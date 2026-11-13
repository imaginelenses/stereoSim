import json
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

MIN_CORRELATION = 0.5  # Guesses less consistent than this are rejected
SATURATION_ANGLE = 88.0  # Guesses at or beyond this are at the slider's end
MIN_USABLE_TRIALS = 4

# Every trial plays both cues together, as the app does, and the answers fit one
# overall strength that scales the time and level cues together.
Trial = namedtuple("Trial", "angle")
TRIAL_RANGE = (15.0, 60.0)  # The level difference peaks near 61 degrees
OUTLIER_ANGLE = 20.0  # Answers this far off the first fit are ignored
MAX_OUTLIERS = 2
MIN_STEP = 20.0  # Minimum angle change between consecutive trials
MIN_SCALE = MIN_HEAD_RADIUS / DEFAULT_HEAD_RADIUS
MAX_SCALE = MAX_HEAD_RADIUS / DEFAULT_HEAD_RADIUS

PROFILE_PATH = Path(__file__).resolve().parent / "profile.json"


def make_trials(count=10, rng=None):
	"""Random lateral test bearings, all in front of the listener.

	One angle per band across the range, split evenly between both sides, so no
	trial is near straight ahead (hard to tell apart) or at the extremes.
	Consecutive trials differ by at least MIN_STEP.
	"""
	rng = rng or np.random.default_rng()
	edges = np.linspace(*TRIAL_RANGE, count + 1)
	for _ in range(1000):
		magnitudes = [rng.uniform(a, b) for a, b in zip(edges[:-1], edges[1:])]
		signs = [1] * (count // 2) + [-1] * (count // 2)
		signs += [int(rng.choice([-1, 1]))] * (count % 2)
		angles = rng.permutation(np.array(magnitudes) * rng.permutation(signs))
		if np.all(np.abs(np.diff(angles)) >= MIN_STEP):
			break
	return [Trial(float(a)) for a in angles]


def _itd_shape(bearing):
	rad = np.deg2rad(np.asarray(bearing, dtype=float))
	return rad + np.sin(rad)


def _fit_ratio(true_bearings, guessed_bearings, shape, limit=SATURATION_ANGLE):
	"""Best fit k with shape(true) = k * shape(guess), or None if inconsistent.

	Answers at the end of the slider are ignored: the true perceived angle may
	lie beyond it, so they would bias the estimate.
	"""
	true_bearings = np.asarray(true_bearings, dtype=float)
	guessed_bearings = np.asarray(guessed_bearings, dtype=float)
	usable = np.abs(guessed_bearings) < limit
	if np.count_nonzero(usable) < MIN_USABLE_TRIALS:
		return None
	true_shape = shape(true_bearings[usable])
	guess_shape = shape(guessed_bearings[usable])

	denominator = np.sum(guess_shape ** 2)
	if denominator < 1e-9 or np.std(guess_shape) < 1e-9:
		return None
	if np.corrcoef(true_shape, guess_shape)[0, 1] < MIN_CORRELATION:
		return None
	return float(np.sum(true_shape * guess_shape) / denominator)


def _expected_guess(bearings, shape, limit, ratio):
	"""Where a listener described by `ratio` would place each sound."""
	grid = np.linspace(-limit, limit, 1801)
	return np.interp(shape(bearings) / ratio, shape(grid), grid)


@dataclass
class CalibrationResult:
	head_radius: float | None  # None: keep the previous value
	ild_strength: float | None
	mean_abs_error: float  # Before calibration
	scatter: float | None  # RMS spread of answers around the fitted model
	sides_correct: int
	report: str


def calibrate(trials, guesses):
	"""Fit the listener's overall strength and describe how well answers matched."""
	angles = np.array([t.angle for t in trials])
	guesses = np.asarray(guesses, dtype=float)
	errors = guesses - angles

	ratio = _fit_ratio(angles, guesses, _itd_shape)
	kept = np.ones(len(angles), dtype=bool)
	scale, scatter = None, None
	if ratio is not None:
		# A slip of the hand shouldn't skew the fit: refit without the worst
		# answers if they are far off the first fit.
		first = np.clip(ratio, MIN_SCALE, MAX_SCALE)
		residual = np.abs(guesses - _expected_guess(angles, _itd_shape, 90.0, first))
		worst = np.argsort(residual)[::-1][:MAX_OUTLIERS]
		kept[worst[residual[worst] > OUTLIER_ANGLE]] = False
		refit = _fit_ratio(angles[kept], guesses[kept], _itd_shape)
		if refit is None:
			kept[:] = True
		else:
			ratio = refit
		scale = float(np.clip(ratio, MIN_SCALE, MAX_SCALE))

		used = kept & (np.abs(guesses) < SATURATION_ANGLE)
		expected = _expected_guess(angles[used], _itd_shape, 90.0, scale)
		scatter = float(np.sqrt(np.mean(np.square(guesses[used] - expected))))

	result = CalibrationResult(
		head_radius=None if scale is None else DEFAULT_HEAD_RADIUS * scale,
		ild_strength=None if scale is None else DEFAULT_ILD_STRENGTH * scale,
		mean_abs_error=float(np.mean(np.abs(errors))),
		scatter=scatter,
		sides_correct=int(np.sum(np.sign(guesses) == np.sign(angles))),
		report="")
	result.report = _format_report(angles, guesses, errors, result, scale, ratio, kept)
	return result


def _verdict(result):
	if result.head_radius is None:
		return ("Your answers were not consistent enough to tune the sound, so "
			"nothing was changed. Try again with headphones in a quiet place.")
	if result.scatter > 15:
		return "Poor: your answers vary a lot. The result may not be reliable."
	if result.scatter > 8:
		return "Fair: the sound was tuned, but your answers were a bit uneven."
	return "Good: your answers were consistent, so the tuning should be reliable."


def _format_report(angles, guesses, errors, result, scale, ratio, kept):
	lines = ["Played   You said   Error"]
	for angle, guess, error, keep in zip(angles, guesses, errors, kept):
		lines.append(f"{angle:+6.0f}°{guess:+10.0f}°{error:+8.0f}°" + ("" if keep else "   (ignored)"))

	abs_errors = np.abs(errors)
	lines += ["", f"Average error: {result.mean_abs_error:.0f}°",
		f"Correct side: {result.sides_correct} of {len(angles)}"]

	near = np.abs(angles) < 35
	if near.any() and (~near).any():
		lines.append(
			f"Near the middle (under 35°): {np.mean(abs_errors[near]):.0f}° error, "
			f"wider angles: {np.mean(abs_errors[~near]):.0f}° error")

	if scale is not None:
		lines.append(f"Personal strength: 1.00 -> {scale:.2f}")
		if ratio != scale:
			lines.append("Your answers asked for more change than the sound allows, "
				"so the result is at its limit.")
	if result.scatter is not None:
		lines.append(
			f"Consistency: answers vary by about ±{result.scatter:.0f}° around the "
			f"fitted curve, so directions closer than about {2 * result.scatter:.0f}° "
			"probably can't be told apart.")
	lines += ["", _verdict(result)]
	return "\n".join(lines)


def load_profile(path=PROFILE_PATH):
	"""Return the saved (head_radius, ild_strength), or defaults if none is valid."""
	try:
		data = json.loads(Path(path).read_text())
		radius = float(data["head_radius"])
		strength = float(data["ild_strength"])
	except (OSError, ValueError, KeyError, TypeError):
		return DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH
	if not (MIN_HEAD_RADIUS <= radius <= MAX_HEAD_RADIUS
			and MIN_ILD_STRENGTH <= strength <= MAX_ILD_STRENGTH):
		return DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH
	return radius, strength


def save_profile(head_radius, ild_strength, path=PROFILE_PATH):
	"""Save the single profile, replacing whatever was there."""
	Path(path).write_text(json.dumps({
		"head_radius": float(head_radius),
		"ild_strength": float(ild_strength)}))
