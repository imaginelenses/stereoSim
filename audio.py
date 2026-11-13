import pyaudio
import wave
import numpy as np

from scipy.signal import lfilter

class Audio:
	def __init__(self, wavfile, bearing=0):
		self._get_wave_file(wavfile)
		self.bearing = bearing
		self.BLOCK_LEN = 1024
		self.p = pyaudio.PyAudio()
		self.stream = self.p.open(
			format=pyaudio.paInt16,
			channels=2, # stereo audio
			rate=self.RATE,
			input=False,
			output=True,
			start=False,
			stream_callback=self._audio_callback,
			frames_per_buffer=self.BLOCK_LEN)
		self.head_radius = 0.09  # Approximate radius of the human head in meters
		
		self.itd_left = ITD(self.head_radius, self.RATE)
		self.itd_right = ITD(self.head_radius, self.RATE)
		
		self.ild_left = ILD(self.head_radius, self.RATE)
		self.ild_right = ILD(self.head_radius, self.RATE)
		
		self.bearing_rad = np.deg2rad(bearing + 90) / 2

		self.OUTPUT_GAIN = 0.5 # Overall gain to leave room for near ear treble boost


	def _get_wave_file(self, wavfile):
		print('Name of wave file: %s' % wavfile)

		# Open wave file
		self.wf = wave.open(wavfile, 'rb')

		# Read wave file properties
		self.RATE        = self.wf.getframerate()     # Frame rate (frames/second)
		self.WIDTH       = self.wf.getsampwidth()     # Number of bytes per sample
		self.LEN         = self.wf.getnframes()       # Signal length
		self.CHANNELS    = self.wf.getnchannels()     # Number of channels

		if self.CHANNELS != 1 or self.WIDTH != 2 or self.LEN == 0:
			self.wf.close()
			raise ValueError('Expected a non-empty mono 16-bit WAV file')

		return
		
	def start(self):
		"""Start the audio stream."""
		self.stream.start_stream()

	def update_bearing(self, bearing):
		"""Update the audio processing based on the bearing angle.

		Args:
			bearing (float): The bearing angle in degrees. 
			Left: -90, Ahead: 0, Right: 90
		"""
		self.bearing = bearing
		self.bearing_rad = np.deg2rad(bearing + 90) / 2
		return

	def update_head_radius(self, radius):
		"""Update the head radius used for audio processing.

		Args:
			radius (float): The radius of the head in meters.
		"""
		self.head_radius = radius
		self.itd_left.update_head_radius(radius)
		self.itd_right.update_head_radius(radius)
		self.ild_left.update_head_radius(radius)
		self.ild_right.update_head_radius(radius)
		return

	def _audio_callback(self, in_data, frame_count, time_info, status):
		if frame_count == 0:
			return (b'', pyaudio.paContinue)

		# Fill the entire block, including across one or more file loops.
		chunks = []
		remaining = frame_count
		while remaining:
			if self.wf.tell() == self.LEN:
				self.wf.rewind()
			chunk = self.wf.readframes(remaining)
			if not chunk:
				raise EOFError('WAV file ended before its declared frame count')
			chunks.append(chunk)
			remaining -= len(chunk) // self.WIDTH
		signal_block = np.frombuffer(b''.join(chunks), dtype=np.int16)

		# Apply interaural time difference (ITD) based on head radius and bearing
		bearing = self.bearing
		itd = ITD.calculate_delay(self.head_radius, abs(bearing))

		# Convert ITD to sample delay
		sample_delay = itd * self.RATE

		# Left: negative, Right: positive
		left_delay = sample_delay if bearing > 0 else 0
		right_delay = sample_delay if bearing < 0 else 0

		# Apply ITD delay to the left and right channels
		left = self.itd_left.process_delay(signal_block, left_delay)
		right = self.itd_right.process_delay(signal_block, right_delay)

		# A forward source is 90 degrees off-axis to both ears. The angles
		# change continuously as the source moves to either side.
		left_theta = 90.0 + bearing
		right_theta = 90.0 - bearing

		left = self.ild_left.process(left, left_theta)
		right = self.ild_right.process(right, right_theta)

		stereo_block = np.column_stack((left, right)) * self.OUTPUT_GAIN
		stereo_block = np.clip(stereo_block, -32768, 32767).astype(np.int16)

		return (stereo_block.tobytes(), pyaudio.paContinue)

	def close(self):
		"""Close the audio stream and release resources."""
		self.stream.stop_stream()
		self.stream.close()
		self.p.terminate()
		self.wf.close()


class ITD:
	SPEED_OF_SOUND = 343.0  # Speed of sound in m/s
	MAX_DELAY = 0.001  # Maximum interaural time difference in seconds (1 ms)
	BASE_DELAY_SAMPLES = 2
	DELAY_SAMPLES_MARGIN = 4

	def __init__(self, head_radius, RATE):
		self.RATE = RATE
		self.head_radius = head_radius
		self.history_len = (
					int(ITD.MAX_DELAY * self.RATE) 
					+ ITD.BASE_DELAY_SAMPLES 
					+ ITD.DELAY_SAMPLES_MARGIN)
		self.history_buffer = np.zeros(self.history_len, dtype=np.int16) # Single channel history buffer
		self.prev_delay = 0  # Previous sample delay for smooth ramping

	def update_head_radius(self, head_radius):
		self.head_radius = head_radius

	@staticmethod
	def calculate_delay(head_radius, bearing):
		"""
		Calculate the interaural time difference (ITD) 
		based on the current bearing and head radius.
		"""
		angle_rad = np.deg2rad(bearing)
		delay = (head_radius / ITD.SPEED_OF_SOUND) * (angle_rad + np.sin(angle_rad))
		return delay 

	def process_delay(self, sample_block, sample_delay):
		n = len(sample_block)

		# Extended block with history for interpolation
		ext_block = np.concatenate((self.history_buffer, sample_block))

		if self.prev_delay == 0 and sample_delay == 0:
			real_pos = self.history_len - self.BASE_DELAY_SAMPLES
			delayed_block = ext_block[real_pos : real_pos + n]
		else:
			# Ramp up the delay to avoid abrupt changes in the audio signal
			delay = (self.prev_delay 
							+ (sample_delay - self.prev_delay) * np.arange(1, n + 1) / n)

			# Fractional read position (now - delay)
			real_pos = (self.history_len + np.arange(n)) - (delay + self.BASE_DELAY_SAMPLES)

			# Split each read position into whole and fractional parts.
			floor_index = np.floor(real_pos).astype(int)
			fractional_offset = real_pos - floor_index

			# Lagrange weights for the neighbors at floor_index - 1, +0, +1, +2.
			weight_one_before = (
					-fractional_offset * (fractional_offset - 1) * (fractional_offset - 2) / 6.0
			)
			weight_at_floor = (
					(fractional_offset + 1) * (fractional_offset - 1) * (fractional_offset - 2) / 2.0
			)
			weight_one_after = (
					-(fractional_offset + 1) * fractional_offset * (fractional_offset - 2) / 2.0
			)
			weight_two_after = (
					(fractional_offset + 1) * fractional_offset * (fractional_offset - 1) / 6.0
			)

			# Weighted sum of the four neighboring samples.
			delayed_block = (
					weight_one_before  * ext_block[floor_index - 1]
					+ weight_at_floor  * ext_block[floor_index]
					+ weight_one_after * ext_block[floor_index + 1]
					+ weight_two_after * ext_block[floor_index + 2]
			)
		
		# Update history buffer with the latest samples
		self.history_buffer = ext_block[-self.history_len:]

		# Update previous delay for the next block
		self.prev_delay = sample_delay

		return delayed_block

class ILD:
	"""Frequency-dependent interaural level difference (Brown-Duda head shadow).

	One-pole, one-zero filter per ear:
		H(s) = (1 + alpha * s / (2 * w0)) / (1 + s / (2 * w0)),  w0 = c / a
	Low frequencies pass unchanged (DC gain is 1). High frequencies are
	scaled by alpha, which depends on the angle between the source and the ear.
	"""
	ALPHA_MIN = 0.1  # Controls the maximum high-frequency attenuation
	THETA_MIN = 150.0  # Angle (degrees) where the shadow is deepest

	def __init__(self, head_radius, RATE):
		self.RATE = RATE
		self.update_head_radius(head_radius)
		self.filter_state = np.zeros(1)  # Filter state carried across blocks
		self.previous_input = 0.0
		self.previous_alpha = None

	def update_head_radius(self, head_radius):
		self.head_radius = head_radius

		# beta = fs / w0, used by the bilinear transform
		self.beta = self.RATE * self.head_radius / ITD.SPEED_OF_SOUND

	@staticmethod
	def _calculate_alpha(theta):
		"""
		Calculate the high-frequency gain for the angle between
		the source and the ear axis (in degrees, 0 to 180).

		The gain decreases smoothly to ALPHA_MIN at THETA_MIN and remains there
		for larger angles.
		"""
		theta = np.clip(theta, 0.0, 180.0)
		theta = np.minimum(theta, ILD.THETA_MIN)
		alpha = (
			(1.0 + ILD.ALPHA_MIN) / 2
			+ (1.0 - ILD.ALPHA_MIN) / 2
			* np.cos(np.pi * theta / ILD.THETA_MIN)
		)
		return np.clip(alpha, ILD.ALPHA_MIN, 1.0)

	def process(self, sample_block, theta):
		target_alpha = self._calculate_alpha(theta)
		sample_block = np.asarray(sample_block, dtype=float)
		if sample_block.size == 0:
			return sample_block

		if self.previous_alpha is None:
			alpha = np.full(sample_block.size, target_alpha)
		else:
			alpha = np.linspace(
				self.previous_alpha, target_alpha, sample_block.size
			)

		beta = self.beta

		# Apply the bilinear-transform numerator with smoothly varying alpha.
		previous_samples = np.concatenate(
			([self.previous_input], sample_block[:-1])
		)
		filter_input = (
			sample_block
			+ previous_samples
			+ beta * alpha * (sample_block - previous_samples)
		) / (1 + beta)
		denominator = np.array([1.0, (1 - beta) / (1 + beta)])

		filtered_block, self.filter_state = lfilter(
			[1.0], denominator, filter_input, zi=self.filter_state
		)
		self.previous_input = sample_block[-1]
		self.previous_alpha = target_alpha

		return filtered_block