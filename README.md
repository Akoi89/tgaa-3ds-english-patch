# <a name="the-great-ace-attorney-1--2-3ds-english-patch"></a>The Great Ace Attorney 1 & 2: English Patch for Nintendo 3DS

This patch brings Capcom's official English localization from *The Great Ace Attorney Chronicles* to both original Nintendo 3DS games, *Adventures* (2015) and *Resolve* (2017). Along with the script, it ports the English voice acting, animated cutscenes, title logos and court graphics, and reformats the text for the 3DS screen.

Both games' DLC is in English as well, including the first game's magazine with its short stories, subtitled commentary videos and Picture Book. If you'd rather hear the original cast, there's a Japanese voice edition of each game.

The patch is built on the first playable English 3DS versions of both games, by [Scarlet Study / Fan Translators International](https://www.romhacking.net/translations/6510/). You need your own copy of the Japanese game you want to play, and no other translation has to be installed first.

<a name="-download-v19w"></a>**[Download v1.9w](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/latest)** | [Installation](#installation) | [Changelog](RELEASE_NOTES.md) | [Report a bug](https://github.com/Akoi89/tgaa-3ds-english-patch/issues/1)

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

## <a name="whats-in-it"></a><a name="what-you-get"></a>Features

- Capcom's English script for the main episodes of both games
- English voice acting: the shouts, story lines and episode narration, and the first game's seven animated cutscenes
- Official title logos, shout lettering, court banners and verdicts, and most evidence cards
- Dialogue, evidence captions, questions and Court Record pages reformatted to fit the 3DS text boxes
- [DLC for both games](#dlc) in English
- An English manual on the HOME menu, and an optional [English HOME menu banner](#home-banner), which Azahar also needs for the manual

v1.9w fixes a crash in the second game's Select Episode menu, restores words that were cut off when you looked at another witness or juror during an answer, and corrects the subtitles of the first game's DLC videos. The [changelog](RELEASE_NOTES.md) has the full list.

## Downloads

For each game, download the update, which is the patch itself, and one DLC file if you want the DLC. The files with "base" in their names are the updates, not the games. These have the English voices; the [Japanese voice edition](#japanese-voices) is separate.

**The Great Ace Attorney: Adventures** (first game, TGAA1)

| File | What it is | Size |
|---|---|---:|
| [`TGAA1-base-3.4.7.cia`](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/download/v1.9w/TGAA1-base-3.4.7.cia) | The update | 186 MB |
| [`TGAA1-DLC-1.0.24.cia`](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/download/v1.9w/TGAA1-DLC-1.0.24.cia) | The DLC, for a 3DS | 327 MB |
| [`TGAA1-EN-DLC-v1.9w.cia`](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/download/v1.9w/TGAA1-EN-DLC-v1.9w.cia) | The DLC, for an emulator | 327 MB |

**The Great Ace Attorney 2: Resolve** (second game, TGAA2)

| File | What it is | Size |
|---|---|---:|
| [`TGAA2-base-1.0.34.cia`](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/download/v1.9w/TGAA2-base-1.0.34.cia) | The update | 94 MB |
| [`TGAA2-DLC-1.0.20.cia`](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/download/v1.9w/TGAA2-DLC-1.0.20.cia) | The DLC, for a 3DS | 40 MB |
| [`TGAA2-EN-DLC-v1.9w.cia`](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/download/v1.9w/TGAA2-EN-DLC-v1.9w.cia) | The DLC, for an emulator | 40 MB |

The two DLC files for a game have the same content. The emulator one doesn't have Capcom's encryption on the files inside, so an emulator needs no keys of its own to read it. A 3DS takes either. Exact sizes and hashes are [further down](#files).

### <a name="japanese-voices"></a>English and Japanese voices

| | English voices | Japanese voices |
|---|---|---|
| Text and graphics | English | The same |
| Shouts, story lines, narration, cutscenes and the DLC's voice clips | Capcom's English recordings, apart from the few lines [never recorded in English](#known-issues) | Capcom's original Japanese recordings |
| DLC commentary videos | Japanese with English subtitles | The same |
| Files | Ready to install, or patches for your own dump | Patches only, for your own dump, [dumped encrypted and decrypted on a PC](INSTALL.md#getting-the-right-dump) |
| First game | [Files above](#downloads) | [`TGAA1-3DS-English-JPvoice-v1.9w-xdelta.zip`](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/download/v1.9w/TGAA1-3DS-English-JPvoice-v1.9w-xdelta.zip) |
| Second game | [Files above](#downloads) | [`TGAA2-3DS-English-JPvoice-v1.9w-xdelta.zip`](https://github.com/Akoi89/tgaa-3ds-english-patch/releases/download/v1.9w/TGAA2-3DS-English-JPvoice-v1.9w-xdelta.zip) |
| Instructions | [Installation](#installation) | [Japanese voices](INSTALL.md#japanese-voices) in the install guide |
| Tested on | Original 3DS and Azahar | Azahar only, a short check |

Both editions show the same version numbers. Pick one for each game and take the update and the DLC from the same edition. To switch, install the other edition's files over them.

## DLC

The first game's DLC is *The Randst Magazine*, a series of issues with short stories and bonus material. The second game's DLC adds two mini-episodes.

| Game | Content | Source of the English |
|---|---|---|
| *Adventures* | Eight short stories | Capcom |
| *Adventures* | Special Issue | Fan translation |
| *Adventures* | Picture Book, 66 pages | Capcom's commentary on all but one page; the notes on the sketches are translated for this patch |
| *Adventures* | Eleven videos | Subtitles made for this patch, with Capcom's lines for most of the game scenes |
| *Adventures* | Playable sample (issue No. 13) | Capcom's text on 196 of its 206 pages; the rest is translated for this patch |
| *Adventures* | Theme titles and Editor's Notes | Translated for this patch |
| *Adventures* | 46 gallery voice clips | Capcom's English recordings |
| *Resolve* | Two mini-episodes | Fan translation, with 34 of Capcom's English shouts |

The fan translations of the Special Issue and the mini-episodes come from [senyarom's project](#credits). [DETAILS.md](DETAILS.md#the-dlc) describes each part of the DLC.

## <a name="what-you-need"></a>Requirements

- The **Japanese** version of the game you want to play
- A modded 3DS with FBI, or the Azahar emulator, with that game already working
- Free space on the SD card for both the downloaded files and the installed update and DLC: about 1.1 GB for the first game and 0.3 GB for the second. The `.cia` files can be deleted afterwards.

The update and DLC with English voices are ready to install. For Japanese voices, you patch your own dumps.

## <a name="install"></a>Installation

If you already have an older version, read [Updating](#updating-from-an-older-version) first.

The update installs on top of the Japanese game, so don't delete the game. If your console offers an update for either game, decline it, because that's Capcom's Japanese one.

1. If you already have saves, back them up, for example with Checkpoint on a 3DS. They belong to the Japanese game and carry over.
2. Download the update for your game and, if you want it, one DLC file from [Downloads](#downloads). To check a download, run `Get-FileHash` on it in PowerShell and compare the result with the [hashes](#files).
3. Install the update first, then the DLC if you have it.
   - On a 3DS, copy the files anywhere on your SD card, open FBI, choose SD, pick the file and choose **Install CIA**.
   - In Azahar, use File, Install CIA.
4. Start the game and check the version number. If you installed the DLC, its number is under Extras on the title screen.

| | First game | Second game |
|---|---|---|
| Title screen, top right | `ENG 3.4.7` | `ENG 1.0.34` |
| DLC | `DLC 1.0.24`, top left of the first magazine cover | `DLC 1.0.20`, bottom right of the costume pack banner |

> [!WARNING]
> If the second game ever says your save is corrupted, decline the prompt. Confirming it wipes your save slots.

### <a name="updating-from-an-older-version"></a>Updating

Back up your saves first. The update and the DLC are both new in v1.9w, so install the update again for each game you play, and the DLC if you use it.

- On a 3DS, install the new files over the old ones with FBI. Nothing has to be deleted first.
- In Azahar, remove the old update first: right-click the game in the list and choose Uninstall, then Update. Don't choose Application or Everything, because those remove the game.
- If you use the [HOME menu banner](#home-banner), make it again with the new patch and your original dump. The patch files keep their old names, so check the [hash](#files) if you aren't sure which one you have.

Your saves carry over. The optional lock add-on hasn't changed.

### <a name="extras-most-people-can-skip"></a><a name="other-ways-to-install-and-play"></a>Other installation options

- <a name="home-banner"></a>English HOME menu banner: an optional patch for the base game itself, `TGAA1-Base-enbanner.xdelta` or `TGAA2-Base-enbanner.xdelta`. It needs a dump of an installed game, not of a cartridge, and it also puts the English manual where Azahar looks for it. See [HOME menu banner](INSTALL.md#home-menu-banner).
- Patching your own dump: `TGAA1-3DS-English-v1.9w-xdelta.zip` and `TGAA2-3DS-English-v1.9w-xdelta.zip` make the same update and DLC from your own files. The DLC you get is the `EN-DLC` one, which works on a 3DS and in an emulator. See [Patching your own dump](INSTALL.md#patching-your-own-dump).
- Luma mod folders and the lock add-on: for people building on this patch. Neither is needed to play. See [Luma folders and the lock add-on](INSTALL.md#luma-folders-and-the-lock-add-on).

> [!IMPORTANT]
> **If you patch your own dump, dump it as an encrypted CIA and decrypt it on the PC, not in GodMode9.** GodMode9's own decrypt gives you a file of the right size with different contents, and the patch will refuse it. This applies to the banner, the xdelta zips and the Japanese voice edition, not to the ready-made files.

## <a name="if-something-looks-or-sounds-wrong"></a><a name="if-something-goes-wrong"></a>Troubleshooting

| Problem | Solution |
|---|---|
| The title screen shows an older number | An older update is still installed. Delete the update, not the game, and install the new one again. In Azahar, see [Updating](#updating-from-an-older-version). On a 3DS, the update is title `0004000E0014AD00` for the first game or `0004000E001AE200` for the second in Data Management. |
| The second game's manual says "The SD card was removed" | Install the second game's update again with FBI. This happened on my 3DS after installing v1.9w with Custom Install over an older version, and FBI fixed it. [More about this](INSTALL.md#the-manual-says-the-sd-card-was-removed). |
| The DLC has a padlock, returns to the title screen or won't install in an emulator | Use the emulator DLC from [Downloads](#downloads). |
| The second game says your save is corrupted | **Decline the prompt.** Confirming it wipes your save slots. Then [report it](https://github.com/Akoi89/tgaa-3ds-english-patch/issues/1). |
| The second game crashes in Select Episode | v1.9w fixed a crash there. If the title screen shows a number below `ENG 1.0.34`, install the new update. Otherwise, [report it](https://github.com/Akoi89/tgaa-3ds-english-patch/issues/1). |
| "target window checksum mismatch" when patching your own dump | The dump was probably decrypted or trimmed in GodMode9, or already had a translation on it. See [Getting the right dump](INSTALL.md#getting-the-right-dump). |

The install guide has [more fixes](INSTALL.md#more-fixes).

## <a name="known-problems"></a>Known issues

- Some lines are still spoken in Japanese because Capcom never recorded English for them: 54 story lines across both games, four courtroom shouts by two minor characters in the second game, and two "Take that!" shouts in its DLC.
- The first game's DLC commentary videos are also in Japanese, with English subtitles.
- The second game's end credits are in Japanese. The PC version lays them out differently, so its English credits can't be ported, and I didn't want to risk misspelling people's names.
- The page arrow overlaps 13 one-word screams in the second game and one juror's line in the first game. One scream in the first game touches the edge of its box.
- The small Testimony caption still has older fan lettering, and so do the manual's logo, a few of its headings and some of its diagrams.
- Issues No. 9 to 12 of the first game's DLC magazine are empty. They're Capcom's own empty slots, and removing them breaks the magazine.
- The Picture Book keeps some Japanese name tags and production scribbles on the sketches.

[DETAILS.md](DETAILS.md#known-issues) has the full list.

## <a name="testing-and-reports"></a>Testing

I installed v1.9w on an original 3DS over the previous version, and a 15-step check of both games passed. It covered the title screens, Select Episode, a few court scenes, a DLC video and both manuals. The second game's manual only opened after I installed its update again with FBI. In Azahar, all 129 parts listed in Select Episode open without a crash. On v1.2 and v1.4, a tester played both of the second game's DLC stories from start to finish on an original 3DS.

Neither main game has been played all the way through on a console yet, and the Japanese voice edition has only run in the emulator. [TESTING.md](TESTING.md) has the full coverage.

Post bugs in [issue #1](https://github.com/Akoi89/tgaa-3ds-english-patch/issues/1) or open a new one, with the game, episode, chapter and the version number on the title screen. Add a photo if you can.

## <a name="files"></a>File sizes and hashes

<a name="first-game-files"></a>**First game (*Adventures*)**

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `TGAA1-base-3.4.7.cia` | 186,389,504 | `9085a4b012471051e2030c3b2c14df84fd0f5ec93e3f10adef1eac5ccf9b8c45` |
| `TGAA1-DLC-1.0.24.cia` | 326,695,936 | `e1bae035c1c621f4d9260dc3b408069b2029acbad7cab30b0660f19445e8f797` |
| `TGAA1-EN-DLC-v1.9w.cia` | 326,695,936 | `5499d998a145e9ad89b3fcbb3b099c079426e14aa8943cfa19140e4c6589d5bc` |
| `TGAA1-Base-enbanner.xdelta` | 1,604,784 | `98dc950cf5122c439aa4d710d953a3eb901885c42caa59f70f457395df35bc7d` |
| `TGAA1-3DS-English-v1.9w-xdelta.zip` | 138,887,270 | `f71eab5b36c2260e79657460f47ad26926985c7731e5a6bf5102390f7cced636` |
| `TGAA1-3DS-English-JPvoice-v1.9w-xdelta.zip` | 109,300,562 | `98a8a768ada7af72d96d6853548287d5d4437e48198a1f2f900874a06020b2e5` |
| `TGAA1-README-v1.9w.txt` | 10,228 | `cf826006f3d2813b609f216b9aa6f916a700717295845ccb218fe4f9edcd526c` |

<a name="second-game-files"></a>**Second game (*Resolve*)**

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `TGAA2-base-1.0.34.cia` | 94,409,728 | `3db801eb9efdf78b1c691d84ac1ee99db737a9f53dff78b17dd8d816226a8a25` |
| `TGAA2-DLC-1.0.20.cia` | 40,274,304 | `f30295c5d2ce823590154acbb73756a56f36a93d3748d8636301efb18ff05cda` |
| `TGAA2-EN-DLC-v1.9w.cia` | 40,274,304 | `a88a03d2bca74439bcceae921c151db70e87c6afb86726365dd72527ac4f4922` |
| `TGAA2-Base-enbanner.xdelta` | 1,559,126 | `81f3b3a52c85131389ff6178cf73714e2fd1823481e10f96b5b3dd9f3d043126` |
| `TGAA2-3DS-English-v1.9w-xdelta.zip` | 36,955,375 | `6cf0d799bb12dd69657090310846ec710c37ead3838bba473cd8e8870ed35350` |
| `TGAA2-3DS-English-JPvoice-v1.9w-xdelta.zip` | 16,117,451 | `55428615302aacefa6b57b72e61aa7b449af15c2243f61e0285114cd5e8592ca` |
| `TGAA2-README-v1.9w.txt` | 10,089 | `c96fac36afef7f2b9658325e1f775ca7f2e237af0bd4fb13df926cccd636df21` |
| `TGAA2-SevenWheelLock-LayeredFS-v1.9r.zip` | 1,264,481 | `cc64ccb4475e78fbd81a1088decce9f6ddbeaebbfdeac20b308064a1c1e4600c` |

`HASHES_v1.9w.txt` (2,303 bytes) covers both games and lists the patches, the sources they were made from and the results. Your own decrypted dump won't have the same hash as my source, because the PC decryptor writes a few random bytes into every file. The patches ignore those. The two README files are the ones inside the xdelta zips. The first game's update is about twice as big as before because it now carries the whole end credits film.

The sizes of the dumps to start from, and of what each patch makes, are in the [install guide](INSTALL.md#getting-the-right-dump).

## <a name="all-the-documents"></a>Documentation

- [INSTALL.md](INSTALL.md): full install guide, with the banner, the Japanese voices, patching your own dump and more fixes
- [RELEASE_NOTES.md](RELEASE_NOTES.md): changes in each version
- [TESTING.md](TESTING.md): test coverage
- [DETAILS.md](DETAILS.md): what was changed, where the text and graphics come from, known issues and what the tools do. It mentions things from late in both games.
- [BUILD_NOTES.md](BUILD_NOTES.md): the full technical record of every version, with spoilers
- [LOCK_PATCH_NOTES.md](LOCK_PATCH_NOTES.md): how to port one second-game puzzle fix to another language, with spoilers

The tools are in [`tools/`](tools/). The patch is also on romhacking.net, for the [first game](https://www.romhacking.net/translations/7719/) and the [second game](https://www.romhacking.net/translations/7720/).

## Credits

**[Scarlet Study / Fan Translators International](https://www.romhacking.net/translations/6510/)** made the first playable English 3DS builds of both games, years before this patch, with the font, rendering and reverse engineering work that made them possible. Their TGAA1 v2.4.1 and TGAA2 v2.1.0 builds sit underneath everything here. The English manual is theirs as well; I revised its wording for this patch and retook its screenshots in the patched game.

- Capcom: the games, and the English text, voices and art from *Chronicles*
- [senyarom](https://github.com/senyarom/tgaa2-en-patch): the port of Capcom's script onto the 3DS with its layout tools, and the DLC stories this patch started from, including its project's own translation of the Special Issue and the second game's two mini-episodes. I've made small changes to them. GPL-3.0-or-later.
- Everyone who has tested the patch and reported problems, in [issue #1](https://github.com/Akoi89/tgaa-3ds-english-patch/issues/1) and elsewhere. Many of the fixes started with one of their photos.
- xdelta3 (Joshua MacDonald), [3dstool](https://github.com/dnasdw/3dstool), Batch CIA 3DS Decryptor, GodMode9, FBI, Luma3DS and Azahar

To play Capcom's translation as Capcom made it, buy *The Great Ace Attorney Chronicles*, which is on current consoles and PC.

### AI assistance

The tooling was written with LLM assistance (Claude, through Claude Code). I directed the work and decided which changes to include. Most of what ships is Capcom's own text, voices and art. Some of the English in the first game's DLC was made for this patch with AI help:

- The DLC video subtitles started as English transcripts by Google's Gemini. Claude timed, corrected and often reworded them, and shortened them for this version. Gemini then compared the subtitles for spoken lines with the Japanese audio, and Claude corrected the ones it judged wrong. Four stayed unclear and were left as they were. Nobody who speaks Japanese has checked the subtitles. One of the eleven videos and most of the game scenes in the others use Capcom's lines instead.
- The theme titles, the Editor's Notes, the notes on the sketches and one Picture Book page were translated with Claude's help, then checked against a second model and against Capcom's spelling of every name. The other 65 Picture Book pages have Capcom's own commentary, with a few words cut on eight of them so the text fits.
- I worked through the playable sample line by line for the first release, with Gemini drafting the longer files and Claude checking them. From v1.9w it uses Capcom's own lines wherever the same page exists in Episode 1.

Two of the first game's evidence graphics, the Waiter's Business Card and the Medical Report Card cover (and their small list icons), were made with an image generator and finished by me, because *Chronicles* has no English version of either. They aren't Capcom's artwork. The Dance of Deduction uses Capcom's words, with a font of its own on the object labels, and the three banners in the second game's DLC are adapted from Capcom's artwork. Where Japanese sat over a drawing, the covered part was filled in with an image inpainting model (LaMa). The patch has no AI-generated audio.

## <a name="licence"></a><a name="legal"></a>License

The tools and documents here are GPL-3.0-or-later, the license of [senyarom's project](https://github.com/senyarom/tgaa2-en-patch). 147 of the scripts import modules from it. See [LICENSE](LICENSE) and [NOTICE](NOTICE). A few of the one-off build scripts are lost, and [tools/README.md](tools/README.md) says what's missing. The tools come with no game data.

The GPL doesn't cover Capcom's content, which isn't mine to license. The Japanese base games are not distributed here. The update and DLC packages are installable CIAs that contain Capcom's content with English assets put in, the same kind of files [senyarom's releases](https://github.com/senyarom/tgaa2-en-patch/releases) carry.

*The Great Ace Attorney* and *The Great Ace Attorney Chronicles* are © Capcom. This is an unofficial fan patch and isn't affiliated with or endorsed by Capcom or Nintendo.
