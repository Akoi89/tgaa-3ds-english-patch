# HOME menu manual

These scripts unpack, edit and rebuild the electronic manual that opens from the HOME menu.

| script | what it does |
|---|---|
| `emtool.py` | unpacks a manual CFA down to its layouts and packs it again; also lists and replaces text |
| `filler.py` | works out character widths from an unpacked manual, then fits new text into a text-only page |
| `editor.py` | edits single paragraphs on pages that also hold screenshots, and checks for text that runs too wide |
| `preview.py` | draws a rough picture of a page, for spotting overflow (the font is a stand-in) |
| `step1_extract.py` | pulls the English manual out of each of my update CIAs |
| `build_manual.py` | makes the base game patch that carries the manual and the English banner, then test-applies it |
| `build_cia.py`, `cci_to_cia_mk016.py` | build an installable CIA from the patched base game and check it |

An unmodified manual comes back byte for byte: I unpacked and repacked the manuals from
`TGAA1-base-3.4.5.cia` and `TGAA2-base-1.0.33.cia` with these copies and got the same files.
`build_manual.py` also still makes the same two base game patches that are on the releases page.
I haven't rerun `build_cia.py` and `cci_to_cia_mk016.py` since cleaning up their paths.

`filler.py` needs a `widths.json`, which isn't here because it's worked out from the game's own
pages. Make it with `python filler.py fitwidths <first game's manual> <second game's manual>`, giving it
the two folders `emtool.py` unpacked. It saves the file next to the script.

The manual's pages, pictures and edited text aren't included either. They're Capcom's.

To build the patch, run `step1_extract.py <TGAA1 update CIA> <TGAA2 update CIA>`, then
`build_manual.py TGAA1 B <older banner-only patch>`, and the same for TGAA2. The banner patch on the
releases page won't work there, because it already has the manual in it. Then run
`build_cia.py TGAA1 B` if you want a CIA.

Set `TGAA_ROOT` to the project folder, and `THREEDSTOOL` to the 3dstool program if it isn't
inside that. `TGAA_MANUAL_OUT` picks the work folder (`_manual_build` in the project folder if you
leave it out), and `MAKEROM` points at the makerom v0.16 program; the newer v0.19 ignores the title
version. You also need `ctrtool` and `xdelta3`, plus Pillow and NumPy for the page tools. The work
folder is cleared and refilled as the scripts run, so don't keep anything of your own in it.
