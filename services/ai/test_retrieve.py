import unittest

from retrieve import select_hits


STOP_SIGN = {
    "title": "Starter notes",
    "section": "Stop signs",
    "content": "Come to a full stop at the stop line, or before the crosswalk if there is no line.",
    "distance": 0.306,
}
NO_PARKING = {
    "title": "Parking",
    "section": "No parking",
    "content": "A no-parking sign means you may stop only long enough to load or unload people or goods.",
    "distance": 0.295,
}
SPEED = {
    "title": "Starter notes",
    "section": "Speed",
    "content": "Slow down for rain, snow, ice, fog, and heavy traffic.",
    "distance": 0.358,
}
MERGING = {
    "title": "Highway",
    "section": "Merging",
    "content": "Match the speed of traffic on the highway as you use the acceleration lane.",
    "distance": 0.427,
}


class SelectHitsTest(unittest.TestCase):
    def test_stop_sign_question_keeps_the_stop_sign_section(self) -> None:
        kept = select_hits(
            "What should I do at a stop sign?",
            [NO_PARKING, STOP_SIGN],
            max_distance=0.40,
            max_gap=0.05,
        )
        self.assertEqual([hit["section"] for hit in kept], ["Stop signs"])

    def test_snow_question_keeps_the_nearer_speed_section(self) -> None:
        kept = select_hits(
            "Should I keep the posted speed in snow?",
            [SPEED, MERGING],
            max_distance=0.40,
            max_gap=0.05,
        )
        self.assertEqual([hit["section"] for hit in kept], ["Speed"])

    def test_far_hits_are_dropped(self) -> None:
        kept = select_hits(
            "What is the legal blood alcohol limit?",
            [{**SPEED, "distance": 0.404}],
            max_distance=0.40,
            max_gap=0.05,
        )
        self.assertEqual(kept, [])


if __name__ == "__main__":
    unittest.main()
