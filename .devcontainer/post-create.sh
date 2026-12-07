#!/usr/bin/env bash
# Runs once after the container is created.
set -euo pipefail

sudo apt-get update

# Expose the polkit action, pkexec helper, origins config and app icon at their packaged paths.
sudo install -Dm644 data/io.github.debscope.policy \
    /usr/share/polkit-1/actions/io.github.debscope.policy
sudo install -d /usr/libexec/debscope
sudo ln -sf "$PWD/helper/debscope-pkexec-helper" /usr/libexec/debscope/debscope-pkexec-helper
sudo install -Dm644 data/origins.toml /etc/debscope/origins.toml
sudo install -Dm644 data/icons/hicolor/scalable/apps/io.github.debscope.svg \
    /usr/share/icons/hicolor/scalable/apps/io.github.debscope.svg
# dpkg triggers do this for the .deb; a stale cache hides the icon from GTK.
sudo gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor
