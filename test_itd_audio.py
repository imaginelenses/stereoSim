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

	def test_centered_signal_is_continuous_across_blocks(self):
		samples = (20000 * np.sin(2 * np.pi * 440 * np.arange(2048) / 48000)).astype(np.int16)
		audio = self.create_audio(samples)
		output = np.concatenate([self.read_block(audio, 1024) for _ in range(2)])
		expected = np.concatenate((np.zeros(2, dtype=np.int16), samples[:-2]))
		expected = (expected * (np.sqrt(0.5) / 2)).astype(np.int16)
		np.testing.assert_array_equal(output[:, 0], expected)
		np.testing.assert_array_equal(output[:, 1], expected)

	def test_loop_fills_blocks_without_dropping_tail(self):
		audio = self.create_audio([1000, 2000, 3000])
		output = np.concatenate([self.read_block(audio, 2) for _ in range(3)])
		expected = (np.array([0, 0, 1000, 2000, 3000, 1000]) * (np.sqrt(0.5) / 2)).astype(np.int16)
		np.testing.assert_array_equal(output[:, 0], expected)
		np.testing.assert_array_equal(output[:, 1], expected)

	def test_interpolation_overshoot_is_attenuated_before_conversion(self):
		audio = self.create_audio([1000] * 8)
		audio.itd_left.process_delay = lambda block, delay: np.full(len(block), 36862.875)
		audio.itd_right.process_delay = lambda block, delay: np.full(len(block), -36862.875)
		output = self.read_block(audio, 8)
		self.assertEqual(output[0, 0], int(36862.875 * np.sqrt(0.5) / 2))
		self.assertEqual(output[0, 1], int(-36862.875 * np.sqrt(0.5) / 2))

	def test_output_clips_after_gain(self):
		audio = self.create_audio([1000] * 8)
		audio.itd_left.process_delay = lambda block, delay: np.full(len(block), 100000.0)
		audio.itd_right.process_delay = lambda block, delay: np.full(len(block), -100000.0)
		output = self.read_block(audio, 8)
		self.assertTrue(np.all(output[:, 0] == 32767))
		self.assertTrue(np.all(output[:, 1] == -32768))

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

	def test_panning_changes_smoothly_across_block(self):
		audio = self.create_audio([10000] * 32)
		audio.itd_left.process_delay = lambda block, delay: block.astype(float)
		audio.itd_right.process_delay = lambda block, delay: block.astype(float)
		before = self.read_block(audio, 8)
		audio.update_bearing(90)
		after = self.read_block(audio, 8)
		self.assertLess(abs(int(after[0, 0]) - int(before[-1, 0])), 500)
		self.assertEqual(after[-1, 0], 0)
		self.assertEqual(after[-1, 1], 5000)

	def test_rejects_empty_or_non_mono_16_bit_files(self):
		for file in (make_wav(b''), make_wav(b'\0\0\0\0', channels=2), make_wav(b'\0', width=1)):
			with self.subTest(file=file):
				with self.assertRaisesRegex(ValueError, 'non-empty mono 16-bit'):
					Audio(file)


if __name__ == '__main__':
	unittest.main()
