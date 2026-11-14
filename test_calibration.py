import tempfile
import unittest
from pathlib import Path

import numpy as np

from calibration import (
	DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH, MAX_HEAD_RADIUS, MIN_HEAD_RADIUS,
	calibrate, load_profile, make_trials, save_profile, _predicted_answers,
)


def answers(trials, scale, noise=0.0, seed=0):
	"""Answers of a listener whose cues are `scale` times the rendered ones."""
	rng = np.random.default_rng(seed)
	references = np.array([t.reference for t in trials])
	tests = np.array([t.angle for t in trials])
	return _predicted_answers(references, tests, scale) + rng.normal(0, noise, len(trials))


class CalibrationTests(unittest.TestCase):
	def test_trials_are_front_only_with_a_reference_and_a_shift(self):
		for seed in range(50):
			trials = make_trials(10, np.random.default_rng(seed))
			references = np.array([t.reference for t in trials])
			self.assertEqual(len(trials), 10)
			self.assertEqual(np.sum(references > 0), 5)
			self.assertTrue(np.all(np.abs(references) >= 25))
			self.assertTrue(np.all(np.abs(np.diff(references)) >= 15))
			for t in trials:
				self.assertGreaterEqual(abs(t.offset), 10)
				self.assertLessEqual(abs(t.offset), 20)
				self.assertEqual(np.sign(t.angle), np.sign(t.reference))
				self.assertTrue(10 <= abs(t.angle) <= 60)

	def test_recovers_personal_strength(self):
		for scale in (0.8, 1.0, 1.15):
			estimates = []
			for seed in range(20):
				trials = make_trials(10, np.random.default_rng(seed))
				result = calibrate(trials, answers(trials, scale, noise=4, seed=seed))
				estimates.append(result.ild_strength)
				self.assertAlmostEqual(result.head_radius, DEFAULT_HEAD_RADIUS * result.ild_strength)
			with self.subTest(scale=scale):
				self.assertAlmostEqual(np.mean(estimates), scale, delta=0.07)
				self.assertLess(np.std(estimates), 0.1)

	def test_noisier_answers_are_reported_as_less_certain(self):
		trials = make_trials(10, np.random.default_rng(1))
		clean = calibrate(trials, answers(trials, 1.0, noise=2))
		noisy = calibrate(trials, answers(trials, 1.0, noise=15))
		self.assertLess(clean.uncertainty, noisy.uncertainty)
		self.assertIn("Good", clean.report)
		self.assertNotIn("Good", noisy.report)

	def test_answers_going_the_wrong_way_change_nothing(self):
		trials = make_trials(10, np.random.default_rng(3))
		result = calibrate(trials, [t.reference - t.offset for t in trials])
		self.assertIsNone(result.head_radius)
		self.assertIsNone(result.ild_strength)
		self.assertIn("did not follow", result.report)

	def test_result_stays_in_range(self):
		trials = make_trials(10, np.random.default_rng(4))
		for scale in (0.6, 2.0):
			result = calibrate(trials, answers(trials, scale))
			self.assertGreaterEqual(result.head_radius, MIN_HEAD_RADIUS)
			self.assertLessEqual(result.head_radius, MAX_HEAD_RADIUS)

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
