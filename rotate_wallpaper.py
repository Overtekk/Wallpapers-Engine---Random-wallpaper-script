#!/usr/bin/env python3
"""Set a random Wallpaper Engine wallpaper on KDE Plasma, without repeats."""

import argparse
import datetime
import fcntl
import json
import os
import random
import subprocess
import sys
from pathlib import Path

import yaml

PLUGIN = "com.github.catsout.wallpaperEngineKde"
USER_CONFIG = Path("~/.config/wallpaper-rotate/config.yaml").expanduser()
DEFAULTS = {
    "workshop_dir": "~/.local/share/Steam/steamapps/workshop/content/431960",
    "history_file": "~/.local/state/wallpaper-rotate/history.yaml",
    "types": ["scene", "video"],
    "exclude": [],
}


def load_config(path):
    if path is None:
        path = USER_CONFIG if USER_CONFIG.exists() else Path(__file__).with_name("config.yaml")
        if not path.exists():
            return dict(DEFAULTS)
    with open(path, encoding="utf-8") as f:
        return {**DEFAULTS, **(yaml.safe_load(f) or {})}


def find_wallpapers(config):
    """Return {id: (folder, source)} for every usable wallpaper."""
    root = Path(config["workshop_dir"]).expanduser()
    types = {str(t).lower() for t in config["types"]}
    exclude = {str(i) for i in config["exclude"] or []}
    wallpapers = {}

    for project in root.glob("*/project.json"):
        folder = project.parent
        if folder.name in exclude:
            continue
        try:
            data = json.loads(project.read_text(encoding="utf-8-sig"))
            kind = str(data.get("type", "")).strip().lower()
            rel_file = data.get("file", "")
            if kind not in types or not rel_file:
                continue
            target = folder / rel_file
            # Scenes are packed: scene.json lives inside scene.pkg.
            packed = kind == "scene" and target.with_suffix(".pkg").exists()
            if target.exists() or packed:
                wallpapers[folder.name] = (str(folder), f"file:{target}+{kind}")
        except (OSError, ValueError, AttributeError, TypeError):
            continue

    return wallpapers


def load_history(path):
    empty = {"month": None, "shown": []}
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return {"month": data.get("month"), "shown": [str(i) for i in data.get("shown") or []]}
    except FileNotFoundError:
        return empty
    except (yaml.YAMLError, AttributeError, TypeError):
        print(f"Unreadable history, starting over: {path}", file=sys.stderr)
        return empty


def save_history(path, history):
    # Atomic write: a sudden shutdown must not leave a truncated file.
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        yaml.safe_dump(history, f, sort_keys=False)
    os.replace(tmp, path)


def pick(wallpapers, history, month):
    """Pick a wallpaper not shown yet, clearing the list when needed."""
    shown = history["shown"]
    last = shown[-1] if shown else None

    if history["month"] != month:
        shown = []
    remaining = sorted(set(wallpapers) - set(shown))
    if not remaining:
        shown = []
        # Avoid picking the wallpaper currently on screen again.
        remaining = sorted(set(wallpapers) - {last}) or sorted(wallpapers)

    chosen = random.choice(remaining)
    return chosen, {"month": month, "shown": shown + [chosen]}


def apply_wallpaper(wallpaper_id, folder, source):
    script = f"""
var all = desktops();
for (var i = 0; i < all.length; i++) {{
    var d = all[i];
    d.wallpaperPlugin = {json.dumps(PLUGIN)};
    d.currentConfigGroup = ["Wallpaper", {json.dumps(PLUGIN)}, "General"];
    d.writeConfig("Folder", {json.dumps(folder)});
    d.writeConfig("WallpaperWorkShopId", {json.dumps(wallpaper_id)});
    d.writeConfig("WallpaperSource", {json.dumps(source)});
    d.reloadConfig();
}}
"""
    res = subprocess.run(
        ["qdbus6", "org.kde.plasmashell", "/PlasmaShell",
         "org.kde.PlasmaShell.evaluateScript", script],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        sys.exit(f"qdbus6 failed: {res.stderr.strip()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="YAML configuration file")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true", help="show cycle progress")
    group.add_argument("--reset", action="store_true", help="clear the list of shown wallpapers")
    group.add_argument("--dry-run", action="store_true", help="pick without changing anything")
    args = parser.parse_args()

    config = load_config(args.config)
    history_file = Path(config["history_file"]).expanduser()
    history_file.parent.mkdir(parents=True, exist_ok=True)
    month = datetime.date.today().strftime("%Y-%m")

    # Lock: keeps the timer and a manual run from stepping on each other.
    with open(history_file.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)

        if args.reset:
            save_history(history_file, {"month": month, "shown": []})
            print("List cleared.")
            return

        wallpapers = find_wallpapers(config)
        if not wallpapers:
            sys.exit(f"No wallpaper found in {config['workshop_dir']}")
        history = load_history(history_file)

        if args.status:
            seen = set(history["shown"]) & set(wallpapers) if history["month"] == month else set()
            print(f"{len(seen)}/{len(wallpapers)} wallpapers shown this cycle ({month})")
            return

        chosen, history = pick(wallpapers, history, month)
        if not args.dry_run:
            apply_wallpaper(chosen, *wallpapers[chosen])
            save_history(history_file, history)
        print(f"{chosen} ({len(set(history['shown']) & set(wallpapers))}/{len(wallpapers)})")


if __name__ == "__main__":
    main()
