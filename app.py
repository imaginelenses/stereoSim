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


from audio import Audio, ITD
from calibration import (
    DEFAULT_HEAD_RADIUS,
    DEFAULT_ILD_STRENGTH,
    make_trials, calibrate, load_profile, save_profile,
)


audio = Audio("./author.wav")
# audio = Audio("./piano.wav")

root = tk.Tk()
root.title("Hello App")
# root.geometry("1000x500")
PANEL_PADDING = 8
SECTION_GAP = 10
WRAP = 470  # Text wrap width that fits the 500 px wide plots

# The content lives in a canvas so the window can be scrolled on small screens.
scroll_canvas = tk.Canvas(root, highlightthickness=0)
scrollbar = ttk.Scrollbar(root, orient="vertical", command=scroll_canvas.yview)
scroll_canvas.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right", fill="y")
scroll_canvas.pack(side="left", fill="both", expand=True)

frame = ttk.Frame(scroll_canvas, padding=10)
frame.columnconfigure(0, weight=1)
frame_window = scroll_canvas.create_window((0, 0), window=frame, anchor="n")


def on_frame_resized(event):
    scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all"))


def on_canvas_resized(event):
    # Keep the content centred when the window is wider than the content
    scroll_canvas.coords(frame_window, event.width / 2, 0)


def on_mouse_wheel(event):
    if scroll_canvas.yview() == (0.0, 1.0):
        return
    step = -1 if (event.num == 4 or event.delta > 0) else 1
    scroll_canvas.yview_scroll(step, "units")


frame.bind("<Configure>", on_frame_resized)
scroll_canvas.bind("<Configure>", on_canvas_resized)
root.bind_all("<MouseWheel>", on_mouse_wheel)
root.bind_all("<Button-4>", on_mouse_wheel)
root.bind_all("<Button-5>", on_mouse_wheel)


def section(title, row):
    """A titled box; all boxes share one column so everything lines up."""
    box = ttk.LabelFrame(frame, text=title, padding=PANEL_PADDING)
    box.grid(column=0, row=row, sticky="ew", pady=(SECTION_GAP, 0))
    box.columnconfigure(0, weight=1)
    return box


def describe(parent, text, row):
    label = ttk.Label(parent, text=text, wraplength=WRAP, justify="left")
    label.grid(column=0, row=row, sticky="w", pady=(0, 6))
    return label


direction = section("Direction of the sound", 0)

fig1 = Figure(figsize=(5, 2.5), dpi=100)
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

canvas1 = FigureCanvasTkAgg(fig1, master=direction)
canvas1.get_tk_widget().grid(column=0, row=1)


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
    angle = float(val)
    side = "straight ahead" if abs(angle) < 0.5 else (
        f"{abs(angle):.0f}° to the {'right' if angle > 0 else 'left'}")
    direction_text.set(f"Sound is {side}")
    # While calibrating the slider is the user's answer, so it must not move the sound.
    if not calibrating:
        audio.update_bearing(float(val))


describe(direction,
         "Move the slider to place the sound between your left (-90°) and right "
         "(+90°) ear. Only left/right is simulated: no height and no sound from "
         "behind.", 0)
direction_text = tk.StringVar()
ttk.Label(direction, textvariable=direction_text, font=("TkDefaultFont", 10, "bold")
          ).grid(column=0, row=2, pady=(6, 0))

slider_row = ttk.Frame(direction)
slider_row.grid(column=0, row=3, pady=(4, 0))
ttk.Label(slider_row, text="Left").grid(column=0, row=0, padx=6)
slider = ttk.Scale(
  slider_row, from_=-90, to=90,
  value=bearing,
  orient=tk.HORIZONTAL,
  length=380,
  command=on_bearing
  )
slider.grid(column=1, row=0)
ttk.Label(slider_row, text="Right").grid(column=2, row=0, padx=6)
on_bearing(bearing)

def reset():
    slider.set(0)
    on_bearing(0)

ttk.Button(
    direction, text="Reset to centre",
    command=reset
    ).grid(column=0, row=4, pady=(6, 0))


# --- Personalization -------------------------------------------------------

personalize = section("Personalize", 1)

head_radius, ild_strength = load_profile()
audio.update_head_radius(head_radius)
audio.update_ild_strength(ild_strength)


def save_current():
    save_profile(audio.head_radius, audio.ild_strength)


status = tk.StringVar(
    value="Not sounding right? Press Calibrate to tune the sound to you.")
describe(personalize,
         "Heads differ, so the same cues sound like different directions to "
         "different people. You hear a reference at a known angle, then the same "
         "sound shifted slightly, and move the slider to where it went. 10 answers "
         "tune the cue strength to you (one saved profile, replaced each time).", 0)
ttk.Label(
    personalize, textvariable=status, wraplength=WRAP, justify="center"
    ).grid(column=0, row=1, pady=6)

buttons = ttk.Frame(personalize)
buttons.grid(column=0, row=2)
calibrate_button = ttk.Button(buttons, text="Calibrate", width=12)
calibrate_button.grid(column=0, row=0, padx=8)
next_button = ttk.Button(buttons, text="Next", width=12, state="disabled")
next_button.grid(column=1, row=0, padx=8)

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

# --- Live signal view ------------------------------------------------------

LIVE_SAMPLES = 240  # About 5 ms, enough to see the interaural delay
LIVE_INTERVAL_MS = 60

live = section("Live signal at the two ears", 2)
describe(live,
         "Last 5 ms of the sound at the left (blue) and right (orange) ear, before "
         "the room is added. The far ear hears it later (ITD) and quieter (ILD); "
         "straight ahead the traces are identical.", 0)

fig2 = Figure(figsize=(5, 1.6), dpi=100)
fig2.subplots_adjust(left=0.04, right=0.96, bottom=0.25, top=0.95)
ax2 = fig2.add_subplot(111)
ax2.set_xlabel("time (ms)")
ax2.set_yticks([])
left_line, = ax2.plot([], [], color="tab:blue", lw=1, label="Left ear")
right_line, = ax2.plot([], [], color="tab:orange", lw=1, label="Right ear")
ax2.legend(loc="upper right", fontsize=8, ncol=2)
canvas2 = FigureCanvasTkAgg(fig2, master=live)
canvas2.get_tk_widget().grid(column=0, row=1)

readout = tk.StringVar()
ttk.Label(live, textvariable=readout, justify="center",
          font=("TkDefaultFont", 10, "bold")).grid(column=0, row=2, pady=(4, 0))


def describe_cues(block, bearing):
    itd_us = ITD.calculate_delay(audio.head_radius, abs(bearing)) * 1e6
    rms = np.sqrt(np.mean(block.astype(float) ** 2, axis=0))
    ild_db = 20 * np.log10((rms[1] + 1e-9) / (rms[0] + 1e-9))
    if abs(bearing) < 1:
        return f"ITD 0 µs, ILD {abs(ild_db):.1f} dB (centered)"
    later = "left" if bearing > 0 else "right"
    louder = "right" if ild_db > 0 else "left"
    return f"ITD {itd_us:.0f} µs ({later} ear later), ILD {abs(ild_db):.1f} dB ({louder} ear louder)"


def refresh_live():
    block = audio.last_direct
    if calibrating:
        readout.set("Hidden during calibration")
        left_line.set_data([], [])
        right_line.set_data([], [])
    elif block is not None and len(block) >= LIVE_SAMPLES:
        recent = block[-LIVE_SAMPLES:].astype(float)
        t_ms = np.arange(LIVE_SAMPLES) / audio.RATE * 1000
        left_line.set_data(t_ms, recent[:, 0])
        right_line.set_data(t_ms, recent[:, 1])
        peak = max(np.abs(recent).max(), 1.0) * 1.1
        ax2.set_xlim(0, t_ms[-1])
        ax2.set_ylim(-peak, peak)
        readout.set(describe_cues(block, audio.bearing))
    canvas2.draw_idle()
    root.after(LIVE_INTERVAL_MS, refresh_live)


refresh_live()

HOW_TEXT = (
    "ITD (interaural time difference): the ear far from the source gets the "
    "sound up to about 0.6 ms later, using a head-radius model.\n\n"
    "ILD (interaural level difference): the head shadows the far ear, mostly "
    "high frequencies, so it is quieter and duller. A loudness compensation "
    "keeps the overall volume steady as the sound moves.\n\n"
    "Room acoustics: a few early reflections plus a short reverb tail are added "
    "to both ears. The room does not move with the slider, and a quieter direct "
    "sound against a steady room makes the source seem farther away, which "
    "pushes the sound stage out of the head. Calibration uses the dry sound so "
    "the cues stay sharp.")


def show_how():
    window = tk.Toplevel(root)
    window.title("How the sound is made")
    ttk.Label(window, text=HOW_TEXT, wraplength=420, justify="left", padding=12).pack()
    ttk.Button(window, text="Close", command=window.destroy).pack(pady=(0, 12))


bottom = ttk.Frame(frame)
bottom.grid(column=0, row=3, pady=(SECTION_GAP, 0))
ttk.Button(bottom, text="How the sound is made", command=show_how).grid(column=0, row=0, padx=8)
ttk.Button(bottom, text="Quit", command=root.destroy).grid(column=1, row=0, padx=8)

# Open at the content size, but never taller than the screen
root.update_idletasks()
scroll_canvas.configure(
    width=frame.winfo_reqwidth(),
    height=min(frame.winfo_reqheight(), root.winfo_screenheight() - 120))

audio.start()
root.mainloop()


audio.close()
