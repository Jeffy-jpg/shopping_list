"""Pure export functions (no GUI). Used by export.py.

Items are the dicts returned by inventory_db, with keys:
    id, name, quantity, price, category, low_stock
Two modes:
    "shopping"  - only items that are low or out of stock (what to buy)
    "inventory" - every item with its current stock and price

Items added by hand in the export panel are "extra" rows (see make_extra).
"""

from datetime import date
from html import escape


def stock_status(item):
    """Same rules as get_stock_status in list.py."""
    qty = item.get("quantity", 0) or 0
    try:
        threshold = max(0, int(str(item.get("low_stock", 0)).strip()))
    except (TypeError, ValueError):
        threshold = 0
    if qty <= 0:
        return "Out of Stock"
    if threshold > 0 and qty <= threshold:
        return "Low Stock"
    return "In Stock"


def _norm(item):
    return {
        "id": item.get("id"),
        "name": str(item.get("name", "")).strip(),
        "quantity": item.get("quantity", 0) or 0,
        "price": item.get("price", 0) or 0,
        "category": str(item.get("category", "") or "Other").strip() or "Other",
        "low_stock": item.get("low_stock", 0),
        "status": stock_status(item),
    }


def make_extra(name, quantity=1, category="Other"):
    """A one-off item added by hand. It is exported as 'Name xQty'."""
    return {
        "id": None,
        "name": str(name).strip(),
        "quantity": quantity,
        "price": 0,
        "category": str(category or "Other").strip() or "Other",
        "low_stock": 0,
        "status": "Added",
        "extra": True,
    }


def sort_rows(rows):
    return sorted(rows, key=lambda r: (r["category"].lower(), r["name"].lower()))


def select_items(items, mode):
    rows = [_norm(i) for i in items]
    if mode == "shopping":
        rows = [r for r in rows if r["status"] != "In Stock"]
    return sort_rows(rows)


def _group(rows):
    groups = {}
    for r in sort_rows(rows):
        groups.setdefault(r["category"], []).append(r)
    return groups


def row_label(row, mode):
    if row.get("extra"):
        return f'{row["name"]} x{row["quantity"]}'
    if mode == "shopping":
        if row["status"] == "Out of Stock":
            return f'{row["name"]} - out of stock'
        return f'{row["name"]} - {row["quantity"]} left'
    return f'{row["name"]} - {row["quantity"]} in stock, ${float(row["price"]):.2f} each'


def _title(mode):
    return "Shopping List" if mode == "shopping" else "Inventory"


def render_text(rows, mode="shopping"):
    lines = [f"{_title(mode)} - {date.today().isoformat()}", ""]
    for category, group in _group(rows).items():
        lines.append(category.upper())
        for r in group:
            prefix = "[ ] " if mode == "shopping" else "- "
            lines.append(f"  {prefix}{row_label(r, mode)}")
        lines.append("")
    return "\n".join(lines)


def render_html(rows, mode="shopping"):
    title = _title(mode)
    sections = []
    for category, group in _group(rows).items():
        li = []
        for r in group:
            text = escape(row_label(r, mode))
            if mode == "shopping":
                li.append(f'<li><label><input type="checkbox"> <span>{text}</span></label></li>')
            else:
                li.append(f"<li>{text}</li>")
        sections.append(f"<h2>{escape(category)}</h2>\n<ul>\n" + "\n".join(li) + "\n</ul>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  body {{ font-family: sans-serif; max-width: 600px; margin: 0 auto; padding: 16px; color: #000; background: #fff; }}
  h1 {{ font-size: 1.4em; }}
  h2 {{ font-size: 1.1em; border-bottom: 1px solid #000; margin-top: 1.5em; }}
  ul {{ list-style: none; padding: 0; }}
  li {{ padding: 10px 0; font-size: 1.15em; }}
  input {{ width: 1.4em; height: 1.4em; vertical-align: middle; margin-right: 8px; }}
  input:checked + span {{ text-decoration: line-through; color: #666; }}
</style>
</head>
<body>
<h1>{title}</h1>
<p>{date.today().isoformat()}</p>
{chr(10).join(sections) if sections else "<p>Nothing to show.</p>"}
</body>
</html>
"""


# convenience wrappers that take raw inventory items
def to_text(items, mode="shopping"):
    return render_text(select_items(items, mode), mode)


def to_html(items, mode="shopping"):
    return render_html(select_items(items, mode), mode)


def save(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path
