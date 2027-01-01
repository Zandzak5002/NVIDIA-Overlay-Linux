#!/usr/bin/env python3

import glob
import json
import os
import re
import sys

MISSING = object()
AUTO = object()


def home_dir():
    return os.path.expanduser("~")


def steam_roots():
    home = home_dir()
    return [
        os.path.join(home, ".local/share/Steam"),
        os.path.join(home, ".steam/steam"),
        os.path.join(home, ".steam/debian-installation"),
        os.path.join(home, ".var/app/com.valvesoftware.Steam/.local/share/Steam"),
        os.path.join(home, ".var/app/com.valvesoftware.Steam/.steam/steam"),
    ]


def steamapps_dirs():
    dirs = []
    for root in steam_roots():
        candidate = os.path.join(root, "steamapps")
        if os.path.isdir(candidate) and candidate not in dirs:
            dirs.append(candidate)
        library_file = os.path.join(root, "steamapps/libraryfolders.vdf")
        if os.path.isfile(library_file):
            try:
                with open(library_file, "r", encoding="utf-8", errors="replace") as handle:
                    content = handle.read()
                for match in re.finditer(r'"path"\s+"([^"]+)"', content):
                    library_path = match.group(1).replace("\\\\", "/")
                    library_apps = os.path.join(library_path, "steamapps")
                    if os.path.isdir(library_apps) and library_apps not in dirs:
                        dirs.append(library_apps)
            except OSError:
                pass
    return dirs


def list_games():
    games = {}
    for steamapps in steamapps_dirs():
        for manifest in sorted(glob.glob(os.path.join(steamapps, "appmanifest_*.acf"))):
            try:
                with open(manifest, "r", encoding="utf-8", errors="replace") as handle:
                    content = handle.read()
            except OSError:
                continue
            appid_match = re.search(r'"appid"\s+"([0-9]+)"', content)
            name_match = re.search(r'"name"\s+"([^"]*)"', content)
            if not appid_match:
                continue
            appid = appid_match.group(1)
            name = name_match.group(1) if name_match else appid
            games[appid] = name
    return games


def find_localconfigs():
    configs = []
    for root in steam_roots():
        pattern = os.path.join(root, "userdata", "*", "config", "localconfig.vdf")
        for path in sorted(glob.glob(pattern)):
            if os.path.isfile(path) and path not in configs:
                configs.append(path)
    return configs


def unescape_vdf(value):
    out = []
    index = 0
    while index < len(value):
        char = value[index]
        if char == "\\" and index + 1 < len(value):
            out.append(value[index + 1])
            index += 2
        else:
            out.append(char)
            index += 1
    return "".join(out)


def escape_vdf(value):
    return value.replace("\\", "\\\\").replace('"', '\\"')


def wrapped_options(old):
    old_value = old if old is not None else ""
    if "mangohud" in old_value:
        return old_value
    stripped = old_value.strip()
    if not stripped:
        return "mangohud %command%"
    if "%command%" in stripped:
        return "mangohud " + stripped
    return "mangohud %command% " + stripped


def update_vdf_text(text, updates):
    lines = text.splitlines(keepends=True)
    out = []
    frames = []
    pending = None
    changes = {}
    for line in lines:
        raw = line.rstrip("\r\n")
        newline = line[len(raw):]
        stripped = raw.strip()
        if not stripped:
            out.append(line)
            continue
        match_open = re.match(r'^(\s*)"([^"]*)"\s*\{\s*$', raw)
        if match_open:
            key = match_open.group(2)
            pending = None
            parent = [item["key"].lower() for item in frames]
            target = key.isdigit() and key in updates and len(parent) >= 4 and parent[-4:] == ["software", "valve", "steam", "apps"]
            frames.append({"key": key, "target": target, "appid": key, "found": False})
            out.append(line)
            continue
        if stripped == "{":
            key = pending if pending is not None else ""
            pending = None
            parent = [item["key"].lower() for item in frames]
            target = key.isdigit() and key in updates and len(parent) >= 4 and parent[-4:] == ["software", "valve", "steam", "apps"]
            frames.append({"key": key, "target": target, "appid": key, "found": False})
            out.append(line)
            continue
        if stripped == "}":
            frame = frames.pop() if frames else None
            if frame and frame.get("target"):
                appid = frame["appid"]
                spec = updates.get(appid, MISSING)
                if not frame.get("found") and spec is not MISSING:
                    if spec is AUTO:
                        desired = wrapped_options("")
                        changes[appid] = None
                    else:
                        desired = spec
                    if desired is not None:
                        indent = re.match(r"^(\s*)", raw).group(1)
                        escaped = escape_vdf(desired)
                        out.append(f'{indent}\t"LaunchOptions"\t\t"{escaped}"{newline}')
            out.append(line)
            continue
        match_pair = re.match(r'^(\s*)"([^"]*)"\s+"(.*)"\s*$', raw)
        if match_pair:
            pending = None
            indent = match_pair.group(1)
            key = match_pair.group(2)
            old_value = unescape_vdf(match_pair.group(3))
            if frames and frames[-1].get("target") and key == "LaunchOptions":
                frame = frames[-1]
                frame["found"] = True
                appid = frame["appid"]
                spec = updates.get(appid, MISSING)
                if spec is not MISSING:
                    if spec is AUTO:
                        desired = wrapped_options(old_value)
                    else:
                        desired = spec
                    if desired is None:
                        changes[appid] = old_value
                        continue
                    if desired != old_value:
                        escaped = escape_vdf(desired)
                        out.append(f'{indent}"LaunchOptions"\t\t"{escaped}"{newline}')
                        changes[appid] = old_value
                        continue
            out.append(line)
            continue
        match_key = re.match(r'^(\s*)"([^"]*)"\s*$', raw)
        if match_key:
            pending = match_key.group(2)
            out.append(line)
            continue
        pending = None
        out.append(line)
    return "".join(out), changes


def load_changes(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict) and isinstance(data.get("entries"), list):
            return data
    except (OSError, ValueError):
        pass
    return {"entries": []}


def save_changes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp." + str(os.getpid())
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
    os.replace(tmp, path)


def write_text_atomic(path, text):
    tmp = path + ".tmp." + str(os.getpid())
    with open(tmp, "w", encoding="utf-8", errors="surrogateescape") as handle:
        handle.write(text)
    os.replace(tmp, path)


def apply_changes(changes_path):
    games = list_games()
    if not games:
        print("No Steam games found in the default Steam locations.")
        return 0
    localconfigs = find_localconfigs()
    if not localconfigs:
        print("No Steam localconfig.vdf found; start Steam once and log in to a Steam account.")
        return 1
    changes_data = load_changes(changes_path)
    entries = changes_data.setdefault("entries", [])
    total_updated = 0
    for localconfig in localconfigs:
        try:
            with open(localconfig, "r", encoding="utf-8", errors="surrogateescape") as handle:
                text = handle.read()
        except OSError:
            continue
        updates = {appid: AUTO for appid in games}
        new_text, changed = update_vdf_text(text, updates)
        if not changed:
            continue
        for appid, old_value in changed.items():
            existing = next(
                (
                    item
                    for item in entries
                    if item.get("path") == localconfig and item.get("appid") == appid
                ),
                None,
            )
            if existing is None:
                entries.append(
                    {
                        "path": localconfig,
                        "appid": appid,
                        "name": games.get(appid, appid),
                        "old": old_value,
                    }
                )
        write_text_atomic(localconfig, new_text)
        total_updated += len(changed)
        print(f"Updated: {localconfig} ({len(changed)} game(s))")
    if entries:
        save_changes(changes_path, changes_data)
    if total_updated == 0:
        print("No Steam launch options were changed.")
    else:
        print("Steam launch options updated. Revert with: nvidia-overlay --steam-revert")
    return 0


def revert_changes(changes_path):
    data = load_changes(changes_path)
    entries = data.get("entries", [])
    if not entries:
        print("No recorded Steam launch option changes to revert.")
        return 0
    by_path = {}
    for entry in entries:
        by_path.setdefault(entry.get("path"), []).append(entry)
    restored = 0
    for path, items in by_path.items():
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="surrogateescape") as handle:
                text = handle.read()
        except OSError:
            continue
        updates = {}
        for item in items:
            appid = item.get("appid")
            old = item.get("old")
            if appid:
                updates[appid] = old if isinstance(old, str) else None
        new_text, _changed = update_vdf_text(text, updates)
        try:
            write_text_atomic(path, new_text)
            restored += len(updates)
            print(f"Reverted: {path}")
        except OSError:
            pass
    try:
        os.remove(changes_path)
    except OSError:
        pass
    print(f"Restored {restored} Steam launch option entr{'y' if restored == 1 else 'ies'}.")
    return 0


def main(argv):
    if len(argv) < 2:
        print("Usage: steam_config.py apply|revert --changes FILE", file=sys.stderr)
        return 2
    action = argv[1]
    changes_path = None
    index = 2
    while index < len(argv):
        if argv[index] == "--changes" and index + 1 < len(argv):
            changes_path = argv[index + 1]
            index += 2
            continue
        index += 1
    if not changes_path:
        config_home = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home_dir(), ".config")
        changes_path = os.path.join(config_home, "nvidia-overlay", "steam-changes.json")
    if action == "apply":
        return apply_changes(changes_path)
    if action == "revert":
        return revert_changes(changes_path)
    print(f"Unknown action: {action}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
