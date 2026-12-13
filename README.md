# Wallpaper Engine — random wallpaper (KDE Plasma)

Automatically switches your wallpaper to a random [Wallpaper Engine](https://store.steampowered.com/app/431960/) one, **never showing the same one twice** until you have seen them all.

Script written by [Overtekk](https://github.com/Overtekk), improved with [Claude](https://claude.com/claude-code).

## How it works

- Every 30 minutes (and shortly after login), a wallpaper is picked and applied to all screens.
- Shown wallpapers are recorded in `~/.local/state/wallpaper-rotate/history.yaml`, which is kept across reboots.
- The list is cleared:
  - on the first change of each month (so even if the computer was off on the 1st);
  - once every available wallpaper has been shown.
- The total is recounted on every run: new Workshop subscriptions are picked up right away.

## Requirements

- Linux with KDE Plasma 6 (`qdbus6`) and systemd
- Wallpaper Engine installed through Steam, with Workshop wallpapers
- The [wallpaper-engine-kde-plugin](https://github.com/catsout/wallpaper-engine-kde-plugin) plugin
- Python 3 and PyYAML (`sudo pacman -S python-yaml` on Arch)

## Installation

```sh
git clone git@github.com:Overtekk/Wallpapers-Engine---Random-wallpaper-script.git
cd Wallpapers-Engine---Random-wallpaper-script
./install.sh
```

## Usage

```sh
~/.local/bin/rotate_wallpaper.py            # change now
~/.local/bin/rotate_wallpaper.py --status   # cycle progress
~/.local/bin/rotate_wallpaper.py --dry-run  # pick without changing anything
~/.local/bin/rotate_wallpaper.py --reset    # clear the list
```

## Configuration

File: `~/.config/wallpaper-rotate/config.yaml`

| Key | Purpose |
| --- | --- |
| `workshop_dir` | Workshop folder (change it if your Steam library is elsewhere) |
| `history_file` | Location of the list of shown wallpapers |
| `types` | Types to display: `scene`, `video`, `web` |
| `exclude` | Workshop IDs to skip (a wallpaper that crashes or that you no longer like) |

The frequency is set by `OnCalendar` in `systemd/wp-rotate.timer`; run `./install.sh` again afterwards.

## Uninstall

```sh
systemctl --user disable --now wp-rotate.timer
rm ~/.config/systemd/user/wp-rotate.{service,timer} ~/.local/bin/rotate_wallpaper.py
```

## License

[CC0 1.0](LICENSE): public domain, do whatever you like with it. Workshop wallpapers are not included and belong to their authors.
