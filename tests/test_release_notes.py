import unittest
from pathlib import Path

from tools.release_notes import notes

CHANGELOG = """# Changelog

Intro.

## [Unreleased]

### Added

- Next thing.

## [0.2.0] - 2027-02-01

### Fixed

- A bug.

## [0.1.0] - 2027-01-02

- First release.
"""


class ReleaseNotesTest(unittest.TestCase):
    def test_returns_only_the_section_of_the_tag(self):
        self.assertEqual(notes(CHANGELOG, "v0.2.0"), "### Fixed\n\n- A bug.")
        self.assertEqual(notes(CHANGELOG, "v0.1.0"), "- First release.")

    def test_a_version_without_a_section_is_refused(self):
        for tag in ("v0.3.0", "v0.2", "v0x2.0", "vUnreleased"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                notes(CHANGELOG, tag)

    def test_an_empty_section_is_refused(self):
        with self.assertRaises(ValueError):
            notes("## [0.2.0] - 2027-02-01\n\n## [0.1.0]\n\n- First.\n", "v0.2.0")

    def test_link_definitions_at_the_end_are_not_notes(self):
        links = "\n[0.2.0]: https://example.com/b\n[0.1.0]: https://example.com/a\n"
        self.assertEqual(notes(CHANGELOG + links, "v0.1.0"), "- First release.")
        with self.assertRaises(ValueError):
            notes("## [0.1.0] - 2027-01-02\n" + links, "v0.1.0")

    def test_a_prerelease_uses_unreleased_until_it_has_its_own_section(self):
        self.assertEqual(notes(CHANGELOG, "v0.3.0-rc.1"), "### Added\n\n- Next thing.")
        own = CHANGELOG + "\n## [0.3.0-rc.1] - 2027-03-01\n\n- Candidate.\n"
        self.assertEqual(notes(own, "v0.3.0-rc.1"), "- Candidate.")

    def test_the_repository_changelog_has_an_unreleased_section(self):
        text = (Path(__file__).parent.parent / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("\n## [Unreleased]\n", text)


if __name__ == "__main__":
    unittest.main()
