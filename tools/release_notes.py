"""Print the CHANGELOG.md section of a tag, for the GitHub release.

Usage: python3 -m tools.release_notes v0.1.0
"""

import re
import sys
from pathlib import Path


def notes(changelog, tag):
    version = tag.removeprefix("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?", version):
        raise ValueError(f"{tag} is not a version tag such as v0.1.0 or v0.2.0-rc.1")
    changelog = re.sub(r"^\[[^\]]+\]: .*$", "", changelog, flags=re.MULTILINE)
    parts = re.split(r"^## \[(.+?)\].*$", changelog, flags=re.MULTILINE)
    sections = {name: body.strip() for name, body in zip(parts[1::2], parts[2::2])}
    text = sections.get(version) or ("-" in version and sections.get("Unreleased"))
    if not text:
        raise ValueError(f"CHANGELOG.md has no entries under [{version}]")
    return text


if __name__ == "__main__":
    path = Path(__file__).parent.parent / "CHANGELOG.md"
    try:
        print(notes(path.read_text(encoding="utf-8"), sys.argv[1]))
    except ValueError as error:
        sys.exit(f"stop: {error}")
