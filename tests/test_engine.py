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
IMRAN = "+92-321-4567823"
BILAL = "+92-312-6677889"
NEW2 = "+92-322-9998877"

PRACTICE_STEP7 = ("Bhai udhaar pe samaan chahiye: 40 kg chawal, 20 kg "
                  "cheeni, 5 dozen anday. Payment kal kar dunga")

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
    # Practice-sequence fixtures (data/practice_messages.txt wording).
    "2 dozen anday aur 1 kg cheeni": {"intent": "order", "items": [
        {"raw": "anday", "quantity": 2, "unit": "dozen", "confidence": 0.95,
         "ref_last": False},
        {"raw": "cheeni", "quantity": 1, "unit": "kg", "confidence": 0.95,
         "ref_last": False}], "edits": [], "payment": "cash"},
    PRACTICE_STEP7: {"intent": "order", "items": [
        {"raw": "chawal", "quantity": 40, "unit": "kg", "confidence": 0.95,
         "ref_last": False},
        {"raw": "cheeni", "quantity": 20, "unit": "kg", "confidence": 0.95,
         "ref_last": False},
        {"raw": "anday", "quantity": 5, "unit": "dozen", "confidence": 0.95,
         "ref_last": False}], "edits": [], "payment": "credit"},
    # Credit order whose first choice is out of stock (substitute path).
    "1 pack olpers udhaar par": {"intent": "order", "items": [
        {"raw": "olpers", "quantity": 1, "unit": "pack", "confidence": 0.9,
         "ref_last": False}], "edits": [], "payment": "credit"},
    # One item the model is unsure about (confidence below threshold).
    "2 kg chawal aur kuch cheeni": {"intent": "order", "items": [
        {"raw": "chawal", "quantity": 2, "unit": "kg", "confidence": 0.95,
         "ref_last": False},
        {"raw": "cheeni", "quantity": 1, "unit": "kg", "confidence": 0.4,
         "ref_last": False}], "edits": [], "payment": "cash"},
    # Whisper may transcribe the same order in Urdu script, and the
    # extractor may pass quantities/units through as spoken strings.
    "ڈیڑھ درجن انڈے اور ۲ کلو چاول": {
        "intent": "order", "language": "ur", "items": [
            {"raw": "انڈے", "quantity": "ڈیڑھ", "unit": "درجن",
             "brand": None, "confidence": 0.93, "ref_last": False},
            {"raw": "چاول", "quantity": "۲", "unit": "کلو",
             "brand": None, "confidence": 0.93, "ref_last": False}],
        "edits": [], "payment": "cash", "note": None},
    # Probe 4 live shape (brain/ML_PROBES.md): a Roman-Urdu edit the
    # model labelled intent "order", with the quantity change parked
    # in items and only the removal in edits.
    "rice 5 kilo kar do aur anday hata do": {
        "intent": "order", "language": "roman_ur", "items": [
            {"raw": "rice", "quantity": 5, "unit": "kilo",
             "confidence": 0.99, "ref_last": False}],
        "edits": [{"action": "remove", "raw": "anday",
                   "quantity": None, "unit": None}],
        "payment": "cash", "note": None},
}


def fixture_extractor(text, hint=""):
    if text not in FIXTURES:
        raise AssertionError("no fixture for: %r" % text)
    return FIXTURES[text], {"prompt_tokens": 120, "completion_tokens": 40,
                            "total_tokens": 160}


def broken_extractor(text, hint=""):
    raise RuntimeError("model service exploded")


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


class UrduScriptTest(unittest.TestCase):
    """Whisper often returns Urdu script instead of Roman Urdu; the
    deterministic layer must normalize it identically."""

    def test_urdu_number_words(self):
        self.assertEqual(parse_number("ڈیڑھ"), 1.5)
        self.assertEqual(parse_number("ایک"), 1)
        self.assertEqual(parse_number("دو"), 2)
        self.assertEqual(parse_number("آدھا"), 0.5)
        self.assertEqual(parse_number("بارہ"), 12)

    def test_urdu_digits(self):
        self.assertEqual(parse_number("۲"), 2)
        self.assertEqual(parse_number("۱۰"), 10)
        self.assertEqual(parse_number("۲٫۵"), 2.5)

    def test_urdu_units(self):
        self.assertEqual(normalize_quantity(2, "درجن", "dozen")["qty"], 2)
        self.assertEqual(normalize_quantity(1, "پاؤ", "kg")["qty"], 0.25)
        self.assertEqual(normalize_quantity(2, "کلو", "kg")["qty"], 2)
        self.assertEqual(normalize_quantity(500, "گرام", "kg")["qty"], 0.5)

    def test_urdu_string_quantity_and_piece_conflict(self):
        out = normalize_quantity("ڈیڑھ", "درجن", "dozen")
        self.assertEqual(out["qty"], 1.5)
        out = normalize_quantity(2, "عدد", "dozen")
        self.assertIn("unit_conflict", out["flags"])

    def test_full_order_in_urdu_script(self):
        store = fresh_store()
        r = eng.process_message(
            store, TARIQ, "ڈیڑھ درجن انڈے اور ۲ کلو چاول", now_ts=1000.0,
            extractor=fixture_extractor)
        self.assertEqual(r["kind"], "confirmed")
        order = r["order"]
        self.assertEqual({l["sku"] for l in order["lines"]},
                         {"EGG-01", "RICE-01"})
        # 1.5 dozen eggs @360 = 540; 2 kg rice @320 = 640
        self.assertEqual(order["total"], 1180)


class RegressionTest(unittest.TestCase):
    """Regression tests for the QA-proven bugs (brain/QA_CHAT_CHECK.md)
    and the Auditor additions (brain/CHAT_AUDIT.md)."""

    def setUp(self):
        self.store = fresh_store()

    def send(self, phone, text, ts=1000.0, extractor=fixture_extractor):
        return eng.process_message(self.store, phone, text, now_ts=ts,
                                   extractor=extractor)

    # Bug 1: natural-sentence yes resumes the parked substitute offer.
    def test_natural_sentence_accept_completes_flagship(self):
        r = self.send(TARIQ, ORDER_MAIN)
        self.assertEqual(r["kind"], "substitute_offer")
        r2 = self.send(TARIQ, "Han, Tarang hi laga dein", ts=1030.0)
        self.assertEqual(r2["kind"], "confirmed")
        self.assertEqual(r2["order"]["total"], 1450)

    # Addition 5: Urdu-script yes resumes too.
    def test_urdu_yes_resumes(self):
        self.send(TARIQ, ORDER_MAIN)
        r = self.send(TARIQ, "ہاں", ts=1030.0)
        self.assertEqual(r["kind"], "confirmed")
        self.assertEqual(r["order"]["total"], 1450)

    # Bug 1: a natural NO declines the substitute, rest confirms.
    def test_natural_no_declines_substitute(self):
        self.send(TARIQ, ORDER_MAIN)
        r = self.send(TARIQ, "Nahi, rehne dein", ts=1030.0)
        self.assertEqual(r["kind"], "confirmed")
        self.assertEqual(r["order"]["total"], 1180)  # rice + eggs only
        self.assertNotIn("MILK-02", {l["sku"] for l in r["order"]["lines"]})
        self.assertEqual(self.store["catalog"]["MILK-02"]["stock"], 24)

    # Bug 2a: the substitute-resume path re-runs the credit gate. Tariq
    # is within his limit when the offer is made; a second credit order
    # (simulated by raising his balance) eats the headroom before he
    # answers, so accepting must park the order, not confirm it.
    def test_resume_reruns_credit_gate(self):
        r = self.send(TARIQ, "1 pack olpers udhaar par")
        self.assertEqual(r["kind"], "substitute_offer")
        cust = self.store["customers"][eng.risk_module.normalize_phone(TARIQ)]
        cust["credit_balance"] = 4900  # limit 5000; Tarang adds Rs 270
        r2 = self.send(TARIQ, "ok", ts=1030.0)
        self.assertEqual(r2["kind"], "over_limit")
        self.assertEqual(r2["order"]["status"], "pending_owner")
        self.assertEqual(self.store["catalog"]["MILK-02"]["stock"], 24)

    # Bug 2a/2b: a new number's credit order whose first choice is out
    # of stock still lands in the owner queue and cannot be confirmed
    # without approval — and approval alone cannot confirm an
    # out-of-stock order either.
    def test_new_number_credit_with_substitute_goes_to_owner(self):
        r = self.send(NEWNUM, "1 pack olpers udhaar par")
        self.assertEqual(r["kind"], "owner_approval_pending")
        self.assertEqual(r["order"]["status"], "pending_owner")
        self.assertEqual(r["order"]["total"], 290)
        q = [q for q in self.store["owner_queue"]
             if q["type"] == "credit_approval"]
        self.assertEqual(len(q), 1)
        self.assertEqual(self.store["catalog"]["MILK-02"]["stock"], 24)
        eng.owner_resolve(self.store, q[0]["id"], approve=True)
        self.assertNotEqual(r["order"]["status"], "confirmed")
        self.assertTrue(any(x["type"] == "out_of_stock"
                            for x in self.store["owner_queue"]))

    # Bug 2c: "chawal" is an exact alias of BOTH rices; an unknown
    # customer with no history gets ONE clarifying question.
    def test_unknown_customer_chawal_asks_one_question(self):
        r = self.send(NEWNUM, "2 kg chawal")
        self.assertEqual(r["kind"], "clarification")
        self.assertIn("Basmati", r["reply"])
        self.assertIn("Sella", r["reply"])
        self.assertEqual(len(self.store["orders"]), 0)

    # Bug 3: editing an UNCONFIRMED order changes lines only.
    def test_edit_on_unconfirmed_order_leaves_stock_untouched(self):
        r = self.send(TARIQ, ORDER_MAIN)
        self.assertEqual(r["kind"], "substitute_offer")
        r2 = self.send(TARIQ, "Make the rice 5 kg and remove the eggs",
                       ts=1030.0)
        self.assertEqual(r2["kind"], "edit_applied")
        self.assertEqual(r2["order"]["total"], 1600)  # 5 kg rice only
        self.assertEqual(self.store["catalog"]["RICE-01"]["stock"], 45)
        self.assertEqual(self.store["catalog"]["EGG-01"]["stock"], 15)

    # Addition 6: a low-confidence item triggers one question, no order.
    def test_low_confidence_item_asks_one_question(self):
        r = self.send(TARIQ, "2 kg chawal aur kuch cheeni")
        self.assertEqual(r["kind"], "clarification")
        self.assertIn("cheeni", r["reply"])
        self.assertEqual(len(self.store["orders"]), 0)

    # Addition 7: a broken extractor is held for the owner with a safe
    # reply; nothing raises out of process_message.
    def test_broken_extractor_held_for_owner(self):
        r = self.send(TARIQ, "2 kg chawal", extractor=broken_extractor)
        self.assertEqual(r["kind"], "extraction_failed")
        self.assertIn("owner", r["reply"])
        self.assertTrue(any(q["type"] == "extraction_failed"
                            for q in self.store["owner_queue"]))
        self.assertEqual(len(self.store["orders"]), 0)

    # Addition 8: traces persist in the store with model names recorded.
    def test_trace_persisted_with_model_names(self):
        self.send(TARIQ, "2 kg chawal")
        self.assertEqual(len(self.store["traces"]), 1)
        self.assertEqual(self.store["traces"][0]["models"].get("extraction"),
                         eng.extract_mod.EXTRACT_MODEL)

    # Probe 4 (brain/ML_PROBES.md): the model labels the Roman-Urdu
    # edit "rice 5 kilo kar do aur anday hata do" as intent "order",
    # parks the quantity change in items and only the removal in
    # edits. The routing guard must land it on Tariq's open order as
    # an edit: Rs 1,450 -> Rs 1,870, version 2, no new order.
    def test_mislabelled_edit_routes_to_open_order(self):
        self.send(TARIQ, ORDER_MAIN)
        r = self.send(TARIQ, "ok", ts=1010.0)
        self.assertEqual(r["order"]["total"], 1450)
        r = self.send(TARIQ, "rice 5 kilo kar do aur anday hata do",
                      ts=1020.0)
        self.assertEqual(r["kind"], "edit_applied")
        order = r["order"]
        self.assertEqual(order["version"], 2)
        # 5 kg rice @320 = 1600 + Tarang 270; eggs gone
        self.assertEqual(order["total"], 1870)
        self.assertEqual({l["sku"] for l in order["lines"]},
                         {"RICE-01", "MILK-02"})
        self.assertEqual(len(self.store["orders"]), 1)  # no new order
        types = {d["type"] for d in order["diffs"]}
        self.assertEqual(types, {"qty_changed", "removed"})
        self.assertEqual(self.store["catalog"]["RICE-01"]["stock"], 40)
        self.assertEqual(self.store["catalog"]["EGG-01"]["stock"], 15)

    # Guard boundary: the same extraction from a customer with NO open
    # order keeps today's behaviour — no crash, and no order is edited
    # (any order created is a fresh version-1 order with no diffs).
    def test_edits_without_open_order_are_not_an_edit(self):
        r = self.send(IMRAN, "rice 5 kilo kar do aur anday hata do")
        self.assertNotEqual(r["kind"], "edit_applied")
        for o in self.store["orders"]:
            self.assertEqual(o["version"], 1)
            self.assertEqual(o["diffs"], [])


class PracticeSequenceTest(unittest.TestCase):
    """The brief's practice sequence (data/practice_messages.txt) run
    end-to-end, 30 s spacing, deterministic fixture extractor — the
    same method QA used. All 8 steps must pass."""

    def setUp(self):
        self.store = fresh_store()

    def send(self, phone, text, step):
        return eng.process_message(self.store, phone, text,
                                   now_ts=1000.0 + 30.0 * step,
                                   extractor=fixture_extractor)

    def test_practice_sequence(self):
        # 1. Tariq's order -> Tarang substitute offer (Rs 20 cheaper).
        r = self.send(TARIQ, ORDER_MAIN, 1)
        self.assertEqual(r["kind"], "substitute_offer")
        self.assertIn("Rs 20 cheaper", r["reply"])
        # 2. Natural-sentence accept -> confirmed at Rs 1,450.
        r = self.send(TARIQ, "Han, Tarang hi laga dein", 2)
        self.assertEqual(r["kind"], "confirmed")
        self.assertEqual(r["order"]["total"], 1450)
        # 3. Edit -> invoice v2 at Rs 1,870 (Bug 4 cascade check).
        r = self.send(TARIQ, "Make the rice 5 kg and remove the eggs", 3)
        self.assertEqual(r["kind"], "edit_applied")
        self.assertEqual(r["order"]["version"], 2)
        self.assertEqual(r["order"]["total"], 1870)
        # 4. 500 kg sugar from a household -> "did you mean 5 kg?".
        r = self.send(IMRAN, "500 kg cheeni bhej dein", 4)
        self.assertEqual(r["kind"], "clarification")
        self.assertIn("5 kg", r["reply"])
        # 5. Bilal's order confirms at Rs 875.
        r = self.send(BILAL, "2 dozen anday aur 1 kg cheeni", 5)
        self.assertEqual(r["kind"], "confirmed")
        self.assertEqual(r["order"]["total"], 875)
        # 6. The same order 30 s later is a duplicate, not a 2nd order.
        r = self.send(BILAL, "2 dozen anday aur 1 kg cheeni", 6)
        self.assertEqual(r["kind"], "duplicate")
        self.assertEqual(len([o for o in self.store["orders"]
                              if o["phone"] == eng.risk_module.normalize_phone(BILAL)]), 1)
        # 7. New number, big credit order -> owner approval, queued.
        r = self.send(NEW2, PRACTICE_STEP7, 7)
        self.assertEqual(r["kind"], "owner_approval_pending")
        self.assertEqual(r["order"]["total"], 15100)
        self.assertTrue(any(q["type"] == "credit_approval"
                            for q in self.store["owner_queue"]))
        # 8. Complaint -> routed to the owner, no order created.
        before = len(self.store["orders"])
        r = self.send(TARIQ, "Kal wale anday kharab niklay thay", 8)
        self.assertEqual(r["kind"], "routed")
        self.assertTrue(any(q["type"] == "complaint"
                            for q in self.store["owner_queue"]))
        self.assertEqual(len(self.store["orders"]), before)
        # Final stock integrity (QA's corruption check, now clean).
        cat = self.store["catalog"]
        self.assertEqual(cat["RICE-01"]["stock"], 40)
        self.assertEqual(cat["EGG-01"]["stock"], 13)
        self.assertEqual(cat["MILK-02"]["stock"], 23)
        self.assertEqual(cat["SUG-01"]["stock"], 119)


if __name__ == "__main__":
    unittest.main()
