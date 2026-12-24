# Corresponding source

This is the source for the changes layered on top of
[senyarom/tgaa2-en-patch](https://github.com/senyarom/tgaa2-en-patch) to produce the
builds on this repository's [releases page](../../../releases).

senyarom's project is **GPL-3.0-or-later**, and 147 of the scripts here import their
`dgs2tool` modules directly. These are derivative works, so they carry the same licence.
See [`../LICENSE`](../LICENSE). Publishing them is the licence working as intended, not a
favour: the same terms that let this project exist require it to pass the freedom on.

## Setting expectations

**This is research code.** It was written to answer specific questions about two specific
games and then kept because it worked. It is not a general toolkit, there are no tests,
several scripts are single-use, and some exist only to prove a thing was safe to do. Paths
that used to be hardcoded are now environment variables, but nothing here has been
hardened for anyone else's machine.

It is published so that the changes in the releases can be checked and mostly rebuilt.
It is not a complete rebuild kit. Some steps are not here:

- The script that split a CIA into its contents for the video work (`split_v17.py`, and
  the `build_vNN.py` scripts that went with it) was not kept. The `Cia` class in
  `cia.py` reads a CIA's contents, but `video_inject/inject_videos.py` still calls the
  old script, so it stops at that step.
- The seven-wheel lock fix needs a patched camera file (`scene/lock/lock.lcm`) and a patched
  `.code`. Both are Capcom's data with changes, so they are not included.
  `lock_patch/` holds the scripts that generate the code patch (they need
  `keystone-engine` and `capstone`), and `LOCK_PATCH_NOTES.md` in the project describes the camera edit.
- Some of the one-off scripts that built a single version are gone, including the ones that
  packed the versions before v1.8a. The ones I still have are in `release_builds/`, and its
  README lists what's missing.
- A few tables of game text and the edited pages of the HOME menu manual, because they're mostly
  Capcom's words. The READMEs in `release_builds/` and `home_manual/` say which scripts need them.

What is here is the main tooling, and most scripts have only been run on the machine they
were written on. Several were written for one build and still carry that build's file names.
`build_rhdn_patches.py` is the older version of `build_rhdn_patches_v15.py`.

**No game data is included here, and none will be.** Every script expects you to supply
your own extracted content.

## What you need

| | |
|---|---|
| A checkout of [senyarom/tgaa2-en-patch](https://github.com/senyarom/tgaa2-en-patch) | the `dgs2tool` package most of this imports |
| Python 3, with `pillow` and `numpy` | image and audio work |
| `opencv-python`, `av`, `etcpak`, `narc`, `torch` | only for the scripts that import them (scoresheet and cover images, DLC voices, textures, the LaMa model) |
| `capstone` and `keystone-engine` | only for `lock_patch/` |
| `ffmpeg` | audio and video re-encoding |
| [`3dstool`](https://github.com/dnasdw/3dstool) | unpacking and rebuilding CIA contents |
| `ctrtool` and `xdelta3` | the scripts that make the patch files and zips, and a couple in `banner_tools/` |
| *The Great Ace Attorney Chronicles* on PC | the source of Capcom's official English audio |

## Environment variables

Most paths come from environment variables. Set what a given script needs:

| variable | what it points at |
|---|---|
| `DGS2TOOL` | your checkout of senyarom/tgaa2-en-patch |
| `FFMPEG` | the ffmpeg binary, if it is not on `PATH` |
| `THREEDSTOOL` | the 3dstool binary, if it is not on `PATH` |
| `TGAAC_STEAM` | the Chronicles PC install: either the folder that holds `nativeDX11x64`, or `nativeDX11x64` itself (every script that reads this variable accepts both; a few in `dlc_ai_voice/`, `jpvoice/` and `banner_tools/` ignore it and look for a `TGAAC Steam` folder inside the project folder instead) |
| `AZAHAR` | the Azahar emulator binary (the driving rig only) |
| `BANNER_ART`, `BANNER_OUT`, `SWEEP_OUT` | input and output folders for specific scripts |
| `TGAA_ROOT` | the project folder these scripts were written against |
| `MODELS_ROOT` | the folder holding downloaded ML models (the LaMa inpainting weights) |
| `TGAA_WORK` | the scratch folder the scripts in `release_builds/` read and write |
| `TGAA_MANUAL_OUT` | optional: the work folder for the build scripts in `home_manual/` |
| `MAKEROM` | the makerom v0.16 binary (`home_manual/` only) |
| `TGAA_NAS` | the NAS destination folder used by `jpvoice/stage_and_nas.py` |
| `TGAA_QUALITY_TREE` | the folder holding the first game's pre-edit build tree, whose Episode 2 opening timing the Japanese-voice edition keeps (`jpvoice/build_jpvoice.py`, first game's update only) |
| `JPVOICE_OUT_ROOT` | optional: a scratch output folder for `jpvoice/build_jpvoice.py`, so a fix can be proven without overwriting the real outputs |

## What is here

| folder | |
|---|---|
| `audio_tools/` | the bulk of it. Voice extraction, MCA/DSP-ADPCM encoding, the slot fitter, and the audit that compares every clip against Capcom's own recording |
| `arc_tools/` | reading and rebuilding `.arc` archives |
| `font_investigation/` | glyph advance measurement, caption fitting, and the review-page builder |
| `cover_build/` | rebuilding the DLC magazine covers from the official Chronicles banners |
| `lock_patch/` | the generators for the seven-wheel lock code patch (see the list above of what is missing) |
| `home_manual/` | unpacking, editing and rebuilding the manual that opens from the HOME menu |
| `release_builds/` | the one-off scripts that built individual versions, one folder per version |
| `tgaa2/` | second-game specific text work, including the DLC banners |
| `video_inject/` | subtitling and re-encoding the commentary videos to Capcom's container spec |
| `azrig/` | the emulator driving rig: screen capture, input, and a per-process audio meter used to measure what actually reaches the speaker |

### The two worth reading

**`audio_tools/fit_slots.py`** carries the finding that cost the most time. A voice stream
larger than Capcom's original slot is cut off in game at an unpredictable point, not
truncated to the slot length. The measured evidence is in its docstring. The fix trims
only edge silence and then lowers the sample rate until the complete take fits, so the
cost is treble rather than words.

**`azrig/playtime.ps1`** measures what the speaker actually does, against a pre-touch
baseline, using a per-process meter. It exists because the offline audit passed a build in
which one line was silent and another was cut in half. Every real defect in this project
was found by looking or listening; none were found by reading files.
