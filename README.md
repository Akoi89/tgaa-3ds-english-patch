# The Great Ace Attorney 1 & 2: 3DS English patch

Capcom's English text, voices and much of the art from *The Great Ace Attorney Chronicles*, carried onto the two Japanese 3DS games, with the DLC in English too. It stands on the first playable English 3DS builds, by [Scarlet Study / Fan Translators International](https://www.romhacking.net/translations/6510/). You need your own copies of the Japanese games.

### [⬇ Download v1.9w](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/latest)

<p>
<img src="images/title-1.png" width="400" alt="Title screen of The Great Ace Attorney: Adventures on the 3DS, with ENG 3.4.7 at the top right">
<img src="images/title-2.png" width="400" alt="Title screen of The Great Ace Attorney 2: Resolve on the 3DS, with ENG 1.0.34 at the top right">
</p>
<p>
<img src="images/dialogue-1.png" width="400" alt="The Judge in his seat, saying: Can we start proceedings, Counsel?">
<img src="images/dlc-1.png" width="400" alt="English cover of The Randst Magazine, the DLC of the first game, with DLC 1.0.24 at the top left">
</p>

| Japanese 3DS version | With the patch |
|---|---|
| <img src="images/logo-before.png" width="400" alt="Title screen of the first game with the Japanese logo"> | <img src="images/logo-after.png" width="400" alt="The same title screen with the English logo, The Great Ace Attorney: Adventures"> |
| <img src="images/line-before.png" width="400" alt="Mikotoba speaking in Japanese at the start of the first trial"> | <img src="images/line-after.png" width="400" alt="Mikotoba saying: I hardly recognise you. You cut a fine figure, Counsel."> |
| <img src="images/manual-before.png" width="400" alt="Contents page of the manual with Japanese chapter names"> | <img src="images/manual-after.png" width="400" alt="The same contents page in English, with Notice, Getting Started and Prologue"> |

## <a name="whats-in-it"></a>What you get

- **English text.** The main episodes of both games are in Capcom's own words. You don't need to install any other translation first.
- **English voices.** Capcom's English shouts, story lines, episode narration and cutscenes. If you'd rather hear the Japanese cast, there's an [edition for that](#japanese-voices).
- **The DLC.** The second game's two mini-episodes, and the first game's magazine with its short stories, eleven subtitled videos, Picture Book and playable sample.
- **Capcom's art.** The title logos, shouts, court banners, verdicts and most evidence cards are Capcom's English ones.
- **Text that fits.** Dialogue, captions, questions and report pages are laid out again for the 3DS boxes.
- **An English manual,** the one you open from the HOME menu.

New in v1.9w: a crash in the second game's chapter menu is fixed, long answers in court no longer lose their last word, the DLC videos are redone, and more lettering and menu words are Capcom's. The [release notes](RELEASE_NOTES.md) have the full list.

## What you need

- The **Japanese** version of the game you want to play.
- A modded 3DS with FBI (you have it if you followed the usual modding guide), or the Azahar emulator.
- Free space on your SD card for the files you copy over and the installed update and DLC: about 1.1 GB for the first game and 0.3 GB for the second. You can delete the `.cia` files afterwards.

You don't have to dump or patch anything for the steps below. The update and the DLC are ready to install.

## Install

Already playing an older version? Read [Updating](#updating-from-an-older-version) first.

These are the files, on the [latest release](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/latest) under Assets. TGAA1 is *Adventures*, TGAA2 is *Resolve*. You only need the column for the game you're playing.

| | First game (*Adventures*) | Second game (*Resolve*) |
|---|---|---|
| **1. The update.** This is the patch | `TGAA1-base-3.4.7.cia` | `TGAA2-base-1.0.34.cia` |
| **2. The DLC,** optional, for a 3DS | `TGAA1-DLC-1.0.24.cia` | `TGAA2-DLC-1.0.20.cia` |
| **2. The DLC,** optional, for an emulator | `TGAA1-EN-DLC-v1.9w.cia` | `TGAA2-EN-DLC-v1.9w.cia` |

The update has "base" in its name, but it isn't the game. It goes on top of the Japanese game you already have, so don't delete that one.

1. Back up your saves, for example with Checkpoint. They belong to the Japanese game and carry over.
2. Download the update and, if you want it, the DLC. To be sure a download is good, compare it with the [hashes](#files).
3. Copy the files anywhere on your SD card, open FBI, choose SD, pick the update and choose **Install CIA**. Then do the same with the DLC. In Azahar, use File, Install CIA, in the same order.
4. If your console offers an update for either game, decline it. That's Capcom's Japanese one.
5. Start the game and check the number. The DLC's number is under Extras on the title screen.

| | First game | Second game |
|---|---|---|
| Title screen, top right | `ENG 3.4.7` | `ENG 1.0.34` |
| DLC | `DLC 1.0.24`, top left of the first magazine cover | `DLC 1.0.20`, bottom right of the costume pack banner |

**On an emulator, take the DLC from the emulator row.** It's the same DLC with Capcom's encryption taken off the files inside, so the emulator doesn't need keys of its own to read it. A 3DS takes either. Install one or the other, not both.

## <a name="if-something-looks-or-sounds-wrong"></a>If something goes wrong

- **The title screen shows an older number:** an older update is still installed. Delete the update (not the game) and install the new one again.
- **The second game's manual says "The SD card was removed":** install the second game's update again with FBI. It happened on my 3DS when I installed v1.9w with Custom Install over an older version, and FBI fixed it. [More about this](INSTALL.md#the-manual-says-the-sd-card-was-removed).
- **The DLC has a padlock, sends you back to the title or won't install in an emulator:** use the DLC from the emulator row above.
- **The second game says your save is corrupted:** decline it, because confirming wipes your slots, and tell me.
- **The second game crashes in Select Episode:** that's a version before v1.9w. Install the new update.
- **"target window checksum mismatch":** that's only for people patching their own dump, and it's nearly always the dump, not the patch. See [Getting the right dump](INSTALL.md#getting-the-right-dump).

[More fixes are here](INSTALL.md#more-fixes).

## Updating from an older version

Every file is new in v1.9w except the optional lock add-on, so install both the update and the DLC again for each game you play. On a 3DS, put the new files over the old ones; nothing has to be deleted first. In an emulator, remove the old update first, but not the game. Your saves carry over either way, but back them up anyway. If you use the [HOME menu banner](#home-banner), redo that too. Its patch files keep their old names, so check the [hash](#files) if you aren't sure which one you have.

## <a name="extras-most-people-can-skip"></a>Other ways to install and play

- <a name="japanese-voices"></a>**Japanese voices:** the same English text and pictures with Capcom's Japanese audio. It comes as patches for your own dump: `TGAA1-3DS-English-JPvoice-v1.9w-xdelta.zip` and `TGAA2-3DS-English-JPvoice-v1.9w-xdelta.zip`. Install one edition or the other, not both. [Steps are here](INSTALL.md#japanese-voices).
- <a name="home-banner"></a>**An English banner on the HOME menu:** an optional patch for the base game itself. It needs a dump of an installed game, not of a cartridge. It also puts the English manual where Azahar looks for it. [Steps are here](INSTALL.md#home-menu-banner).
- **Patching your own dump:** `TGAA1-3DS-English-v1.9w-xdelta.zip` and `TGAA2-3DS-English-v1.9w-xdelta.zip` make the same update and DLC from your own files. The DLC you get is the `EN-DLC` one, which works on a 3DS and in an emulator. [Steps are here](INSTALL.md#patching-your-own-dump).
- **Luma mod folders and the lock add-on:** for people building on this patch. You don't need either to play. [Details are here](INSTALL.md#luma-folders-and-the-lock-add-on).

> [!IMPORTANT]
> **If you patch your own dump, dump it as an encrypted CIA and decrypt it on the PC, not in GodMode9.** GodMode9's own decrypt gives you a file of the right size with different bytes in it, and the patch will refuse it. None of this matters for the ready-made files above.

## Known problems

- **Some lines are still spoken in Japanese.** Capcom never recorded English for 54 story lines, four courtroom shouts by two minor characters and two "Take that!" shouts in the second game's DLC.
- **The second game's end credits are in Japanese,** on purpose. The PC version lays them out differently, and a misspelled credit is worse than an untranslated one.
- **A few lines still run under the page arrow:** 13 one-word screams in the second game and one juror's line in the first. One scream in the first game touches the edge of its box.
- **Some older fan lettering is left:** the small Testimony caption, and the logo, a few headings and some diagrams in the manual.
- **The first game's DLC magazine has empty issues, No.9 to 12.** They're Capcom's own empty slots, and taking them out breaks the magazine. The Picture Book also keeps some Japanese name tags and production scribbles on the sketches.

The [full list](DETAILS.md#still-japanese-or-not-quite-right) is on the details page.

## Testing and reports

v1.9w runs on my original 3DS. I installed everything there over the older version and did a 15 step check of both games, from the title screens and Select Episode to a few court scenes and a DLC video. It all passed, and both manuals open, the second game's after installing its update again with FBI. In the Azahar emulator I opened all 129 parts listed in Select Episode and none crashed.

On v1.2 and v1.4 a tester played both of the second game's DLC stories from start to finish on an original 3DS. Nobody has played either main game all the way through on a console yet, and this version's Japanese-voice edition has only run in the emulator. [TESTING.md](TESTING.md) has the details.

If something looks or sounds wrong, tell me in [issue #1](https://github.com/Akoi89/tgaa-3ds-english-patch/issues/1), or open a new one. The game, episode and chapter are enough to go on. A photo helps most, and it's fine if somebody has reported it already.

## <a name="files"></a>File sizes and hashes

<a name="first-game-files"></a>**First game (*Adventures*)**

| File | Size | SHA-256 |
|---|---:|---|
| `TGAA1-base-3.4.7.cia` | 186,389,504 | `9085a4b012471051e2030c3b2c14df84fd0f5ec93e3f10adef1eac5ccf9b8c45` |
| `TGAA1-DLC-1.0.24.cia` | 326,695,936 | `e1bae035c1c621f4d9260dc3b408069b2029acbad7cab30b0660f19445e8f797` |
| `TGAA1-EN-DLC-v1.9w.cia` | 326,695,936 | `5499d998a145e9ad89b3fcbb3b099c079426e14aa8943cfa19140e4c6589d5bc` |
| `TGAA1-Base-enbanner.xdelta` | 1,604,784 | `98dc950cf5122c439aa4d710d953a3eb901885c42caa59f70f457395df35bc7d` |
| `TGAA1-3DS-English-v1.9w-xdelta.zip` | 138,887,270 | `f71eab5b36c2260e79657460f47ad26926985c7731e5a6bf5102390f7cced636` |
| `TGAA1-3DS-English-JPvoice-v1.9w-xdelta.zip` | 109,300,562 | `98a8a768ada7af72d96d6853548287d5d4437e48198a1f2f900874a06020b2e5` |
| `TGAA1-README-v1.9w.txt` | 10,228 | `cf826006f3d2813b609f216b9aa6f916a700717295845ccb218fe4f9edcd526c` |

<a name="second-game-files"></a>**Second game (*Resolve*)**

| File | Size | SHA-256 |
|---|---:|---|
| `TGAA2-base-1.0.34.cia` | 94,409,728 | `3db801eb9efdf78b1c691d84ac1ee99db737a9f53dff78b17dd8d816226a8a25` |
| `TGAA2-DLC-1.0.20.cia` | 40,274,304 | `f30295c5d2ce823590154acbb73756a56f36a93d3748d8636301efb18ff05cda` |
| `TGAA2-EN-DLC-v1.9w.cia` | 40,274,304 | `a88a03d2bca74439bcceae921c151db70e87c6afb86726365dd72527ac4f4922` |
| `TGAA2-Base-enbanner.xdelta` | 1,559,126 | `81f3b3a52c85131389ff6178cf73714e2fd1823481e10f96b5b3dd9f3d043126` |
| `TGAA2-3DS-English-v1.9w-xdelta.zip` | 36,955,375 | `6cf0d799bb12dd69657090310846ec710c37ead3838bba473cd8e8870ed35350` |
| `TGAA2-3DS-English-JPvoice-v1.9w-xdelta.zip` | 16,117,451 | `55428615302aacefa6b57b72e61aa7b449af15c2243f61e0285114cd5e8592ca` |
| `TGAA2-README-v1.9w.txt` | 10,089 | `c96fac36afef7f2b9658325e1f775ca7f2e237af0bd4fb13df926cccd636df21` |
| `TGAA2-SevenWheelLock-LayeredFS-v1.9r.zip` | 1,264,481 | `cc64ccb4475e78fbd81a1088decce9f6ddbeaebbfdeac20b308064a1c1e4600c` |

`HASHES_v1.9w.txt` (2,303 bytes) covers both games and lists the patches, the sources they were made from and the results. Your own decrypted dump won't have the same hash as my source, and that's fine. The two README files are the ones inside the xdelta zips. The first game's update is about twice as big as before because it now carries the whole end credits film.

The sizes of the dumps to start from, and of what each patch makes, are in the [install guide](INSTALL.md#getting-the-right-dump).

## All the documents

- [INSTALL.md](INSTALL.md): the longer install guide, with the banner, the Japanese voices, patching your own dump and more fixes
- [RELEASE_NOTES.md](RELEASE_NOTES.md): what's new and what each version changed
- [TESTING.md](TESTING.md): what's been tested and what hasn't
- [DETAILS.md](DETAILS.md): what was changed, whose words and pictures are used, what's still Japanese and what the tools do. It mentions things from late in both games.
- [BUILD_NOTES.md](BUILD_NOTES.md): the full technical record of every version, with spoilers
- [LOCK_PATCH_NOTES.md](LOCK_PATCH_NOTES.md): how to carry one second-game puzzle fix over to another language, with spoilers

The tools are in [`tools/`](tools/). The patch is also on romhacking.net, for the [first game](https://www.romhacking.net/translations/7719/) and the [second game](https://www.romhacking.net/translations/7720/).

## Credits

- **Capcom:** the games, and the English text, voices and art from *Chronicles*.
- **[Scarlet Study / Fan Translators International](https://www.romhacking.net/translations/6510/):** the first playable English 3DS builds of both games, years before this one, with the font, rendering and reverse engineering work that made them possible. Their TGAA1 v2.4.1 and TGAA2 v2.1.0 builds sit underneath everything here. The English manual is theirs as well. I revised its wording for this patch and retook its screenshots in the patched game.
- **[senyarom](https://github.com/senyarom/tgaa2-en-patch):** the port of Capcom's script onto the 3DS with its layout tools, and the DLC story text this patch started from, which I've made small changes to. GPL-3.0-or-later.
- **Everyone who has tested and reported,** in [issue #1](https://github.com/Akoi89/tgaa-3ds-english-patch/issues/1) and elsewhere. Many of the fixes started with one of their photos.
- xdelta3 (Joshua MacDonald), [3dstool](https://github.com/dnasdw/3dstool), Batch CIA 3DS Decryptor, GodMode9, FBI, Luma3DS and Azahar.

The tooling was written with LLM assistance (Claude, through Claude Code). Most of what ships is Capcom's own text, voices and art. Some of the English in the first game's DLC was made for this patch with AI help:

- **The DLC video subtitles** started as English transcripts by Google's Gemini. Claude timed, corrected and often reworded them, and shortened them for this version. Gemini then compared the spoken ones with the Japanese sound, and Claude corrected the ones it judged wrong. Four stayed unclear and are as they were. Nobody who speaks Japanese has checked them. One of the eleven videos and most of the game scenes in the others use Capcom's lines instead.
- **The theme titles, the Editor's Notes, the notes on the sketches and one Picture Book page** were translated with Claude's help, then checked against a second model and against Capcom's spelling of every name. The other 65 Picture Book pages have Capcom's own commentary, with a few words cut on eight of them so the text fits.
- **The playable sample:** I worked through it line by line for the first release, with Gemini drafting the longer files and Claude checking them. From v1.9w it uses Capcom's own lines wherever the same page exists in Episode 1.

Two of the first game's evidence pictures, the Waiter's Business Card and the Medical Report Card cover (and their small list icons), were made with an image generator and finished by me, because *Chronicles* has no English version of either. They aren't Capcom's artwork. The Dance of Deduction uses Capcom's words, with a font of its own on the object labels, and the three banners in the second game's DLC are adapted from Capcom's artwork. Where Japanese sat over a drawing, the covered part was filled in with an image inpainting model (LaMa). No generated audio ships.

If you want Capcom's translation as Capcom made it, buy *The Great Ace Attorney Chronicles*. It's on current consoles and PC.

## <a name="licence"></a><a name="legal"></a>License

The tools and documents here are GPL-3.0-or-later, the licence of [senyarom's project](https://github.com/senyarom/tgaa2-en-patch), whose modules 147 of these scripts import. See [LICENSE](LICENSE) and [NOTICE](NOTICE). A few of the one-off build scripts are lost, and [tools/README.md](tools/README.md) says what's missing. It's research code, and it ships with no game data.

That doesn't cover Capcom's content, which isn't mine to license. The Japanese base games are not distributed here. The update and DLC packages are installable CIAs that contain Capcom's content with English assets put in, the same kind of files [senyarom's releases](https://github.com/senyarom/tgaa2-en-patch/releases) carry.

*The Great Ace Attorney* and *The Great Ace Attorney Chronicles* are © Capcom. This is an unofficial fan patch and isn't affiliated with or endorsed by Capcom or Nintendo.
