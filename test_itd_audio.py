import io
import unittest
import wave
from unittest.mock import patch

import numpy as np

from audio import Audio


def make_wav(samples, channels=1, width=2):
	file = io.BytesIO()
	with wave.open(file, 'wb') as writer:
		writer.setnchannels(channels)
		writer.setsampwidth(width)
		writer.setframerate(48000)
		writer.writeframes(samples)
	file.seek(0)
	return file


class AudioCallbackTests(unittest.TestCase):
	def setUp(self):
		pyaudio_patch = patch('audio.pyaudio.PyAudio')
		pyaudio_patch.start()
		self.addCleanup(pyaudio_patch.stop)

	def create_audio(self, samples, yaw=0):
		file = make_wav(np.asarray(samples, dtype=np.int16).tobytes())
		audio = Audio(file, bearing=yaw)
		self.addCleanup(audio.close)
		return audio

	def read_block(self, audio, size):
		data, _ = audio._audio_callback(None, size, None, 0)
		self.assertEqual(len(data), size * 2 * np.dtype(np.int16).itemsize)
		return np.frombuffer(data, dtype=np.int16).reshape(size, 2)

	def test_far_ear_is_delayed_with_independent_state(self):
		samples = np.zeros(2048, dtype=np.int16)
		samples[1024 + 256] = 20000
		for bearing, far_channel in ((60, 0), (-60, 1)):
			with self.subTest(bearing=bearing):
				audio = self.create_audio(samples, yaw=bearing)
				self.read_block(audio, 1024)
				output = self.read_block(audio, 1024)
				far_peak = np.argmax(np.abs(output[:, far_channel]))
				near_peak = np.argmax(np.abs(output[:, 1 - far_channel]))
				self.assertGreater(far_peak, near_peak)
				far_itd = audio.itd_left if far_channel == 0 else audio.itd_right
				near_itd = audio.itd_right if far_channel == 0 else audio.itd_left
				self.assertGreater(far_itd.prev_delay, 0)
				self.assertEqual(near_itd.prev_delay, 0)

	def test_no_gain_step_when_crossing_straight_ahead(self):
		samples = (10000 * np.sin(2 * np.pi * 300 * np.arange(8192) / 48000)).astype(np.int16)
		audio = self.create_audio(samples, yaw=-0.5)
		before = self.read_block(audio, 1024)
		audio.update_bearing(0.5)
		after = self.read_block(audio, 1024)
		for channel in range(2):
			step = abs(int(after[0, channel]) - int(before[-1, channel]))
			typical = np.max(np.abs(np.diff(before[:, channel].astype(int))))
			self.assertLessEqual(step, 2 * typical)

	def test_loudness_is_roughly_constant_across_bearings(self):
		noise = np.random.default_rng(0).normal(0, 3000, 48000).astype(np.int16)
		levels = []
		for bearing in (0, 30, 60, 90):
			audio = self.create_audio(noise, yaw=bearing)
			self.read_block(audio, 2048)  # let the gain ramp settle
			output = self.read_block(audio, 8192).astype(float)
			levels.append(10 * np.log10(np.mean(output ** 2)))
		self.assertLess(max(levels) - min(levels), 3.0)

	def test_room_adds_delayed_energy_after_an_impulse(self):
		samples = np.zeros(2048, dtype=np.int16)
		samples[100] = 20000
		audio = self.create_audio(samples)
		output = self.read_block(audio, 1024).astype(float)
		first_reflection = int(0.0071 * 48000)
		# Direct sound arrives at 102 (base delay); reflections come well after it.
		self.assertGreater(np.max(np.abs(output[102 + first_reflection - 2:, 0])), 0)

	def test_test_sound_is_continuous_noise(self):
		audio = self.create_audio([0] * 8)
		audio.set_test_sound(True)
		output = self.read_block(audio, 48000)
		for start in range(0, 48000, 4800):
			self.assertGreater(np.std(output[start:start + 4800, 0]), 100)

	def test_test_sound_is_dry_and_room_returns_afterwards(self):
		audio = self.create_audio([0] * 8)
		audio.set_test_sound(True)
		self.assertFalse(audio.room_enabled)
		audio.set_test_sound(False)
		self.assertTrue(audio.room_enabled)

	def test_ild_strength_scales_level_difference(self):
		noise = np.random.default_rng(2).normal(0, 3000, 48000).astype(np.int16)
		differences = []
		for strength in (0.5, 1.0, 1.5):
			audio = self.create_audio(noise, yaw=40)
			audio.update_ild_strength(strength)
			self.read_block(audio, 2048)
			out = self.read_block(audio, 8192).astype(float)
			differences.append(abs(np.diff(10 * np.log10(np.mean(out ** 2, axis=0)))[0]))
		self.assertLess(differences[0], differences[1])
		self.assertLess(differences[1], differences[2])

	def test_room_tail_rings_after_the_direct_sound(self):
		samples = np.zeros(48000, dtype=np.int16)
		samples[100] = 20000
		audio = self.create_audio(samples)
		audio.DIRECT_GAIN = 0
		output = self.read_block(audio, 24000).astype(float)
		tail = output[int(0.1 * 48000):int(0.3 * 48000)]
		self.assertGreater(np.max(np.abs(tail)), 20)

	def test_rejects_empty_or_non_mono_16_bit_files(self):
		for file in (make_wav(b''), make_wav(b'\0\0\0\0', channels=2), make_wav(b'\0', width=1)):
			with self.subTest(file=file):
				with self.assertRaisesRegex(ValueError, 'non-empty mono 16-bit'):
					Audio(file)


if __name__ == '__main__':
	unittest.main()
