# Testing

What has been checked on v1.9w and what hasn't. Install steps are in the [README](README.md).

## Finished

- **v1.9w on an original 3DS,** 28 and 29 December 2026, with Luma3DS. Both updates and both DLCs were installed over v1.9v, and a 15 step check passed:
  - First game: it starts and shows ENG 3.4.7, and the chapter menu route that crashed the second game is fine. I watched the Episode 3 opening with its eight voiced captions, started a scene each from Episodes 4 and 5, opened the Court Record, and played one DLC video to the end. The DLC cover shows DLC 1.0.24.
  - Second game: it starts and shows ENG 1.0.34, and the crash is gone. I watched the jury give its first six calls in Episode 2, started a testimony with three witnesses in Episode 3, and opened the Court Record. The DLC list shows DLC 1.0.20.
  - Saves copied over from the emulator with Checkpoint work, and both manuals open from the HOME menu. The second game's manual first said "The SD card was removed", and installing the update again with FBI fixed that. [What happened there](INSTALL.md#the-manual-says-the-sd-card-was-removed).
- **v1.9w on the Azahar emulator:** both games start and load an old save, with and without the DLC. I opened all 129 parts listed in Select Episode, 47 in the first game and 82 in the second, and saw how each begins. None crashed. Counting the test builds, the crash route went through at least fifteen times in each game.
- **Test builds of v1.9w, also in Azahar:** the verdicts and court banners, the 64 Picture Book pages of issues 1 to 8 (there are 66 in all), both credits films to the end, eight of the eleven DLC videos from start to finish and about 38 seconds of the other three, and five pages of each manual. I reached many of the scenes by jumping to them.
- **The Japanese-voice edition in Azahar:** both games start and load an old save. I recorded one opening in each, and the narration is Japanese.
- **Earlier versions on consoles:** a tester played both of the second game's DLC stories from start to finish on an original 3DS, on v1.2 and again on v1.4. Several versions have been installed and started on a New 3DS XL and an original 3DS, and players' photos from both main games started many of the text fixes.
- **The files:** the finished files were taken apart again and compared with v1.9v, and only the planned parts differ. Every patch was applied and gives the released file.

## Not finished

- Nobody has played either main game all the way through on a console, with this version or an earlier one. The later chapters of both are the least tested.
- 32 of the first game's shouts (its jury verdicts and pressing voices) have never been heard by anyone in any version.
- Apart from the first six jury calls in the second game's Episode 2, the new endings on 68 English shouts haven't been heard in play. That includes the jurors' "Not guilty" calls.
- 49 of the 72 pages where a line was moved off the page arrow, and two corrected names, have only been checked in the files.
- The other ten DLC videos and most of the Picture Book haven't been looked at on a console in this version.
- The Japanese-voice edition hasn't been run on a console.
- The English manual inside the patched base game has only been checked in Azahar, and Luma mod folders over my updates only by simulation.

## Reports

If anything looks or sounds wrong, tell me in [issue #1](https://github.com/Akoi89/tgaa-3ds-english-patch/issues/1) or open a new one. The game, episode and chapter are enough. A photo helps more than a description. You don't need to check whether I know already, since a second report does no harm.

These are the most useful ones:

- a voice that's silent, cut off, or still Japanese, especially a jury verdict or a shout while you press a witness in the first game
- text that runs out of its box, or a line that's missing
- anything that crashes or doesn't load

What's still Japanese, or known to look a little off, is listed in [DETAILS.md](DETAILS.md#still-japanese-or-not-quite-right). The measurements behind each version are in [BUILD_NOTES.md](BUILD_NOTES.md#testing-record).
