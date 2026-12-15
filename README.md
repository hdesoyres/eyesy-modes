EYESY Emulator
==

# Dev Guidelines
## Installation
I recommend using a dedicated python 2.7 virtualenv
```
# Create a python 2.7 virtualenv in the ~/.venv/eyesy directory 
virtualenv --python python27 ~/.venv/eyesy

# Activate the virtualenv
source ~/.venv/eyesy/bin/activate

# Optional : upgrade pip
python -m pip install --upgrade pip
```

Then all you need is to install dependencies
```
pip install -r requirements.txt
```

## Usage
```
usage: emulator.py [-h] [-m MODE] [-w WAV] [--port PORT]

Run an ETC emulator playing a mode and optionally a .wav file

optional arguments:
-h, --help            show this help message and exit
-m MODE, --mode MODE  Name of the mode (default: S - Riton I)
-w WAV, --wav WAV     Name of the mode (default: None)
--port PORT           UDP port for ZIG SIM OSC knob input
```

Run `python emulator.py -m 'S - Playa' --port 8000` and configure ZIG SIM to send OSC over UDP to your computer's IP address on port 8000. Enable Gravity and 2D Touch. `gravity` X/Y/Z drive knobs 1–3, and `touch0` X/Y drive knobs 4–5. The emulator maps `-1..1` to `0..1` and keeps the last value when a sensor stops sending.

Run `python emulator.py -m bubbles_travel --port 8000` to fly through audio-reactive soap bubbles. See the [bubbles_travel controls](Modes/Python/bubbles_travel/README.md).

## Simulating knobs/button inputs
Without `--port`, use the keyboard to adjust knobs while the emulator window is active.
- a: Increase knob1
- q: Decrease knob1
- z: Increase knob2
- s: Decrease knob2
- e: Increase knob3
- d: Decrease knob3
- r: Increase knob4
- f: Decrease knob4
- t: Increase knob5
- g: Decrease knob5

Trigger button is emulated with the "ENTER"/"RETURN" key.

Press `w` in `S - Playa` to send a randomly accessorized crab across the beach. The effect keys `w`, `x`, `c`, `v`, and `b` are available even with `--port`. Only `w` has an effect assigned in this mode.
