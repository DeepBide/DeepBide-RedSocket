"""Companion operations for an already released mod. Each write is independently gated."""
import hashlib
import html
import http.client
import io
import json
import os
from pathlib import Path
import sys
import urllib.request
import zipfile

from check import PLAN, REPO, TAG, emit, inventory, page, require


INFO = json.loads(Path(__file__).with_name("source.json").read_text(encoding="utf-8-sig"))
VERSION = PLAN["version"]
NAME = PLAN["product"]
ARCHIVE = f"{NAME}-{VERSION}-source.zip"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source():
    require(len(INFO["description"]) <= 255, "Description too long")
    url = f"https://github.com/{REPO}/releases/download/{TAG}/"
    with urllib.request.urlopen(url + ARCHIVE, timeout=45) as res:
        data = res.read(INFO["bytes"] + 1)
    require(len(data) == INFO["bytes"] and sha(data) == INFO["sha256"], "Wrong source package")
    with urllib.request.urlopen(url + "SHA256SUMS.txt", timeout=30) as res:
        sums = [line.split() for line in res.read(16384).decode().splitlines()]
    require([row for row in sums if row and row[-1] == ARCHIVE] == [[INFO["sha256"], ARCHIVE]],
            "Source checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())), "Invalid ZIP")
        manifest = json.loads(z.read("release-manifest.json"))
        require(manifest["version"] == VERSION and manifest["product"] == NAME, "Wrong release")
        files = {path: sha(z.read(path)) for path in z.namelist() if path != "release-manifest.json"}
        require(files == manifest.get("source_files", manifest.get("files")), "Source tree mismatch")
    print("Verified", ARCHIVE, sha(data))
    return data


def decode(text):
    return html.unescape(text.replace("\r\n", "\n").replace("\n<br />", "\n")).strip()


def revise(text):
    require(sha(text.encode()) == INFO["page_sha256"], "Page changed. Review before writing.")
    content = decode(text)
    for old, new in INFO["replacements"]:
        require(old in content, "Expected text missing")
        content = content.replace(old, new)
    for token in ("[heading]AI disclosure[/heading]", "[heading]Acknowledgments[/heading]",
                  "2.51", "1.39.2", "1.32.1", "0.5.32", "/blob/" + TAG + "/"):
        require(token in content, "Missing release information")
    for tag in ("b", "list", "url", "heading", "*"):
        require(content.count("[" + tag + "]") + content.count("[" + tag + "=")
                == content.count("[/" + tag + "]"), "Unbalanced BBCode " + tag)
    print("Checked description", sha(content.encode()), len(content))
    return content


def update_page(content):
    key = os.environ["NEXUSMODS_API_KEY"].strip()
    require(key, "Missing Nexus author key")
    conn = http.client.HTTPSConnection("api.nexusmods.com", timeout=30)
    try:
        conn.request("PATCH", "/v3/mods/" + PLAN["mod_id"],
                     json.dumps({"description": content}).encode(),
                     {"Content-Type": "application/json", "User-Agent": "DeepBide-release/1",
                      "apikey": key})
        response = conn.getresponse()
        print("PATCH description status", response.status, flush=True)
        require(response.status == 204, "Reconcile the description before further action")
    finally:
        conn.close()
    current = page(PLAN)["description"]
    print("Description readback", sha(decode(current).encode()), "exact", decode(current) == content)


def select(rows, file_id, version, previous_id=None):
    records = [row for row in rows if str(row["file"]["id"]) == file_id and row["version"] == version]
    require(len(records) == 1, "Missing or ambiguous file version")
    row = records[0]
    if previous_id:
        require(str(row["id"]) == previous_id and row["category"] in ("main", "old_version", "optional"),
                "Check previous version availability")
    return row


def published(data, rows):
    old = select(rows, INFO["mod_file"], PLAN["previous"], PLAN["previous_id"])
    item = select(rows, INFO["mod_file"], VERSION)
    primary = data.get("main_file_version") or {}
    require(data["version"] == VERSION and str(item["id"]) == INFO["runtime_id"]
            and str(primary.get("id")) == INFO["runtime_id"] and primary.get("is_primary")
            and item.get("is_primary") and item["category"] == "main"
            and item["security_scan_status"] == "cleared" and item["size_in_bytes"] == PLAN["bytes"],
            "Wait for the approved runtime to become the cleared primary file")
    print("Primary confirmed", item["id"], "previous retained", old["id"])


def companion(rows, expected=None):
    previous = select(rows, INFO["source_file"], PLAN["previous"], INFO["previous_source_id"])
    require("source" in previous["name"].lower() and not previous.get("is_primary"),
            "Source group identity mismatch")
    if expected is None:
        require(previous["category"] == "main", "Previous source is not current")
        require(not any(str(r["file"]["id"]) == INFO["source_file"] and
                        r["version"].removeprefix("v") == VERSION for r in rows),
                "Source already exists. Never repeat an upload.")
        return
    row = select(rows, INFO["source_file"], VERSION)
    require(expected and str(row["id"]) == expected and not row.get("is_primary")
            and row["category"] == "main" and row["size_in_bytes"] == INFO["bytes"]
            and row["security_scan_status"] != "quarantined", "Review source upload")
    print("Source receipt", row["id"], "scan", row["security_scan_status"],
          "previous retained", previous["id"])


def run(mode):
    require(os.environ["GITHUB_REPOSITORY"] == REPO and INFO["version"] == VERSION, "Wrong release")
    if mode in ("source", "page"):
        require(os.environ["GITHUB_RUN_ATTEMPT"] == "1" and os.environ.get("RUNNER_DEBUG") != "1",
                "Reconcile before any retry")
    data = page(PLAN)
    if mode == "preview":
        source()
        revise(data["description"])
        return
    rows = inventory()
    for row in rows:
        print("Version record", row["file"]["id"], row["id"], row["game_scoped_id"], row["version"],
              row["category"], row.get("is_primary"), row["security_scan_status"], row["size_in_bytes"])
        if mode == "inspect" and row["version"] == VERSION and row.get("manifest_url"):
            from urllib.parse import urlsplit
            url = urlsplit(row["manifest_url"])
            if (url.scheme == "https" and (url.hostname or "").endswith(".nexusmods.com")
                    and not url.query and not url.username):
                print("Public manifest", row["id"], "https://" + url.hostname + url.path)
    if mode == "inspect":
        return
    published(data, rows)
    if mode == "page":
        update_page(revise(data["description"]))
    elif mode == "source":
        companion(rows)
        with open(ARCHIVE, "xb") as f:
            f.write(source())
        emit(file_id=INFO["source_file"], filename=ARCHIVE, version=VERSION,
             display_name=f"{NAME} {VERSION} - Source Code", description=INFO["description"])
    elif mode == "receipt":
        companion(rows, os.environ.get("VERSION_ID", ""))
    else:
        raise SystemExit("Unknown mode")


if __name__ == "__main__":
    run(sys.argv[1])