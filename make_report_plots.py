"""Generate the figures for the report into ./report_plots/.

Every curve comes from the real audio code, not from a separate model.
Run:  python make_report_plots.py
"""
import io
import wave
from pathlib import Path
from unittest.mock import patch

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from audio import Audio, ILD, ITD
from calibration import (
    DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH, _predicted_answers, load_profile,
)

OUT = Path(__file__).resolve().parent / "report_plots"
RATE = 48000

# Calibrated profile saved by the app (falls back to the default listener).
RADIUS, STRENGTH = load_profile()

# Answers from the user's calibration run (reference, shifted sound, answer).
CALIBRATION_RUN = np.array([
    (-32, -43, -41), (41, 58, 54), (-39, -20, -26), (49, 37, 39), (29, 13, 17),
    (-35, -46, -43), (44, 33, 35), (-46, -32, -36), (35, 21, 24), (-27, -38, -36),
], dtype=float)


def plot_itd():
    angles = np.linspace(-90, 90, 361)
    fig, ax = plt.subplots(figsize=(6, 4))
    for radius, label in ((DEFAULT_HEAD_RADIUS, "default head"), (RADIUS, "calibrated")):
        ax.plot(angles, np.sign(angles) * ITD.calculate_delay(radius, np.abs(angles)) * 1e6,
                label=f"{label} (r = {radius * 100:.1f} cm)")
    ax.set(xlabel="Source angle (degrees; − = left of centre, + = right)", ylabel="ITD = left-ear arrival − right-ear arrival (µs)",
           title="Interaural time difference (Woodworth)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "1_itd_vs_angle.png", dpi=150)


def ild_db(bearing, freq, radius, strength):
    """Level difference (dB, right minus left ear) of a tone through the ILD filter."""
    t = np.arange(RATE) / RATE
    tone = np.sin(2 * np.pi * freq * t)
    levels = []
    for theta in (90.0 - bearing, 90.0 + bearing):  # right ear, left ear
        out = ILD(radius, RATE).process(tone, theta, strength)[RATE // 2:]
        levels.append(np.sqrt(np.mean(out ** 2)))
    return 20 * np.log10(levels[0] / levels[1])


def plot_ild():
    angles = np.linspace(-90, 90, 181)
    fig, ax = plt.subplots(figsize=(6, 4))
    for freq, style in ((250, "-"), (1000, "--"), (4000, ":")):
        ax.plot(angles, [ild_db(a, freq, RADIUS, STRENGTH) for a in angles],
                style, label=f"{freq} Hz")
    ax.set(xlabel="Source angle (degrees; − = left of centre, + = right)", ylabel="ILD = right-ear level − left-ear level (dB)",
           title="Interaural level difference (head-shadow filter, calibrated)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "2_ild_vs_angle.png", dpi=150)


def render_click(bearing):
    """Pass a single click through the app's audio callback."""
    samples = np.zeros(4096, dtype=np.int16)
    samples[1000] = 20000
    file = io.BytesIO()
    with wave.open(file, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(RATE)
        writer.writeframes(samples.tobytes())
    file.seek(0)
    with patch("audio.pyaudio.PyAudio"):
        audio = Audio(file, bearing=bearing)
    audio.update_head_radius(RADIUS)
    audio.update_ild_strength(STRENGTH)
    audio.update_bearing(bearing)
    audio.room_enabled = False
    blocks = []
    for _ in range(4):
        data, _ = audio._audio_callback(None, 1024, None, 0)
        blocks.append(np.frombuffer(data, dtype=np.int16).reshape(-1, 2))
    audio.close()
    return np.vstack(blocks).astype(float)


def plot_click(bearing=40):
    out = render_click(bearing)
    left, right = out[:, 0], out[:, 1]
    peak_l, peak_r = np.argmax(np.abs(left)), np.argmax(np.abs(right))
    delay_us = (peak_l - peak_r) / RATE * 1e6
    expected_us = ITD.calculate_delay(RADIUS, abs(bearing)) * 1e6
    window = slice(peak_r - 40, peak_l + 40)
    t_ms = (np.arange(len(left))[window] - peak_r) / RATE * 1000
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(t_ms, left[window], label="Left ear", marker=".")
    ax.plot(t_ms, right[window], label="Right ear", marker=".")
    ax.set(xlabel="Time after the first arrival (ms)", ylabel="Amplitude",
           title=f"A click rendered at +{bearing}° (source on the right)")
    ax.text(0.98, 0.5,
            f"measured delay {delay_us:.0f} µs\nformula {expected_us:.0f} µs",
            transform=ax.transAxes, ha="right")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(OUT / "3_click_left_right.png", dpi=150)


def plot_calibration():
    ref, test, said = CALIBRATION_RUN.T
    played = test - ref
    heard = said - ref
    model = _predicted_answers(ref, test, STRENGTH / DEFAULT_ILD_STRENGTH) - ref
    fig, ax = plt.subplots(figsize=(5.5, 5))
    lim = 25
    ax.plot([-lim, lim], [-lim, lim], "k--", lw=0.8, label="heard = played")
    ax.scatter(played, heard, label="answers", zorder=3)
    ax.scatter(played, model, marker="x", color="tab:red", label=f"fit (strength {STRENGTH:.2f})", zorder=3)
    ax.set(xlim=(-lim, lim), ylim=(-lim, lim), aspect="equal",
           xlabel="Change played (degrees)", ylabel="Change heard (degrees)",
           title="Calibration: reference-based answers")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "5_calibration_fit.png", dpi=150)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    plot_itd()
    plot_ild()
    plot_click()
    plot_calibration()
    print(f"Saved figures to {OUT}")
