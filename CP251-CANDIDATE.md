# DeepBide-RedSocket 0.5.3-rc.1 — Cyberpunk 2077 2.51

Experimental prerelease, Windows x64. Tested in one ordinary GOG gameplay session on 12 December 2026: native registration, TCP transport (2,030 accepted telemetry observations and 28 inventory acknowledgements), normal shutdown, plugin unload and terminal cleanup. Two connection warnings occurred on other sockets while a second local receiver was absent; exact attribution was not recorded. No broad compatibility, performance or endurance certification.

## Exact tested requirements

- Cyberpunk 2077 2.51 (file version 3.0.88.65183).
- [CET 1.39.0](https://github.com/maximegmd/CyberEngineTweaks/releases/tag/v1.39.0).
- [RED4ext development build f4e4ea7](https://github.com/wopss/RED4ext/actions/runs/48359835859/artifacts/16313015534) from the official repository. GitHub sign-in may be required; artifacts expire. Not a stable release. Do not use RED4ext 1.31.1 stable for this pairing.
- [redscript 0.5.32](https://github.com/jac3km4/redscript/releases/tag/v0.5.32), compatible Microsoft Visual C++ x64 runtime.

Install dependencies separately. Verify their hashes against the manifest. Close the game and launcher, back up your existing mod files/configuration, and extract the installable ZIP into a temporary directory. Copy its bin/, r6/ and red4ext/ runtime files into the game root. Never run two RedSocket variants together. To uninstall, close the game and remove only the four runtime files listed in the manifest, preserving other mods and restoring your own backups as needed. Do not restore an older game executable or base script cache over 2.51.

Original transport and bridge source unchanged from 0.5.2. Native SDK updated to the exact CET 1.39.0 submodule commit 6eea4418c3635524258d856b11399110359c1105. The CET wrapper API token remains 0.5.2-rc.3, not the native DLL version. See BUILD.md and THIRD_PARTY.md. Keep 0.5.2 for Cyberpunk 2.5. No third-party loader or game data is bundled.
