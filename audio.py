import pyaudio
import wave
import numpy as np

from scipy.signal import lfilter, freqz, butter, sosfilt, sosfilt_zi

class Audio:
	TEST_NOISE_RMS = 4000
	# A narrow band makes the direction easy to pick out. It stays below 1 kHz, where
	# the delay is unambiguous and most precisely judged.
	TEST_BAND = (300.0, 1000.0)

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
		self.ild_strength = 1.0  # Scales the level difference in dB (1 = as modeled)
		
		self.itd_left = ITD(self.head_radius, self.RATE)
		self.itd_right = ITD(self.head_radius, self.RATE)
		
		self.ild_left = ILD(self.head_radius, self.RATE)
		self.ild_right = ILD(self.head_radius, self.RATE)
		
		self.bearing_rad = np.deg2rad(bearing + 90) / 2

		self.room = Room(self.RATE)
		self.loudness_gain = 1.0  # Last loudness compensation gain, for ramping

		self.test_sound = False
		self.test_sos = None
		self.room_enabled = True
		self.last_direct = None  # Latest direct-path block (no room), read by the live plot
		self.rng = np.random.default_rng()

		self.OUTPUT_GAIN = 0.5 # Overall gain to leave room for near ear treble boost
		self.DIRECT_GAIN = 0.7 # Direct sound level against the room (lower sounds farther away)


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

	def update_ild_strength(self, strength):
		"""Scale the interaural level difference (in dB) for this listener."""
		self.ild_strength = strength
		return

	def _audio_callback(self, in_data, frame_count, time_info, status):
		if frame_count == 0:
			return (b'', pyaudio.paContinue)

		if self.test_sound:
			signal_block = self._test_sound_block(frame_count)
		else:
			signal_block = self._read_wave_block(frame_count)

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
		strength = self.ild_strength

		left = self.ild_left.process(left, left_theta, strength)
		right = self.ild_right.process(right, right_theta, strength)

		# Keep the overall loudness steady as the head shadow changes.
		gain = self._loudness_gain(left_theta, right_theta, strength, frame_count)

		# The room is fed by the dry source, so it does not move with the
		# bearing. Quieter direct sound against the room pushes the source out.
		if self.room_enabled:
			wet_left, wet_right = self.room.process(signal_block)
		else:
			wet_left = wet_right = 0.0

		direct_left = left * gain * self.DIRECT_GAIN
		direct_right = right * gain * self.DIRECT_GAIN
		self.last_direct = np.column_stack((direct_left, direct_right)) * self.OUTPUT_GAIN

		stereo_block = np.column_stack((
			direct_left + wet_left,
			direct_right + wet_right)) * self.OUTPUT_GAIN
		stereo_block = np.clip(stereo_block, -32768, 32767).astype(np.int16)

		return (stereo_block.tobytes(), pyaudio.paContinue)

	def _read_wave_block(self, frame_count):
		"""Read one block from the file, looping back to the start as needed."""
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
		return np.frombuffer(b''.join(chunks), dtype=np.int16)

	def set_test_sound(self, enabled):
		"""Play continuous narrowband noise (used for calibration) instead of the file.

		The test sound is dry: the room blurs the left/right cues, so the
		listener should judge the cues alone.
		"""
		self.test_sound = enabled
		self.room_enabled = not enabled

	def _test_sound_block(self, frame_count):
		"""Continuous narrowband noise for calibration."""
		band = Audio.TEST_BAND
		if self.test_sos is None:
			self.test_sos = butter(4, band, btype='bandpass', fs=self.RATE, output='sos')
			self.test_zi = sosfilt_zi(self.test_sos) * 0

		# Scale so the band's RMS matches TEST_NOISE_RMS
		scale = self.TEST_NOISE_RMS * np.sqrt((self.RATE / 2) / (band[1] - band[0]))
		noise = self.rng.standard_normal(frame_count) * scale
		out, self.test_zi = sosfilt(self.test_sos, noise, zi=self.test_zi)
		return out.astype(np.int16)

	def _loudness_gain(self, left_theta, right_theta, strength, frame_count):
		"""Per-sample gain that holds the two-ear power at its straight-ahead value."""
		power = (
			self.ild_left.power_gain(ILD._calculate_alpha(left_theta, strength))
			+ self.ild_right.power_gain(ILD._calculate_alpha(right_theta, strength)))
		reference = 2 * self.ild_left.power_gain(ILD._calculate_alpha(90.0, strength))
		target = float(np.clip(np.sqrt(reference / power), 0.5, 1.5))

		# Ramp across the block so the gain never steps.
		gain = np.linspace(self.loudness_gain, target, frame_count + 1)[1:]
		self.loudness_gain = target
		return gain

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
	ALPHA_MAX = 2.0  # High-frequency gain of an ear facing the source
	THETA_MIN = 150.0  # Angle (degrees) where the shadow is deepest
	LOUDNESS_BAND = (300.0, 8000.0)  # Hz, where the head shadow affects perceived loudness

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
		self._build_power_table()

	def _build_power_table(self):
		"""Tabulate the filter's power gain per alpha for loudness compensation."""
		self._alpha_grid = np.geomspace(0.02, 3.5, 60)
		w = np.linspace(
			2 * np.pi * ILD.LOUDNESS_BAND[0] / self.RATE,
			2 * np.pi * min(ILD.LOUDNESS_BAND[1], self.RATE / 2.05) / self.RATE,
			256)
		weight = 1 / w  # Equal weight per octave
		a0 = 1 + self.beta
		denominator = [1.0, (1 - self.beta) / a0]
		powers = []
		for alpha in self._alpha_grid:
			numerator = [(1 + alpha * self.beta) / a0, (1 - alpha * self.beta) / a0]
			_, h = freqz(numerator, denominator, worN=w)
			powers.append(np.sum(np.abs(h) ** 2 * weight) / np.sum(weight))
		self._power_grid = np.array(powers)

	def power_gain(self, alpha):
		return float(np.interp(alpha, self._alpha_grid, self._power_grid))

	@staticmethod
	def _calculate_alpha(theta, strength=1.0):
		"""
		Calculate the high-frequency gain for the angle between
		the source and the ear axis (in degrees, 0 to 180).

		An ear facing the source (0 degrees) boosts high frequencies, a straight
		ahead source (90 degrees) is mildly attenuated, and the shadow is deepest
		at THETA_MIN. Raising alpha to `strength` scales the level difference in
		dB (0 = no head shadow at all).
		"""
		theta = np.clip(theta, 0.0, 180.0)
		half_min = ILD.ALPHA_MIN / 2
		alpha = (1 + half_min) + (1 - half_min) * np.cos(
				np.deg2rad(theta / ILD.THETA_MIN * 180))
		return alpha ** strength

	def process(self, sample_block, theta, strength=1.0):
		target_alpha = self._calculate_alpha(theta, strength)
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


class _Delayed:
	"""Block-wise comb/all-pass section: y[n] = ... + g * y[n - D].

	Each chunk is at most D samples, so it only needs outputs from earlier
	chunks and can be computed with vector operations.
	"""
	def __init__(self, delay, gain, allpass=False):
		self.delay = delay
		self.gain = gain
		self.allpass = allpass
		self.x_hist = np.zeros(delay)
		self.y_hist = np.zeros(delay)

	def process(self, x):
		out = np.empty(len(x))
		g, d = self.gain, self.delay
		for start in range(0, len(x), d):
			xc = x[start:start + d]
			m = len(xc)
			if self.allpass:
				yc = -g * xc + self.x_hist[:m] + g * self.y_hist[:m]
				self.x_hist = np.concatenate((self.x_hist[m:], xc))
			else:
				yc = xc + g * self.y_hist[:m]
			self.y_hist = np.concatenate((self.y_hist[m:], yc))
			out[start:start + m] = yc
		return out


class Room:
	"""A small room: early reflections plus a short reverberant tail.

	Both are fed by the mono source with different delays per ear, so they are
	decorrelated and do not depend on the bearing. The direct sound is then
	quieter than the room, which is the main cue that the source is outside
	the head. The one-pole low-pass darkens the room as real walls do.
	"""
	LEFT_TAPS = ((0.0071, 0.22), (0.0131, 0.16), (0.0217, 0.11), (0.0309, 0.07))
	RIGHT_TAPS = ((0.0089, 0.22), (0.0157, 0.16), (0.0243, 0.11), (0.0337, 0.07))
	LEFT_COMBS = (0.0297, 0.0371, 0.0411, 0.0437)
	RIGHT_COMBS = (0.0311, 0.0383, 0.0427, 0.0451)
	ALLPASSES = (0.0050, 0.0017)
	COMB_GAIN = 0.7  # Feedback; about 0.6 s of decay
	ALLPASS_GAIN = 0.6
	TAIL_GAIN = 0.25  # Level of the tail against the dry source
	DAMPING = 0.35  # One-pole low-pass coefficient (0 = no damping)

	def __init__(self, RATE):
		self.left_taps = [(int(d * RATE), g) for d, g in Room.LEFT_TAPS]
		self.right_taps = [(int(d * RATE), g) for d, g in Room.RIGHT_TAPS]
		self.history_len = max(d for d, _ in self.left_taps + self.right_taps)
		self.history = np.zeros(self.history_len)
		self.left_state = np.zeros(1)
		self.right_state = np.zeros(1)
		self.left_tail = self._tail(Room.LEFT_COMBS, RATE)
		self.right_tail = self._tail(Room.RIGHT_COMBS, RATE)

	@staticmethod
	def _tail(comb_delays, RATE):
		combs = [_Delayed(int(d * RATE), Room.COMB_GAIN) for d in comb_delays]
		allpasses = [_Delayed(int(d * RATE), Room.ALLPASS_GAIN, True) for d in Room.ALLPASSES]
		return combs, allpasses

	@staticmethod
	def _run_tail(tail, x):
		combs, allpasses = tail
		y = sum(c.process(x) for c in combs) * (Room.TAIL_GAIN / len(combs))
		for a in allpasses:
			y = a.process(y)
		return y

	def _taps(self, ext_block, taps, n):
		wet = np.zeros(n)
		for delay, gain in taps:
			start = self.history_len - delay
			wet += gain * ext_block[start : start + n]
		return wet

	def process(self, sample_block):
		n = len(sample_block)
		dry = sample_block.astype(float)
		ext_block = np.concatenate((self.history, dry))

		left = self._taps(ext_block, self.left_taps, n)
		right = self._taps(ext_block, self.right_taps, n)
		self.history = ext_block[-self.history_len:]
		left = left + self._run_tail(self.left_tail, dry)
		right = right + self._run_tail(self.right_tail, dry)

		b, a = [1 - Room.DAMPING], [1.0, -Room.DAMPING]
		left, self.left_state = lfilter(b, a, left, zi=self.left_state)
		right, self.right_state = lfilter(b, a, right, zi=self.right_state)
		return left, right
