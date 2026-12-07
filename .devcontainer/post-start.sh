#!/usr/bin/env bash
# Containers have no systemd, so start the system bus ourselves; polkitd is
# then D-Bus activated on the first pkexec call.
set -euo pipefail

if [[ ! -S /run/dbus/system_bus_socket ]]; then
    sudo mkdir -p /run/dbus
    sudo rm -f /run/dbus/pid
    sudo dbus-daemon --system --fork
fi
