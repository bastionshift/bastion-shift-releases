# Bastion Shift

*No wall lasts forever.*

Bastion Shift is a siege simulator for Windows where the castle stays in play when it changes hands. Guild wars, bots, a living fief and troop command, all on the same clock.

This repository hosts the official Windows files. The game is in early development, so builds change quickly. News and screenshots live at [bastionshift.com](https://bastionshift.com).

## Download

Get the launcher from [bastionshift.com/online](https://bastionshift.com/online). It downloads the current version of the game, checks it and keeps it up to date.

Please do not download the game files from the releases page by hand. The launcher needs them there, but they are not meant to be opened on their own, and older versions are no longer supported.

## Verify the launcher

Each launcher file has a matching `.sha256` file. To check your download in PowerShell, run this from the folder where you saved it, with the name of your file:

```powershell
(Get-FileHash .\BastionShift-1.5.0-online-setup.exe -Algorithm SHA256).Hash.ToLower()
```

The result must match the hash in the `.sha256` file of the same [launcher release](../../releases). If it does not, delete the file and download it again.

## Requirements

Windows, 64-bit. Developed and tested on Windows 11.

## Rights

© 2026 Bastion Shift. All rights reserved. Hosting the files here does not give permission to copy, redistribute or modify them. The rules for the test version, and how rights holders can contact us, are at [bastionshift.com/terms](https://bastionshift.com/terms).

The game uses the Godot Engine and other third-party components, each under its own license.
