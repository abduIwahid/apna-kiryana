"""Deterministic engine tests. Extraction is FIXED fixtures (no live model
calls): each input text maps to the exact JSON the extractor would return.
Run: python3 -m unittest discover -s tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine import engine as eng
from engine import pricing
from engine.units import normalize_quantity, parse_number

TARIQ = "+92-300-5550192"
NEWNUM = "+92-300-9999999"

ORDER_MAIN = "2 kg chawal, dedh dozen anday, aur wohi doodh jo pichli baar liya tha"
FIXTURES = {
    ORDER_MAIN: {"intent": "order", "language": "mixed", "items": [
        {"raw": "chawal", "quantity": 2, "unit": "kg", "brand": None,
         "confidence": 0.95, "ref_last": False},
        {"raw": "anday", "quantity": 1.5, "unit": "dozen", "brand": None,
         "confidence": 0.95, "ref_last": False},
        {"raw": "doodh", "quantity": None, "unit": None, "brand": None,
         "confidence": 0.9, "ref_last": True}],
        "edits": [], "payment": "cash", "note": None},
    "ok": {"intent": "other", "items": [], "edits": [], "payment": None},
    "Make the rice 5 kg and remove the eggs": {
        "intent": "edit", "items": [], "payment": None, "edits": [
            {"action": "set_qty", "raw": "chawal", "quantity": 5, "unit": "kg"},
            {"action": "remove", "raw": "anday", "quantity": None, "unit": None}]},
    "Deliver tomorrow instead": {
        "intent": "edit", "items": [], "payment": None, "edits": [
            {"action": "set_delivery", "raw": "", "value": "tomorrow"}]},
    "500 kg cheeni bhej dein": {"intent": "order", "items": [
        {"raw": "cheeni", "quantity": 500, "unit": "kg", "confidence": 0.9,
         "ref_last": False}], "edits": [], "payment": "cash"},
    "2 kg chawal": {"intent": "order", "items": [
        {"raw": "chawal", "quantity": 2, "unit": "kg", "confidence": 0.97,
         "ref_last": False}], "edits": [], "payment": "cash"},
    "10 kg cheeni udhaar par bhej dein": {"intent": "order", "items": [
        {"raw": "cheeni", "quantity": 10, "unit": "kg", "confidence": 0.9,
         "ref_last": False}], "edits": [], "payment": "credit"},
    "2 anday": {"intent": "order", "items": [
        {"raw": "anday", "quantity": 2, "unit": "piece", "confidence": 0.8,
         "ref_last": False}], "edits": [], "payment": "cash"},
    "Kal wale anday kharab niklay thay": {
        "intent": "complaint", "items": [], "edits": [], "payment": None},
}


def fixture_extractor(text, hint=""):
    if text not in FIXTURES:
        raise AssertionError("no fixture for: %r" % text)
    return FIXTURES[text], {"prompt_tokens": 120, "completion_tokens": 40,
                            "total_tokens": 160}


def fresh_store():
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    return eng.load_store(data_dir)


class UnitsTest(unittest.TestCase):
    def test_local_units(self):
        self.assertEqual(parse_number("dedh"), 1.5)
        self.assertEqual(parse_number("aadha"), 0.5)
        self.assertEqual(parse_number("do"), 2)
        self.assertEqual(normalize_quantity(1, "paao", "kg")["qty"], 0.25)
        self.assertEqual(normalize_quantity(1, "darjan", "dozen")["qty"], 1)
        self.assertEqual(normalize_quantity(500, "g", "kg")["qty"], 0.5)
        self.assertEqual(normalize_quantity(1.5, "dozen", "dozen")["qty"], 1.5)

    def test_unit_conflict_flag(self):
        out = normalize_quantity(2, "piece", "dozen")
        self.assertIn("unit_conflict", out["flags"])


class PricingTest(unittest.TestCase):
    def setUp(self):
        self.store = fresh_store()

    def test_bulk_rules(self):
        rice = self.store["catalog"]["RICE-01"]
        line = pricing.price_line(rice, 10)
        self.assertEqual(line["unit_price"], 300)
        self.assertEqual(line["line_total"], 3000)
        self.assertTrue(line["bulk_applied"])
        line = pricing.price_line(rice, 2)
        self.assertEqual(line["unit_price"], 320)
        sugar = self.store["catalog"]["SUG-01"]
        self.assertEqual(pricing.price_line(sugar, 25)["unit_price"], 148)
        self.assertEqual(pricing.price_line(sugar, 24)["unit_price"], 155)

    def test_substitute_diff(self):
        olpers = self.store["catalog"]["MILK-01"]
        tarang = self.store["catalog"]["MILK-02"]
        diff = pricing.substitute_diff(olpers, tarang, 1)
        self.assertEqual(diff["cheaper_by"], 20)
        self.assertEqual(diff["per_unit"], -20)


class FlowTest(unittest.TestCase):
    def setUp(self):
        self.store = fresh_store()

    def send(self, phone, text, ts=1000.0):
        return eng.process_message(self.store, phone, text, now_ts=ts,
                                   extractor=fixture_extractor)

    def test_substitute_flow_and_totals(self):
        r = self.send(TARIQ, ORDER_MAIN)
        self.assertEqual(r["kind"], "substitute_offer")
        self.assertIn("Tarang", r["reply"])
        self.assertIn("Rs 20 cheaper", r["reply"])
        self.assertIn("last order", r["reply"])  # ref_last was resolved
        r2 = self.send(TARIQ, "ok", ts=1010.0)
        self.assertEqual(r2["kind"], "confirmed")
        order = r2["order"]
        skus = {l["sku"] for l in order["lines"]}
        self.assertEqual(skus, {"RICE-01", "EGG-01", "MILK-02"})
        # 2kg rice @320 = 640; 1.5 dozen eggs @360 = 540; 1 Tarang @270 = 270
        self.assertEqual(order["total"], 1450)
        self.assertEqual(self.store["catalog"]["MILK-02"]["stock"], 23)

    def test_edit_before_packing_touches_only_affected_lines(self):
        self.send(TARIQ, ORDER_MAIN)
        self.send(TARIQ, "ok", ts=1010.0)
        r = self.send(TARIQ, "Make the rice 5 kg and remove the eggs", ts=1020.0)
        self.assertEqual(r["kind"], "edit_applied")
        order = r["order"]
        self.assertEqual(order["version"], 2)
        # 5kg rice @320 = 1600 + Tarang 270; eggs gone
        self.assertEqual(order["total"], 1870)
        self.assertEqual({l["sku"] for l in order["lines"]}, {"RICE-01", "MILK-02"})
        self.assertEqual(self.store["catalog"]["RICE-01"]["stock"], 40)
        self.assertEqual(self.store["catalog"]["EGG-01"]["stock"], 15)
        types = {d["type"] for d in order["diffs"]}
        self.assertEqual(types, {"qty_changed", "removed"})
        self.assertIn("*", eng.orders.render_invoice(order, None, "en"))

    def test_packed_edit_blocked_and_owner_alerted(self):
        r = self.send(TARIQ, "2 kg chawal")
        order = r["order"]
        order["status"] = "packed"  # owner packs it
        r2 = self.send(TARIQ, "Deliver tomorrow instead", ts=2000.0)
        self.assertEqual(r2["kind"], "edit_blocked")
        self.assertEqual(order["delivery"], "today")
        self.assertTrue(any(q["type"] == "packed_edit_attempt"
                            for q in self.store["owner_queue"]))

    def test_duplicate_within_two_minutes(self):
        self.send(TARIQ, "2 kg chawal", ts=1000.0)
        r = self.send(TARIQ, "2 kg chawal", ts=1090.0)  # 90 seconds later
        self.assertEqual(r["kind"], "duplicate")
        self.assertEqual(len(self.store["orders"]), 1)
        r3 = self.send(TARIQ, "2 kg chawal", ts=1300.0)  # outside window
        self.assertEqual(r3["kind"], "confirmed")

    def test_quantity_sanity_asks(self):
        r = self.send(TARIQ, "500 kg cheeni bhej dein")
        self.assertEqual(r["kind"], "clarification")
        self.assertIn("500", r["reply"])
        self.assertIn("5 kg", r["reply"])
        self.assertEqual(len(self.store["orders"]), 0)

    def test_unit_conflict_asks(self):
        r = self.send(TARIQ, "2 anday")
        self.assertEqual(r["kind"], "clarification")
        self.assertIn("dozen", r["reply"])

    def test_credit_from_new_number_goes_to_owner(self):
        r = self.send(NEWNUM, "10 kg cheeni udhaar par bhej dein")
        self.assertEqual(r["kind"], "owner_approval_pending")
        q = [q for q in self.store["owner_queue"] if q["type"] == "credit_approval"]
        self.assertEqual(len(q), 1)
        order = r["order"]
        self.assertEqual(order["status"], "pending_owner")
        eng.owner_resolve(self.store, q[0]["id"], approve=True)
        self.assertEqual(order["status"], "confirmed")
        self.assertEqual(self.store["catalog"]["SUG-01"]["stock"], 110)

    def test_complaint_routed_to_owner(self):
        r = self.send(TARIQ, "Kal wale anday kharab niklay thay")
        self.assertEqual(r["kind"], "routed")
        self.assertTrue(any(q["type"] == "complaint"
                            for q in self.store["owner_queue"]))
        self.assertEqual(len(self.store["orders"]), 0)

    def test_owner_correction_persists(self):
        eng.apply_correction(self.store, "desi cheeni", "SUG-01")
        item, _c, how = eng.catalog.match_item(
            "desi cheeni", self.store["catalog"], self.store["corrections"], [])
        self.assertEqual(item["sku"], "SUG-01")
        self.assertEqual(how, "correction")

    def test_invoice_bilingual(self):
        r = self.send(TARIQ, "2 kg chawal")
        text = eng.orders.render_invoice(r["order"], None, "both")
        self.assertIn("INVOICE", text)
        self.assertIn("رسید", text)
        self.assertIn("TOTAL: Rs 640", text)


if __name__ == "__main__":
    unittest.main()
