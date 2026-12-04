# stereoSim

An interactive desktop simulator for exploring how people perceive left, right,
and distance in sound. stereoSim renders a mono recording through a real-time
binaural-audio pipeline and visualizes the interaural cues delivered to each ear.

![stereoSim interface demonstration](docs/stereosim-demo.gif)

## Highlights

- **Real-time left/right panning** with interaural time difference (ITD) and
  interaural level difference (ILD)
- **Head-shadow filtering** based on the Brown-Duda model
- **Live ear-signal view** showing timing and level differences
- **Listener calibration** that fits cue strength from 10 short listening trials
- **Room acoustics** with stereo early reflections and a short reverberant tail
- **Loudness compensation** that keeps perceived output level stable as the
  source moves
- **Scrollable Tkinter interface** for smaller displays
- **Saved local profile** for personalized playback

## How it works

For a source angle, stereoSim generates two direct signals:

1. The far ear is delayed with the Woodworth head-radius ITD model.
2. A frequency-dependent head-shadow filter applies the ILD.
3. Overall gain is adjusted to counteract directional loudness changes.
4. Fixed room reflections are mixed underneath the directional dry signal.
5. NumPy and SciPy process 1,024-sample blocks delivered by PyAudio.

The live plot displays the final direct-path signal before room processing.
Calibration temporarily switches to controlled narrow-band noise, helping the
listener fit the simulation's ITD and ILD strength to their own perception.

## Requirements

- Python 3.10 or newer
- A working stereo audio output and headphones
- Tkinter
- PortAudio and the Python packages in [`requirements.txt`](requirements.txt)

### Linux

Install the system dependencies, then create a virtual environment:

```bash
sudo apt install python3-tk portaudio19-dev
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### macOS

```bash
brew install python-tk@3 portaudio
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

```bash
python app.py
```

The application resolves its audio asset relative to its own directory, so it
can be started from any working directory.

Use the direction slider while wearing headphones. Press **Calibrate** to run
the guided listening sequence; the fitted values are stored locally in
`profile.txt`. The profile is ignored by Git and can be deleted to return to the
default model.

## Controls

| Control | Purpose |
| --- | --- |
| Direction slider | Place the sound from 90° left to 90° right |
| Reset to centre | Return to a straight-ahead source |
| Calibrate | Start ten reference-and-change listening trials |
| Next | Continue to the next calibration sound or trial |
| How the sound is made | Explain the ITD, ILD, and room models |
| Quit | Stop audio playback and close the app |

## Project structure

```text
.
├── app.py                      # Tkinter UI and live visualization
├── audio.py                    # Audio callback, ITD, ILD, and room processing
├── calibration.py              # Trials, profile fitting, and local persistence
├── piano.wav                   # Mono playback source
├── person-fill.png             # UI listener icon
├── volume-up-fill.png          # UI source icon
├── report_plots/               # Published plots of the signal models
├── docs/
│   └── stereosim-demo.gif       # Interface demonstration
├── AUDIO_LICENSE.md            # Licensing for the bundled recording
└── requirements.txt            # Python dependencies
```

## Audio license

The bundled `piano.wav` is derived from
["Afternoon (Ambient Piano Solo)" by Hakren on Freesound](https://freesound.org/people/Hakren/sounds/418442/).
It is dedicated to the public domain under
[CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/).
See [`AUDIO_LICENSE.md`](AUDIO_LICENSE.md) for the complete notice and usage
details.

## Keywords

`spatial-audio` · `binaural-audio` · `digital-signal-processing` ·
`psychoacoustics` · `interaural-time-difference` ·
`interaural-level-difference` · `audio-visualization` · `Python` · `Tkinter`
