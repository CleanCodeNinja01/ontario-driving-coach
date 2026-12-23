import unittest

from run import judge


class JudgeTest(unittest.TestCase):
    def test_answer_must_cite_the_expected_section(self) -> None:
        case = {"expect": "answer", "section": "Stop signs"}
        payload = {"answer": "Come to a full stop.", "citations": [{"section": "Speed"}]}
        self.assertIn("Stop signs", judge(case, payload) or "")

    def test_forbidden_citation_fails(self) -> None:
        case = {
            "expect": "answer",
            "section": "Stop signs",
            "forbid_sections": ["No parking"],
        }
        payload = {
            "answer": "Come to a full stop.",
            "citations": [{"section": "Stop signs"}, {"section": "No parking"}],
        }
        self.assertIn("No parking", judge(case, payload) or "")

    def test_refusal_passes_when_the_notes_lack_the_rule(self) -> None:
        case = {"expect": "missing"}
        payload = {"answer": "I do not have that material.", "citations": []}
        self.assertIsNone(judge(case, payload))


if __name__ == "__main__":
    unittest.main()
