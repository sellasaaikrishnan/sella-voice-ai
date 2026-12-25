# Sella Voice AI

A modern Tamil (`தமிழ்`) & English Text-to-Speech web application that converts text into natural, studio-quality audio and lets you download it instantly as **MP3** or **WAV**.

## Features

- **Tamil & English Neural Voices**: High-definition voices across India, Sri Lanka, Singapore, Malaysia, US, UK, and Australia (powered by `edge-tts` with automatic `gTTS` fallback).
- **Smart Language Auto-Detection**: Automatically detects Tamil script vs English text and suggests a matching voice.
- **Voice Tuning Controls**: Adjust **Speed**, **Pitch**, and **Volume** with live sliders.
- **Instant Audio Player & Waveform**: Real-time animated waveform visualizer, scrubbable progress bar, play/pause, and playback speed toggle.
- **One-Click Download**: Download generated speech as **MP3** (direct from server) or **WAV** (lossless 16-bit PCM converted client-side) with custom filenames.
- **Upload `.txt` Files**: Import long Tamil or English scripts directly from a text file.
- **Quick Sample Scripts**: Try pre-built Tamil, English, and bilingual presets in one click.
- **Generation History**: Replay, re-download, or delete clips created during your session.
- **Dark & Light Studio Themes**: Crisp typography with `Noto Sans Tamil` and `Plus Jakarta Sans`.

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the server:
   ```bash
   python server.py
   ```

3. Open your browser to:
   ```
   http://localhost:8000
   ```

## Keyboard Shortcuts

- `Ctrl + Enter` (or `⌘ + Enter`): Generate voice audio immediately.
- `Space` (when focused outside inputs): Play / pause the current audio clip.
