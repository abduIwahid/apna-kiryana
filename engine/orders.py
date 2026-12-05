"""Order lifecycle, edits with highlighted diffs, invoices, ledger text.

Lifecycle: new -> confirmed -> packed -> delivered.
Edits are allowed on new/confirmed orders and touch ONLY affected lines.
An edit on a packed or delivered order is never applied silently: it is
blocked and the owner is alerted (brief requirement).
"""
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
             "diffs": [], "pending": None}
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
    Stock is adjusted by the delta of each change."""
    if order["status"] in BLOCKED:
        return [], "order_%s" % order["status"]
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
            item["stock"] = round(item.get("stock", 0) + line["qty"], 3)
            order["lines"] = [l for l in order["lines"] if l["sku"] != sku]
            diffs.append({"type": "removed", "sku": sku, "name": line["name"],
                          "old_qty": line["qty"], "old_total": line["line_total"]})
        elif action == "set_qty" and sku in by_sku:
            line = by_sku[sku]
            new_qty = e["qty"]
            delta = new_qty - line["qty"]
            item["stock"] = round(item.get("stock", 0) - delta, 3)
            new_line = price_line(item, new_qty)
            diffs.append({"type": "qty_changed", "sku": sku, "name": line["name"],
                          "old_qty": line["qty"], "new_qty": new_qty,
                          "old_total": line["line_total"],
                          "new_total": new_line["line_total"]})
            line.update(new_line)
        elif action == "add" and sku not in by_sku:
            new_line = price_line(item, e["qty"])
            item["stock"] = round(item.get("stock", 0) - e["qty"], 3)
            order["lines"].append(new_line)
            by_sku[sku] = new_line
            diffs.append({"type": "added", "sku": sku, "name": new_line["name"],
                          "new_qty": e["qty"], "new_total": new_line["line_total"]})
    if diffs:
        order["version"] += 1
        order["total"] = order_total(order["lines"])
        order["diffs"] = diffs
    return diffs, None


def _line_text(line, changed_skus=()):
    mark = " *" if line["sku"] in changed_skus else ""
    return "%s x %s %s @ Rs %s = Rs %s%s" % (
        fmt_qty(line["qty"]), line["unit"], line["name"],
        line["unit_price"], line["line_total"], mark)


def render_invoice(order, customer=None, lang="en"):
    """Invoice as text. lang: 'en', 'ur' or 'both'. Changed lines (latest
    edit) are marked with * and listed in a changes section: the textual
    form of the highlighted v2 diff."""
    changed = {d["sku"] for d in order.get("diffs", []) if "sku" in d}
    name = (customer or {}).get("name", order["phone"])
    out = []
    if lang in ("en", "both"):
        out.append("INVOICE %s (v%s) - Kiryana Store" % (order["id"], order["version"]))
        out.append("Customer: %s (%s)" % (name, order["phone"]))
        out.append("Status: %s | Payment: %s | Delivery: %s" % (
            order["status"], order.get("payment", "cash"), order.get("delivery", "today")))
        for l in order["lines"]:
            out.append("  " + _line_text(l, changed))
        out.append("TOTAL: Rs %s" % order["total"])
        if order.get("diffs"):
            out.append("Changes in v%s:" % order["version"])
            for d in order["diffs"]:
                out.append("  * " + _diff_text(d))
    if lang in ("ur", "both"):
        out.append("رسید %s (v%s) - کریانہ اسٹور" % (order["id"], order["version"]))
        out.append("گاہک: %s (%s)" % (name, order["phone"]))
        for l in order["lines"]:
            out.append("  " + _line_text(l, changed))
        out.append("کل رقم: Rs %s" % order["total"])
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
