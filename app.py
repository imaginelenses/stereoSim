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


audio = Audio("./author.wav")
# audio = Audio("./piano.wav")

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

ttk.Label(
  frame, 
  text="Move the slider to change the direction of the sound"
  ).grid(column=0, row=1)
slider = ttk.Scale(
  frame, from_=-90, to=90,
  value=bearing,
  orient=tk.HORIZONTAL,
  length=350,  # Set the length of the slider
  command=lambda val: (update_plot(val), audio.update_bearing(float(val)))
  )

slider.grid(column=0, row=2)

def reset():
    update_plot(0)
    audio.update_bearing(0)

    # Move slider 
    slider.set(0)

ttk.Button(
    frame, text="Reset",
    command=reset
    ).grid(column=0, row=3)

ttk.Button(
    frame, text="Quit", command=root.destroy
    ).grid(column=0, row=4)

audio.start()
root.mainloop()


audio.close()
