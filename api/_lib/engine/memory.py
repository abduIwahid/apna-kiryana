"""Customer memory: records, last-order resolution, usual items,
and the owner-corrections store that persists into future matching."""
from .risk import normalize_phone


def load_customers(data):
    out = {}
    for c in data.get("customers", []):
        out[normalize_phone(c["phone"])] = c
    return out


def get_customer(customers, phone):
    return customers.get(normalize_phone(phone))


def history_skus(customer):
    skus = []
    if not customer:
        return skus
    for line in (customer.get("last_order") or {}).get("lines", []):
        skus.append(line["sku"])
    for s in customer.get("usual", []):
        if s not in skus:
            skus.append(s)
    return skus


def last_order_line_for(customer, catalog, category=None, sku=None):
    """Find the matching line in the customer's last order."""
    if not customer:
        return None
    for line in (customer.get("last_order") or {}).get("lines", []):
        if sku and line["sku"] == sku:
            return line
        if category and line["sku"] in catalog and \
                catalog[line["sku"]]["category"] == category:
            return line
    return None


def describe_last_order(customer, catalog):
    lo = (customer or {}).get("last_order") or {}
    parts = []
    for line in lo.get("lines", []):
        item = catalog.get(line["sku"])
        name = item["name"] if item else line["sku"]
        parts.append("%s %s %s" % (_fmt(line["qty"]), line["unit"], name))
    return ", ".join(parts)


def _fmt(q):
    return str(int(q)) if isinstance(q, float) and q == int(q) else str(q)
