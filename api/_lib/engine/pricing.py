"""Pricing: bulk rules, line totals, substitute differences. Pure code."""


def unit_price_for(item, qty):
    """Effective per-unit price after the item's bulk rule."""
    bulk = item.get("bulk")
    if bulk and qty is not None and qty >= bulk["min_qty"]:
        return bulk["price"], True
    return item["price"], False


def price_line(item, qty):
    price, bulk_applied = unit_price_for(item, qty)
    total = round(price * qty, 2)
    if total == int(total):
        total = int(total)
    return {"sku": item["sku"], "name": item["name"], "qty": qty,
            "unit": item["unit"], "unit_price": price,
            "base_price": item["price"], "bulk_applied": bulk_applied,
            "line_total": total}


def order_total(lines):
    t = sum(l["line_total"] for l in lines)
    return int(t) if t == int(t) else round(t, 2)


def substitute_diff(item, substitute, qty):
    """Exact per-unit and total price difference of swapping item->substitute
    for the same quantity (bulk rules applied on both sides)."""
    p_old, _ = unit_price_for(item, qty)
    p_new, _ = unit_price_for(substitute, qty)
    per_unit = p_new - p_old
    return {"per_unit": per_unit, "total": per_unit * qty,
            "cheaper_by": -per_unit if per_unit < 0 else 0,
            "pricier_by": per_unit if per_unit > 0 else 0}
