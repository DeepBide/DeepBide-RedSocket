# DeepBide-RedSocket changelog

## 0.5.3 - 2026-12-19

- Support Cyberpunk 2077 2.51 with official RED4ext 1.32.1, CET 1.39.2 and redscript 0.5.32.
- Ship the tested 0.5.3-rc.2 DLL and unchanged CET and redscript bridges. No API change.
- Verify local transport and normal exit in two attended sessions. See [release notes](RELEASE.md).

## 0.5.3-rc.2 - 2026-12-19 (build)

- Rebuild using the CET 1.39.2 SDK revision. Offline tests only. See CP251-CANDIDATE.md.

## 0.5.3-rc.1 — 2026-12-12 (experimental prerelease)

- Update the native SDK and executable compatibility to Cyberpunk 2.51; retain transport and bridges.
- Scoped native gameplay transport and ordinary shutdown verified with CET 1.39.0 and RED4ext f4e4ea7.
- Keep the 2.5 stable release available. See CP251-CANDIDATE.md for exact dependencies and limits.

## 0.5.2 — 2026-11-26 (stable)

- Stable distribution with byte-identical RC3 binary, bridges and build inputs.
- Attended gameplay, controlled reconnect, reload and ordinary shutdown validated with Telemetry 1.0.0.
- Retains 0.5.2-rc.3 runtime token for exact compatibility. See RELEASE.md for scope and limits.

## 0.5.2-rc.3 — 2026-11-26 — first public release candidate

Forked from RedSocket v0.5.0 by Louis Poirier (rayshader). The changes below
describe the maintained fork, not the upstream project's release history.

- Retains the RedSocket module, RTTI, DLL and script paths for compatibility.
- Independent socket ownership, bounded command and event queues, explicit
  listener admission and retirement; individual destruction is idempotent.
- LF/CRLF receive framing, CRLF send framing and strict single-line UTF-8
  validation, with bounded parsing and queue accounting.
- Separate transport generations and retained asynchronous operation buffers;
  stale completions cannot mutate replacement connections.
- Corrected callback and send-error ownership, clean EOF handling and
  isolation between consumers.
- Worker shutdown, cancellation draining and allocation/submission fault
  recovery; normal loader-driven unload supported on the tested pairing.
- Standalone pinned build, native and Lua regression suites, release manifests,
  original upstream MIT copyright, six third-party notices and acknowledgments.

Validation: see RELEASE.md for the exact CP2077 2.5 pairing, audit scope,
transport/reconnect/ordinary-exit evidence and remaining limitations.
No throughput, FPS, prolonged stability or forced-unload guarantee.

Thank you to Louis Poirier and every upstream creator, maintainer and
community listed in THIRD_PARTY.md. This release builds on their work.
