#!/usr/bin/env bash
# Runs once after the container is created.
set -euo pipefail

sudo apt-get update

# Expose the polkit action, pkexec helper and origins config at their packaged paths.
sudo install -Dm644 data/io.github.debscope.policy \
    /usr/share/polkit-1/actions/io.github.debscope.policy
sudo install -d /usr/libexec/debscope
sudo ln -sf "$PWD/helper/debscope-pkexec-helper" /usr/libexec/debscope/debscope-pkexec-helper
sudo install -Dm644 data/origins.toml /etc/debscope/origins.toml
