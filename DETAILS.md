# Details

What was changed in both games, whose words and pictures are in there, what's still Japanese, and what the tools do. You don't need any of it to install or play. If you're here because something looks odd, start with [the list of what's known](#still-japanese-or-not-quite-right).

This page names evidence, documents and one puzzle from late in both games. The full record of every version, with the measurements, is in [BUILD_NOTES.md](BUILD_NOTES.md).

- [What was done](#what-was-done)
  - [What it's built on](#what-its-built-on)
  - [The DLC](#the-dlc)
  - [Voices and sound](#voices-and-sound)
  - [Text and fonts](#text-and-fonts)
  - [Pictures](#pictures)
  - [The manual](#the-manual)
  - [The seven-wheel lock](#the-seven-wheel-lock)
  - [The crash in Select Episode](#the-crash-in-select-episode)
- [Still Japanese, or not quite right](#still-japanese-or-not-quite-right)
- [How it works](#how-it-works)
- [Sent back upstream](#sent-back-upstream)
- [Which numbers you can reproduce](#which-numbers-you-can-reproduce)

## What was done

### <a name="what-this-adds-on-top-of-senyaroms-patch"></a>What it's built on

[Scarlet Study / Fan Translators International](https://www.romhacking.net/translations/6510/) made the first playable English 3DS builds of both games, with the font, rendering and reverse engineering work behind them. Their TGAA1 v2.4.1 and TGAA2 v2.1.0 builds sit underneath this patch, and the English manual is theirs too.

The port of Capcom's script onto the 3DS, its layout tools and the DLC story text this patch started from are [senyarom](https://github.com/senyarom/tgaa2-en-patch)'s (GPL-3.0-or-later).

On top of that, this patch has what Capcom localised besides the text: the English voices, the cutscenes and the art. It also has English for the parts of the DLC that were still Japanese, the manual, and a lot of layout fixes you only notice when you play. 854 script files across the two updates and two DLCs differ from the text it started from. Most of those are line breaks, not new wording.

### <a name="1-the-dlc"></a>The DLC

**Whose words they are:**

| Part | Where the English comes from |
|---|---|
| First game, eight short stories | Capcom's text from *Chronicles*, ported by senyarom |
| First game, Special Issue | translated from the Japanese for senyarom's project, small changes by me |
| Second game, two mini-episodes | translated from the Japanese for senyarom's project, small changes by me |
| First game, playable sample (issue No. 13) | my translation, with AI help, and Capcom's own lines on 196 of its 206 pages from v1.9w (see below) |
| First game, Picture Book | Capcom's commentary on 65 of 66 pages from v1.9w, with a few words cut on eight of them. The sketch notes are translated for this patch |
| First game, theme titles and Editor's Notes | translated for this patch with Claude's help and checked against a second model |
| First game, video subtitles | see below |

**What was still Japanese in the DLC and is English now:**

- 46 gallery voice clips in the first game's DLC and 34 shouts in the second game's
- eleven commentary videos, subtitled
- 14 magazine covers: nine rebuilt from Capcom's banner art and five relabelled, so you can tell the empty issues from the playable one
- 76 pages that are pictures: 66 of the Picture Book, eight theme titles and two pages of Editor's Notes
- three banners and the icon labels, and four event pictures in the second game's DLC

**The playable sample.** I worked through this one line by line for the first release. Gemini drafted the longer files, Claude checked them, and I went through the text in small chunks and built the files. It was still Japanese in the DLC I started from. From v1.9w it uses Capcom's own lines wherever the same page exists in Episode 1, which is 196 of its 206 pages.

**The video subtitles** started as English transcripts by Google's Gemini. Claude timed them, corrected them and often reworded them, and shortened them for v1.9w so there's time to read them. Special Trial 2014 and most of the game scenes in the other videos use Capcom's lines. For v1.9w Gemini listened to every spoken comment again and judged the captions, and Claude corrected the ones it judged wrong. Four stayed unclear and are as they were. Nobody who speaks Japanese has checked them, so if you do, I'd like to hear from you.

**The Picture Book, Theme and Editor's Notes buttons** used to send you back to the title. The game checks a status value before it opens them, and that value only seems to be right with Nintendo's servers behind it. The patch already skipped that check for the rest of the DLC, and from v1.7 it skips it for these three screens as well.

**The Picture Book's drawings.** On 29 pages the Japanese sat on a see-through panel over the artwork. In v1.7 an inpainting model (LaMa) filled in that part and smeared it. From v1.8 the writing is lifted out without repainting anything, and v1.9w repairs the drawings on 27 pages that earlier versions had damaged.

### <a name="2-english-voices-in-both-base-games-as-well-as-the-dlc"></a>Voices and sound

Capcom recorded English voices for *Chronicles*, and none of that was in the 3DS text patches. This is what plays in English now:

| | First game | Second game |
|---|---:|---:|
| Courtroom shouts | 81 | 85 |
| Story voice clips | 25 | 235 |
| Courtroom crowd sounds and reactions | 6 | 20 |
| Animated cutscenes | 7 | |
| Narration slots in the episode openings | 20 | |

Across both games, 54 story lines stay Japanese because Capcom never recorded them in English. *Chronicles* has 288 English voice files, and every one of them is matched to a 3DS clip.

A few things that went wrong on the way, because you may still have an older version:

- **Grain, clicks and cut-off lines.** Up to v1.8b my tools wrote every English track a few bytes away from where the game starts reading. That was behind the grain over the cutscenes, the scrambled crowd sounds, the click after some shouts and the lines that stopped early. v1.9 fixed it. Before that I had believed a clip couldn't be longer than Capcom's Japanese one, so some lines were stored at lower quality, had their pauses cut or stayed Japanese. Every line Capcom recorded in English is at full length and quality now.
- **Episode 2's opening narration** in the first game has half as many English takes as Japanese lines. From v1.9a it follows the timing of Capcom's PC version. The Japanese-voice edition keeps the Japanese timing.

<a name="the-shout-sound-effect-v19n"></a>**The "shing" under the shouts.** In Capcom's Japanese files the short metallic sound is part of the shout itself, and the English recordings came without it. v1.9n put it back under 186 clips, 81 of them in the second game's DLC, at Capcom's own level. In v1.9w 68 shouts got a better ending: 43 have the ringing end back, 44 end with a fade, and 19 of those have both. Of those I've only heard six in the game so far, the first jury's "Guilty!" calls in the second game's Episode 2.

### <a name="3-text-that-fits-the-box-and-a-font-that-behaves"></a>Text and fonts

The 3DS boxes are smaller than the ones Capcom's English was written for, so most of the work after the DLC was layout. Words were only changed where a line couldn't fit any other way.

- **Dialogue.** 1,438 pages got new line breaks with the right letter widths. In the second game 7,320 of the 7,358 pages that ran under the page arrow were cleared in v1.4 without changing a word, and 1,635 page breaks that Capcom's Japanese doesn't have were joined back together.
- **Court.** 202 cross-examination statements were laid out again for their narrower box, and 48 of them are slightly shorter. In v1.9w 226 witness pages and 62 jury pages keep the end of a long line when you look at someone else during an answer. The game moves the text to the right there to make room for the portrait.
- **Court Record.** 185 captions and 24 location descriptions are shorter than Capcom's, because the panel shrinks its letters when a caption is too long.
- **Centred lines and line ends.** v1.9w sets 35 centred pages again and moves the line break on 72 pages where the last word touched the page arrow.
- **Menus.** 42 menu strings in the second game used a decorative face that was hard to read. From v1.9w both games use more of Capcom's words, like "Investigate", "Converse", "Ship Protocols" and "Final Chapter".
- **The fonts.** 43 letter widths are corrected in the second game's dialogue font. The gaps after T, V, W and w are tighter, and H, E and F keep their crossbar when a caption is drawn small.

<a name="the-present-and-examine-question-v19n"></a>**The Present and Examine question.** The question on the lower screen is drawn in its own box, and the six longest ones were cut off partway through a word. They have new line breaks from v1.9n.

<a name="the-chapter-names-and-episode-headings-v19p"></a>**Chapter names and episode headings.** The chapter name is centred in the box that asks whether to start a chapter. From v1.9w both games show "Episode 1" and so on, with the title on the line below.

### <a name="4-capcoms-art-where-the-patch-had-redrawn-its-own"></a>Pictures

*Chronicles* has English versions of most textures with words on them, and those replaced the older fan-made ones wherever they fit:

- both title logos
- nine evidence cards, such as maps, pawn tickets and a contract, which now use the names the dialogue uses
- the big lettering of the shouts, and from v1.9w the verdicts and the court banners
- the first game's end card
- 15 more textures that no 3DS patch had used, with text on costumes, evidence and backgrounds

The rest had to be made for the 3DS:

- **Dance of Deduction.** 168 object labels are lettered again in a font of their own, and from v1.9w they and the note cards use Capcom's words. <a name="the-flying-words-second-pass-v19r"></a>The words that fly across the top screen line up from v1.9q, and from v1.9r the second game's keep the tails of g, y and p.
- <a name="the-two-redrawn-evidence-pictures-and-the-capital-h-v19p"></a>**Two evidence pictures,** the first game's Waiter's Business Card and Medical Report Card cover. *Chronicles* has no English version of either and the older fan ones disagreed with the dialogue, so v1.9p has new ones made with an image generator and finished by me. They aren't Capcom's artwork.
- **The first game's staff credits.** 44 of the 54 pictures are lettered again to follow Capcom's English credits, matched person by person.
- **Names in pictures.** Signatures, newspapers and handwritten pages that still had old fan names use the dialogue's names now, wherever I found one you can read.

<a name="picture-pass-2-v19m"></a>For v1.9m I looked at all 370 pictures the patch changed, one at a time beside the Japanese original. 64 had something wrong and were fixed.

### <a name="the-english-manual-v19o-pictures-retaken-in-v19q"></a>The manual

The manual you open from the HOME menu is English from v1.9o. [Issue #4](../../issues/4) asked for it. The text is Scarlet Study's fan translation, with names and terms changed to match the game. I retook the main screenshots in the patched game for v1.9q: 13 pictures in the first game's manual and 11 in the second's.

v1.9w brings both up to date with this patch: the second game's now covers its DLC and the backlog, and the part about deleting all saves is corrected in both. The logo, a few headings and some diagrams are still from the older fan manual.

It's stored in the update, next to the game's own files. A 3DS reads it from there, and both manuals have been opened on an original 3DS. Azahar reads it from the base game, which is why the [optional base patch](INSTALL.md#home-menu-banner) has it too.

### <a name="the-seven-wheel-suitcase-lock-v19r"></a>The seven-wheel lock

This one gives away a puzzle in the second game's Episode 5.

The suitcase lock in the cabin has six wheels in the Japanese 3DS game and seven in Capcom's English version, because the answer comes from a name that's one letter longer. The patch had Capcom's seven-digit clue on the six-wheel lock, so the code didn't fit. v1.9q changed the clue to six digits, which then disagreed with the name used everywhere else. v1.9r gives the lock its seventh wheel, and the clue and the tattoo are Capcom's again.

That took a change to the game's program: 68 bytes in 40 places, plus a camera file that shows a slightly wider view. The cursor is clipped a little by the frame on the first and last wheel.

v1.9q and v1.9r both show `ENG 1.0.32` on the title screen and their updates are the same size, 88,699,904 bytes, so only the hash or the lock itself tells them apart:

| Version | SHA-256 of the second game's update | Wheels |
|---|---|---:|
| v1.9q | `0e28c869969d1def939eb4b022cdb33fe775fc1f3e25875e129011effba6e631` | 6 |
| v1.9r | `84c6b79034118e3f17a4987df1c5bfc26bb5ffa7cbb17dfad43cf0e0ddca2e7e` | 7 |

Every version after v1.9r has the seven wheels. For the same fix in another language there's [LOCK_PATCH_NOTES.md](LOCK_PATCH_NOTES.md), and `TGAA2-SevenWheelLock-LayeredFS-v1.9r.zip` has it as [loose files](INSTALL.md#luma-folders-and-the-lock-add-on).

### The crash in Select Episode

In the second game, picking Episode 1's opening, answering No, going Back and then pressing an arrow or opening Episode 1 again crashed the game. It joins the episode number and title in a space of 64 bytes without checking the length, and the English titles needed 86 to 96. From v1.9w they need 49 to 59. The first game's titles always fitted.

In the emulator v1.9v crashed on this route five times out of five. Counting its test builds, v1.9w went through it at least fifteen times in each game there, and it's fine on my 3DS too.

## <a name="something-looks-wrong-is-it-known"></a>Still Japanese, or not quite right

If what you're seeing isn't here, tell me in [issue #1](../../issues/1). If it is here, I still don't mind hearing about it. Problems that were fixed in an earlier version are in the [longer list](BUILD_NOTES.md#known-problems-and-fixes), so check that you have the newest update first.

**Still in Japanese:**

- **54 story lines,** in both games. Capcom never recorded them in English.
- **Four courtroom shouts** in the second game, an "Objection!" and a "Hold it!" each from two minor characters, and **two "Take that!" shouts** in its DLC, for the same reason.
- **The second game's end credits,** all 75 cards, on purpose. The PC version lays them out differently and can't be ported, and a misspelled credit is worse than an untranslated one.
- **Brush-written name tags and production scribbles** on the Picture Book's sketches.

**Text that's still tight:**

- 13 one-word screams in the second game run under the page arrow. They do in the Japanese game too. One juror's line in the first game does as well.
- The arrow moves a little from side to side, so some other lines end right at it. Nothing is cut off.
- Four centred pages in the first game are tight against the edge of the box, and one scream touches it.
- The second game's Court Record captions haven't had the same pass as the first game's, so some may still be drawn small.

**Pictures and menus:**

- The small Testimony caption is still the older fan lettering.
- The manual's logo, a few headings and some diagrams are from the older fan manual.
- On one sketches page of the Picture Book, in issue 6, the tips of the pencil hair are clipped, because they share pixels with the Japanese writing.
- Issues No.9 to 12 of the DLC magazine are empty. They're Capcom's own slots, and removing them breaks the magazine. The "(Empty)" on their covers is mine.
- Four video captions are unclear, and none of the translated ones have been checked by somebody who speaks Japanese.
- A few unused pictures may still have old names in them.

**Looks wrong but isn't:** FBI shows the second game's DLC as 1.1.4 and its update as a 3.x version. The version field can't hold the real numbers, so go by the ones in the game.

What has and hasn't been tried on a console is in [TESTING.md](TESTING.md).

## How it works

**The update** replaces files inside the Japanese game without touching the game itself. Its program file is changed too. It starts from the English one it was built on, and my changes add the version number, the DLC screens, the seven-wheel lock and, from v1.9w, a change that should let Luma mod folders work over it.

**The two DLC files** for each game have the same content. The one named `EN-DLC` doesn't have Capcom's encryption on the files inside, which is what emulators without keys of their own need.

<a name="patch-files"></a>**The patch files** are for people who'd rather build from their own dump. Each of the two main `-xdelta.zip` files has three patches:

| Patch | Applies to | Makes |
|---|---|---|
| `-update.xdelta` | your decrypted game, `.cci` | the update, byte for byte the one on the release page |
| `-DLC.xdelta` | your decrypted DLC, `.cia` | the `EN-DLC` file, byte for byte |
| `-base.xdelta` | your decrypted game, `.cci` | the game with the English HOME banner and manual |

The PC decryptor writes a few random bytes into every dump, so the patches are built to ignore those. Everything else in the source has to match, which is why a dump decrypted in GodMode9 is refused. The first game's DLC patch is about 100 MB because the subtitled videos are new data. [The steps are in the install guide](INSTALL.md#patching-your-own-dump).

<a name="japanese-voice-edition"></a>**The Japanese-voice edition** is the same update and DLC with Capcom's Japanese audio put back, plus the Japanese timing of the first game's Episode 2 opening. I compared it file by file with the main release and with the Japanese originals. Its patch for the first game's base also keeps the Japanese HOME menu jingle.

**The tools** are in [`tools/`](tools/), with a [readme](tools/README.md) that says what each folder does. They read and rebuild Capcom's archives, fonts, sound and textures, measure text against the real boxes, put subtitles on the videos, build the manual and the patches, and drive the emulator for testing. 147 of the scripts import senyarom's modules. Most were written for one job and have only run on my PC, and no game data comes with them.

## <a name="5-what-was-sent-back-upstream"></a>Sent back upstream

Two bugs that other people had reported on senyarom's tracker are fixed here: [text running off the screen](https://github.com/senyarom/tgaa2-en-patch/issues/1) in the first game's Episode 4, and [blank names and invalid choices](https://github.com/senyarom/tgaa2-en-patch/issues/2) in the second game's DLC.

I sent three changes back: one that [reflows centred pages](https://github.com/senyarom/tgaa2-en-patch/pull/3), one that [stops letters running into each other](https://github.com/senyarom/tgaa2-en-patch/pull/4), and [shorter wording for 93 Court Record captions](https://github.com/senyarom/tgaa2-en-patch/pull/8).

I also reported three problems there: the [Picture Book and Theme buttons](https://github.com/senyarom/tgaa2-en-patch/issues/6), fixed here from v1.7; the [second game's Japanese credits](https://github.com/senyarom/tgaa2-en-patch/issues/5), still open in both; and [40 lines in the decorative face](https://github.com/senyarom/tgaa2-en-patch/issues/7) that run past their box, mostly fixed here from v1.9c.

## Which numbers you can reproduce

- **The files.** The sizes and hashes in the [README](README.md#files) and `HASHES_v1.9w.txt` can be checked with `Get-FileHash`. The patches make the same update and DLC from your own dump, byte for byte.
- **The text and audio counts** come from comparing this patch with the Japanese game, senyarom's release and *Chronicles*. You need all three and the scripts in [`tools/`](tools/) to repeat them, and some of the one-off scripts are lost.
- **What was seen or heard on a screen** can't be reproduced from files. [TESTING.md](TESTING.md) says what it was checked on.

<a name="release-by-release-in-full"></a>What each version changed is in the [release notes](RELEASE_NOTES.md#version-history), one line each, and in the [build notes](BUILD_NOTES.md#every-release-in-full) at full length. <a name="testing-status"></a>What's been tested is in [TESTING.md](TESTING.md).
