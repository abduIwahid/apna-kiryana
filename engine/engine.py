"""Engine orchestration: one incoming message -> reply + order state +
risk flags + owner-queue items, with a full trace.

Design law: the model only reads language (via an injectable extractor).
Every price, stock, credit and risk decision below is plain code.
Nothing about any specific catalog or customer is hardcoded: the store
is built from data files the judges can swap.
"""
import time

from . import catalog as cat_mod
from . import extract as extract_mod
from . import memory as mem_mod
from . import orders as ord_mod
from . import pricing
from . import risk
from .trace import Trace
from .units import normalize_quantity, fmt_qty

# public aliases for API/tests binding
catalog = cat_mod
orders = ord_mod
pricing_module = pricing
memory = mem_mod
risk_module = risk

YES_WORDS = {"han", "haan", "yes", "ok", "okay", "theek", "theek hai", "ji",
             "g", "acha", "achha", "bilkul", "sure", "confirm"}
NO_WORDS = {"nahi", "nahin", "no", "cancel", "rehne do", "rehne dein", "nope"}


def new_store(catalog_data, customers_data, rules):
    return {
        "catalog": cat_mod.load_catalog(catalog_data),
        "customers": mem_mod.load_customers(customers_data),
        "rules": rules,
        "orders": [],
        "owner_queue": [],
        "corrections": {},
        "recent": [],
        "ledger": [],
        "counters": {"order": 0, "queue": 0},
        "pending": {},
    }


def load_store(data_dir):
    import json, os
    def read(name):
        with open(os.path.join(data_dir, name)) as f:
            return json.load(f)
    return new_store(read("catalog.json"), read("customers.json"), read("rules.json"))


def _queue(store, qtype, phone, detail, order_id=None):
    store["counters"]["queue"] = store["counters"].get("queue", 0) + 1
    item = {"id": "Q-%03d" % store["counters"]["queue"], "type": qtype,
            "phone": phone, "detail": detail, "order_id": order_id,
            "status": "open", "ts": time.time()}
    store["owner_queue"].append(item)
    return item


def _context_hint(store, customer):
    items = ", ".join("%s (%s, %s)" % (i["name"], "/".join(i.get("aliases", [])),
                                       i["unit"]) for i in store["catalog"].values())
    hint = "CATALOG: " + items
    if customer and customer.get("last_order"):
        hint += "\nCUSTOMER LAST ORDER: " + mem_mod.describe_last_order(
            customer, store["catalog"])
    return hint


def _confirm_order(store, order, customer, trace):
    """Deduct stock, write the ledger, update memory. Pure code."""
    order["status"] = "confirmed"
    order["pending"] = None
    for line in order["lines"]:
        item = store["catalog"][line["sku"]]
        item["stock"] = round(item.get("stock", 0) - line["qty"], 3)
        if item["stock"] <= store["rules"].get("low_stock_threshold", 5):
            _queue(store, "low_stock", order["phone"],
                   "%s is low: %s %s left" % (item["name"], fmt_qty(item["stock"]),
                                              item["unit"]), order["id"])
            trace.flag("low_stock", item["sku"])
    credit_added = 0
    if order.get("payment") == "credit" and customer is not None:
        customer["credit_balance"] = customer.get("credit_balance", 0) + order["total"]
        credit_added = order["total"]
    store["ledger"].append({"ts": time.time(), "phone": order["phone"],
                            "order_id": order["id"], "total": order["total"],
                            "payment": order.get("payment", "cash"),
                            "credit_added": credit_added})
    if customer is not None:
        customer["last_order"] = {"days_ago": 0, "lines": [
            {"sku": l["sku"], "qty": l["qty"], "unit": l["unit"]}
            for l in order["lines"]]}
    trace.step("order_confirmed", order["id"])


def _resolve_lines(store, customer, ext_items, trace):
    """Turn extracted items into priced lines, or the FIRST blocking
    question (the brief's rule: one clear question at a time)."""
    catalog = store["catalog"]
    hist = mem_mod.history_skus(customer)
    lines, notes = [], []
    for raw_item in ext_items:
        raw = raw_item.get("raw", "")
        item, candidates, how = cat_mod.match_item(
            raw, catalog, store["corrections"], hist)
        qty = raw_item.get("quantity")
        unit = raw_item.get("unit")
        if raw_item.get("ref_last"):
            ref = None
            if item is not None:
                ref = mem_mod.last_order_line_for(customer, catalog,
                                                  category=item["category"])
            if ref is None and customer:
                for ln in (customer.get("last_order") or {}).get("lines", []):
                    ci = catalog.get(ln["sku"])
                    if ci and raw.lower() in [a.lower() for a in ci.get("aliases", [])]:
                        ref = ln
                        break
            if ref is not None:
                item = catalog[ref["sku"]]
                if qty is None:
                    qty = ref["qty"]
                if unit is None:
                    unit = ref["unit"]
                notes.append("From your last order: %s %s %s." % (
                    fmt_qty(ref["qty"]), ref["unit"], item["name"]))
                trace.step("ref_last_resolved", ref["sku"])
            elif item is None:
                return None, ("question", "I could not find that item in your "
                              "last order. Could you tell me the item name?")
        if item is None:
            return None, ("question", "Sorry, I could not match '%s' to any "
                          "item in our catalog. Could you check the name?" % raw)
        # ambiguity: ask only when history cannot break the tie AND price differs
        if len(candidates) > 1 and how in ("alias", "fuzzy"):
            top, second = candidates[0], candidates[1]
            if cat_mod.ambiguous_price_conflict(candidates) and not (
                    top["sku"] in hist and second["sku"] not in hist):
                return None, ("question",
                              "Did you mean %s (Rs %s/%s) or %s (Rs %s/%s)?" % (
                                  top["name"], top["price"], top["unit"],
                                  second["name"], second["price"], second["unit"]))
        norm = normalize_quantity(qty, unit, item["unit"])
        if "unit_conflict" in norm["flags"]:
            trace.flag("unit_conflict", raw)
            return None, ("question",
                          "Just to confirm: did you mean %s pieces of %s, or "
                          "%s dozen?" % (fmt_qty(qty), item["name"], fmt_qty(qty)))
        if norm["qty"] is None:
            return None, ("question", "How much %s would you like?" % item["name"])
        qty = norm["qty"]
        flagged, suggested = risk.quantity_sanity(
            (customer or {}).get("type", "unknown"), item["unit"], qty,
            store["rules"])
        if flagged:
            trace.flag("quantity_sanity", "%s %s" % (qty, item["unit"]))
            sug = (" Did you mean %s %s?" % (fmt_qty(suggested), item["unit"])
                   if suggested is not None else " Please confirm.")
            return None, ("question", "That is %s %s of %s, which is a lot "
                          "for a household order.%s" % (
                              fmt_qty(qty), item["unit"], item["name"], sug))
        lines.append((item, qty))
    priced = [pricing.price_line(item, qty) for item, qty in lines]
    return (priced, notes), None


def _stock_check(store, priced, trace):
    """Return (blocking_substitute_offer or None). Checks live stock."""
    for line in priced:
        item = store["catalog"][line["sku"]]
        if line["qty"] > item.get("stock", 0):
            subs = cat_mod.find_substitutes(item, store["catalog"])
            trace.flag("out_of_stock", line["sku"])
            if subs:
                sub = subs[0]
                diff = pricing.substitute_diff(item, sub, line["qty"])
                if diff["cheaper_by"]:
                    msg = ("%s is out of stock. %s is Rs %s cheaper "
                           "(Rs %s vs Rs %s per %s). OK?" % (
                               item["name"], sub["name"], fmt_qty(diff["cheaper_by"]),
                               sub["price"], item["price"], item["unit"]))
                else:
                    msg = ("%s is out of stock. %s is available at Rs %s "
                           "per %s (Rs %s difference). OK?" % (
                               item["name"], sub["name"], sub["price"],
                               sub["unit"], fmt_qty(abs(diff["per_unit"]))))
                return {"from_sku": item["sku"], "to_sku": sub["sku"],
                        "qty": line["qty"], "message": msg}
            return {"from_sku": item["sku"], "to_sku": None, "qty": line["qty"],
                    "message": "%s is out of stock and no substitute is "
                               "available right now." % item["name"]}
    return None


def process_message(store, phone, text, now_ts=None, extractor=None, trace=None):
    now_ts = now_ts if now_ts is not None else time.time()
    trace = trace or Trace()
    phone_n = risk.normalize_phone(phone)
    customer = mem_mod.get_customer(store["customers"], phone_n)
    is_new_number = customer is None
    result = {"kind": None, "reply": "", "order": None, "flags": [],
              "owner_items": [], "trace": None}
    trace.step("received", {"phone": phone_n, "channel_text": text})

    # --- resume a pending substitute offer on a yes/no reply -------------
    pending = store["pending"].get(phone_n)
    low = " ".join((text or "").lower().strip().split())
    if pending and pending.get("type") == "substitute":
        order = ord_mod.find_order(store, pending["order_id"])
        if low in YES_WORDS:
            sub_item = store["catalog"][pending["to_sku"]]
            line = pricing.price_line(sub_item, pending["qty"])
            order["lines"].append(line)
            order["total"] = pricing.order_total(order["lines"])
            store["pending"].pop(phone_n, None)
            _confirm_order(store, order, customer, trace)
            result.update(kind="confirmed", order=order,
                          reply="Done, I have added %s instead. %s" % (
                              sub_item["name"],
                              ord_mod.confirmation_text(order, customer)))
            result["trace"] = trace.to_dict()
            return result
        if low in NO_WORDS:
            store["pending"].pop(phone_n, None)
            order["lines"] = [l for l in order["lines"]
                              if l["sku"] != pending["from_sku"]]
            order["total"] = pricing.order_total(order["lines"])
            _confirm_order(store, order, customer, trace)
            result.update(kind="confirmed", order=order,
                          reply="No problem, I removed that item. %s" % (
                              ord_mod.confirmation_text(order, customer)))
            result["trace"] = trace.to_dict()
            return result

    # --- extraction (the model's only job) ------------------------------
    extractor = extractor or extract_mod.extract_message
    try:
        ext, usage = extractor(text, _context_hint(store, customer))
    except extract_mod.GroqUnavailable as e:
        result.update(kind="error", reply="System note: %s" % e)
        result["trace"] = trace.to_dict()
        return result
    trace.step("extracted", ext)
    trace.add_tokens(usage)
    intent = ext.get("intent", "order")

    # --- complaints and out-of-scope: route to the owner -----------------
    if risk.looks_like_complaint(text, ext, store["rules"]) or \
            intent in ("complaint", "question", "other"):
        qtype = "complaint" if (intent == "complaint" or
                                risk.looks_like_complaint(text, ext, store["rules"])) \
            else "customer_message"
        item = _queue(store, qtype, phone_n,
                      "Customer message routed to owner: %s" % text)
        trace.flag(qtype, text)
        result.update(kind="routed", owner_items=[item], reply=(
            "I am sorry about that. I have passed your message to the shop "
            "owner, who will contact you directly." if qtype == "complaint"
            else "I have passed your message to the shop owner, who will "
                 "reply to you directly."))
        result["trace"] = trace.to_dict()
        return result

    # --- post-confirmation edits ------------------------------------------
    if intent == "edit":
        return _handle_edit(store, phone_n, customer, ext, trace, result)

    # --- new order ----------------------------------------------------------
    resolved, blocking = _resolve_lines(store, customer, ext.get("items", []), trace)
    if blocking is not None:
        result.update(kind="clarification", reply=blocking[1])
        result["trace"] = trace.to_dict()
        return result
    priced, notes = resolved

    # duplicate guard (same order inside the window)
    sig = risk.order_signature(priced)
    window = store["rules"].get("duplicate_window_seconds", 120)
    if risk.is_duplicate(store["recent"], phone_n, sig, now_ts, window):
        trace.flag("duplicate_order", sig)
        result.update(kind="duplicate", reply=(
            "This is the same order you sent a moment ago, so I have not "
            "placed it twice. Your first order is being processed."))
        result["trace"] = trace.to_dict()
        return result
    store["recent"].append({"phone": phone_n, "signature": sig, "ts": now_ts})
    store["recent"] = [r for r in store["recent"] if now_ts - r["ts"] <= window * 10]

    payment = ext.get("payment") or "cash"
    order = ord_mod.create_order(store, phone_n, [], payment=payment)

    # stock / substitute gate
    offer = _stock_check(store, priced, trace)
    if offer is not None:
        kept = [l for l in priced if l["sku"] != offer["from_sku"]]
        order["lines"] = kept
        order["total"] = pricing.order_total(kept)
        order["status"] = "needs_clarification"
        if offer["to_sku"]:
            order["pending"] = {"type": "substitute", **offer}
            store["pending"][phone_n] = {"type": "substitute",
                                         "order_id": order["id"], **offer}
            prefix = (" ".join(notes) + " ") if notes else ""
            result.update(kind="substitute_offer", order=order,
                          reply=prefix + offer["message"])
        else:
            _queue(store, "out_of_stock", phone_n, offer["message"], order["id"])
            result.update(kind="clarification", order=order, reply=offer["message"])
        result["trace"] = trace.to_dict()
        return result
    order["lines"] = priced
    order["total"] = pricing.order_total(priced)

    # credit gate (code, never the model)
    decision = risk.credit_decision(customer, is_new_number, order["total"],
                                    payment, store["rules"])
    if decision == "owner_approval":
        order["status"] = "pending_owner"
        item = _queue(store, "credit_approval", phone_n,
                      "New number %s requested a Rs %s order on credit. "
                      "Approve?" % (phone_n, order["total"]), order["id"])
        trace.flag("credit_owner_approval", order["id"])
        result.update(kind="owner_approval_pending", order=order,
                      owner_items=[item], reply=(
                          "Your order totals Rs %s. Because this is a new "
                          "number asking for credit, I have sent it to the "
                          "owner for approval. We will confirm shortly."
                          % order["total"]))
        result["trace"] = trace.to_dict()
        return result
    if decision == "over_limit":
        item = _queue(store, "credit_over_limit", phone_n,
                      "Credit order Rs %s exceeds limit (balance Rs %s of "
                      "Rs %s)" % (order["total"], customer.get("credit_balance", 0),
                                  customer.get("credit_limit", 0)), order["id"])
        order["status"] = "pending_owner"
        trace.flag("credit_over_limit", order["id"])
        result.update(kind="over_limit", order=order, owner_items=[item], reply=(
            "This order (Rs %s) would take your credit balance over your "
            "limit of Rs %s (current balance Rs %s). I have informed the "
            "owner, who can approve it." % (
                order["total"], customer.get("credit_limit", 0),
                customer.get("credit_balance", 0))))
        result["trace"] = trace.to_dict()
        return result

    _confirm_order(store, order, customer, trace)
    prefix = (" ".join(notes) + " ") if notes else ""
    result.update(kind="confirmed", order=order,
                  reply=prefix + ord_mod.confirmation_text(order, customer))
    result["trace"] = trace.to_dict()
    return result


def _handle_edit(store, phone_n, customer, ext, trace, result):
    order = ord_mod.latest_order_for(store, phone_n)
    if order is None:
        result.update(kind="clarification",
                      reply="I could not find a recent order for your number.")
        result["trace"] = trace.to_dict()
        return result
    if order["status"] in ord_mod.BLOCKED:
        item = _queue(store, "packed_edit_attempt", phone_n,
                      "Customer tried to edit %s after it was %s: change NOT "
                      "applied silently." % (order["id"], order["status"]),
                      order["id"])
        trace.flag("packed_edit_blocked", order["id"])
        result.update(kind="edit_blocked", order=order, owner_items=[item],
                      reply=("Your order %s is already %s, so I cannot change "
                             "it directly. I have informed the owner, who "
                             "will help you." % (order["id"], order["status"])))
        result["trace"] = trace.to_dict()
        return result
    resolved = []
    for e in ext.get("edits", []):
        if e.get("action") == "set_delivery":
            resolved.append({"action": "set_delivery", "value": e.get("value")})
            continue
        item, _c, _h = cat_mod.match_item(e.get("raw", ""), store["catalog"],
                                          store["corrections"],
                                          [l["sku"] for l in order["lines"]])
        if item is None:
            continue
        entry = {"action": e["action"], "sku": item["sku"]}
        if e.get("action") in ("set_qty", "add"):
            norm = normalize_quantity(e.get("quantity"), e.get("unit"),
                                      item["unit"])
            entry["qty"] = norm["qty"]
        resolved.append(entry)
    diffs, blocked = ord_mod.apply_edits(store, order, resolved, store["catalog"])
    trace.step("edits_applied", diffs)
    result.update(kind="edit_applied", order=order,
                  reply="Updated. Here is your revised invoice:\n" +
                        ord_mod.render_invoice(order, customer, "en"))
    result["trace"] = trace.to_dict()
    return result


def process_audio(store, phone, audio_bytes, filename="note.ogg",
                  transcriber=None, **kw):
    transcriber = transcriber or extract_mod.transcribe_audio
    text, _usage = transcriber(audio_bytes, filename)
    trace = Trace()
    trace.step("transcribed", text)
    return process_message(store, phone, text, trace=trace, **kw)


def process_image(store, phone, image_bytes, reader=None, **kw):
    reader = reader or extract_mod.read_handwritten_list
    text, _usage = reader(image_bytes)
    trace = Trace()
    trace.step("ocr_text", text)
    return process_message(store, phone, text, trace=trace, **kw)


def owner_resolve(store, queue_id, approve=True):
    """Owner one-tap decision on a queue item. Approving a credit request
    confirms the parked order (stock + ledger handled in code)."""
    for item in store["owner_queue"]:
        if item["id"] == queue_id and item["status"] == "open":
            item["status"] = "approved" if approve else "rejected"
            if item["type"] == "credit_approval" and item.get("order_id"):
                order = ord_mod.find_order(store, item["order_id"])
                if order is not None and order["status"] == "pending_owner":
                    if approve:
                        cust = mem_mod.get_customer(store["customers"],
                                                    order["phone"])
                        _confirm_order(store, order, cust, Trace())
                    else:
                        order["status"] = "cancelled"
            return item
    return None


def apply_correction(store, raw_term, sku):
    """Owner correction: learn that a raw term means this SKU, permanently."""
    if sku in store["catalog"]:
        store["corrections"][" ".join(raw_term.lower().split())] = sku
        return True
    return False


def daily_summary(store):
    sales = store["ledger"]
    revenue = sum(s["total"] for s in sales)
    credit_out = sum(c.get("credit_balance", 0) for c in store["customers"].values())
    return {"orders": len(sales), "revenue": revenue,
            "credit_outstanding": credit_out,
            "open_owner_items": len([q for q in store["owner_queue"]
                                      if q["status"] == "open"])}
