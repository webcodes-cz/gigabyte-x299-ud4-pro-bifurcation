#!/usr/bin/env python3
"""Read Linux PCIe NVMe controllers, namespaces and link status from sysfs."""

import argparse
import json
from pathlib import Path
import re

SYS = Path("/sys")
BDF = re.compile(r"[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]")
CONTROLLER = re.compile(r"nvme[0-9]+")


def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return None


def pci_function(address):
    node = SYS / "bus/pci/devices" / address
    fields = (
        "vendor", "device", "class", "current_link_speed", "current_link_width",
        "max_link_speed", "max_link_width", "aer_dev_correctable",
        "aer_dev_nonfatal", "aer_dev_fatal",
    )
    return {
        "bdf": address,
        "acpi_path": read(node / "firmware_node/path"),
        **{field: read(node / field) for field in fields},
    }


def namespaces(controller):
    name_pattern = re.compile(rf"{controller.name}(?:c[0-9]+)?n[0-9]+")
    for child in sorted(controller.iterdir()):
        if name_pattern.fullmatch(child.name):
            blocks = read(SYS / "class/block" / child.name / "size")
            yield {"name": child.name, "size_bytes": int(blocks) * 512 if blocks else None}


def inventory(include_serial):
    for controller in sorted((SYS / "class/nvme").glob("nvme*")):
        if not CONTROLLER.fullmatch(controller.name):
            continue
        if read(controller / "transport") != "pcie":
            continue
        chain = [part for part in controller.resolve().parts if BDF.fullmatch(part)]
        result = {
            "controller": controller.name,
            "model": read(controller / "model"),
            "firmware": read(controller / "firmware_rev"),
            "state": read(controller / "state"),
            "namespaces": list(namespaces(controller)),
            "pci_path_root_to_endpoint": [pci_function(bdf) for bdf in chain],
        }
        if include_serial:
            result["serial"] = read(controller / "serial")
        yield result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-serial", action="store_true",
                        help="include real serial numbers for a private comparison")
    args = parser.parse_args()
    print(json.dumps({
        "smbios_bios_version": read(SYS / "class/dmi/id/bios_version"),
        "controllers": list(inventory(args.include_serial)),
    }, indent=2))


if __name__ == "__main__":
    main()
