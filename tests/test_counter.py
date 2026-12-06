"""Counter Billing tests (ADR-R2-016). Deterministic, no model calls:
the counter path is pure code over the shared store."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine import engine as eng
from engine import counter

TARIQ = "+92-300-5550192"


def fresh_store():
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    return eng.load_store(data_dir)


class BarcodeTest(unittest.TestCase):
    def setUp(self):
        self.store = fresh_store()

    def test_seeded_barcode_lookup(self):
        item = counter.find_by_barcode(self.store, "100004")
        self.assertEqual(item["sku"], "MILK-02")
        # Whitespace and hyphens from a scanner/manual entry are ignored.
        item = counter.find_by_barcode(self.store, " 100 004 ")
        self.assertEqual(item["sku"], "MILK-02")
        self.assertIsNone(counter.find_by_barcode(self.store, "999999"))

    def test_first_scan_registration(self):
        item = counter.register_barcode_product(
            self.store, "00123", "Desi Ghee (500g)", 850, "pack", stock=12)
        self.assertEqual(item["sku"], "BC-00123")
        self.assertEqual(item["barcode"], "00123")  # leading zeroes kept
        found = counter.find_by_barcode(self.store, "00123")
        self.assertEqual(found["name"], "Desi Ghee (500g)")
        # Registering the same barcode again returns the same item.
        again = counter.register_barcode_product(
            self.store, "00123", "Other Name", 1, "pack", stock=1)
        self.assertEqual(again["sku"], "BC-00123")
        self.assertEqual(again["price"], 850)

    def test_registration_validation(self):
        with self.assertRaises(ValueError):
            counter.register_barcode_product(
                self.store, "555", "Bad Price", 0, "pack")
        with self.assertRaises(ValueError):
            counter.register_barcode_product(
                self.store, "556", "Bad Unit", 10, "crate")
        with self.assertRaises(ValueError):
            counter.register_barcode_product(
                self.store, "", "No Code", 10, "pack")


class CounterLinesTest(unittest.TestCase):
    def setUp(self):
        self.store = fresh_store()

    def test_loose_goods_by_weight(self):
        quote = counter.quote_counter_sale(
            self.store, [{"sku": "SUG-01", "qty": 500, "unit": "g"}])
        line = quote["lines"][0]
        self.assertEqual(line["qty"], 0.5)
        self.assertEqual(line["line_total"], 77.5)
        self.assertEqual(quote["total"], 77.5)

    def test_loose_goods_by_amount(self):
        quote = counter.quote_counter_sale(
            self.store, [{"sku": "SUG-01", "amount": 310}])
        line = quote["lines"][0]
        self.assertEqual(line["qty"], 2)
        self.assertEqual(line["line_total"], 310)
        self.assertEqual(line["amount"], 310)

    def test_amount_uses_bulk_price_at_bulk_quantity(self):
        # Rs 3,700 of sugar buys exactly 25 kg at the bulk Rs 148 rate.
        quote = counter.quote_counter_sale(
            self.store, [{"sku": "SUG-01", "amount": 3700}])
        line = quote["lines"][0]
        self.assertEqual(line["qty"], 25)
        self.assertEqual(line["unit_price"], 148)
        self.assertTrue(line["bulk_applied"])
        self.assertEqual(line["line_total"], 3700)

    def test_duplicate_scans_merge_before_bulk_pricing(self):
        quote = counter.quote_counter_sale(self.store, [
            {"barcode": "100001", "qty": 6, "unit": "kg"},
            {"barcode": "100001", "qty": 4, "unit": "kg"},
        ])
        self.assertEqual(len(quote["lines"]), 1)
        line = quote["lines"][0]
        self.assertEqual(line["qty"], 10)
        self.assertEqual(line["unit_price"], 300)  # bulk, not 320
        self.assertEqual(quote["total"], 3000)

    def test_quote_reports_stock_warning_without_mutating(self):
        quote = counter.quote_counter_sale(
            self.store, [{"sku": "MILK-02", "qty": 30, "unit": "pack"}])
        self.assertEqual(len(quote["stock_warnings"]), 1)
        self.assertEqual(self.store["catalog"]["MILK-02"]["stock"], 24)
        self.assertEqual(len(self.store["orders"]), 0)


class CounterSaleTest(unittest.TestCase):
    def setUp(self):
        self.store = fresh_store()

    def test_completed_sale_deducts_stock_and_writes_counter_ledger(self):
        r = eng.complete_counter_sale(
            self.store,
            [{"barcode": "100004", "qty": 2, "unit": "pack"},
             {"sku": "SUG-01", "amount": 310}],
            phone=TARIQ, payment="cash", cash_tendered=1000,
            sale_id="sale-test-1")
        self.assertEqual(r["kind"], "counter_sale_completed")
        order = r["order"]
        self.assertEqual(order["total"], 850)  # 2 x 270 + Rs 310 sugar
        self.assertEqual(order["channel"], "counter")
        self.assertEqual(order["status"], "confirmed")
        self.assertEqual(order["cash_tendered"], 1000)
        self.assertEqual(order["change_due"], 150)
        self.assertEqual(self.store["catalog"]["MILK-02"]["stock"], 22)
        self.assertEqual(self.store["catalog"]["SUG-01"]["stock"], 118)
        row = self.store["ledger"][-1]
        self.assertEqual(row["channel"], "counter")
        self.assertEqual(row["total"], 850)
        self.assertEqual(row["order_id"], order["id"])
        cust = self.store["customers"][eng.risk_module.normalize_phone(TARIQ)]
        self.assertEqual({l["sku"] for l in cust["last_order"]["lines"]},
                         {"MILK-02", "SUG-01"})
        summary = eng.daily_summary(self.store)
        self.assertEqual(summary["orders"], 1)
        self.assertEqual(summary["revenue"], 850)

    def test_sale_id_is_idempotent(self):
        lines = [{"barcode": "100004", "qty": 1, "unit": "pack"}]
        r1 = eng.complete_counter_sale(self.store, lines, sale_id="dup-1")
        r2 = eng.complete_counter_sale(self.store, lines, sale_id="dup-1")
        self.assertEqual(r1["order"]["id"], r2["order"]["id"])
        self.assertTrue(r2.get("duplicate_sale"))
        self.assertEqual(len(self.store["orders"]), 1)
        self.assertEqual(self.store["catalog"]["MILK-02"]["stock"], 23)

    def test_insufficient_stock_blocks_whole_sale(self):
        r = eng.complete_counter_sale(
            self.store,
            [{"barcode": "100004", "qty": 1, "unit": "pack"},
             {"sku": "MILK-01", "qty": 1, "unit": "pack"}])
        self.assertEqual(r["kind"], "error")
        self.assertEqual(len(self.store["orders"]), 0)
        self.assertEqual(len(self.store["ledger"]), 0)
        self.assertEqual(self.store["catalog"]["MILK-02"]["stock"], 24)

    def test_cash_below_total_blocks_sale(self):
        r = eng.complete_counter_sale(
            self.store, [{"barcode": "100004", "qty": 1, "unit": "pack"}],
            payment="cash", cash_tendered=100)
        self.assertEqual(r["kind"], "error")
        self.assertIn("less than the total", r["reply"])
        self.assertEqual(self.store["catalog"]["MILK-02"]["stock"], 24)

    def test_qr_sale_completes_without_cash(self):
        r = eng.complete_counter_sale(
            self.store, [{"barcode": "100001", "qty": 2, "unit": "kg"}],
            payment="qr")
        self.assertEqual(r["kind"], "counter_sale_completed")
        self.assertEqual(r["order"]["payment"], "qr")
        self.assertEqual(r["order"]["total"], 640)
        self.assertEqual(self.store["catalog"]["RICE-01"]["stock"], 43)


class CounterApiTest(unittest.TestCase):
    """The api/run.py surface the counter page binds to."""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        path = os.path.join(os.path.dirname(__file__), "..", "api", "run.py")
        spec = importlib.util.spec_from_file_location("ak_api_run", path)
        cls.api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.api)

    def setUp(self):
        self.store = fresh_store()

    def call(self, **payload):
        payload.setdefault("store", self.store)
        return self.api.handle_request(payload)

    def test_customer_role_is_refused(self):
        out = self.call(action="counter_lookup", barcode="100001",
                        role="customer")
        self.assertEqual(out["result"]["error"], "forbidden")
        # The refused call left the store untouched.
        self.assertEqual(self.store["catalog"]["RICE-01"]["stock"], 45)

    def test_lookup_register_quote_sale_flow(self):
        out = self.call(action="counter_lookup", barcode="100004",
                        role="staff")
        self.assertTrue(out["result"]["found"])
        self.assertEqual(out["result"]["item"]["sku"], "MILK-02")

        out = self.call(action="counter_register", barcode="777001",
                        name="Counter Test Soap", price=120, unit="pack",
                        stock=5, role="owner")
        self.assertEqual(out["result"]["kind"], "counter_registered")
        self.assertEqual(out["result"]["item"]["sku"], "BC-777001")

        out = self.call(action="counter_quote", role="owner", lines=[
            {"barcode": "777001", "qty": 2, "unit": "pack"},
            {"sku": "SUG-01", "amount": 310}])
        self.assertEqual(out["result"]["kind"], "counter_quote")
        self.assertEqual(out["result"]["total"], 240 + 310)

        out = self.call(action="counter_sale", role="owner",
                        phone=TARIQ, payment="cash", cash_tendered=1000,
                        sale_id="api-sale-1", lines=[
                            {"barcode": "777001", "qty": 2, "unit": "pack"},
                            {"sku": "SUG-01", "amount": 310}])
        self.assertEqual(out["result"]["kind"], "counter_sale_completed")
        self.assertEqual(out["result"]["whatsapp_bill"],
                         {"attempted": False, "sent": False})
        self.assertEqual(self.store["catalog"]["BC-777001"]["stock"], 3)
        self.assertEqual(self.store["catalog"]["SUG-01"]["stock"], 118)
        self.assertEqual(self.store["ledger"][-1]["channel"], "counter")

    def test_settings_update(self):
        out = self.call(action="settings_update", role="owner",
                        payment_provider="JazzCash",
                        payment_handle="0300-1234567")
        self.assertEqual(out["result"]["kind"], "settings_saved")
        self.assertEqual(self.store["settings"]["payment_provider"],
                         "JazzCash")
        self.assertEqual(self.store["settings"]["payment_handle"],
                         "0300-1234567")
        out = self.call(action="settings_update", role="owner",
                        payment_provider="Bitcoin")
        self.assertEqual(out["result"]["kind"], "error")


if __name__ == "__main__":
    unittest.main()
