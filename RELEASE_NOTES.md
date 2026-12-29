# Release notes

This patch puts Capcom's English text, voices and much of the art from *The Great Ace Attorney Chronicles* into the two Japanese 3DS games, with the DLC in English too. It stands on Scarlet Study / Fan Translators International's earlier English builds.

## What this build fixes

- **A crash in the second game's chapter menu.** If you picked Episode 1's opening in Select Episode, answered No, went Back and pressed an arrow or opened Episode 1 again, the game crashed.
- **Words lost at the edge.** Looking at another witness or juror during an answer pushed the text aside, and long lines lost their last word. Four pages in the first game had a third line cut in half.
- **Text touching its frame.** Some centred lines, chapter names, Dance of Deduction titles and line ends ran into the frame, a photo or the page arrow. They're laid out again, and a few place names on cards are shorter.
- **The DLC videos.** All eleven of the first game's bonus videos are redone: no Japanese behind the English, and the right names and speakers. AI compared the captions with the Japanese speech, and the ones it judged wrong are corrected. Four stayed unclear, and nobody who speaks Japanese has checked them.
- **Capcom's lettering and menu words.** The verdicts and big court banners are Capcom's own, the Dance of Deduction cards use Capcom's words, and so do more of the menus, like "Investigate" and "Converse".
- **The Picture Book and the playable sample.** Capcom's own commentary is on all but one page, with a few words cut to fit, and the drawings are repaired on 27 pages that earlier versions had damaged. The sample uses Capcom's Episode 1 text on 196 of its 206 pages.
- **Clues, names and pictures.** Several evidence pictures match the dialogue now, and the signatures, newspapers and handwritten pages I found with old fan names use the dialogue's names.
- **Smaller things.** A juror's missing opening line in the first game is back, key words in the DLC have their colour again, both manuals are corrected, and many English shouts get their ringing end back. I've only heard six of those in play so far.

Install the update and the DLC again for each game you play, and the banner patch if you use it. The [README](README.md#updating-from-an-older-version) has the steps.

## Version history

- v1.9w: chapter menu crash fixed in the second game; long answers keep their last word; many lines and titles moved off their frames; DLC videos redone; Capcom's verdicts, court banners, menu words and Picture Book commentary; clue, name and manual corrections.
- v1.9v: a few Court Record report pages lost their last line at the bottom of the screen; they fit now.
- v1.9u: first-game conversation pages with three lines in a box for two now run as two pages.
- v1.9t: five first-game questions that ask you to tap a picture show the whole question again.
- v1.9s: the optional base patch also puts the English manual into the base game, for Azahar.
- v1.9r: a second-game puzzle and its clues match Capcom's English version; flying words keep the tails of g, y and p.
- v1.9q: flying words line up; the letters e, t, i, j and l restored; manual screenshots retaken.
- v1.9p: two first-game evidence pictures redrawn; capital H, E and F keep their crossbar; chapter names centred.
- v1.9o: an English manual.
- v1.9n: Present and Examine questions fit; the "shing" is back under English shouts.
- v1.9m: Van Zieks's "Objection!" bubble whole; first-game Dance labels keep their g, p and y tails; staff credits.
- v1.9l: Move list names whole; juror boxes and autopsy pages fit; "Invalid Message" gone; pictures redone.
- v1.9k: stray spaces and typos removed.
- v1.9j: a thought over two pages no longer moves the speaker's mouth.
- v1.9i: no extra space after a lowercase w in the second game.
- v1.9h: centred pages keep their centring; a DLC headline types at the right speed.
- v1.9g: a split page keeps its colour, red highlight and typing speed.
- v1.9f: location cards and second-game documents laid out again; tighter letter gaps.
- v1.9e: long speech-bubble lines no longer cut off.
- v1.9d: English on the Dance of Deduction note cards.
- v1.9c: DLC letters redone; bigger Picture Book commentary; clean DLC icons; "Extras" title card.
- v1.9b: broken t and e on DLC headings fixed; real version numbers on the second game.
- v1.9a: the first game's Episode 2 opening narration reads straight through.
- v1.9: cutscene grain, crowd sounds and voice click fixed; full-quality voices; more story lines in English.
- v1.8b: the cutscene crackle fixed.
- v1.8a: no game change; the xdelta patches also work on cartridge dumps.
- v1.8: blurred DLC art book pages fixed.
- v1.7: first-game DLC art book, themes and editor's notes in English; DLC icons redrawn.
- v1.6: Capcom's own shout graphics and more textures; the second game's logo.
- v1.5: voice-line click covered with silence; the second-game patch outranks Capcom's update.
- v1.4: first DLC playthrough on a 3DS; second-game dialogue mostly clear of the page arrow; more English voices; HOME icon.
- v1.3: cross-examination fix carried to the second game and DLC; long evidence pop-ups shortened.
- v1.2: first-game cross-examination statements fit the box; typos fixed.
- v1.1: Capcom's real logos, evidence card names, deduction plates and ending card; real version numbers.
- v1.0: first public release, with English DLC voice clips, subtitled commentary videos and the DLC's playable sample, which I worked through line by line with help from Gemini and Claude.

## What has been tested

v1.9w runs on an original 3DS, and a 15 step check of both games went through there. In the Azahar emulator, every part listed in Select Episode opens. Nobody has played either main game all the way through on a console yet. [TESTING.md](TESTING.md) has the rest.

## Known problems

- Some shouts and story lines are still spoken in Japanese because Capcom never recorded English for them.
- The second game's end credits are Japanese on purpose.
- 13 one-word screams in the second game and one juror's line in the first still run under the page arrow, and one scream in the first game touches its box.
- The small Testimony caption, and the manual's logo, a few headings and some diagrams, are still from the older fan translations.
- The first game's DLC magazine has empty issues, No.9 to 12, and its Picture Book keeps some Japanese name tags and scribbles.

## Files

Which file to take, with sizes and hashes, is in the [README](README.md#files). Everything on the release page is new in v1.9w except the optional `TGAA2-SevenWheelLock-LayeredFS-v1.9r.zip`.

## Credits

The text, voices and art are Capcom's, from *Chronicles*, apart from some DLC text and two evidence pictures. Scarlet Study / Fan Translators International made the first playable English 3DS builds, which sit underneath this patch, and the English manual. senyarom made the script port and the DLC story text this patch started from. The [README](README.md#credits) has the full credits and says what was made with AI help.

*The Great Ace Attorney* and *Chronicles* are © Capcom.
