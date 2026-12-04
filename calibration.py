from collections import namedtuple
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DEFAULT_HEAD_RADIUS = 0.09  # meters
MIN_HEAD_RADIUS = 0.06
MAX_HEAD_RADIUS = 0.12
DEFAULT_ILD_STRENGTH = 1.0
MIN_ILD_STRENGTH = 0.5
MAX_ILD_STRENGTH = 1.5

# Each trial plays a reference at a known angle (shown to the listener), then
# the same sound shifted by a small offset. The listener places the shifted
# sound relative to the reference. Judging a change against an anchor is much
# finer than placing a sound with no reference, and bias in where the reference
# is heard cancels out. The answers fit one overall strength that scales the
# time and level cues together.
Trial = namedtuple("Trial", "reference offset")
Trial.angle = property(lambda self: self.reference + self.offset)  # Shifted sound
REFERENCE_RANGE = (25.0, 50.0)  # Magnitude; stays in front and off the extremes
OFFSET_RANGE = (10.0, 20.0)  # Magnitude of the shift, above what is audible at the sides
MAX_ANGLE = 60.0  # The level difference peaks near 61 degrees
MIN_ANGLE = 10.0  # The shifted sound stays on the reference's side
MIN_REFERENCE_STEP = 15.0  # Minimum change between consecutive references
MIN_TRIALS = 4
ANSWER_SPREAD = 8.0  # Assumed scatter (degrees) of one answer
PRIOR_SPREAD = 0.3  # Assumed spread of listener strength around the default
MIN_SCALE = MIN_HEAD_RADIUS / DEFAULT_HEAD_RADIUS
MAX_SCALE = MAX_HEAD_RADIUS / DEFAULT_HEAD_RADIUS

PROFILE_PATH = Path(__file__).resolve().parent / "profile.txt"


def make_trials(count=10, rng=None):
	"""Random reference/offset pairs, all in front of the listener.

	References are split evenly between both sides and never near straight ahead
	or at the extremes. The shifted sound stays on the reference's side, and
	consecutive references differ by at least MIN_REFERENCE_STEP.
	"""
	rng = rng or np.random.default_rng()
	edges = np.linspace(*REFERENCE_RANGE, count + 1)
	for _ in range(1000):
		magnitudes = [rng.uniform(a, b) for a, b in zip(edges[:-1], edges[1:])]
		signs = [1] * (count // 2) + [-1] * (count // 2)
		signs += [int(rng.choice([-1, 1]))] * (count % 2)
		references = rng.permutation(np.array(magnitudes) * rng.permutation(signs))
		if np.any(np.abs(np.diff(references)) < MIN_REFERENCE_STEP):
			continue

		trials = []
		for reference in references:
			side = np.sign(reference)
			options = [
				side * rng.uniform(*OFFSET_RANGE) * direction for direction in (-1, 1)]
			options = [
				o for o in options if MIN_ANGLE <= abs(reference + o) <= MAX_ANGLE
				and np.sign(reference + o) == side]
			if not options:
				break
			trials.append(Trial(float(reference), float(options[rng.integers(len(options))])))
		else:
			return trials
	raise RuntimeError("Could not generate calibration trials")


def _itd_shape(bearing):
	rad = np.deg2rad(np.asarray(bearing, dtype=float))
	return rad + np.sin(rad)


def _expected_guess(bearings, shape, limit, ratio):
	"""Where a listener described by `ratio` would place each sound."""
	grid = np.linspace(-limit, limit, 1801)
	return np.interp(shape(bearings) / ratio, shape(grid), grid)


def _predicted_answers(references, tests, scale):
	"""Answer of a listener who trusts the reference and hears the shift."""
	return references + (
		_expected_guess(tests, _itd_shape, 90.0, scale)
		- _expected_guess(references, _itd_shape, 90.0, scale))


@dataclass
class CalibrationResult:
	head_radius: float | None  # None: keep the previous value
	ild_strength: float | None
	uncertainty: float | None  # One standard error of the fitted strength
	scatter: float | None  # RMS spread of answers around the fitted model
	direction_correct: int  # Answers that moved the right way from the reference
	report: str


def calibrate(trials, guesses):
	"""Fit the listener's overall strength and describe how well answers matched."""
	references = np.array([t.reference for t in trials])
	tests = np.array([t.angle for t in trials])
	offsets = tests - references
	guesses = np.asarray(guesses, dtype=float)
	shifts = guesses - references
	direction_correct = int(np.sum(np.sign(shifts) == np.sign(offsets)))

	scale = uncertainty = scatter = None
	if len(trials) >= MIN_TRIALS and direction_correct > len(trials) / 2:
		grid = np.linspace(MIN_SCALE, MAX_SCALE, 241)
		cost = [
			np.sum((guesses - _predicted_answers(references, tests, k)) ** 2) / ANSWER_SPREAD ** 2
			+ ((k - 1.0) / PRIOR_SPREAD) ** 2
			for k in grid]
		scale = float(grid[int(np.argmin(cost))])

		residuals = guesses - _predicted_answers(references, tests, scale)
		scatter = float(np.sqrt(np.mean(residuals ** 2)))
		sensitivity = (_predicted_answers(references, tests, scale + 0.01)
			- _predicted_answers(references, tests, scale - 0.01)) / 0.02
		information = np.sum(sensitivity ** 2) / max(scatter, 1.0) ** 2 + 1 / PRIOR_SPREAD ** 2
		uncertainty = float(1 / np.sqrt(information))

	result = CalibrationResult(
		head_radius=None if scale is None else DEFAULT_HEAD_RADIUS * scale,
		ild_strength=None if scale is None else DEFAULT_ILD_STRENGTH * scale,
		uncertainty=uncertainty,
		scatter=scatter,
		direction_correct=direction_correct,
		report="")
	result.report = _format_report(trials, guesses, result, scale)
	return result


def _verdict(result):
	if result.head_radius is None:
		return ("Your answers did not follow the changes in direction, so nothing "
			"was changed. Try again with headphones in a quiet place.")
	if result.uncertainty > 0.12:
		return ("Low confidence: your answers were uneven, so the setting stays "
			"close to the default. Repeating the calibration may help.")
	if result.uncertainty > 0.08:
		return "Fair: the sound was tuned, but your answers were a bit uneven."
	return "Good: your answers were consistent, so the tuning should be reliable."


def _format_report(trials, guesses, result, scale):
	lines = ["Reference   Played   You said   Change played / heard"]
	shifts_played, shifts_heard = [], []
	for trial, guess in zip(trials, guesses):
		played, heard = trial.offset, guess - trial.reference
		shifts_played.append(abs(played))
		shifts_heard.append(heard * np.sign(played))
		lines.append(
			f"{trial.reference:+8.0f}°{trial.angle:+8.0f}°{guess:+9.0f}°"
			f"{played:+10.0f}° /{heard:+4.0f}°")

	lines += ["", f"Moved the right way: {result.direction_correct} of {len(trials)}",
		f"Average change played: {np.mean(shifts_played):.0f}°, "
		f"heard: {np.mean(shifts_heard):.0f}°"]
	if scale is not None:
		lines.append(f"Personal strength: 1.00 -> {scale:.2f} (±{result.uncertainty:.2f})")
		lines.append(
			f"Consistency: answers vary by about ±{result.scatter:.0f}° around the "
			f"fitted model, so changes smaller than about {2 * result.scatter:.0f}° "
			"probably can't be told apart.")
	lines += ["", _verdict(result)]
	return "\n".join(lines)


def load_profile(path=PROFILE_PATH):
	"""Return the saved (head_radius, ild_strength), or defaults if none is valid."""
	try:
		values = {}
		for line in Path(path).read_text().splitlines():
			line = line.strip()
			if line and not line.startswith("#"):
				key, _, value = line.partition("=")
				values[key.strip()] = float(value)
		radius = values["head_radius"]
		strength = values["ild_strength"]
	except (OSError, ValueError, KeyError):
		return DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH
	if not (MIN_HEAD_RADIUS <= radius <= MAX_HEAD_RADIUS
			and MIN_ILD_STRENGTH <= strength <= MAX_ILD_STRENGTH):
		return DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH
	return radius, strength


def save_profile(head_radius, ild_strength, path=PROFILE_PATH):
	"""Save the single profile, replacing whatever was there."""
	Path(path).write_text(
		f"head_radius={float(head_radius)}\nild_strength={float(ild_strength)}\n")
