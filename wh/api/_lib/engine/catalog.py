"""Catalog loading and item matching.

Match order (all deterministic code):
  1. owner corrections (learned mappings raw term -> SKU)
  2. exact alias / name / SKU hit
  3. alias token overlap
  4. fuzzy string similarity (difflib)
Candidates are then ranked by the customer's purchase history, so an
ambiguous word like 'chawal' prefers what THIS customer usually buys.
The engine asks a question only when the top candidates differ in price.
"""
import difflib


def load_catalog(data):
    return {item["sku"]: item for item in data["items"]}


def _norm(s):
    return " ".join(str(s).lower().strip().split())


def match_item(raw, catalog, corrections=None, history_skus=None):
    """Return (best_item_or_None, candidates_ranked, how).

    candidates_ranked: list of item dicts, best first.
    how: 'correction' | 'exact' | 'alias' | 'fuzzy' | None
    """
    if not raw:
        return None, [], None
    q = _norm(raw)
    corrections = corrections or {}
    if q in corrections and corrections[q] in catalog:
        item = catalog[corrections[q]]
        return item, [item], "correction"
    history_skus = history_skus or []

    scored = []
    for item in catalog.values():
        names = [item["name"], item["sku"]] + list(item.get("aliases", []))
        best = 0.0
        how = None
        for n in names:
            nn = _norm(n)
            if q == nn:
                best, how = 1.0, "exact"
                break
            if q in nn.split() or nn in q or q in nn:
                if best < 0.85:
                    best, how = 0.85, "alias"
            r = difflib.SequenceMatcher(None, q, nn).ratio()
            if r > best:
                best, how = r, "fuzzy"
        if best >= 0.55:
            scored.append((best, item, how))
    if not scored:
        return None, [], None
    # rank: match score first, then customer history, then lower price
    def rank_key(entry):
        score, item, _how = entry
        hist = 1 if item["sku"] in history_skus else 0
        return (-score, -hist, item["price"])
    scored.sort(key=rank_key)
    best_item = scored[0][1]
    return best_item, [e[1] for e in scored], scored[0][2]


def ambiguous_price_conflict(candidates):
    """True when 2+ plausible candidates have different prices, so the
    choice changes money and the engine must ask instead of guessing."""
    if len(candidates) < 2:
        return False
    prices = {c["price"] for c in candidates[:2]}
    return len(prices) > 1


def find_substitutes(item, catalog, exclude_skus=(), min_qty=None):
    """Same-category items with stock, cheapest first. When min_qty is
    given, only items that can actually fill that quantity qualify —
    an offer must never promise more than the substitute's own stock."""
    subs = [c for c in catalog.values()
            if c["category"] == item["category"] and c["sku"] != item["sku"]
            and c["sku"] not in exclude_skus and c.get("stock", 0) > 0
            and (min_qty is None or c.get("stock", 0) >= min_qty)]
    subs.sort(key=lambda c: c["price"])
    return subs
