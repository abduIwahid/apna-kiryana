"""Counter Billing: barcode lookup, first-scan registration and
priced counter lines (ADR-R2-016, brain/COUNTER_BILLING.md).

Everything here is deterministic code over the SAME store the
WhatsApp engine uses: one catalog, one stock, one set of pricing
rules. This module prepares and prices lines; completing a sale
(stock deduction, ledger, customer memory) goes through
`engine.complete_counter_sale`, which reuses the shared
confirmation path so the two channels can never disagree.
"""
import re

from . import pricing
from .units import normalize_quantity, fmt_qty

VALID_UNITS = ("kg", "dozen", "pack", "piece")


def normalize_barcode(value):
    """Canonical barcode form: a string with whitespace and hyphens
    removed. Barcodes are identifiers, never numbers — leading
    zeroes are significant and are preserved."""
    if value is None:
        return ""
    return re.sub(r"[\s\-]+", "", str(value)).strip()


def find_by_barcode(store, barcode):
    """Return the catalog item carrying this barcode, or None."""
    code = normalize_barcode(barcode)
    if not code:
        return None
    for item in store["catalog"].values():
        if item.get("barcode") and normalize_barcode(item["barcode"]) == code:
            return item
    return None


def _sku_for_barcode(code):
    slug = re.sub(r"[^A-Za-z0-9]+", "-", code).strip("-").upper()
    return "BC-" + (slug or "ITEM")


def register_barcode_product(store, barcode, name, price, unit,
                             stock=0, category="counter"):
    """First-scan registration: create a catalog item for a barcode
    the shop has never seen. Raises ValueError with a plain reason
    for anything invalid; a barcode already in the catalog returns
    the existing item instead of duplicating it."""
    code = normalize_barcode(barcode)
    if not code:
        raise ValueError("A barcode is required.")
    existing = find_by_barcode(store, code)
    if existing is not None:
        return existing
    name = " ".join(str(name or "").strip().split())
    if not name:
        raise ValueError("A product name is required.")
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValueError("A valid price is required.")
    if price <= 0:
        raise ValueError("The price must be more than zero.")
    if price == int(price):
        price = int(price)
    unit = str(unit or "").strip().lower()
    if unit not in VALID_UNITS:
        raise ValueError("Unit must be one of: kg, dozen, pack, piece.")
    try:
        stock = float(stock or 0)
    except (TypeError, ValueError):
        raise ValueError("A valid stock quantity is required.")
    if stock < 0:
        raise ValueError("Stock cannot be negative.")
    if stock == int(stock):
        stock = int(stock)
    sku = _sku_for_barcode(code)
    base, n = sku, 2
    while sku in store["catalog"]:
        sku = "%s-%d" % (base, n)
        n += 1
    item = {"sku": sku, "name": name, "category": category or "counter",
            "aliases": [name.lower()], "unit": unit, "price": price,
            "bulk": None, "stock": stock, "barcode": code}
    store["catalog"][sku] = item
    return item


def _amount_to_qty(item, amount):
    """Convert a rupee amount for a loose item into a quantity, using
    the item's effective price: the bulk price when the amount buys
    at least the bulk quantity at that price, else the base price.
    The returned quantity is then priced by price_line, so the line
    total is the priced amount for that quantity."""
    bulk = item.get("bulk")
    if bulk and amount >= bulk["min_qty"] * bulk["price"]:
        qty = amount / bulk["price"]
    else:
        qty = amount / item["price"]
    return round(qty, 3)


def prepare_counter_lines(store, raw_lines):
    """Validate and price counter draft lines.

    Each raw line: {"sku" or "barcode", "qty", "unit",
    "amount"}. A line carries either a quantity (in its own unit,
    converted through the existing unit layer) or a rupee amount
    (loose goods sold by value). Duplicate SKUs are merged BEFORE
    pricing so bulk rules see the full quantity. Returns a list of
    priced lines (pricing.price_line shape, plus `amount` on lines
    that were requested by amount). Raises ValueError with a plain
    reason on the first invalid line; nothing is mutated.
    """
    if not raw_lines:
        raise ValueError("The bill is empty.")
    merged = {}
    order = []
    for raw in raw_lines:
        if not isinstance(raw, dict):
            raise ValueError("A bill line is unreadable.")
        item = None
        if raw.get("sku"):
            item = store["catalog"].get(raw["sku"])
        if item is None and raw.get("barcode"):
            item = find_by_barcode(store, raw["barcode"])
        if item is None:
            raise ValueError("An item on this bill is not in the catalog.")
        amount = raw.get("amount")
        if amount is not None:
            try:
                amount = float(amount)
            except (TypeError, ValueError):
                raise ValueError("A valid rupee amount is required for %s."
                                 % item["name"])
            if amount <= 0:
                raise ValueError("The amount for %s must be more than zero."
                                 % item["name"])
            qty = _amount_to_qty(item, amount)
        else:
            norm = normalize_quantity(raw.get("qty"), raw.get("unit"),
                                      item["unit"])
            if "unit_conflict" in norm["flags"] or \
                    "unit_mismatch" in norm["flags"]:
                raise ValueError(
                    "The unit for %s is unclear; use %s or an amount in "
                    "rupees." % (item["name"], item["unit"]))
            qty = norm["qty"]
            if qty is None or qty <= 0:
                raise ValueError("The quantity for %s must be more than "
                                 "zero." % item["name"])
        key = item["sku"]
        if key not in merged:
            merged[key] = {"item": item, "qty": 0.0, "amount": 0.0}
            order.append(key)
        merged[key]["qty"] = round(merged[key]["qty"] + qty, 3)
        if amount is not None:
            merged[key]["amount"] = round(merged[key]["amount"] + amount, 2)
    priced = []
    for sku in order:
        entry = merged[sku]
        line = pricing.price_line(entry["item"], entry["qty"])
        if entry["amount"]:
            line["amount"] = entry["amount"]
        priced.append(line)
    return priced


def quote_counter_sale(store, raw_lines):
    """Price a draft bill without mutating anything. Returns
    {"lines", "total", "stock_warnings"} — warnings name lines whose
    quantity exceeds the stock on the shelf, so the counter can show
    the problem before completion is attempted."""
    lines = prepare_counter_lines(store, raw_lines)
    warnings = []
    for line in lines:
        item = store["catalog"][line["sku"]]
        if line["qty"] > item.get("stock", 0):
            warnings.append({
                "sku": line["sku"],
                "message": "Only %s %s of %s in stock." % (
                    fmt_qty(item.get("stock", 0)), item["unit"],
                    item["name"]),
            })
    return {"lines": lines, "total": pricing.order_total(lines),
            "stock_warnings": warnings}
