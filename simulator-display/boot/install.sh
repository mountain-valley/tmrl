#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 1 || $EUID != 0 ]]; then
    echo "Usage: sudo bash install.sh /path/to/site.local.json" >&2
    exit 1
fi

boot_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
rendered=$(mktemp -d)
trap 'rm -rf -- "$rendered"' EXIT
python3 "$boot_dir/render_boot.py" "$1" "$rendered" > "$rendered/profile"
mapfile -t profile < "$rendered/profile"
profile_host=${profile[0]}
worker_user=${profile[1]}
runtime_dir=${profile[2]}
gpu_pci_address=${profile[3]}
service_prefix=${profile[4]}

if [[ $(hostname -s) != "$profile_host" ]]; then
    echo "The display profile is for a different host." >&2
    exit 1
fi
worker_uid=$(id -u "$worker_user")
if [[ $worker_uid == 0 ]]; then
    echo "Choose a non-root worker user." >&2
    exit 1
fi
test -s "$runtime_dir/Xauthority"
test -s "$runtime_dir/vnc.pass"
systemd-analyze verify --man=no "$rendered/$service_prefix"-*.service

config_dir="/etc/$service_prefix"
install -d -m 0700 -o root -g root "$config_dir"
install -m 0600 -o root -g root "$runtime_dir/Xauthority" "$config_dir/Xauthority"
install -m 0644 -o root -g root "$rendered/xorg.conf" "$config_dir/xorg.conf"
install -m 0644 -o root -g root "$rendered/$service_prefix"-*.service /etc/systemd/system/
install -m 0644 -o root -g root "$rendered/99-$service_prefix.rules" /etc/udev/rules.d/
install -m 0644 -o root -g root "$boot_dir/uinput.conf" "/etc/modules-load.d/$service_prefix.conf"
udevadm control --reload-rules

render_link="/dev/dri/by-path/pci-$gpu_pci_address-render"
if [[ -e $render_link ]]; then
    render_node=$(readlink -f -- "$render_link")
    udevadm trigger --action=change --settle "/sys/class/drm/${render_node##*/}"
    runuser -u "$worker_user" -- test -w "$render_node"
fi

systemctl enable "$service_prefix-xorg.service"
