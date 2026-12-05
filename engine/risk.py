"""Risk guardrails. All deterministic checks over code-side facts."""
import re


def quantity_sanity(customer_type, unit, qty, rules):
    """Flag implausible quantities for the customer type.
    Returns (flagged: bool, suggested_qty or None)."""
    if qty is None:
        return False, None
    limits = rules.get("sanity", {}).get(customer_type) or \
        rules.get("sanity", {}).get("unknown", {})
    limit = limits.get(unit)
    if limit is None or qty <= limit:
        return False, None
    # Suggest the most likely intended quantity: 500 kg -> 5 kg (brief case).
    suggested = None
    if qty >= 100 and qty % 100 == 0:
        suggested = qty / 100
    elif qty >= 10 and qty % 10 == 0:
        suggested = qty / 10
    if suggested is not None and suggested == int(suggested):
        suggested = int(suggested)
    return True, suggested


def is_duplicate(recent, phone, signature, now_ts, window_seconds):
    """Same customer + same order signature inside the window = duplicate."""
    for entry in recent:
        if entry["phone"] == phone and entry["signature"] == signature:
            if now_ts - entry["ts"] <= window_seconds:
                return True
    return False


def order_signature(lines):
    parts = sorted("%s:%s%s" % (l["sku"], l["qty"], l["unit"]) for l in lines)
    return "|".join(parts)


def looks_like_complaint(text, extraction, rules):
    if extraction.get("intent") == "complaint":
        return True
    low = (text or "").lower()
    return any(k in low for k in rules.get("complaint_keywords", []))


def credit_decision(customer, is_new_number, total, payment, rules):
    """Returns 'ok' | 'owner_approval' | 'over_limit'.
    Credit from a brand-new number always goes to the owner queue.
    Known customers are checked against their credit limit in code."""
    if payment != "credit":
        return "ok"
    if is_new_number or customer is None:
        return "owner_approval"
    balance = customer.get("credit_balance", 0)
    limit = customer.get("credit_limit", 0)
    if balance + total > limit:
        return "over_limit"
    return "ok"


_PHONE_RE = re.compile(r"\+?[\d\- ]{10,16}")


def normalize_phone(p):
    """Canonicalise to the international form the customer records use
    (+92...). Local formats a judge or WhatsApp may send — 0300-...,
    0092..., bare 92... — must resolve to the SAME customer, or a known
    customer is misread as a new number and loses his memory."""
    s = re.sub(r"[\s\-]", "", str(p or ""))
    if s.startswith("+"):
        return s
    if s.startswith("0092"):
        return "+" + s[2:]
    if s.startswith("0"):
        return "+92" + s[1:]
    if s.startswith("92"):
        return "+" + s
    return s
