# Nexus Mods publication

Use **Actions → Nexus Mods → Run workflow** on `main`. The workflow only publishes
the named stable mod ZIP approved in [release.json](release.json). It does not rebuild
binaries, install mods or upload the source archive. Source and checksums remain on GitHub.

| Mode | What it does |
| --- | --- |
| `verify` (default) | Downloads the latest public GitHub release assets, checks the ZIP and queries public Nexus metadata. Requires no Nexus key. |
| `inspect` | Adds a read-only check of file groups, version IDs, categories and scan status. |
| `publish` | Repeats those checks and submits the approved update once via the official Nexus Mods action. Checks the returned version and the previous download. |

## Maintainers

1. Save a Nexus author key as the repository Actions secret `NEXUSMODS_API_KEY`.
   Never put a key in the release plan, a workflow input, an issue or a commit.
2. For each new release review the page, global mod ID, previous primary **version** ID,
   version strings, changelog, description (255 characters maximum), exact byte count,
   SHA-256 and any transport requirements in the plan. The upload **file** ID is resolved
   from the previous primary version. Never substitute a page ID or a version ID for it.
3. Run `python3 -I .github/nexus/test_check.py`, then use `verify` and `inspect`.
   Check the main archive, dependency versions, permissions, credits and AI disclosure.
   Publish RedSocket first and confirm that the required version is public before Telemetry.
4. Choose `publish` for the reviewed release. Confirm the new version is public, its
   security scan is clear, and the previous version is still downloadable.
   The action adds the changelog and changes the displayed mod version. Page copy,
   requirements, permissions and disclosure fields are managed separately in Nexus.

Automatic publication is off by default. To enable it for future reviewed stable releases,
set the repository Actions variable `NEXUS_AUTO_PUBLISH` to `true`. The tagged revision
must include the workflow and the reviewed plan on main must match the published assets.

If an upload is interrupted, **do not rerun it**. Keep the Actions run, multipart upload
and version IDs. Run `inspect` separately and check the Nexus page for a pending scan,
partial publication or a missing changelog. Reconcile those effects before another submission.
The workflow rejects reruns of publication and duplicate target versions.

[Official upload action](https://github.com/Nexus-Mods/upload-action) ·
[Nexus API keys](https://www.nexusmods.com/settings/api-keys)

## Companion source and public description

After the runtime has cleared scanning, check the exact primary ID and previous source
record in `source.json`. Review the original description hash and the BBCode replacements.
Use **Nexus source and description** on main. The default `inspect` operation reads all
version records. Use `both` for the reviewed source and description, or `source` and
`page` independently. Only the description field is patched. No mod manager installation
is offered for the separate source archive. A pending scan may delay public visibility.
On an interruption inspect the records and the public text before proceeding.