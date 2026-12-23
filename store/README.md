# Microsoft Store package

The Store version is the same app as the GitHub `.exe`, packed as MSIX. Microsoft
signs it after certification, so the package built here is unsigned.

It uses unpacked app files instead of the single `.exe`, because the single `.exe`
unpacks itself into a temporary folder at every start.

## Build

1. In Partner Center, open the app, then **Product management > Product identity**.
2. Copy the three values into `store\identity.json`, exactly as shown there.
   `DisplayName` must match the reserved app name.
3. Run:

```powershell
powershell -ExecutionPolicy Bypass -File .\store\build_msix.ps1
```

The package is written to `dist\store\`. The script uses an installed Windows SDK, or
downloads Microsoft's build tools into `build\store\sdk`.

For each update, raise `Version` in `identity.json`. The last number must stay 0.

## Test before uploading

`-TestIdentity` builds a trial package that needs no Partner Center values. With
Developer Mode on, install it by registering the unpacked folder:

```powershell
Add-AppxPackage -Register .\build\store\layout\AppxManifest.xml
```

The trial app runs from `build\store\layout`, so keep that folder while it is
installed. To remove the app:

```powershell
Get-AppxPackage AISubtitleGenerator.LocalTest | Remove-AppxPackage
```

Then check: a model download, one MP3, one MP4, saved terminology after a restart,
and uninstall.

## Where the packaged app keeps files

- Saved terminology: Windows keeps new `%APPDATA%` files private to the package and
  removes them on uninstall.
- Whisper models: `%USERPROFILE%\.cache\whisper`, shared with the GitHub version. They
  stay after uninstall.
- Subtitles: next to the selected media file.
