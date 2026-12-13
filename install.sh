#!/bin/sh
set -eu
cd "$(dirname "$0")"

python3 -c 'import yaml' 2>/dev/null || { echo "PyYAML is missing (Arch: sudo pacman -S python-yaml)"; exit 1; }

install -Dm755 rotate_wallpaper.py "$HOME/.local/bin/rotate_wallpaper.py"
install -Dm644 systemd/wp-rotate.service "$HOME/.config/systemd/user/wp-rotate.service"
install -Dm644 systemd/wp-rotate.timer "$HOME/.config/systemd/user/wp-rotate.timer"

# Never overwrite an already customised configuration
config="$HOME/.config/wallpaper-rotate/config.yaml"
[ -e "$config" ] || install -Dm644 config.yaml "$config"

systemctl --user daemon-reload
systemctl --user enable --now wp-rotate.timer
echo "Installed."
