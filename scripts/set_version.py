"""Set the single stable release version in the plugin manifest."""

import re
import sys
from pathlib import Path

NUMBER = r"(?:0|[1-9][0-9]*)"
VERSION = re.compile(rf"{NUMBER}\.{NUMBER}\.{NUMBER}")


def set_version(version, root=Path(".")):
    if not VERSION.fullmatch(version):
        raise ValueError("Expected a stable release version")
    path = root / "plugin.yaml"
    original = path.read_text(encoding="utf-8")
    matches = re.findall(r"(?m)^version:(.*)$", original)
    if len(matches) != 1 or not VERSION.fullmatch(matches[0].strip()):
        raise ValueError("Expected one stable manifest version")
    updated = re.sub(r"(?m)^version:.*$", f"version: {version}", original)
    path.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: set_version.py X.Y.Z")
    set_version(sys.argv[1])
