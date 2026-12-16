import unittest
from Dex import validate, generate_scouting_report

page = dict(url="https://example.org", text="We fund grants.")
case = dict(public_sources=[page], product_name="Grant Tracker", product_sheet="Bananas",
            extra=[dict(page, role="Leadership", text="CEO Sam Lee"),
                   dict(page, role="Competition", text="Online forms")])

def fake(prompt, data):
    if "evidence" in data:
        if data["evidence"]["Competition"]:
            assert data["evidence"]["Leadership"][0]["excerpt"] == "CEO Sam Lee"
            assert data["evidence"]["Competition"][0]["excerpt"] == "Online forms"
        return dict(sheet_match="mismatch", open_question="How do you track grants?"), {}
    i = max(data["pages"])
    return {"findings":[dict(source_id=i, excerpt=data["pages"][i]["text"])]}, {}

class Tests(unittest.TestCase):
    def test_handoff(self):
        notes, report = generate_scouting_report(case, fake)
        self.assertEqual(len(notes["calls"]), 4)
        self.assertEqual(notes["groups"]["Competition"][0]["excerpt"], "Online forms")
        self.assertIn("How do you track grants?", report)
    def test_sheet(self):
        report = generate_scouting_report(case, fake)[1]
        self.assertIn("mismatch", report)
        self.assertNotIn("Bananas", report)
    def test_empty(self):
        self.assertFalse(generate_scouting_report({}, fake)[0]["calls"])
    def test_bad_id(self):
        self.assertFalse(validate([dict(source_id=2, excerpt="We")], {1:page}))
    def test_unverified(self):
        self.assertFalse(validate([dict(source_id=1, excerpt="We sell")], {1:page}))
    def test_length(self):
        s = "word " * 26
        self.assertFalse(validate([dict(source_id=1, excerpt=s)], {1:dict(page,text=s)}))
    def test_duplicate(self):
        self.assertEqual(len(validate([dict(source_id=1, excerpt="We")]*2, {1:page})),1)
    def test_missing_competitor(self):
        notes, report = generate_scouting_report(dict(case, extra=[]), fake)
        self.assertIn("Competition — no verified excerpt", report)
