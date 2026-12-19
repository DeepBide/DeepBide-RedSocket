# DeepBide-RedSocket 0.5.3

Stable TCP client for Cyberpunk 2077 2.51, Windows x64. Tested on GOG, executable 3.0.88.65183.
For Cyberpunk 2.5 keep [0.5.2 and its dependencies](https://github.com/DeepBide/DeepBide-RedSocket/releases/tag/v0.5.2).

## Requirements

Install the upstream releases separately. Keep the Microsoft Visual C++ v14 x64 runtime available.

- [Cyber Engine Tweaks 1.39.2](https://github.com/maximegmd/CyberEngineTweaks/releases/tag/v1.39.2)
- [RED4ext 1.32.1](https://github.com/wopss/RED4ext/releases/tag/v1.32.1)
- [redscript 0.5.32](https://github.com/jac3km4/redscript/releases/tag/v0.5.32)

See release-manifest.json for the exact archive hashes. Dependencies are not bundled.
Rebuilt against the SDK revision used by CET 1.39.2. The TCP implementation,
CET wrapper and redscript bridge remain unchanged. The CET API identifier remains 0.5.2-rc.3.

## Install and verify

1. Close the game and launcher. Back up your existing plugin, bridges and configuration.
2. Download DeepBide-RedSocket-0.5.3-mod.zip and compare its SHA-256 with SHA256SUMS.txt.
   Extract it into an empty folder. Verify the four runtime paths against the bundled release-manifest.json.
3. Copy only the files below, preserving their paths relative to your game folder.
   Keep the manifest, notices and documentation with your archive. Avoid duplicate transport versions.

- `bin/x64/plugins/cyber_engine_tweaks/mods/RedSocket/RedSocket.lua`
- `bin/x64/plugins/cyber_engine_tweaks/mods/RedSocket/init.lua`
- `r6/scripts/RedSocket.reds`
- `red4ext/plugins/RedSocket/RedSocket.dll`

4. On launch, check RED4ext registration and the RedSocket log. The numeric plugin version is
   0.5.3 and the build logs 0.5.3-rc.2. The wrapper token alone cannot identify the installed DLL.
   Use [the Lua example](README.md) with a trusted local server. RedSocket does not start a server.
5. For rollback, close the game, remove only these four files and restore the matching previous
   plugin, bridges, dependencies and configuration from backup. Never forcibly unload the plugin.

## What was checked

On 19 December 2026 the same DLL and three bridge files were used in two attended sessions.
The plugin registered, carried loopback traffic, completed terminal cleanup and unloaded on normal exit.
Connection attempts can fail before the receiver settles. The first run had repeated reconnects.
The second sustained a connection through gameplay after an initial timeout. One receiver shutdown
diagnostic remained incomplete, independently of the plugin's own cleanup record.
Clients must handle reconnects, expiry and missed acknowledgements. These checks cover neither
lossless delivery, hot unload, long-duration performance nor other platforms or game builds.

The source ZIP contains the project, tests and notices. See BUILD.md for toolchain and dependency pins.
Only the mod ZIP contains the DLL. The legacy red.config.json is not an installer.
