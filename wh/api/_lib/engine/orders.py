"""Order lifecycle, edits with highlighted diffs, invoices, ledger text.

Lifecycle: new -> confirmed -> packed -> delivered.
Edits are allowed on new/confirmed orders and touch ONLY affected lines.
An edit on a packed or delivered order is never applied silently: it is
blocked and the owner is alerted (brief requirement).
"""
import time

from .pricing import price_line, order_total
from .units import fmt_qty

EDITABLE = ("new", "confirmed")
BLOCKED = ("packed", "delivered")


def create_order(store, phone, lines, payment="cash", delivery="today"):
    store["counters"]["order"] = store["counters"].get("order", 0) + 1
    oid = "ORD-%04d" % store["counters"]["order"]
    order = {"id": oid, "phone": phone, "lines": lines,
             "total": order_total(lines), "status": "new", "version": 1,
             "payment": payment, "delivery": delivery,
             "diffs": [], "pending": None, "ts": time.time()}
    store["orders"].append(order)
    return order


def find_order(store, order_id):
    for o in store["orders"]:
        if o["id"] == order_id:
            return o
    return None


def latest_order_for(store, phone, statuses=None):
    for o in reversed(store["orders"]):
        if o["phone"] == phone and (statuses is None or o["status"] in statuses):
            return o
    return None


def apply_edits(store, order, resolved_edits, catalog):
    """resolved_edits: list of dicts with action + sku (+qty/unit/value),
    already matched to SKUs by the engine. Returns (diffs, blocked_reason).
    Stock is adjusted by the delta of each change ONLY when the order's
    stock was actually deducted, i.e. the order is confirmed. Stock moves
    at confirmation time, so editing an unconfirmed order (new /
    needs_clarification / pending_owner) changes lines only — adjusting
    stock there would invent or destroy inventory."""
    if order["status"] in BLOCKED:
        return [], "order_%s" % order["status"]
    stock_deducted = order["status"] == "confirmed"
    old_total = order["total"]
    diffs = []
    by_sku = {l["sku"]: l for l in order["lines"]}
    for e in resolved_edits:
        action = e["action"]
        if action == "set_delivery":
            old = order.get("delivery", "today")
            order["delivery"] = e.get("value", old)
            diffs.append({"type": "delivery_changed", "old": old,
                          "new": order["delivery"]})
            continue
        sku = e.get("sku")
        item = catalog.get(sku)
        if item is None:
            continue
        if action == "remove" and sku in by_sku:
            line = by_sku.pop(sku)
            if stock_deducted:
                item["stock"] = round(item.get("stock", 0) + line["qty"], 3)
            order["lines"] = [l for l in order["lines"] if l["sku"] != sku]
            diffs.append({"type": "removed", "sku": sku, "name": line["name"],
                          "old_qty": line["qty"], "old_total": line["line_total"]})
        elif action == "set_qty" and sku in by_sku:
            line = by_sku[sku]
            new_qty = e.get("qty")
            if new_qty is None or new_qty <= 0:
                continue  # unusable quantity: never priced (engine asks)
            delta = new_qty - line["qty"]
            if stock_deducted and item.get("stock", 0) - delta < 0:
                continue  # an edit never drives stock negative
            if stock_deducted:
                item["stock"] = round(item.get("stock", 0) - delta, 3)
            new_line = price_line(item, new_qty)
            diffs.append({"type": "qty_changed", "sku": sku, "name": line["name"],
                          "old_qty": line["qty"], "new_qty": new_qty,
                          "old_total": line["line_total"],
                          "new_total": new_line["line_total"]})
            line.update(new_line)
        elif action == "add" and sku not in by_sku:
            if e.get("qty") is None or e["qty"] <= 0:
                continue  # unusable quantity: never priced (engine asks)
            if stock_deducted and item.get("stock", 0) - e["qty"] < 0:
                continue  # an edit never drives stock negative
            new_line = price_line(item, e["qty"])
            if stock_deducted:
                item["stock"] = round(item.get("stock", 0) - e["qty"], 3)
            order["lines"].append(new_line)
            by_sku[sku] = new_line
            diffs.append({"type": "added", "sku": sku, "name": new_line["name"],
                          "new_qty": e["qty"], "new_total": new_line["line_total"]})
    if diffs:
        order["version"] += 1
        order["total"] = order_total(order["lines"])
        order["diffs"] = diffs
        if stock_deducted:
            _sync_money(store, order, old_total)
    return diffs, None


def _sync_money(store, order, old_total):
    """Keep the ledger, the credit balance and the order total in
    agreement after an edit to a CONFIRMED order: post the DELTA as an
    adjustment row, never rewrite history. The daily summary sums the
    ledger, so revenue tracks the orders' current totals, and a credit
    order's balance moves by exactly what the bill moved."""
    delta = order["total"] - old_total
    if not delta:
        return
    credit_added = 0
    if order.get("payment") == "credit":
        customer = store["customers"].get(order["phone"])
        if customer is not None:
            customer["credit_balance"] = \
                customer.get("credit_balance", 0) + delta
            credit_added = delta
    store["ledger"].append({"ts": time.time(), "phone": order["phone"],
                            "order_id": order["id"], "total": delta,
                            "payment": order.get("payment", "cash"),
                            "credit_added": credit_added,
                            "adjustment": True})


def _line_text(line, changed_skus=()):
    mark = " *" if line["sku"] in changed_skus else ""
    bulk = " (bulk price)" if line.get("bulk_applied") else ""
    return "%s x %s %s @ Rs %s%s = Rs %s%s" % (
        fmt_qty(line["qty"]), line["unit"], line["name"],
        line["unit_price"], bulk, line["line_total"], mark)


def render_invoice(order, customer=None, lang="en"):
    """Invoice as text. lang: 'en', 'ur' or 'both'. Changed lines (latest
    edit) are marked with * and listed in a changes section: the textual
    form of the highlighted v2 diff."""
    changed = {d["sku"] for d in order.get("diffs", []) if "sku" in d}
    name = (customer or {}).get("name", order["phone"])
    date = None
    if order.get("ts"):
        date = time.strftime("%d %b %Y %H:%M", time.localtime(order["ts"]))
    credit = None
    if customer is not None and "credit_balance" in customer:
        credit = "Rs %s of Rs %s limit" % (
            customer.get("credit_balance", 0), customer.get("credit_limit", 0))
    out = []
    if lang in ("en", "both"):
        out.append("INVOICE %s (v%s) - Kiryana Store" % (order["id"], order["version"]))
        out.append("Customer: %s (%s)" % (name, order["phone"]))
        if date:
            out.append("Date: %s" % date)
        out.append("Status: %s | Payment: %s | Delivery: %s" % (
            order["status"], order.get("payment", "cash"), order.get("delivery", "today")))
        for l in order["lines"]:
            out.append("  " + _line_text(l, changed))
        out.append("TOTAL: Rs %s" % order["total"])
        if credit:
            out.append("Credit balance: %s" % credit)
        if order.get("diffs"):
            out.append("Changes in v%s:" % order["version"])
            for d in order["diffs"]:
                out.append("  * " + _diff_text(d))
    if lang in ("ur", "both"):
        out.append("رسید %s (v%s) - کریانہ اسٹور" % (order["id"], order["version"]))
        out.append("گاہک: %s (%s)" % (name, order["phone"]))
        if date:
            out.append("تاریخ: %s" % date)
        for l in order["lines"]:
            out.append("  " + _line_text(l, changed))
        out.append("کل رقم: Rs %s" % order["total"])
        if credit:
            out.append("ادھار بیلنس: %s" % credit)
    return "\n".join(out)


def _diff_text(d):
    if d["type"] == "qty_changed":
        return "%s: %s -> %s (Rs %s -> Rs %s)" % (
            d["name"], d["old_qty"], d["new_qty"], d["old_total"], d["new_total"])
    if d["type"] == "removed":
        return "%s removed (was Rs %s)" % (d["name"], d["old_total"])
    if d["type"] == "added":
        return "%s added x %s (Rs %s)" % (d["name"], d["new_qty"], d["new_total"])
    if d["type"] == "delivery_changed":
        return "Delivery: %s -> %s" % (d["old"], d["new"])
    return str(d)


def confirmation_text(order, customer=None):
    name = (customer or {}).get("name", "")
    lines = ", ".join("%s %s %s" % (fmt_qty(l["qty"]), l["unit"], l["name"])
                      for l in order["lines"])
    return ("Order %s confirmed%s: %s. Total Rs %s. Delivery: %s. "
            "Thank you for shopping with us." % (
                order["id"], (" for " + name) if name else "", lines,
                order["total"], order.get("delivery", "today")))
