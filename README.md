# AH Gesture Controller

**Control your Linux desktop with hand gestures and your voice, running 100% locally. (made with claude)**

A webcam watches your hands and turns gestures into actions: skip songs, pause music, mute your microphone or switch
workspaces. An optional voice assistant ("Hey Jarvis") understands free-form German voice commands, all without
any cloud service.

<!-- TODO: add a short GIF of the gestures in action here -->

## Gestures

| Gesture | Action |
|---|---|
| Left "finger gun" pointing right | Next track |
| Right "finger gun" pointing left | Previous track |
| Metal horns (index + little finger) | Pause / resume |
| Both thumbs up | Mute / unmute microphone (incl. Discord etc.) |
| Flat hand, fingers bent 90° inward | Next / previous workspace (right / left hand) |

Every action shows a short GNOME notification. Works with every MPRIS player (Spotify, VLC, browsers, …).

## Voice assistant (optional)

Say **"Hey Jarvis"**, wait for the beep, then speak naturally, in German, with no fixed command list:
"mach lauter", "spiel das nächste Lied", "suche nach Wetter morgen in Berlin". Jarvis answers with a local
text-to-speech voice and can read out short summaries of web search results.

## How it works

- **Hand tracking:** MediaPipe Hand Landmarker; a detector looks for new hands while a faster video tracker
  follows visible ones. Gestures are classified from the 21 hand landmarks and must stay stable for several frames,
  with cooldowns to prevent double triggers.
- **Desktop integration:** `playerctl` (MPRIS) for media, `wpctl`/`pactl` (PipeWire/PulseAudio) for the
  microphone, `xdotool` for workspaces, `libnotify` for notifications.
- **Voice pipeline:** openWakeWord (wake word) → faster-whisper (speech-to-text) → intent matching →
  Piper (text-to-speech), all on the CPU.
- **Tests:** the gesture logic is unit-tested without a camera or MediaPipe.

## Tech stack

Python · MediaPipe · OpenCV · faster-whisper · openWakeWord · Piper TTS · PipeWire · GNOME

## Installation (Debian 12 / GNOME on X11)

```bash
sudo apt install python3-venv playerctl libnotify-bin xdotool
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/gesture-controller --download-model
.venv/bin/gesture-controller
```

Voice assistant:

```bash
sudo apt install libportaudio2
.venv/bin/pip install -e '.[voice]'
.venv/bin/voice-agent --download-models
.venv/bin/voice-agent
```

Run the tests:

```bash
PYTHONPATH=src python -m unittest discover -v
```

All options, camera sources and troubleshooting are described in the detailed German guide:
[`docs/ANLEITUNG.md`](docs/ANLEITUNG.md).
