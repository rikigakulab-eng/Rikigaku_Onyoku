# Rikigaku Onyoku Room v3.0 (力学音浴室 — Pure Virtual Gear & Spatial)

[日本語版 README はこちら](./README.ja.md)

A real-time listener audio engine combining **Virtual Microphone & Headphone Profiling (Pure Virtual Gear)** via ERB-scale PCHIP spline interpolation with **post-stage KU100 HRTF spatialization, dynamic 3D oral resonance, and skull bone conduction** at ~46 ms latency (`blocksize = 2048` at `44,100 Hz`; ~42.7 ms at `48,000 Hz`).

> **⚠️ Important Listening Notice (Required)**
> Designed exclusively for headphones or earphones. Speaker playback mixes left and right channels and collapses the spatial image, so **always wear headphones or earphones**.
> Disable OS/device-level **spatial audio (e.g., Dolby Atmos)** and **equalizers** to prevent double processing.

---

## Key Features (v3.0)

* **Real-Time Virtual Gear Profiling (Mic / Headphone):**
  * Interpolates 20-point frequency curves on the perceptual ERB scale using monotone cubic splines (PCHIP) into 257-tap linear-phase FIR filters via overlap-add (OLA) convolution.
  * Emulate classic condenser, tube, and ribbon microphones alongside open-back, electrostatic, and planar-magnetic headphones with `-1.50` to `+1.50` intensity (positive character transfer or negative inverse compensation for your own earphones).
  * Easily extensible by adding custom 20-point curves to `engines/lens_profiles.json`.
* **Pure-Direct Path & Instant A/B Reference Hold:**
  * Default **Pure** mode bypasses all spatial gimmicks, auto-gain shifts, and soft-clipper rounding to preserve full source clarity and dynamics.
  * Hold the **A/B Comparison** button to momentarily hear the 100% unprocessed original signal for accurate comparison.
* **Three Streamlined Modes with Context-Aware Sliders:**
  * **Pure:** Virtual Mic/HP gear simulation only (ideal for music and native binaural ASMR recordings).
  * **Front Stage:** Adds virtual 30° front-speaker KU100 crossfeed to eliminate in-head localization (ideal for jazz and live recordings).
  * **ASMR 3D:** Separates center vocals from stereo instruments and applies close-ear positioning, 3D oral cavity resonance, and skull bone conduction.

---

## Requirements & Quick Start

* **OS:** Windows 10 / 11 (64-bit) / **Python:** 3.10+
* **Required Virtual Device:** [VB-CABLE Virtual Audio Device](https://vb-audio.com) (free edition)
* **Optional Auto-Switch Utility:** [SoundVolumeView](https://nirsoft.net) (place `SoundVolumeView.exe` next to the script for automatic Windows device switching)

1. Install [VB-CABLE](https://vb-audio.com) and reboot Windows.
2. Double-click `Launch_onyoku.bat` (installs Python dependencies automatically on first run).
3. Click **Start** to switch Windows playback output to VB-CABLE; closing the window (`×`) automatically restores your original playback device.

---

## Credits & Licenses

* **Spatial Audio Data (HRTF) — Apache License 2.0:**
  This software uses **modified and pre-baked** HRIR data derived from the **SADIE II Database (Subject D1: Neumann KU100)** published by the Audio Lab, University of York.
  * **Source:** [SADIE II Database (University of York)](https://york.ac.uk)
  * **License:** [Apache License, Version 2.0](https://apache.org) (Copyright 2018, University of York)
  * Please refer to the bundled `LICENSE_SADIE_II.txt` file for the full Apache License 2.0 text, copyright notices, and modification details.
* **External Utility:**
  Optional automatic Windows device switching and restoration uses NirSoft SoundVolumeView (`SoundVolumeView.exe`, downloaded separately).
* **Gear Profile Disclaimer:**
  The microphone and headphone profiles in `engines/lens_profiles.json` are original simulation curves inspired by general acoustic designs and eras, not sampled measurements or official products of any manufacturer.

## Terms of Use

* **Generated Audio (Personal & Commercial Use Allowed)**
  * Audio processed, streamed, or recorded with this software may be used freely for **both personal and commercial purposes** (including ASMR releases, monetized streams/videos, games, and video productions). Attribution is optional.
* **Software & Bundled Data**
  * **Unauthorized reposting, redistribution, or resale** of this software and its original bundled assets is prohibited (spatial audio components derived from the SADIE II Database remain governed by the original authors' Apache License, Version 2.0).
  * Provided as an experimental release without warranty; the developer assumes no liability for damages arising from its use.


---

## Adding Custom Gear Profiles (AI-Assisted Workflow)

You can add unlimited custom microphone and headphone profiles by editing `engines/lens_profiles.json`. Instead of calculating 20-band frequency curves manually, simply **upload or paste `lens_profiles.json` into any AI assistant (ChatGPT, Gemini, Claude, etc.)** and ask it to append your favorite gear.

### JSON Format Rules
* Prefix the key name with **`Mic: `** to list it under **Mic Profile**, or **`HP: `** to list it under **HP Profile**.
* The `"db"` array must contain **exactly 20 numeric dB values** corresponding to these 20 center frequencies (Hz), which are interpolated on the perceptual ERB scale via PCHIP splines:
  * `[20, 45, 80, 140, 250, 450, 800, 1250, 2000, 3000, 4200, 5600, 7200, 9000, 11000, 13500, 16000, 19000, 22000, 26000]`

### Example AI Prompt
> Following the exact JSON schema and 20 frequency points (20 Hz to 26 kHz) in this `lens_profiles.json` file, please add a new profile simulating the acoustic character of **[Insert Microphone or Headphone Name]** and output the updated JSON.
