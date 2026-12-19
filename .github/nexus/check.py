"""Verify the approved release and resolve its primary Nexus file. Only GET requests."""
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import sys
import urllib.request
import zipfile


PLAN = json.loads(Path(__file__).with_name("release.json").read_text(encoding="utf-8-sig"))
GAME = "cyberpunk2077"
REPO = "DeepBide/" + PLAN["product"]
TAG = "v" + PLAN["version"]
ZIP = f'{PLAN["product"]}-{PLAN["version"]}-mod.zip'


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


def emit(**values):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        for key, value in values.items():
            require(not re.search(r"[\n\r]", str(value)), "Unexpected multiline value")
            print(f"{key}={value}", file=out)


def api(host, path, headers):
    # Never follow a redirect with credentials. Do not log request headers or bodies.
    conn = http.client.HTTPSConnection(host, timeout=30)
    try:
        conn.request("GET", path, headers={"User-Agent": "DeepBide-release/1", **headers})
        response = conn.getresponse()
        require(response.status == 200, f"GET {host}{path} returned {response.status}")
        return json.load(response)
    finally:
        conn.close()


def nexus(path, private=False):
    headers = {}
    if private:
        key = os.environ.get("NEXUSMODS_API_KEY", "").strip()
        require(key, "Missing GitHub Actions secret NEXUSMODS_API_KEY")
        headers["apikey"] = key
    return api("api.nexusmods.com", "/v3/" + path, headers)["data"]


def page(plan):
    data = nexus(f'games/{GAME}/mods/{plan["page"]}')
    require(data["name"] == plan["product"] and str(data["game_scoped_id"]) == plan["page"]
            and data["status"] == "published" and str(data["game_id"]) == "3333",
            "Wrong Nexus page or unpublished mod")
    if "mod_id" in plan:
        require(str(data["id"]) == plan["mod_id"], "Wrong global Nexus mod ID")
    return data


def package(raw, checksums, digest):
    actual = hashlib.sha256(raw).hexdigest()
    require(len(raw) == PLAN["bytes"] and actual == PLAN["sha256"]
            and digest == "sha256:" + actual, "Unapproved archive")
    rows = [line.split() for line in checksums.splitlines() if line.strip()]
    require([row for row in rows if row[-1] == ZIP] == [[actual, ZIP]], "Checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None,
                "Invalid ZIP members")
        manifest = json.loads(z.read("release-manifest.json"))
        require(manifest["version"] == PLAN["version"] and manifest["product"] == PLAN["product"]
                and manifest["scope"] == "STABLE_CP251_WINDOWS_X64", "Manifest mismatch")
        inventory = manifest.get("mod_files", manifest.get("files"))
        require(inventory == {name: hashlib.sha256(z.read(name)).hexdigest()
                              for name in z.namelist() if name != "release-manifest.json"},
                "Member hashes differ from the manifest")
        if "requires" in PLAN:
            dep = manifest["dependency_profiles"]["2.51"]
            require(dep["mod_sha256"] == PLAN["requires"]["sha256"]
                    and dep["redsocket_version"] == PLAN["requires"]["version"],
                    "Transport pairing mismatch")


def prepare():
    require(os.environ["GITHUB_REPOSITORY"] == REPO, "Unexpected repository")
    if os.environ.get("GITHUB_EVENT_NAME") == "release":
        require(os.environ["GITHUB_REF"] == "refs/tags/" + TAG, "Wrong release event tag")
    require(re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", TAG), "Stable versions only")
    require(len(PLAN["description"]) <= 255, "Nexus description exceeds 255 characters")
    headers = {}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    release = api("api.github.com", f"/repos/{REPO}/releases/latest", headers)
    require(not release["draft"] and not release["prerelease"] and release["tag_name"] == TAG,
            "Latest stable release differs from the approved version")
    assets = {asset["name"]: asset for asset in release["assets"]}

    def download(name, limit):
        asset = assets[name]
        url = f"https://github.com/{REPO}/releases/download/{TAG}/{name}"
        require(asset["browser_download_url"] == url and asset["state"] == "uploaded"
                and 0 < asset["size"] <= limit, "Unexpected GitHub asset")
        with urllib.request.urlopen(url, timeout=45) as response:
            data = response.read(limit + 1)
        require(len(data) == asset["size"], "Unexpected download length")
        return data

    raw = download(ZIP, PLAN["bytes"])
    package(raw, download("SHA256SUMS.txt", 16384).decode(), assets[ZIP]["digest"])
    data = page(PLAN)
    current = data.get("main_file_version") or {}
    print("Verified", ZIP, PLAN["sha256"], flush=True)
    print("Nexus", PLAN["page"], "current version", data["version"],
          "primary version ID", current.get("id"), flush=True)
    if "requires" in PLAN:
        print("Nexus dependency", PLAN["requires"]["product"], page(PLAN["requires"])["version"])
    with open(ZIP, "xb") as file:
        file.write(raw)
    emit(filename=ZIP, version=PLAN["version"], display_name=PLAN["product"] + " " + PLAN["version"],
         description=PLAN["description"], changelog=PLAN["changelog"], mod_id=PLAN["mod_id"])


def identifier(value):
    require(re.fullmatch(r"[a-zA-Z0-9_-]+", str(value)) and value, "Invalid Nexus ID")
    return str(value)


def inventory():
    groups = nexus(f'mods/{PLAN["mod_id"]}/files', True)["mod_files"]
    require(0 < len(groups) <= 50, "Unexpected file group count")
    result = []
    for group in groups:
        uid = identifier(group["id"])
        rows = nexus(f"mod-files/{uid}/versions", True)["versions"]
        require(len(rows) == group["versions_count"], "Incomplete version inventory")
        for item in rows:
            require(str(item["file"]["id"]) == uid, "Wrong parent file")
            result.append(item)
    return result


def target(data, rows):
    primary = data.get("main_file_version") or {}
    require(data["version"] == PLAN["previous"] and str(primary.get("id")) == PLAN["previous_id"]
            and primary.get("is_primary") is True, "Nexus primary version changed. Reconcile first.")
    require(not any(str(row["version"]).removeprefix("v") == PLAN["version"] for row in rows),
            "Target version already exists. Reconcile before any further upload.")
    old = [row for row in rows if str(row["id"]) == PLAN["previous_id"]]
    require(len(old) == 1 and old[0]["version"] == PLAN["previous"]
            and old[0]["category"] == "main" and old[0]["is_primary"] is True
            and not re.search(r"\b(source|sources|sdk)\b", old[0]["name"], re.I),
            "Expected one primary mod archive")
    return identifier(old[0]["file"]["id"])


def inspect():
    data = page(PLAN)
    rows = inventory()
    for row in rows:
        print("File", identifier(row["file"]["id"]), "version ID", identifier(row["id"]),
              "version", repr(row["version"]), row["category"], row.get("security_scan_status"),
              "primary", row.get("is_primary"), repr(row["name"]))
    if os.environ["MODE"] == "inspect":
        return
    require(os.environ["MODE"] == "publish", "Invalid mode")
    require(os.environ["GITHUB_RUN_ATTEMPT"] == "1", "Do not rerun an upload")
    require(os.environ.get("RUNNER_DEBUG") != "1", "Disable runner debugging before publication")
    if "requires" in PLAN:
        dep = page(PLAN["requires"])
        require(dep["version"] == PLAN["requires"]["version"]
                and (dep.get("main_file_version") or {}).get("is_primary"),
                "Publish and verify the transport first")
    require(hashlib.sha256(Path(ZIP).read_bytes()).hexdigest() == PLAN["sha256"],
            "Package changed after verification")
    uid = target(data, rows)
    print("Verified Nexus target file", uid)
    emit(file_id=uid)


def receipt():
    expected = os.environ.get("VERSION_ID", "")
    rows = inventory()
    new = [row for row in rows if str(row["id"]) == expected and row["version"] == PLAN["version"]]
    old = [row for row in rows if str(row["id"]) == PLAN["previous_id"]]
    print("Nexus version ID", expected or "unconfirmed", "matching records", len(new))
    require(expected and len(new) == 1 and new[0]["category"] == "main"
            and str(new[0]["file"]["id"]) == os.environ["FILE_ID"],
            "UNVERIFIED upload. Use inspect, never a blind retry.")
    require(len(old) == 1 and old[0]["category"] in ("main", "old_version", "optional"),
            "Previous download requires review")
    if "size_in_bytes" in new[0]:
        require(new[0]["size_in_bytes"] == PLAN["bytes"], "Review uploaded file size")
    print("Previous version preserved.", "Security scan:", new[0].get("security_scan_status"))
    data = page(PLAN)
    print("Public version", data["version"], "primary ID", (data.get("main_file_version") or {}).get("id"))
    require(new[0].get("security_scan_status") != "quarantined", "Nexus quarantined the upload")


if __name__ == "__main__":
    {"prepare": prepare, "inspect": inspect, "receipt": receipt}[sys.argv[1]]()