# Bastion Shift

*No wall lasts forever.*

Bastion Shift is a siege simulator for Windows where the castle stays in play when it changes hands. Guild wars, bots, a living fief and troop command, all on the same clock.

This repository hosts the official Windows downloads. The game is in early development, so builds change quickly. News and screenshots live at [bastionshift.com](https://bastionshift.com).

## Download

1. Open the [latest release](../../releases/latest).
2. Download `BastionShift.zip` (smaller) or `BastionShift.exe`.
3. If you downloaded the zip, extract it, then run `BastionShift.exe`.

There is no installer. Nothing else needs to be set up.

## Verify your download

Every file has a matching `.sha256` file next to it (`BastionShift.zip.sha256`, `BastionShift.exe.sha256`). Each one holds the expected SHA-256 hash, followed by the file name.

To check a download in PowerShell, run this from the folder where you saved the files:

```powershell
(Get-FileHash .\BastionShift.zip -Algorithm SHA256).Hash.ToLower()
Get-Content .\BastionShift.zip.sha256
```

The hash printed by the first command must match the hash at the start of the line printed by the second. If it does not, delete the file and download it again. Use `BastionShift.exe` instead of `BastionShift.zip` in both commands if that is the file you downloaded.

## Update

From the title screen, choose **Check for updates**. The game looks up the latest release, downloads it, verifies its SHA-256 hash and restarts on the new version.

You can also update by hand: download the latest release and replace your `BastionShift.exe` with the new one.

## Requirements

Windows, 64-bit. Developed and tested on Windows 11.
