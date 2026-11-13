import tempfile
import unittest
from pathlib import Path

import numpy as np

from calibration import (
	DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH, MAX_HEAD_RADIUS, MIN_STEP,
	Trial, calibrate, load_profile, make_trials, save_profile, _itd_shape,
)


def perceived(true_bearing, ratio):
	"""Where a listener whose cues are `ratio` times the rendered ones hears a sound."""
	grid = np.linspace(-90, 90, 20001)
	return float(np.interp(_itd_shape(true_bearing) / ratio, _itd_shape(grid), grid))


class CalibrationTests(unittest.TestCase):
	def test_trials_are_front_only_spread_and_not_near_center(self):
		for seed in range(50):
			angles = np.array([t.angle for t in make_trials(10, np.random.default_rng(seed))])
			self.assertEqual(len(angles), 10)
			self.assertTrue(np.all(np.abs(angles) >= 15))
			self.assertTrue(np.all(np.abs(angles) <= 60))
			self.assertTrue(np.all(np.abs(np.diff(angles)) >= MIN_STEP))
			self.assertEqual(np.sum(angles > 0), 5)

	def test_recovers_personal_strength(self):
		for seed in range(10):
			trials = make_trials(10, np.random.default_rng(seed))
			for scale in (0.75, 0.9, 1.0, 1.2, 1.3):
				guesses = [perceived(t.angle, scale) for t in trials]
				result = calibrate(trials, guesses)
				with self.subTest(seed=seed, scale=scale):
					self.assertAlmostEqual(result.head_radius, DEFAULT_HEAD_RADIUS * scale, delta=0.004)
					self.assertAlmostEqual(result.ild_strength, scale, delta=0.05)
					self.assertLess(result.scatter, 2)

	def test_a_slip_of_the_hand_is_ignored(self):
		trials = make_trials(10, np.random.default_rng(2))
		guesses = [perceived(t.angle, 1.1) for t in trials]
		guesses[3] = -guesses[3] / 3 + 5 * np.sign(trials[3].angle)  # wild answer
		result = calibrate(trials, guesses)
		self.assertAlmostEqual(result.ild_strength, 1.1, delta=0.05)
		self.assertIn("(ignored)", result.report)

	def test_report_flags_unreliable_answers(self):
		trials = make_trials(5, np.random.default_rng(4))
		rng = np.random.default_rng(0)
		noisy = [t.angle + rng.normal(0, 25) for t in trials]
		result = calibrate(trials, np.clip(noisy, -85, 85))
		self.assertIn("Average error", result.report)
		self.assertNotIn("Good", result.report)

	def test_rejects_inconsistent_guesses(self):
		trials = make_trials(5, np.random.default_rng(3))
		result = calibrate(trials, [-t.angle for t in trials])
		self.assertIsNone(result.head_radius)
		self.assertIsNone(result.ild_strength)
		self.assertIn("not consistent", result.report)

	def test_result_stays_in_range_and_ignores_answers_at_the_slider_end(self):
		trials = [Trial(a) for a in (20.0, -25.0, 35.0, -45.0, 60.0, -58.0)]
		result = calibrate(trials, [a.angle / 5 for a in trials])
		self.assertEqual(result.head_radius, MAX_HEAD_RADIUS)
		self.assertEqual(result.ild_strength, MAX_HEAD_RADIUS / DEFAULT_HEAD_RADIUS)
		result = calibrate(trials, [20.0, -25.0, 35.0, -45.0, 90.0, -90.0])
		self.assertAlmostEqual(result.head_radius, DEFAULT_HEAD_RADIUS, places=6)
		self.assertIsNone(calibrate(trials, [90.0, -90.0] * 3).head_radius)

	def test_single_profile_is_replaced_and_bad_files_fall_back(self):
		defaults = (DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH)
		with tempfile.TemporaryDirectory() as folder:
			path = Path(folder) / "profile.json"
			self.assertEqual(load_profile(path), defaults)
			save_profile(0.08, 0.8, path)
			save_profile(0.1, 1.2, path)
			self.assertEqual(load_profile(path), (0.1, 1.2))
			self.assertEqual(len(list(Path(folder).iterdir())), 1)
			path.write_text("not json")
			self.assertEqual(load_profile(path), defaults)
			save_profile(5.0, 1.0, path)
			self.assertEqual(load_profile(path), defaults)


if __name__ == "__main__":
	unittest.main()
