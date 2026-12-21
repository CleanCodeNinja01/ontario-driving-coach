import unittest

from ingest import title_and_sections


class TitleAndSectionsTest(unittest.TestCase):
    def test_h1_is_the_title_and_each_h2_is_a_section(self) -> None:
        markdown = "# Parking\n\nIntro.\n\n## Hills\n\nTurn the wheels.\n\n## No parking\n\nDo not leave the car.\n"
        title, sections = title_and_sections(markdown)
        self.assertEqual(title, "Parking")
        self.assertEqual(
            sections,
            [("Hills", "Turn the wheels."), ("No parking", "Do not leave the car.")],
        )

    def test_empty_sections_are_skipped(self) -> None:
        title, sections = title_and_sections("# Notes\n\n## Blank\n\n## Speed\n\nSlow down.\n")
        self.assertEqual(title, "Notes")
        self.assertEqual(sections, [("Speed", "Slow down.")])


if __name__ == "__main__":
    unittest.main()
