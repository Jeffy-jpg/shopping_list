import customtkinter as ctk
from tkinter import messagebox

import inventory_db
from list import get_stock_status, notify_stock_changes


def clamp_quantity(value) -> int:
    """Stock can't go below zero. Bad input becomes None (caller ignores it)."""
    try:
        return max(0, int(str(value).strip()))
    except (TypeError, ValueError):
        return None


STATUS_COLORS = {
    "In Stock": "#10B981",
    "Low Stock": "#F59E0B",
    "Out of Stock": "#EF4444",
}


class quick_update_panel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, width=690, height=400, corner_radius=8, fg_color="#1e1e1e")
        self.pack_propagate(False)

        self.current_category = "All Categories"
        self.rows = {}  # item id -> dict of widgets

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=15, padx=20)

        self.title_label = ctk.CTkLabel(header, text="Quick Update",
                                        font=("Segoe UI", 18, "bold"))
        self.title_label.pack(side="left")

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh())
        self.search_entry = ctk.CTkEntry(header, width=200, placeholder_text="Search items",
                                         textvariable=self.search_var)
        self.search_entry.pack(side="right")

        self.scroll_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_frame.pack(fill="both", expand=True, padx=15, pady=(0, 10))

    # called by main.py when the sidebar selection changes or this tab opens
    def filter_by_category(self, category_name: str):
        self.current_category = category_name
        self.refresh()

    def _load_items(self):
        name = str(self.current_category or "All Categories")
        if name.strip().lower() == "all categories":
            items = inventory_db.get_all_items()
        else:
            items = inventory_db.get_items_by_category(name.capitalize())
        query = self.search_var.get().strip().lower()
        if query:
            items = [i for i in items if query in i["name"].lower()]
        return items

    def refresh(self):
        for widgets in self.rows.values():
            widgets["frame"].destroy()
        self.rows.clear()

        showing_all = str(self.current_category).strip().lower() == "all categories"
        self.title_label.configure(
            text="Quick Update - All Categories" if showing_all
            else f"Quick Update - {str(self.current_category).capitalize()}")

        for item in self._load_items():
            self._build_row(item, showing_all)

    def _build_row(self, item, show_category):
        frame = ctk.CTkFrame(self.scroll_frame, fg_color="#4a4a4a")
        frame.pack(pady=6, padx=5, fill="x")

        name = f"{item['name']} ({item['category']})" if show_category else item["name"]
        ctk.CTkLabel(frame, text=name, font=("Segoe UI", 15, "bold")).pack(
            side="left", padx=10, pady=10)

        # controls on the right, packed right-to-left
        set_btn = ctk.CTkButton(frame, text="Set", width=45,
                                fg_color="#3B82F6", hover_color="#2563EB",
                                command=lambda i=item["id"]: self._set_from_entry(i))
        set_btn.pack(side="right", padx=(0, 10), pady=10)

        entry = ctk.CTkEntry(frame, width=60, placeholder_text="qty")
        entry.pack(side="right", padx=(10, 5), pady=10)
        entry.bind("<Return>", lambda _e, i=item["id"]: self._set_from_entry(i))

        plus = ctk.CTkButton(frame, text="+", width=32, fg_color="#10B981",
                             hover_color="#059669",
                             command=lambda i=item["id"]: self._change(i, +1))
        plus.pack(side="right", padx=3, pady=10)

        qty_label = ctk.CTkLabel(frame, text=str(item["quantity"]), width=40,
                                 font=("Segoe UI", 15, "bold"))
        qty_label.pack(side="right", pady=10)

        minus = ctk.CTkButton(frame, text="-", width=32, fg_color="#EF4444",
                              hover_color="#DC2626",
                              command=lambda i=item["id"]: self._change(i, -1))
        minus.pack(side="right", padx=3, pady=10)

        status_label = ctk.CTkLabel(frame, text="", font=("Segoe UI", 12, "italic"), width=90)
        status_label.pack(side="right", padx=10, pady=10)

        self.rows[item["id"]] = {
            "frame": frame, "qty": qty_label, "status": status_label, "entry": entry,
        }
        self._paint(item)

    def _paint(self, item):
        widgets = self.rows.get(item["id"])
        if not widgets:
            return
        status = get_stock_status(item)
        widgets["qty"].configure(text=str(item["quantity"]))
        widgets["status"].configure(text=status, text_color=STATUS_COLORS[status])

    # ---- actions ----

    def _change(self, item_id, delta):
        item = inventory_db.get_item_by_id(item_id)
        if not item:
            return
        self._apply(item, item["quantity"] + delta)

    def _set_from_entry(self, item_id):
        item = inventory_db.get_item_by_id(item_id)
        widgets = self.rows.get(item_id)
        if not item or not widgets:
            return
        new_qty = clamp_quantity(widgets["entry"].get())
        if new_qty is None:
            messagebox.showwarning("Quick Update", "Please type a whole number.", parent=self)
            return
        widgets["entry"].delete(0, "end")
        self._apply(item, new_qty)

    def _apply(self, item, new_qty):
        new_qty = max(0, new_qty)
        if new_qty == item["quantity"]:
            return

        prev_status = get_stock_status(item)
        inventory_db.update_item(
            item["id"],
            item["name"],
            item["quantity"],   # old quantity
            new_qty,            # new quantity
            item["price"],
            item.get("low_stock", 0),
        )
        updated = inventory_db.get_item_by_id(item["id"])
        if updated:
            self._paint(updated)
            notify_stock_changes(prev_status, updated)
