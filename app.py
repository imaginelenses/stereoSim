import wave
import pyaudio
import struct
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import numpy as np
from PIL import Image

from matplotlib import image as mpimg
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.offsetbox import AnnotationBbox, OffsetImage


from audio import Audio
from calibration import (
    DEFAULT_HEAD_RADIUS,
    DEFAULT_ILD_STRENGTH,
    make_trials, calibrate, load_profile, save_profile,
)


# audio = Audio("./author.wav")
audio = Audio("./piano.wav")

root = tk.Tk()
root.title("Hello App")
# root.geometry("1000x500")
frame = ttk.Frame(root, padding=10)
frame.grid()
frame.pack()

fig1 = Figure(figsize=(5, 3), dpi=100)
fig1.subplots_adjust(left=0.1, right=0.9) # Symmetric margins for the plot
ax1 = fig1.add_subplot(111)
ax1.set_xlim(-1.2, 1.2)
ax1.set_ylim(-0.2, 1.2)
ax1.set_aspect("equal")
ax1.set_axis_off()  # Hide axes, ticks and border.

arrow = ax1.quiver(
    0, 1, 0, -1,
    angles="xy", scale_units="xy", scale=1, color="tab:red"
)

# Plot unit circle
t = np.linspace(0, np.pi, 200)
ax1.plot(np.cos(t), np.sin(t), "k--", lw=0.5)

icon_dir = Path(__file__).resolve().parent
speaker_source = Image.open(icon_dir / "volume-up-fill.png").convert("RGBA")
speaker_image = OffsetImage(speaker_source, zoom=0.375)
speaker = AnnotationBbox(
    speaker_image,
    (0, 1), frameon=False, pad=0
)
person = AnnotationBbox(
    OffsetImage(mpimg.imread(icon_dir / "person-fill.png"), zoom=0.375),
    (0, 0), frameon=False, pad=0
)
ax1.add_artist(speaker)
ax1.add_artist(person)

canvas1 = FigureCanvasTkAgg(fig1, master=frame)
canvas1.get_tk_widget().grid(column=0, row=0)


def update_plot(val):
    yaw_deg = float(val)
    yaw_rad = np.deg2rad(yaw_deg)
    x, y = np.sin(yaw_rad), np.cos(yaw_rad)
    arrow.set_offsets([[x, y]])
    arrow.set_UVC(-0.85 * x, -0.85 * y)
    speaker.xy = speaker.xybox = (x, y)
    speaker_image.set_data(
        speaker_source.rotate(-90 - yaw_deg, resample=Image.Resampling.BICUBIC, expand=True)
    )
    canvas1.draw_idle()

bearing = 0
update_plot(bearing)

calibrating = False


def on_bearing(val):
    update_plot(val)
    # While calibrating the slider is the user's answer, so it must not move the sound.
    if not calibrating:
        audio.update_bearing(float(val))


ttk.Label(
  frame, 
  text="Move the slider to change the direction of the sound"
  ).grid(column=0, row=1)
slider = ttk.Scale(
  frame, from_=-90, to=90,
  value=bearing,
  orient=tk.HORIZONTAL,
  length=350,  # Set the length of the slider
  command=on_bearing
  )

slider.grid(column=0, row=2)

def reset():
    slider.set(0)
    on_bearing(0)

ttk.Button(
    frame, text="Reset",
    command=reset
    ).grid(column=0, row=3)


# --- Personalization -------------------------------------------------------

personalize = ttk.LabelFrame(frame, text="Personalize", padding=8)
personalize.grid(column=0, row=4, pady=(10, 0), sticky="ew")

head_radius, ild_strength = load_profile()
audio.update_head_radius(head_radius)
audio.update_ild_strength(ild_strength)


def save_current():
    save_profile(audio.head_radius, audio.ild_strength)


status = tk.StringVar(
    value="Not sounding right? Press Calibrate to tune the sound to you.")
ttk.Label(
    personalize, textvariable=status, wraplength=350, justify="center"
    ).grid(column=0, row=0, columnspan=3, pady=6)

calibrate_button = ttk.Button(personalize, text="Calibrate")
calibrate_button.grid(column=0, row=1, columnspan=2)
next_button = ttk.Button(personalize, text="Next", state="disabled")
next_button.grid(column=2, row=1)

TRIAL_COUNT = 10
trials, guesses = [], []
phase = "reference"
previous_values = (DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH)


def set_personal_values(radius, strength):
    audio.update_head_radius(radius)
    audio.update_ild_strength(strength)


def begin_trial():
    """Play the reference first; the slider and plot show where it is."""
    global phase
    phase = "reference"
    trial = trials[len(guesses)]
    audio.update_bearing(trial.reference)
    slider.set(trial.reference)
    on_bearing(trial.reference)
    status.set(
        f"Sound {len(guesses) + 1} of {len(trials)}: this is the reference, "
        "shown on the slider. Press Next to hear it change.")


def begin_answer():
    """Play the shifted sound; the slider starts at the reference to be moved."""
    global phase
    phase = "answer"
    audio.update_bearing(trials[len(guesses)].angle)
    status.set(
        f"Sound {len(guesses) + 1} of {len(trials)}: it moved a little. "
        "Move the slider to where it is now, then press Next.")


def end_calibration(message):
    global calibrating
    calibrating = False
    audio.set_test_sound(False)
    slider.set(0)
    on_bearing(0)
    next_button.state(["disabled"])
    calibrate_button.config(text="Calibrate", command=start_calibration)
    status.set(message)


def show_report(text):
    window = tk.Toplevel(root)
    window.title("Calibration report")
    box = tk.Text(window, width=62, height=min(30, text.count("\n") + 2), wrap="word")
    box.insert("1.0", text)
    box.config(state="disabled")
    box.pack(padx=10, pady=10)
    ttk.Button(window, text="Close", command=window.destroy).pack(pady=(0, 10))


def start_calibration():
    global calibrating, trials, guesses, previous_values
    calibrating = True
    trials, guesses = make_trials(TRIAL_COUNT), []
    previous_values = (audio.head_radius, audio.ild_strength)

    # Always start from the default listener so every calibration is independent
    set_personal_values(DEFAULT_HEAD_RADIUS, DEFAULT_ILD_STRENGTH)
    audio.set_test_sound(True)
    next_button.state(["!disabled"])
    calibrate_button.config(text="Cancel", command=cancel_calibration)
    begin_trial()


def cancel_calibration():
    set_personal_values(*previous_values)
    end_calibration("Calibration cancelled. Your previous setting is kept.")


def next_trial():
    if phase == "reference":
        begin_answer()
        return
    guesses.append(float(slider.get()))
    if len(guesses) < len(trials):
        begin_trial()
        return

    result = calibrate(trials, guesses)
    if result.head_radius is None:
        set_personal_values(*previous_values)
        message = ("Your answers weren't consistent enough to tune the sound. "
                   "Your previous setting is kept.")
    else:
        set_personal_values(result.head_radius, result.ild_strength)
        save_current()
        message = "Done! The sound is now tuned to you. See the report for details."
    end_calibration(message)
    show_report(result.report)


calibrate_button.config(command=start_calibration)
next_button.config(command=next_trial)

ttk.Button(
    frame, text="Quit", command=root.destroy
    ).grid(column=0, row=5, pady=(10, 0))

audio.start()
root.mainloop()


audio.close()
