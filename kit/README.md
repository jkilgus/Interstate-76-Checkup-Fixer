# Community kit

The zip players download: `INSTALL.bat`, the installer (`install.ps1`, Windows PowerShell 5.1,
nothing to install), a read-me, and `patches/`. No game files.

`python3 tools/make_community_kit.py <stock I76Nitro folder> <out.zip> [folder with built files]` builds it: it makes
the tested files from the stock ones with the scripts in `tools/`, checks them against the
SHA-256 of the files that were play-tested, and writes each as a patch in `patches/` ("copy
these ranges of your own file, put these new bytes in between"). Without nasm, give it a folder that already has
the built files: it uses the ones whose SHA-256 matches. The zip also takes the five
current launchers and `i76-settings.ini` from `launchers/`, the wrapper settings from
`configs/`, `tools/i76-tune.ps1` and the controller app's source from `controller-setup/`.

The installer copies the player's game folder, replays the patches on their own files,
checks every result, fetches dgVoodoo2 2.87.8 and cnc-ddraw 7.1.0.0 from their authors'
GitHub releases (pinned by SHA-256, or taken from zips placed next to `INSTALL.bat`), sizes
the dgVoodoo picture for the screen, compiles the controller app with the C# compiler that
ships in Windows, and offers the per-user A3D sound registration.
