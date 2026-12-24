# Release build scripts

These are the one-off scripts I used to build individual versions of the patches, one folder per version. I've kept them so the releases can be checked. They aren't a tidy tool set.

## What was checked

- The v1.9v scripts rebuild four released files byte for byte: `TGAA1-base-3.4.5.cia`, `TGAA2-base-1.0.33.cia` and their two `-jpvoice` versions. Those four are the updates for the main games, in spite of the "base" in the name.
- Everything else has only been checked to compile, and compared with my original scripts. Paths and comments differ, and I also changed a few other things:
  - some printed messages were reworded
  - `build_dlc_1015.py` now writes its scratch files under `TGAA_WORK`
  - `port_story_voices.py` and `restore_fullrate.py` use the `ffmpeg` on `PATH` if `FFMPEG` isn't set
  - the v1.8a update script can test its patch on a second decrypted copy of the first game, if `TGAA1_SECOND_DECRYPT` points at one
  - `v1.9l\fixes.py` had columns of work notes that nothing else reads, and I took them out
  - `build_banner_t2.py` checks that no folder names from my PC end up in the patch, and it now gets those names from `TGAA_ROOT`

## What the scripts made

| Version | What |
|---|---|
| early_dlc_text | DLC line breaks, ellipsis spacing and the TGAA2 DLC fiction card |
| v1.8a | update patches that also accept a cartridge dump |
| v1.8b | rebuilt cutscene audio (the script still calls itself a test build) |
| v1.9 | merged audio and text fixes, base and DLC |
| v1.9a | re-split opening narration |
| v1.9b | thicker letter t |
| v1.9c | another font edit and larger Picture Book text |
| v1.9d | English Dance of Deduction card fonts |
| v1.9e | speech bubble line wrapping |
| v1.9f | full fix set, capital letter spacing and DLC builds |
| v1.9g | fixes for pages that lost their text settings after a page break |
| v1.9h, v1.9j, v1.9k | centring, thought brackets and stray spaces |
| v1.9i | one letter width change in TGAA2 |
| v1.9l | picture fixes, covers, banner and builds |
| v1.9m | more pictures, Dance topic art and credits |
| v1.9n | prompt pages and shout clips |
| v1.9o | the English HOME menu manual added to the updates |
| v1.9p | thicker crossbars on the capital H, E and F, and two evidence pictures |
| v1.9q | the six-wheel lock clue version of the updates and DLC (some of its picture scripts are missing, see below) |
| v1.9r | the seven-wheel lock in TGAA2 |
| v1.9t, v1.9u | page layout fixes in TGAA1, and packaging |
| v1.9s | English base patch with the manual (the manual builders are in `tools/home_manual`) |
| v1.9v | TGAA1 3.4.5 and TGAA2 1.0.33, Japanese voice builds and xdeltas |

## How to run

- They were written for Windows and I run them with Python 3.13.
- Set `TGAA_ROOT` to the project folder (game dumps, `Final`, `testimony_pipeline` and so on) and `TGAA_WORK` to a scratch folder. Without them a script stops with a `KeyError`. The scripts that repair pictures also need `MODELS_ROOT`. The other main variables are listed in [`../README.md`](../README.md); a few optional ones are only in the scripts.
- For v1.9v the order is `extract_c0.py`, `mk.py`, `jpv19v_build.py`, then `build_v19v_en.py` and `jpv19v_patches.py` for the patch files. Run `extract_c0.py <update CIA> <TGAA_WORK>\fix_txtcut\ship1` for the first game, and the same with `ship2` for the second. `mk.py` also needs `font00_t1.gfd` and `font00_t2.gfd` in `fix_txtcut`. The other scripts show their arguments at the top.
- Put these on `PYTHONPATH`:
  - `common\`
  - the version folders a script borrows from: `v1.9b`, `v1.9c`, `v1.9e`, `v1.9l`, `v1.9p` and `v1.9p\work`
  - from the public `tools\` folder: `tools` itself, `audio_tools`, `banner_tools`, `cover_build`, `cover_build\lib`, `dlc_ai_voice`, `font_investigation`, `jpvoice` and `picturebook` (for the modules `lama_inpaint`, `restore_art` and `theme_titles`)
- You also need `dgs2tool` from senyarom/tgaa2-en-patch, plus Pillow, NumPy, SciPy, OpenCV, etcpak and fontTools, and PyTorch for the picture repairs. The scripts that open or pack game files call `3dstool`, `ctrtool`, `xdelta3` or `makerom`.
- Most of the older scripts start from the previous version's files, and I no longer have most of those. So they're here mainly as a record, not as something you can run from start to finish. Some comments mention working notes that aren't published.

## What is missing

- Text tables I left out because they are mostly game script:
  - `edits_data.py`, needed by `v1.9l\build_text\build.py`
  - `roll_spec.py`, needed by `v1.9m\build_roll.py` and `fit_old.py`
  - `translate_placeholders.py`, run by `v1.9c\build_tgaa1_dlc_1017_tree.py`
- The `.gfd` font files the scripts read.
- The LaMa model file. Put `big-lama.pt` in the folder `MODELS_ROOT` points at; `common\lama_gpu.py` and `picturebook\lama_inpaint.py` load it from there.
- No script survives for:
  - the builds before v1.8a
  - the v1.8b TGAA2 1.0.16 build
  - some v1.9f interface fixes (text box sizes, the capital T spacing, DLC heading size)
  - the v1.9n shout clip generator
  - the v1.9q wording fix, font changes and flying word pictures
  - the v1.9r flying word pictures and the TGAA2 1.0.32 build that shipped
  - the 74 Dance of Deduction pictures from v1.9m
  - the `TGAA1-base-3.4.4.cia` build in v1.9u

## Careful

Run these on copies only.

- `v1.9r\build_v19r.py` deletes the whole folder you give it as its first argument.
- `extract_cia()` in `common\rebuild_common.py` deletes its destination folder first.
- `v1.9l\fix_banner_cia_version.py` replaces a file in the release folder.
- These rewrite the folder you give them when run with `--apply`: `apply_review_breaks.py`, `make_dlc_fiction_card.py`, `normalize_ellipsis.py`, `restore_font_breaks.py` and `rewrap_dlc_dialogue.py`.
- `quality_fixes.py`, `restore_pauses.py` and `placecard.py` change an unpacked game folder in place.
- Several others clear and refill their own output folders, including `port_recitals.py`, `port_story_voices.py`, `restore_fullrate.py`, `build_dancefonts.py`, `build_tgaa2_dlc_1014.py`, `fix_v19k.py`, `v1.9v\mk.py` and the `build_*` scripts.
