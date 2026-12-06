"""Engine orchestration: one incoming message -> reply + order state +
risk flags + owner-queue items, with a full trace.

Design law: the model only reads language (via an injectable extractor).
Every price, stock, credit and risk decision below is plain code.
Nothing about any specific catalog or customer is hardcoded: the store
is built from data files the judges can swap.
"""
import difflib
import re
import time

from . import catalog as cat_mod
from . import counter as counter_mod
from . import extract as extract_mod
from . import memory as mem_mod
from . import orders as ord_mod
from . import pricing
from . import risk
from .trace import Trace
from .units import normalize_quantity, fmt_qty, parse_number, UNIT_MAP

# public aliases for API/tests binding
catalog = cat_mod
counter = counter_mod
orders = ord_mod
pricing_module = pricing
memory = mem_mod
risk_module = risk

# An extracted item below this confidence is never ordered on a guess:
# the engine asks one clarifying question about that item instead.
CONFIDENCE_THRESHOLD = 0.6

# Yes/no intent for short replies to a pending question (e.g. a parked
# substitute offer). Judges and customers answer in natural sentences
# ("Han, Tarang hi laga dein"), so detection is token/phrase based over
# the whole reply, never a whole-string comparison. Latin + Urdu script.
YES_WORDS = {"han", "haan", "yes", "ok", "okay", "theek", "ji",
             "g", "acha", "achha", "bilkul", "sure", "confirm",
             "ہاں", "جی", "ٹھیک", "بالکل", "اچھا"}
NO_WORDS = {"nahi", "nahin", "no", "cancel", "nope",
            "نہیں", "نہ", "رہنے"}
YES_PHRASES = {"theek hai", "theek hy", "laga dein", "laga do",
               "bhej dein", "bhej do", "kar dein", "kar do",
               "ٹھیک ہے"}
NO_PHRASES = {"rehne dein", "rehne do", "nahi chahiye", "nahin chahiye",
              "mat dein", "mat bhejo", "رہنے دو", "نہیں چاہیے"}

_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


def _yes_no(text):
    """Classify a reply as 'yes' / 'no' / None.

    Priority: ANY no signal (phrase or single token) vetoes every yes
    signal — when a reply carries both, NO wins, because an ambiguous
    reply is never read as consent to a money-affecting change."""
    tokens = _TOKEN_RE.findall((text or "").lower())
    if not tokens:
        return None
    joined = " " + " ".join(tokens) + " "

    def has(phrases):
        return any((" " + p + " ") in joined for p in phrases)

    if has(NO_PHRASES):
        return "no"
    if any(t in NO_WORDS for t in tokens):
        return "no"
    if has(YES_PHRASES):
        return "yes"
    if any(t in YES_WORDS for t in tokens):
        return "yes"
    return None


def _catalog_tokens(store):
    toks = set()
    for item in store["catalog"].values():
        for name in [item["name"]] + list(item.get("aliases", [])):
            toks.update(_TOKEN_RE.findall(str(name).lower()))
    return toks


def _is_plausible_answer(store, pending, text):
    """A parked substitute offer may only claim a reply that is
    plausibly JUST an answer to that offer:
      - no complaint keywords (a complaint takes precedence and is
        routed to the owner, never read as a verdict);
      - no new-order content: no quantities, no unit words, and no
        catalog item other than the two the offer itself names (the
        out-of-stock item and the substitute — naming the substitute
        back, 'Han, Tarang hi laga dein', is still just an answer);
      - and the reply is short, or starts with a yes/no word.
    Anything else falls through to the normal pipeline with the
    offer still parked, so a fresh order or a complaint in the next
    message is never swallowed by the resume branch."""
    if risk.looks_like_complaint(text, {}, store["rules"]):
        return False
    tokens = _TOKEN_RE.findall((text or "").lower())
    if not tokens:
        return False
    allowed = set()
    for sku in (pending.get("from_sku"), pending.get("to_sku")):
        item = store["catalog"].get(sku or "")
        if item:
            for name in [item["name"]] + list(item.get("aliases", [])):
                allowed.update(_TOKEN_RE.findall(str(name).lower()))
    catalog_tokens = _catalog_tokens(store)
    for tok in tokens:
        if tok in allowed:
            continue
        if parse_number(tok) is not None or tok in UNIT_MAP \
                or tok in catalog_tokens:
            return False
    if len(tokens) <= 6:
        return True
    return tokens[0] in YES_WORDS or tokens[0] in NO_WORDS


def _is_receipt_answer(store, text):
    """A parked photo/list receipt may only be claimed by a reply that
    is plausibly JUST a yes/no to that receipt: no complaint, and no
    new-order content at all (no quantities, no unit words, no catalog
    words — the receipt spans several items, so any item word means
    the customer is saying something new, which the normal pipeline
    must hear with the receipt still parked)."""
    if risk.looks_like_complaint(text, {}, store["rules"]):
        return False
    tokens = _TOKEN_RE.findall((text or "").lower())
    if not tokens:
        return False
    catalog_tokens = _catalog_tokens(store)
    for tok in tokens:
        if parse_number(tok) is not None or tok in UNIT_MAP \
                or tok in catalog_tokens:
            return False
    if len(tokens) <= 6:
        return True
    return tokens[0] in YES_WORDS or tokens[0] in NO_WORDS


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
        "traces": [],
        "counters": {"order": 0, "queue": 0},
        "pending": {},
        "settings": {"payment_provider": "Raast", "payment_handle": ""},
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


TRACE_CAP = 200


def _persist_trace(store, result):
    """Keep each message's trace in the store (capped) so it stays
    inspectable after the call returns, not just in the reply."""
    tr = result.get("trace") if result else None
    if tr is None:
        return
    traces = store.setdefault("traces", [])
    traces.append(tr)
    del traces[:-TRACE_CAP]


def _extraction_failed(store, phone_n, raw_label, trace, result, err):
    """Model-failure safety: never crash, never invent an extraction.
    The raw message is held for the owner; the customer gets a safe
    reply that promises a human check."""
    item = _queue(store, "extraction_failed", phone_n,
                  "Message could not be read automatically; held for "
                  "the owner: %s" % raw_label)
    trace.flag("extraction_failed", "%s: %s" % (type(err).__name__, err))
    trace.step("extraction_failed", str(err))
    result.update(kind="extraction_failed", owner_items=[item], reply=(
        "Sorry, I could not read that message clearly. I have passed "
        "it to the shop owner, who will check it and reply to you."))
    result["trace"] = trace.to_dict()
    return result


def _credit_gate(store, order, customer, is_new_number, trace):
    """The credit decision for an order that is about to be confirmed.
    EVERY confirmation path runs this gate (new order, substitute
    resume, any future path) — no route to _confirm_order skips it.
    Returns None when the order may confirm, else a result fragment
    (kind/reply/owner_items) with the order parked for the owner."""
    decision = risk.credit_decision(customer, is_new_number, order["total"],
                                    order.get("payment", "cash"),
                                    store["rules"])
    if decision == "owner_approval":
        order["status"] = "pending_owner"
        item = _open_queue_item(store, "credit_approval", order["id"])
        if item is None:
            item = _queue(store, "credit_approval", order["phone"],
                          "New number %s requested a Rs %s order on credit. "
                          "Approve?" % (order["phone"], order["total"]),
                          order["id"])
        trace.flag("credit_owner_approval", order["id"])
        return {"kind": "owner_approval_pending", "owner_items": [item],
                "reply": ("Your order totals Rs %s. Because this is a new "
                          "number asking for credit, I have sent it to the "
                          "owner for approval. We will confirm shortly."
                          % order["total"])}
    if decision == "over_limit":
        order["status"] = "pending_owner"
        item = _open_queue_item(store, "credit_over_limit", order["id"])
        if item is None:
            item = _queue(store, "credit_over_limit", order["phone"],
                          "Credit order Rs %s exceeds limit (balance Rs %s "
                          "of Rs %s)" % (order["total"],
                                         customer.get("credit_balance", 0),
                                         customer.get("credit_limit", 0)),
                          order["id"])
        trace.flag("credit_over_limit", order["id"])
        return {"kind": "over_limit", "owner_items": [item],
                "reply": ("This order (Rs %s) would take your credit "
                          "balance over your limit of Rs %s (current "
                          "balance Rs %s). I have informed the owner, who "
                          "can approve it." % (
                              order["total"], customer.get("credit_limit", 0),
                              customer.get("credit_balance", 0)))}
    return None


def _open_queue_item(store, qtype, order_id):
    for q in store["owner_queue"]:
        if q["type"] == qtype and q.get("order_id") == order_id \
                and q["status"] == "open":
            return q
    return None


def _finalize_order(store, order, customer, is_new_number, trace):
    """Shared confirmation pipeline for paths that resume a parked
    order (the substitute yes/no branch): credit gate first, then a
    stock re-check (the parked lines were never reserved, so stock may
    have moved), then _confirm_order. Returns None when confirmed,
    else a result fragment with the order parked or held."""
    gate = _credit_gate(store, order, customer, is_new_number, trace)
    if gate is not None:
        return gate
    for line in order["lines"]:
        item = store["catalog"][line["sku"]]
        if line["qty"] > item.get("stock", 0):
            order["status"] = "needs_clarification"
            q = _queue(store, "out_of_stock", order["phone"],
                       "%s went out of stock before the order could be "
                       "confirmed." % item["name"], order["id"])
            trace.flag("out_of_stock", line["sku"])
            return {"kind": "clarification", "owner_items": [q],
                    "reply": ("Sorry, %s just went out of stock. I have "
                              "informed the owner, who will help you."
                              % item["name"])}
    _confirm_order(store, order, customer, trace)
    return None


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
                            "channel": order.get("channel", "whatsapp"),
                            "credit_added": credit_added})
    if customer is not None and order["lines"]:
        # Memory is only replaced by a real order with lines — an
        # empty confirmation must never wipe 'same as last time'.
        customer["last_order"] = {"days_ago": 0, "lines": [
            {"sku": l["sku"], "qty": l["qty"], "unit": l["unit"]}
            for l in order["lines"]]}
    trace.step("order_confirmed", order["id"])


def _resolve_lines(store, customer, ext_items, trace, defer_ambiguity=False):
    """Turn extracted items into priced lines, or the FIRST blocking
    question (the brief's rule: one clear question at a time).

    defer_ambiguity is set for a credit order from a brand-new number:
    the risk gate outranks matching ambiguity there (brief tie-break:
    Risk first) because the order will be parked UNCONFIRMED for the
    owner, who sees and can correct the chosen item. Nothing is
    confirmed or charged on a deferred tie."""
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
        # ambiguity: ask only when history cannot break the tie AND price
        # differs. An EXACT alias shared by two SKUs ("chawal" is an
        # exact alias of both rices) is a real tie too: without a
        # history preference the choice changes money, so ask.
        if len(candidates) > 1 and how in ("exact", "alias", "fuzzy") \
                and not defer_ambiguity:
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
        if norm["qty"] is None or norm["qty"] <= 0:
            # A missing, zero or negative quantity is never priced:
            # -5 kg would confirm at a negative total and ADD stock.
            # One clear question instead, exactly like a missing qty.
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
            subs = cat_mod.find_substitutes(item, store["catalog"],
                                             min_qty=line["qty"])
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
    """Public entry: run one message, then persist its trace in the
    store so the pipeline stays inspectable after the call."""
    result = _process_message(store, phone, text, now_ts=now_ts,
                              extractor=extractor, trace=trace)
    _persist_trace(store, result)
    return result


def _process_message(store, phone, text, now_ts=None, extractor=None, trace=None):
    now_ts = now_ts if now_ts is not None else time.time()
    trace = trace or Trace()
    phone_n = risk.normalize_phone(phone)
    customer = mem_mod.get_customer(store["customers"], phone_n)
    is_new_number = customer is None
    result = {"kind": None, "reply": "", "order": None, "flags": [],
              "owner_items": [], "trace": None}
    trace.step("received", {"phone": phone_n, "channel_text": text})

    # --- resume a pending photo/list receipt on a yes/no reply -----------
    pending = store["pending"].get(phone_n)
    if pending and pending.get("type") == "receipt":
        order = ord_mod.find_order(store, pending["order_id"])
        # Only a reply that is plausibly just the verdict may claim
        # the receipt; anything else falls through to the normal
        # pipeline with the receipt still parked.
        verdict = _yes_no(text) if order is not None and \
            _is_receipt_answer(store, text) else None
        if verdict == "yes":
            store["pending"].pop(phone_n, None)
            order["pending"] = None
            # shared pipeline: credit gate + stock re-check, then confirm
            frag = _finalize_order(store, order, customer, is_new_number, trace)
            if frag is not None:
                result.update(order=order, **frag)
            else:
                result.update(kind="confirmed", order=order,
                              reply=ord_mod.confirmation_text(order, customer))
            result["trace"] = trace.to_dict()
            return result
        if verdict == "no":
            store["pending"].pop(phone_n, None)
            order["pending"] = None
            order["status"] = "cancelled"
            result.update(kind="clarification", order=order, reply=(
                "No problem, I have cancelled that order (%s). Let me "
                "know what you would like instead." % order["id"]))
            result["trace"] = trace.to_dict()
            return result

    # --- resume a pending substitute offer on a yes/no reply -------------
    pending = store["pending"].get(phone_n)
    if pending and pending.get("type") == "substitute":
        order = ord_mod.find_order(store, pending["order_id"])
        # The resume branch may only claim a message that is plausibly
        # just an answer to the offer; a complaint or a fresh order in
        # the next message falls through to the normal pipeline below
        # (the offer stays parked) instead of being read as a verdict.
        verdict = _yes_no(text) if order is not None and \
            _is_plausible_answer(store, pending, text) else None
        if verdict == "yes":
            sub_item = store["catalog"][pending["to_sku"]]
            existing = next((l for l in order["lines"]
                             if l["sku"] == sub_item["sku"]), None)
            if existing is not None:
                # Merge into the line the order already has for this
                # SKU — a duplicate line would corrupt later edits,
                # which address lines by SKU.
                merged = pricing.price_line(
                    sub_item, round(existing["qty"] + pending["qty"], 3))
                existing.update(merged)
            else:
                order["lines"].append(
                    pricing.price_line(sub_item, pending["qty"]))
            order["total"] = pricing.order_total(order["lines"])
            store["pending"].pop(phone_n, None)
            order["pending"] = None
            # shared pipeline: credit gate + stock re-check, then confirm
            frag = _finalize_order(store, order, customer, is_new_number, trace)
            if frag is not None:
                result.update(order=order, **frag)
            else:
                result.update(kind="confirmed", order=order,
                              reply="Done, I have added %s instead. %s" % (
                                  sub_item["name"],
                                  ord_mod.confirmation_text(order, customer)))
            result["trace"] = trace.to_dict()
            return result
        if verdict == "no":
            store["pending"].pop(phone_n, None)
            order["pending"] = None
            order["lines"] = [l for l in order["lines"]
                              if l["sku"] != pending["from_sku"]]
            order["total"] = pricing.order_total(order["lines"])
            if not order["lines"]:
                order["status"] = "cancelled"
                result.update(kind="clarification", order=order, reply=(
                    "No problem, I have removed that item. Let me know "
                    "what else you would like."))
                result["trace"] = trace.to_dict()
                return result
            frag = _finalize_order(store, order, customer, is_new_number, trace)
            if frag is not None:
                result.update(order=order, **frag)
            else:
                result.update(kind="confirmed", order=order,
                              reply="No problem, I removed that item. %s" % (
                                  ord_mod.confirmation_text(order, customer)))
            result["trace"] = trace.to_dict()
            return result

    # --- extraction (the model's only job) ------------------------------
    extractor = extractor or extract_mod.extract_message
    try:
        ext, usage = extractor(text, _context_hint(store, customer))
        if not isinstance(ext, dict):
            raise extract_mod.GroqUnavailable(
                "extractor returned an unreadable result")
    except Exception as e:
        # No key, network failure, timeout, unreadable model output:
        # hold the message for the owner, never crash, never invent.
        return _extraction_failed(store, phone_n, text, trace, result, e)
    trace.step("extracted", ext)
    trace.add_tokens(usage)
    trace.set_model("extraction", extract_mod.EXTRACT_MODEL)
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
    # Routing guard: the model sometimes labels an edit as "order" and
    # parks the quantity change in items (live probe 4,
    # brain/ML_PROBES.md: "rice 5 kilo kar do aur anday hata do"). A
    # non-empty edits array plus an existing order this could target
    # means the message IS an edit, whatever the intent label says;
    # _handle_edit folds any matching items into set_qty edits. With
    # no targetable order, today's behaviour stands untouched.
    if intent == "edit" or (ext.get("edits") and
                            _edit_target(store, phone_n) is not None):
        if intent != "edit":
            trace.flag("edit_routed_by_guard", intent)
        return _handle_edit(store, phone_n, customer, ext, trace, result)

    # --- new order ----------------------------------------------------------
    # Low-confidence extraction: ask ONE question about the unclear item
    # instead of guessing (a money-affecting detail is never invented).
    for raw_item in ext.get("items", []):
        conf = raw_item.get("confidence")
        try:
            conf = float(conf) if conf is not None else None
        except (TypeError, ValueError):
            conf = None
        if conf is not None and conf < CONFIDENCE_THRESHOLD:
            trace.flag("low_confidence", raw_item.get("raw"))
            result.update(kind="clarification", reply=(
                "I want to be sure I read your list right: one item was "
                "not clear ('%s'). Could you confirm what you meant by "
                "it?" % raw_item.get("raw", "")))
            result["trace"] = trace.to_dict()
            return result

    if not ext.get("items"):
        # An order with no items is not an order: never confirm an
        # empty Rs 0 order (which also used to wipe the customer's
        # remembered last order). One clear question instead.
        trace.flag("empty_extraction", intent)
        result.update(kind="clarification", reply=(
            "What would you like to order? Please tell me the items "
            "and quantities."))
        result["trace"] = trace.to_dict()
        return result

    payment = ext.get("payment") or "cash"
    defer_ambiguity = (payment == "credit" and is_new_number)
    resolved, blocking = _resolve_lines(store, customer, ext.get("items", []),
                                        trace, defer_ambiguity=defer_ambiguity)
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

    order = ord_mod.create_order(store, phone_n, priced, payment=payment)

    # Credit gate BEFORE the stock gate (code, never the model): a
    # credit order that must be parked for the owner never discusses
    # substitutes and never confirms, whatever the stock picture is.
    # The resume path re-runs this same gate via _finalize_order.
    gate = _credit_gate(store, order, customer, is_new_number, trace)
    if gate is not None:
        result.update(order=order, **gate)
        result["trace"] = trace.to_dict()
        return result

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

    _confirm_order(store, order, customer, trace)
    prefix = (" ".join(notes) + " ") if notes else ""
    result.update(kind="confirmed", order=order,
                  reply=prefix + ord_mod.confirmation_text(order, customer))
    result["trace"] = trace.to_dict()
    return result


def _edit_target(store, phone_n):
    """The customer's latest order if an edit could target it, else
    None. Packed/delivered orders count as targets: _handle_edit
    blocks those and alerts the owner (the brief's rule) instead of
    silently opening a new order. Cancelled orders are not targets."""
    order = ord_mod.latest_order_for(store, phone_n)
    if order is None or order["status"] == "cancelled":
        return None
    return order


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
    if order["status"] == "pending_owner":
        # Parked for the owner's credit decision: the customer cannot
        # edit it underneath the number the owner is about to approve.
        item = _queue(store, "parked_edit_attempt", phone_n,
                      "Customer tried to edit %s while it waits for the "
                      "owner's credit decision: change NOT applied."
                      % order["id"], order["id"])
        trace.flag("parked_edit_blocked", order["id"])
        result.update(kind="edit_blocked", order=order, owner_items=[item],
                      reply=("Your order %s is waiting for the owner's "
                             "approval, so it cannot be changed until the "
                             "owner decides. I have informed the owner."
                             % order["id"]))
        result["trace"] = trace.to_dict()
        return result
    if order["status"] == "cancelled":
        result.update(kind="clarification", order=order, reply=(
            "That order was cancelled, so there is nothing to change. "
            "You can place a new order whenever you like."))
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
    # Fold items into edits (probe 4): a quantity change the model
    # parked in items is a set_qty when it names a line already on the
    # order, and an addition when it names anything else (apply_edits
    # supports add). Items that match nothing, or carry no quantity,
    # are noted in the trace — never dropped silently, and never
    # allowed to become a new order.
    order_skus = [l["sku"] for l in order["lines"]]
    for raw_item in ext.get("items", []):
        item, _c, _h = cat_mod.match_item(raw_item.get("raw", ""),
                                          store["catalog"],
                                          store["corrections"], order_skus)
        if item is None:
            trace.flag("edit_item_unmatched", raw_item.get("raw"))
            continue
        norm = normalize_quantity(raw_item.get("quantity"),
                                  raw_item.get("unit"), item["unit"])
        if norm["qty"] is None:
            trace.flag("edit_item_no_qty", raw_item.get("raw"))
            continue
        action = "set_qty" if item["sku"] in order_skus else "add"
        resolved.append({"action": action, "sku": item["sku"],
                         "qty": norm["qty"]})
        trace.step("edit_item_folded", {"sku": item["sku"],
                                        "action": action,
                                        "qty": norm["qty"]})
    # Gates (missing/non-positive qty, sanity, stock): the same
    # discipline as the order path. A set_qty/add with no usable
    # quantity is ONE question, never a crash and never a priced line;
    # an implausible quantity gets the sanity question; and a change
    # the stock on hand cannot cover is refused — an edit must never
    # drive stock negative the way a new order never could.
    by_sku_now = {l["sku"]: l for l in order["lines"]}
    for entry in resolved:
        if entry["action"] not in ("set_qty", "add"):
            continue
        item = store["catalog"][entry["sku"]]
        qty = entry.get("qty")
        if qty is None or qty <= 0:
            trace.flag("edit_qty_unusable", entry["sku"])
            result.update(kind="clarification", order=order, reply=(
                "How much %s would you like? Your order is unchanged."
                % item["name"]))
            result["trace"] = trace.to_dict()
            return result
        flagged, suggested = risk.quantity_sanity(
            (customer or {}).get("type", "unknown"), item["unit"], qty,
            store["rules"])
        if flagged:
            trace.flag("quantity_sanity_edit",
                       "%s %s" % (qty, item["unit"]))
            sug = (" Did you mean %s %s?" % (fmt_qty(suggested),
                                             item["unit"])
                   if suggested is not None else " Please confirm.")
            result.update(kind="clarification", order=order, reply=(
                "That change would make it %s %s of %s, which is a lot "
                "for a household order.%s Your order is unchanged." % (
                    fmt_qty(qty), item["unit"], item["name"], sug)))
            result["trace"] = trace.to_dict()
            return result
        if order["status"] == "confirmed":
            # Stock was already deducted for this order: only the
            # DELTA between the new and current quantity needs cover.
            current = by_sku_now[entry["sku"]]["qty"] if (
                entry["action"] == "set_qty"
                and entry["sku"] in by_sku_now) else 0
            needed = qty - current
        else:
            # Unconfirmed: the full quantity is deducted at confirm.
            needed = qty
        if needed > item.get("stock", 0):
            trace.flag("edit_exceeds_stock", entry["sku"])
            result.update(kind="clarification", order=order, reply=(
                "We only have %s %s of %s in stock right now, so I "
                "cannot change it to %s %s. Your order is unchanged." % (
                    fmt_qty(item.get("stock", 0)), item["unit"],
                    item["name"], fmt_qty(qty), item["unit"])))
            result["trace"] = trace.to_dict()
            return result
    diffs, blocked = ord_mod.apply_edits(store, order, resolved, store["catalog"])
    trace.step("edits_applied", diffs)
    result.update(kind="edit_applied", order=order,
                  reply="Updated. Here is your revised invoice:\n" +
                        ord_mod.render_invoice(order, customer, "en"))
    result["trace"] = trace.to_dict()
    return result


def _blank_result():
    return {"kind": None, "reply": "", "order": None, "flags": [],
            "owner_items": [], "trace": None}


def process_audio(store, phone, audio_bytes, filename="note.ogg",
                  transcriber=None, **kw):
    transcriber = transcriber or extract_mod.transcribe_audio
    trace = Trace()
    trace.set_model("stt", extract_mod.STT_MODEL)
    try:
        text, usage = transcriber(audio_bytes, filename)
    except Exception as e:
        result = _extraction_failed(store, risk.normalize_phone(phone),
                                    "<voice note: %s>" % filename, trace,
                                    _blank_result(), e)
        _persist_trace(store, result)
        return result
    trace.add_tokens(usage)
    trace.step("transcribed", text)
    return process_message(store, phone, text, trace=trace, **kw)


def _build_receipt(store, phone_n, customer, matched_items, ext,
                   unavailable, trace):
    """Draft-receipt path for a multi-item photo/list: price every
    matched item into a PARKED order and show the receipt before
    anything is confirmed (the customer confirms with a yes, exactly
    like the substitute-offer pattern). Returns {"order", "reply"}
    or None when any matched item hits a blocking condition (price
    ambiguity the customer's history cannot break, a unit conflict,
    an implausible quantity, low extraction confidence, a last-order
    reference) — the caller then falls back to the normal pipeline,
    which asks its one question as usual. An item with no quantity
    is drafted as 1 of its selling unit, shown plainly on the
    receipt for the customer to check before confirming. An
    out-of-stock item that has a substitute is drafted as the
    substitute, with the swap noted on the receipt."""
    catalog = store["catalog"]
    hist = mem_mod.history_skus(customer)
    priced, swap_notes = [], []
    for raw_item in matched_items:
        conf = raw_item.get("confidence")
        try:
            conf = float(conf) if conf is not None else None
        except (TypeError, ValueError):
            conf = None
        if conf is not None and conf < CONFIDENCE_THRESHOLD:
            return None
        if raw_item.get("ref_last"):
            return None
        item, candidates, how = cat_mod.match_item(
            raw_item.get("raw", ""), catalog, store["corrections"], hist)
        if item is None:
            return None
        if len(candidates) > 1 and how in ("exact", "alias", "fuzzy"):
            top, second = candidates[0], candidates[1]
            if cat_mod.ambiguous_price_conflict(candidates) and not (
                    top["sku"] in hist and second["sku"] not in hist):
                return None
        norm = normalize_quantity(raw_item.get("quantity"),
                                  raw_item.get("unit"), item["unit"])
        if "unit_conflict" in norm["flags"]:
            return None
        qty = norm["qty"]
        if qty is None:
            qty = 1
        if qty <= 0:
            return None
        flagged, _sug = risk.quantity_sanity(
            (customer or {}).get("type", "unknown"), item["unit"], qty,
            store["rules"])
        if flagged:
            return None
        if qty > item.get("stock", 0):
            subs = cat_mod.find_substitutes(item, catalog, min_qty=qty)
            if not subs:
                return None
            sub = subs[0]
            swap_notes.append(
                "%s is out of stock, so the receipt has %s instead "
                "(Rs %s per %s vs Rs %s)." % (
                    item["name"], sub["name"], fmt_qty(sub["price"]),
                    sub["unit"], fmt_qty(item["price"])))
            item = sub
        line = pricing.price_line(item, qty)
        existing = next((p for p in priced if p["sku"] == item["sku"]), None)
        if existing is not None:
            existing.update(pricing.price_line(
                item, round(existing["qty"] + qty, 3)))
        else:
            priced.append(line)
    if not priced:
        return None
    payment = ext.get("payment") or "cash"
    order = ord_mod.create_order(store, phone_n, priced, payment=payment)
    order["status"] = "needs_clarification"
    order["pending"] = {"type": "receipt"}
    store["pending"][phone_n] = {"type": "receipt", "order_id": order["id"]}
    trace.step("receipt_parked", order["id"])
    lines_txt = "\n".join(
        "- %s %s %s: Rs %s" % (fmt_qty(l["qty"]), l["unit"], l["name"],
                               fmt_qty(l["line_total"]))
        for l in order["lines"])
    parts = ["Here is the receipt from your photo, please check it:",
             lines_txt,
             "Total: Rs %s" % order["total"],
             "Tracking ID: %s" % order["id"]]
    for n in swap_notes:
        parts.append("Note: " + n)
    if unavailable:
        parts.append("Please note: %s %s not available at our shop." % (
            ", ".join(unavailable),
            "is" if len(unavailable) == 1 else "are"))
    parts.append("Shall I confirm this order? Reply yes to confirm, "
                 "or no to cancel.")
    return {"order": order, "reply": "\n".join(parts)}


def _photo_match(raw, store, hist):
    """Catalog match for a name read from a PHOTO. Corrections, exact
    and alias hits count, as does a strong fuzzy hit — but a weak
    fuzzy hit does NOT: a photo of bananas must never be guessed into
    eggs just because the strings are vaguely similar. Weak hits are
    reported to the customer as not available instead."""
    item, _c, how = cat_mod.match_item(raw, store["catalog"],
                                       store["corrections"], hist)
    if item is None or how in ("correction", "exact", "alias"):
        return item
    q = " ".join(str(raw).lower().split())
    names = [item["name"], item["sku"]] + list(item.get("aliases", []))
    best = max(difflib.SequenceMatcher(
        None, q, " ".join(str(n).lower().split())).ratio() for n in names)
    return item if best >= 0.8 else None


def process_image(store, phone, image_bytes, reader=None, **kw):
    reader = reader or extract_mod.read_handwritten_list
    trace = Trace()
    trace.set_model("vision", extract_mod.VISION_MODEL)
    try:
        text, usage = reader(image_bytes)
    except Exception as e:
        result = _extraction_failed(store, risk.normalize_phone(phone),
                                    "<photo of a handwritten list>", trace,
                                    _blank_result(), e)
        _persist_trace(store, result)
        return result
    trace.add_tokens(usage)
    trace.step("ocr_text", text)
    if text.strip().upper().startswith("NO PRODUCT FOUND"):
        # The vision reader found neither a list nor a shop product in
        # the photo: say so plainly, never invent an order, and let the
        # owner see the photo happened.
        phone_n = risk.normalize_phone(phone)
        item = _queue(store, "customer_message", phone_n,
                      "Customer sent a photo with no list or product in it.")
        result = _blank_result()
        result.update(kind="routed", owner_items=[item], reply=(
            "I could not find a shopping list or any product we sell in "
            "that photo, so I have not added anything to your order. "
            "I have passed it to the shop owner."))
        result["trace"] = trace.to_dict()
        _persist_trace(store, result)
        return result
    # Multi-product photos: the vision text may name several products.
    # Split them into catalog matches and misses BEFORE the order
    # pipeline, so one unknown product can never block the others,
    # and every miss is named to the customer as not available —
    # never silently dropped, never invented into the order.
    phone_n = risk.normalize_phone(phone)
    customer = mem_mod.get_customer(store["customers"], phone_n)
    extractor = kw.pop("extractor", None) or extract_mod.extract_message
    try:
        ext, usage = extractor(text, _context_hint(store, customer))
    except Exception:
        ext = None
    if ext is not None and ext.get("items"):
        hist = mem_mod.history_skus(customer)
        matched, unavailable, seen_miss = [], [], set()
        for raw_item in ext["items"]:
            raw = (raw_item.get("raw") or "").strip()
            item = _photo_match(raw, store, hist)
            if item is None:
                miss_key = " ".join(raw.lower().split())
                if raw and miss_key not in seen_miss:
                    seen_miss.add(miss_key)
                    unavailable.append(raw)
            else:
                matched.append(raw_item)
        if len(ext["items"]) >= 2 and matched:
            # Multi-item photo/list: receipt first, confirmation
            # second — nothing is final until the customer says yes.
            built = _build_receipt(store, phone_n, customer, matched,
                                   ext, unavailable, trace)
            if built is not None:
                if unavailable:
                    trace.flag("photo_items_unavailable",
                               ", ".join(unavailable))
                result = _blank_result()
                result.update(kind="clarification", order=built["order"],
                              reply=built["reply"])
                result["trace"] = trace.to_dict()
                _persist_trace(store, result)
                return result
            trace.flag("receipt_fallback", "blocking matched item")
        if unavailable:
            trace.flag("photo_items_unavailable", ", ".join(unavailable))
            note = ("\nPlease note: %s %s not available at our shop."
                    % (", ".join(unavailable),
                       "is" if len(unavailable) == 1 else "are"))
            if not matched:
                result = _blank_result()
                result.update(kind="clarification", reply=(
                    "I looked at your photo." + note +
                    " Is there anything else you would like?"))
                result["trace"] = trace.to_dict()
                _persist_trace(store, result)
                return result
            filtered = dict(ext, items=matched)

            def _stub(_text, _hint, _ext=filtered, _usage=usage):
                return _ext, _usage

            result = process_message(store, phone, text, extractor=_stub,
                                     trace=trace, **kw)
            if result.get("reply"):
                result["reply"] = result["reply"] + note
            return result
        # Everything recognised: run the pipeline on this extraction
        # directly instead of paying for a second identical call.
        def _stub_all(_text, _hint, _ext=ext, _usage=usage):
            return _ext, _usage

        return process_message(store, phone, text, extractor=_stub_all,
                               trace=trace, **kw)
    return process_message(store, phone, text, trace=trace, **kw)


def owner_resolve(store, queue_id, approve=True):
    """Owner one-tap decision on a queue item. Approving a credit request
    confirms the parked order (stock + ledger handled in code)."""
    for item in store["owner_queue"]:
        if item["id"] == queue_id and item["status"] == "open":
            item["status"] = "approved" if approve else "rejected"
            if item["type"] in ("credit_approval", "credit_over_limit") \
                    and item.get("order_id"):
                order = ord_mod.find_order(store, item["order_id"])
                if order is not None and order["status"] == "pending_owner":
                    if approve:
                        cust = mem_mod.get_customer(store["customers"],
                                                    order["phone"])
                        # Approval is not a stock guarantee: re-check
                        # before confirming so approval can never drive
                        # stock negative; a short order is held for the
                        # owner instead of being confirmed blindly.
                        short = [l for l in order["lines"]
                                 if l["qty"] > store["catalog"][l["sku"]].get(
                                     "stock", 0)]
                        if short:
                            _queue(store, "out_of_stock", order["phone"],
                                   "Credit approved but %s is out of stock; "
                                   "order held for the owner." % short[0]["name"],
                                   order["id"])
                            order["status"] = "needs_clarification"
                        else:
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


def complete_counter_sale(store, raw_lines, phone=None, payment="cash",
                          cash_tendered=None, sale_id=None, trace=None):
    """Complete one counter sale (ADR-R2-016). Validates every line
    and the stock for the whole bill BEFORE mutating anything, then
    confirms through the shared _confirm_order path: stock deducted,
    ledger written with channel "counter", and a known customer's
    memory updated exactly as for a WhatsApp order. A repeated
    sale_id returns the original order without deducting twice.
    Failures come back as kind "error" with a plain reason; the
    store is left untouched."""
    trace = trace or Trace()
    result = _blank_result()
    if sale_id:
        for existing in store["orders"]:
            if existing.get("counter_sale_id") == sale_id:
                result.update(kind="counter_sale_completed", order=existing,
                              duplicate_sale=True,
                              reply=ord_mod.render_invoice(
                                  existing, mem_mod.get_customer(
                                      store["customers"], existing["phone"]),
                                  "en"))
                result["trace"] = trace.to_dict()
                return result
    payment = str(payment or "cash").strip().lower()
    if payment not in ("cash", "qr"):
        result.update(kind="error", reply="Payment must be cash or QR.")
        result["trace"] = trace.to_dict()
        return result
    try:
        priced = counter_mod.prepare_counter_lines(store, raw_lines)
    except ValueError as e:
        result.update(kind="error", reply=str(e))
        result["trace"] = trace.to_dict()
        return result
    for line in priced:
        item = store["catalog"][line["sku"]]
        if line["qty"] > item.get("stock", 0):
            result.update(kind="error", reply=(
                "Only %s %s of %s in stock, so this sale cannot be "
                "completed." % (fmt_qty(item.get("stock", 0)),
                                item["unit"], item["name"])))
            result["trace"] = trace.to_dict()
            return result
    total = pricing.order_total(priced)
    tendered = None
    change = None
    if payment == "cash" and cash_tendered is not None:
        try:
            tendered = float(cash_tendered)
        except (TypeError, ValueError):
            result.update(kind="error",
                          reply="The cash received amount is not a number.")
            result["trace"] = trace.to_dict()
            return result
        if tendered < total:
            result.update(kind="error", reply=(
                "Cash received (Rs %s) is less than the total (Rs %s)."
                % (fmt_qty(tendered), fmt_qty(total))))
            result["trace"] = trace.to_dict()
            return result
        change = round(tendered - total, 2)
        if tendered == int(tendered):
            tendered = int(tendered)
        if change == int(change):
            change = int(change)
    phone_n = risk.normalize_phone(phone) if phone else "counter"
    customer = mem_mod.get_customer(store["customers"], phone_n) \
        if phone else None
    queue_before = len(store["owner_queue"])
    order = ord_mod.create_order(store, phone_n, priced, payment=payment,
                                 delivery="counter")
    order["channel"] = "counter"
    if sale_id:
        order["counter_sale_id"] = sale_id
    if tendered is not None:
        order["cash_tendered"] = tendered
        order["change_due"] = change
    _confirm_order(store, order, customer, trace)
    trace.step("counter_sale_completed", order["id"])
    reply = ord_mod.render_invoice(order, customer, "en")
    if payment == "cash" and tendered is not None:
        reply += "\nCash received: Rs %s | Change: Rs %s" % (
            fmt_qty(tendered), fmt_qty(change))
    if payment == "qr":
        reply += "\nPayment: QR (shop payment ID)"
    result.update(kind="counter_sale_completed", order=order, reply=reply,
                  owner_items=store["owner_queue"][queue_before:])
    result["trace"] = trace.to_dict()
    _persist_trace(store, result)
    return result


def daily_summary(store):
    sales = store["ledger"]
    # Revenue sums every ledger row, including edit adjustments, so it
    # always equals the sum of the orders' CURRENT totals. The order
    # count counts sales only — an adjustment row is not a new order.
    revenue = sum(s["total"] for s in sales)
    credit_out = sum(c.get("credit_balance", 0) for c in store["customers"].values())
    return {"orders": len([s for s in sales if not s.get("adjustment")]),
            "revenue": revenue,
            "credit_outstanding": credit_out,
            "open_owner_items": len([q for q in store["owner_queue"]
                                      if q["status"] == "open"])}
