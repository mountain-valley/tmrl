"""Render a simulator's display services from a local JSON profile."""

import argparse
import json
import re
from pathlib import Path


FIELDS = {
    "host": r"[a-zA-Z0-9][a-zA-Z0-9.-]*",
    "user": r"[a-z_][a-z0-9_-]*",
    "runtime_dir": r"/[a-zA-Z0-9_./-]+",
    "gpu_pci_address": r"0000:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]",
    "service_prefix": r"tmrl-[a-z0-9]+(?:-[a-z0-9]+)*",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    try:
        profile = json.loads(args.profile.read_text())
        if not isinstance(profile, dict) or profile.keys() != FIELDS.keys():
            raise ValueError("profile must contain exactly: " + ", ".join(FIELDS))
        for field, pattern in FIELDS.items():
            if not isinstance(profile[field], str) or not re.fullmatch(pattern, profile[field]):
                raise ValueError(f"invalid profile field: {field}")
        if ".." in Path(profile["runtime_dir"]).parts:
            raise ValueError("runtime_dir must not contain '..'")
    except (OSError, ValueError) as error:
        parser.error(str(error))

    prefix = profile["service_prefix"]
    _, bus, device, function = re.split(r"[:.]", profile["gpu_pci_address"])
    profile["xorg_bus_id"] = f"PCI:{int(bus, 16)}:{int(device, 16)}:{int(function, 16)}"
    templates = {
        "xorg.service.in": f"{prefix}-xorg.service",
        "desktop.service.in": f"{prefix}-desktop.service",
        "vnc.service.in": f"{prefix}-vnc.service",
        "device-access.rules.in": f"99-{prefix}.rules",
        "xorg.conf.in": "xorg.conf",
    }
    for template, output in templates.items():
        content = Path(__file__).with_name(template).read_text()
        for field, value in profile.items():
            content = content.replace(f"@{field.upper()}@", value)
        (args.output / output).write_text(content)

    for field in FIELDS:
        print(profile[field])


if __name__ == "__main__":
    main()
