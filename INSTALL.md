# Install guide

The short version is in the [README](README.md#installation). This page covers the details, the optional parts and more fixes. TGAA1 is the first game, *Adventures*, and TGAA2 is the second, *Resolve*. The sizes and hashes of every download are in the [README](README.md#files).

- [Installing](#installing)
- [Emulators](#emulators)
- [The HOME menu manual](#the-home-menu-manual)
- [HOME menu banner](#home-menu-banner)
- [Getting the right dump](#getting-the-right-dump)
- [Patching your own dump](#patching-your-own-dump)
- [Japanese voices](#japanese-voices)
- [Luma folders and the lock add-on](#luma-folders-and-the-lock-add-on)
- [More fixes](#more-fixes)

## Installing

The order matters:

1. **The Japanese base game.** You supply it. If you want the English [HOME menu banner](#home-menu-banner), install that version of it over the Japanese one now.
2. **The update,** `TGAA1-base-3.4.7.cia` or `TGAA2-base-1.0.34.cia`. This is the patch. The English manual is inside it.
3. **The DLC,** `TGAA1-DLC-1.0.24.cia` or `TGAA2-DLC-1.0.20.cia`. In an emulator, or if you made your own files with the patches, it's the `EN-DLC` file instead. The DLC is optional: both games start and load a save without it.

On a 3DS, use FBI. Put the new files over the old ones; there's nothing to delete first. For an emulator, see [Emulators](#emulators). Your saves belong to the base game, so they stay, but back them up anyway.

Both title screens should show Capcom's own *Adventures* and *Resolve* logos, with the version number at the top right. In the first game there's a second check: the first statement of the opening cross-examination should be on two lines. If there are three and the third is cut off, the update didn't install.

FBI shows other numbers for the second game, and that isn't a fault. Its update is a 3.x version to the console, so that it outranks Capcom's own 1.3.0, and its DLC shows as 1.1.4. Go by the numbers in the game.

If your console offers you Capcom's Japanese update, decline it. The offer should stop once this patch is installed. If you accepted it at some point, delete the update title (`0004000E0014AD00` for the first game, `0004000E001AE200` for the second) in Data Management and install this one again.

## Emulators

In Azahar, use File, Install CIA for the update and then the DLC, with the Japanese game already installed. If an older version of this patch or another English patch is installed, remove that update first: right-click the game in the list and choose Uninstall, then Update. Don't choose Application or Everything, because those remove the game.

Take `TGAA1-EN-DLC-v1.9w.cia` or `TGAA2-EN-DLC-v1.9w.cia` for the DLC. It's the same DLC, version and size as the other one, without Capcom's encryption on the files inside. With the encrypted one, an emulator that has no keys of its own shows a padlock, goes back to the title or refuses to install it.

I test on the desktop version of Azahar. The Android one should work the same way, but I haven't tried it.

## The HOME menu manual

On a 3DS, highlight the game on the HOME menu and tap Manual. The English one comes with the update.

Azahar reads the manual from the base game instead, so you'll still see the Japanese one there. If you want it in English, install the [patched base game](#home-menu-banner).

### The manual says the SD card was removed

On my 3DS the second game's manual stopped with "The SD card was removed" after I had installed v1.9w with Custom Install over an older version. The card and the file were both fine. Installing the same update again with FBI fixed it, so do that if you see it.

The likely cause is a leftover ticket, the small file that tells the console which parts of a title it may open. Updates before v1.9o had no manual, Custom Install kept the old ticket, and the console then refused the manual. FBI replaces it. [My Custom Install fork](https://github.com/Akoi89/custom-install) has `custom-install-finalize` 1.8 from v2.1-fork5, which adds a new ticket, and that worked on the same 3DS too. Older versions of it don't.

## HOME menu banner

This is an optional patch for the base game itself. It gives you the English banner and title on the HOME menu, and it puts the English manual where Azahar looks for it. The game's code and data aren't touched.

| | First game | Second game |
|---|---|---|
| The patch on its own | `TGAA1-Base-enbanner.xdelta` | `TGAA2-Base-enbanner.xdelta` |
| The same patch in the xdelta zip | `TGAA1-v1.9w-base.xdelta` | `TGAA2-v1.9w-base.xdelta` |

It needs a dump of the **installed** game and won't take a converted cartridge image.

1. [Dump and decrypt your base game](#getting-the-right-dump).
2. Put the `-decrypted.cci` in a folder with the files from `TGAA1-3DS-English-v1.9w-xdelta.zip` or `TGAA2-3DS-English-v1.9w-xdelta.zip`, open PowerShell there and run the line for your game, with your own file name in the quotes:

   ```powershell
   .\xdelta3.exe -d -s "<your game>-decrypted.cci" TGAA1-v1.9w-base.xdelta TGAA1-EN-base-v1.9w.cci
   ```

   ```powershell
   .\xdelta3.exe -d -s "<your game>-decrypted.cci" TGAA2-v1.9w-base.xdelta TGAA2-EN-base-v1.9w.cci
   ```

3. Check the result against the [table below](#what-you-should-get).
4. Copy the new `.cci` to your SD card. In GodMode9, open it, then choose NCSD image options, Build CIA from file.
5. Install that CIA over the Japanese base game. The update and DLC on top stay as they are.

If the HOME menu still shows the Japanese name, reboot. The menu keeps old icons for a while.

I tried the banner steps on a New 3DS from a clean install. The English manual inside the patched base has only been checked in Azahar.

## Getting the right dump

You only need this if you're patching something yourself: the banner, the xdelta zips or the Japanese voices. The patches are strict, and a file of the right size isn't necessarily the right file.

- In GodMode9, dump each title to CIA **with no decrypt and no trim**. Where it offers both, that's Build CIA (legit). Build CIA (standard) decrypts while it builds.
- GodMode9's own decrypt gives you a file of the right size with different bytes in it. Running the PC decryptor on it afterwards doesn't fix it.
- It has to be the plain Japanese release. A copy that already has a fan translation on it is refused.
- The Japanese DLC was a free eShop download. If it's on your console, GodMode9 dumps it too.

Then copy the dumps to your PC and run Batch CIA 3DS Decryptor on them. The game comes out as `<name>-decrypted.cci` and the DLC as `<name> (DLC)-decrypted.cia`. Those are the files the patches apply to.

| Decrypted file | Title ID | Size |
|---|---|---:|
| First game, `.cci` | `000400000014AD00` | 689,790,976 |
| First game's DLC, `.cia` | `0004008C0014AD00` | 335,531,008 |
| Second game, `.cci` | `00040000001AE200` | 844,902,400 |
| Second game's DLC, `.cia` | `0004008C001AE200` | 39,676,288 |

Your files won't have the same hash as mine, and that's fine. The decryptor writes a few random bytes into every file, and the patches ignore those. Everything else has to match.

**If you own the cartridge,** you can dump the card to `.3ds` instead, convert it in GodMode9 (NCSD image options, Build CIA from file) and decrypt that CIA on the PC the same way. The update patch has taken files made like that since v1.8a. The banner patch doesn't, and the DLC isn't on the cartridge, so dump that from the console.

## Patching your own dump

The ready-made update and `EN-DLC` files on the release page are the same thing, so you can skip this. If you'd rather make them yourself, get `TGAA1-3DS-English-v1.9w-xdelta.zip` or `TGAA2-3DS-English-v1.9w-xdelta.zip`. The patches, `xdelta3.exe` and a readme are inside.

Unzip it, put your decrypted game in the same folder (and your decrypted DLC, if you want it), open PowerShell there and run these with your own file names in the quotes.

First game:

```powershell
.\xdelta3.exe -d -s "<your game>-decrypted.cci" TGAA1-v1.9w-update.xdelta TGAA1-base-3.4.7.cia
```

```powershell
.\xdelta3.exe -d -s "<your DLC> (DLC)-decrypted.cia" TGAA1-v1.9w-DLC.xdelta TGAA1-EN-DLC-v1.9w.cia
```

Second game:

```powershell
.\xdelta3.exe -d -s "<your game>-decrypted.cci" TGAA2-v1.9w-update.xdelta TGAA2-base-1.0.34.cia
```

```powershell
.\xdelta3.exe -d -s "<your DLC> (DLC)-decrypted.cia" TGAA2-v1.9w-DLC.xdelta TGAA2-EN-DLC-v1.9w.cia
```

### What you should get

These have to match exactly. To see a file's hash, run `Get-FileHash` on it in PowerShell. If one is wrong, don't install it.

| File | Size | SHA-256 |
|---|---:|---|
| `TGAA1-base-3.4.7.cia` | 186,389,504 | `9085a4b012471051e2030c3b2c14df84fd0f5ec93e3f10adef1eac5ccf9b8c45` |
| `TGAA1-EN-DLC-v1.9w.cia` | 326,695,936 | `5499d998a145e9ad89b3fcbb3b099c079426e14aa8943cfa19140e4c6589d5bc` |
| `TGAA1-EN-base-v1.9w.cci` | 689,762,304 | `b7e714aab4c820ed5f8fd3729cd4db61e9d23832b7a5c4b221749fd9ff1b4258` |
| `TGAA2-base-1.0.34.cia` | 94,409,728 | `3db801eb9efdf78b1c691d84ac1ee99db737a9f53dff78b17dd8d816226a8a25` |
| `TGAA2-EN-DLC-v1.9w.cia` | 40,274,304 | `a88a03d2bca74439bcceae921c151db70e87c6afb86726365dd72527ac4f4922` |
| `TGAA2-EN-base-v1.9w.cci` | 845,520,896 | `134851045b965115c996eac4fe97cd03c4a7614a05285679755525bd1626e762` |

The first game's DLC patch is about 100 MB because the subtitled videos are new data. The others are much smaller, since most of what they make is already in your dump. Then [install](#installing) the results.

## Japanese voices

This edition has the same English text and graphics with Capcom's Japanese audio: the shouts, story lines, narration, cutscenes, crowd sounds and the DLC's voice clips. The DLC's commentary videos are in Japanese with English subtitles in both editions. The one difference in the text is that the first game's Episode 2 opening keeps the page timing of the Japanese recording.

It has the same version numbers as the main one, so install one or the other. Its files are the same for a 3DS and an emulator. Whichever you install last is the one that runs. It hasn't been run on a console yet.

1. [Dump and decrypt](#getting-the-right-dump) your game, and the DLC if you want it.
2. Get `TGAA1-3DS-English-JPvoice-v1.9w-xdelta.zip` or `TGAA2-3DS-English-JPvoice-v1.9w-xdelta.zip` and unzip it into a folder with your decrypted files.
3. Open PowerShell there and run the update line for your game, and the DLC line only if you're making the DLC.

   First game:

   ```powershell
   .\xdelta3.exe -d -s "<your game>-decrypted.cci" TGAA1-v1.9w-jpvoice-update.xdelta TGAA1-base-3.4.7-jpvoice.cia
   ```

   ```powershell
   .\xdelta3.exe -d -s "<your DLC> (DLC)-decrypted.cia" TGAA1-v1.9w-jpvoice-DLC.xdelta TGAA1-DLC-1.0.24-jpvoice.cia
   ```

   Second game:

   ```powershell
   .\xdelta3.exe -d -s "<your game>-decrypted.cci" TGAA2-v1.9w-jpvoice-update.xdelta TGAA2-base-1.0.34-jpvoice.cia
   ```

   ```powershell
   .\xdelta3.exe -d -s "<your DLC> (DLC)-decrypted.cia" TGAA2-v1.9w-jpvoice-DLC.xdelta TGAA2-DLC-1.0.20-jpvoice.cia
   ```

4. Check the results, then [install](#installing) them, the update first and then the DLC.

| File | Size | SHA-256 |
|---|---:|---|
| `TGAA1-base-3.4.7-jpvoice.cia` | 161,711,104 | `fa5525006ab77739acd2690fa8a189856153a8499a602ceb02ea305cdaab3505` |
| `TGAA1-DLC-1.0.24-jpvoice.cia` | 326,204,416 | `1a54d9f941d02202ef54259d4fbfba1385d2635b38ab3a9cf0e32161a942e30a` |
| `TGAA1-EN-base-v1.9w-jpvoice.cci` | 689,762,304 | `d95d5d38d2d58d648b05f239045cd1e066c0733a6f30a86d18568a2e99494860` |
| `TGAA2-base-1.0.34-jpvoice.cia` | 74,281,984 | `b2743d52aa54ff3db485b488fcb686ea436ae97015c524b71f7a558dd85d7fb4` |
| `TGAA2-DLC-1.0.20-jpvoice.cia` | 40,323,456 | `aa16d729b26f06b108784960f3c0b0576cbc658d2fdb882db015622675d02c09` |

These zips have an optional [banner patch](#home-menu-banner) too. For the first game, use this line instead, because its patch keeps the Japanese HOME menu jingle:

```powershell
.\xdelta3.exe -d -s "<your game>-decrypted.cci" TGAA1-v1.9w-jpvoice-base.xdelta TGAA1-EN-base-v1.9w-jpvoice.cci
```

The second game's banner patch is the same one as in the main edition.

To go back to the English voices, install the main edition's update and DLC over these.

## Luma folders and the lock add-on

These are for people building on the patch. Neither is needed to play.

**Luma mod folders.** From v1.9w, Luma mod folders for these games should work over my updates. I've only tested that by simulation, not on a console. Over v1.9v and older I expect Luma to apply a mod's `code.ips` and skip the files in its `romfs` folder.

**The lock add-on.** `TGAA2-SevenWheelLock-LayeredFS-v1.9r.zip` has one puzzle fix for the second game as loose files, for someone on Azahar who wants only that, or for someone making a patch in another language. On a 3DS, don't put it over an English update; install the newest update instead. The updates have had it built in since v1.9r, so it adds nothing there. I've only tried it in Azahar. Its readme says which versions it fits, and [LOCK_PATCH_NOTES.md](LOCK_PATCH_NOTES.md) has the porting notes. Both give away a puzzle from late in the second game.

## More fixes

- **"target window checksum mismatch":** the source isn't the file the patch was made from. Usually GodMode9 decrypted or trimmed the dump, or it already had a translation on it. [Dump it again](#getting-the-right-dump) and decrypt it on the PC.
- **The banner patch is refused but the update patch works:** your dump probably comes from a cartridge. The banner patch only takes a dump of an installed game.
- **The title screen shows an older number:** an older update is still installed and outranks this one. Delete the update, not the game, and install again. The update's title ID is under [Installing](#installing), and [Emulators](#emulators) has the steps for Azahar.
- **The number is right but the DLC menu shows an older one:** the DLC is a separate file. Install that too.
- **The second game reads `ENG 1.0.32`:** v1.9q to v1.9u all show that number. Install the newest update and it won't matter. [How to tell v1.9q and v1.9r apart](DETAILS.md#the-seven-wheel-suitcase-lock-v19r) is in the details, with a spoiler.
- **A corrupted save prompt in the second game:** decline it, because confirming wipes the slots. The game shows it when it finds data it doesn't expect.
- **The HOME menu still shows the Japanese name after the banner patch:** reboot the console.
- **The manual is still Japanese:** in Azahar, see [The HOME menu manual](#the-home-menu-manual). On a 3DS, check that the update is installed.
- **`.\xdelta3.exe` isn't recognized:** PowerShell isn't open in the folder with the files.

If none of these help, post in [issue #1](https://github.com/Akoi89/tgaa-3ds-english-patch/issues/1) with the file you installed, how you installed it, the device and what the screen said.
