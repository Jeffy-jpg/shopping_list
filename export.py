import customtkinter as ctk
from tkinter import filedialog

import inventory_db
from export_functions import (select_items, make_extra, row_label,
                            render_html, render_text, save)

STATUS_COLORS = {
    "In Stock": "#10B981",
    "Low Stock": "#F59E0B",
    "Out of Stock": "#EF4444",
    "Added": "#3B82F6",
}


class ExportPanel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, corner_radius=8, fg_color="#1e1e1e")
        self.current_category = "All Categories"
        self.extras = []          # items added by hand (not saved to the inventory)
        self.selected = {}        # row key -> BooleanVar (is the row ticked for export?)
        self.row_frames = []
        self._next_extra_id = 1

        # ---- header ----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(15, 5), padx=20)
        self.title_label = ctk.CTkLabel(header, text="Export List",
                                        font=("Segoe UI", 18, "bold"))
        self.title_label.pack(side="left")
        ctk.CTkButton(header, text="Add Item", width=90,
                      fg_color="#10B981", hover_color="#059669",
                      font=("Segoe UI", 12, "bold"),
                      command=self.open_add_popup).pack(side="right", padx=10)

        # ---- options ----
        options = ctk.CTkFrame(self, fg_color="transparent")
        options.pack(fill="x", padx=20, pady=(0, 5))

        self.mode = ctk.StringVar(value="shopping")
        ctk.CTkRadioButton(options, text="Low or out of stock",
                           variable=self.mode, value="shopping",
                           command=self.refresh).pack(side="left", padx=(0, 15))
        ctk.CTkRadioButton(options, text="Full inventory",
                           variable=self.mode, value="inventory",
                           command=self.refresh).pack(side="left")

        self.summary = ctk.CTkLabel(self, text="", font=("Segoe UI", 12, "italic"))
        self.summary.pack(anchor="w", padx=20, pady=(0, 5))

        # ---- bottom bar (packed before the list so it always stays visible) ----
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=20, pady=(5, 15))

        btn_style = dict(font=("arial", 15, "bold"), corner_radius=8,
                         fg_color="#3B82F6", hover_color="#2563EB")
        ctk.CTkButton(bottom, text="Export as phone page (.html)",
                      command=lambda: self._export("html"), **btn_style).pack(
            side="left", padx=(0, 10), ipadx=10, ipady=5)
        ctk.CTkButton(bottom, text="Export as text (.txt)",
                      command=lambda: self._export("txt"), **btn_style).pack(
            side="left", ipadx=10, ipady=5)
        self.status = ctk.CTkLabel(bottom, text="", font=("Segoe UI", 12))
        self.status.pack(side="left", padx=15)

        # ---- list view ----
        self.scroll_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_frame.pack(fill="both", expand=True, padx=15, pady=(0, 5))

        self.refresh()

    # called by main.py when the sidebar selection changes or this tab opens
    def filter_by_category(self, category_name: str):
        self.current_category = category_name
        self.refresh()

    # ---------- data ----------

    def _is_all(self):
        return str(self.current_category).strip().lower() in ("", "all categories", "all")

    def default_category(self):
        """Category given to new hand-typed items: the one being viewed, else 'Other'."""
        return "Other" if self._is_all() else str(self.current_category).capitalize()

    def _base_rows(self):
        """Low/out-of-stock (or all, in inventory mode) items for the selected category."""
        if self._is_all():
            items = inventory_db.get_all_items()
        else:
            items = inventory_db.get_items_by_category(str(self.current_category).capitalize())
        return select_items(items, self.mode.get())

    @staticmethod
    def _key(row):
        return ("extra", row["eid"]) if row.get("extra") else ("db", row["id"])

    def _all_rows(self):
        extras = self.extras
        if not self._is_all():
            extras = [r for r in extras
                      if r["category"].lower() == str(self.current_category).lower()]
        return self._base_rows() + extras

    def _ticked_rows(self):
        rows = self._all_rows()
        return [r for r in rows if self.selected.get(self._key(r)) is None
                or self.selected[self._key(r)].get()]

    # ---------- list view ----------

    def refresh(self):
        for frame in self.row_frames:
            frame.destroy()
        self.row_frames.clear()

        try:
            rows = self._all_rows()
        except Exception as e:
            self.summary.configure(text=f"Could not read inventory: {e}")
            return

        # forget ticks for items that dropped off the list (e.g. restocked), so they
        # come back ticked if they run low again
        # (checked against every category so switching category keeps your ticks)
        live_keys = {self._key(r) for r in
                     select_items(inventory_db.get_all_items(), self.mode.get())} | \
                    {self._key(r) for r in self.extras}
        self.title_label.configure(
            text="Export List" if self._is_all()
            else f"Export List - {str(self.current_category).capitalize()}")
        for stale in [k for k in self.selected if k not in live_keys]:
            del self.selected[stale]

        mode = self.mode.get()
        for row in rows:
            key = self._key(row)
            if key not in self.selected:
                self.selected[key] = ctk.BooleanVar(value=True)

            frame = ctk.CTkFrame(self.scroll_frame, fg_color="#4a4a4a")
            frame.pack(pady=4, padx=5, fill="x")
            self.row_frames.append(frame)

            ctk.CTkCheckBox(frame, text=row_label(row, mode),
                            variable=self.selected[key],
                            font=("Segoe UI", 14, "bold"),
                            command=self._update_summary).pack(
                side="left", padx=10, pady=10)

            if row.get("extra"):
                ctk.CTkButton(frame, text="✕", width=28, height=28,
                              fg_color="#EF4444", hover_color="#DC2626",
                              command=lambda eid=row["eid"]: self.remove_extra(eid)).pack(
                    side="right", padx=10, pady=10)

            ctk.CTkLabel(frame, text=row["category"] + "  |  " + row["status"],
                         font=("Segoe UI", 12, "italic"),
                         text_color=STATUS_COLORS.get(row["status"], "white")).pack(
                side="right", padx=10, pady=10)

        self._update_summary()

    def _update_summary(self):
        try:
            count = len(self._ticked_rows())
            total = len(self._all_rows())
        except Exception as e:
            self.summary.configure(text=f"Could not read inventory: {e}")
            return
        self.summary.configure(text=f"{count} of {total} items ticked for export")

    # ---------- adding one-off items ----------

    def open_add_popup(self):
        AddExportItemModal(self)

    def add_extra(self, name, quantity=1, category="Other"):
        row = make_extra(name, quantity, category)
        row["eid"] = self._next_extra_id
        self._next_extra_id += 1
        self.extras.append(row)
        self.refresh()
        return row

    def remove_extra(self, eid):
        self.extras = [r for r in self.extras if r["eid"] != eid]
        self.selected.pop(("extra", eid), None)
        self.refresh()

    # ---------- exporting ----------

    def _export(self, kind):
        try:
            rows = self._ticked_rows()
        except Exception as e:
            self.status.configure(text=f"Could not read inventory: {e}")
            return
        if not rows:
            self.status.configure(text="Nothing ticked to export.")
            return

        mode = self.mode.get()
        ext = ".html" if kind == "html" else ".txt"
        default = "shopping_list" if mode == "shopping" else "inventory"
        path = filedialog.asksaveasfilename(
            defaultextension=ext,
            initialfile=f"{default}{ext}",
            filetypes=[("HTML page" if kind == "html" else "Text file", f"*{ext}")],
        )
        if not path:
            return

        content = render_html(rows, mode) if kind == "html" else render_text(rows, mode)
        save(path, content)
        self.status.configure(text=f"Saved {len(rows)} items")


class AddExportItemModal(ctk.CTkToplevel):
    """Add one item to the export list. Pick an inventory item or type a new name."""

    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.title("Add Item To Export")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.grab_set()

        items = inventory_db.get_all_items()
        self.lookup = {}
        for it in items:
            self.lookup.setdefault(it["name"].strip().lower(), it)
        names = sorted({it["name"].strip() for it in items}, key=str.lower)

        ctk.CTkLabel(self, text="Add Item", font=("Segoe UI", 16, "bold")).pack(pady=10)

        ctk.CTkLabel(self, text="Item (pick from inventory or type a new one):",
                     font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=30, pady=(5, 0))
        self.name_box = ctk.CTkComboBox(self, values=names or [""], width=260)
        self.name_box.set("")
        self.name_box.pack(fill="x", padx=30, pady=(0, 5))

        ctk.CTkLabel(self, text="Quantity:",
                     font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=30, pady=(5, 0))
        self.qty_entry = ctk.CTkEntry(self)
        self.qty_entry.insert(0, "1")
        self.qty_entry.pack(fill="x", padx=30, pady=(0, 5))

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(fill="x", padx=30, pady=20)
        ctk.CTkButton(btns, text="Cancel", width=110, fg_color="#64748B",
                      command=self.destroy).pack(side="left", padx=(0, 5))
        ctk.CTkButton(btns, text="Add Item", width=110, fg_color="#059669",
                      command=self.add).pack(side="right", padx=(5, 0))

    def add(self):
        name = self.name_box.get().strip()
        if not name:
            return
        try:
            qty = max(1, int(self.qty_entry.get().strip() or 1))
        except ValueError:
            qty = 1

        match = self.lookup.get(name.lower())
        if match:
            name, category = match["name"], match["category"]
        else:
            category = self.panel.default_category()
        self.panel.add_extra(name, qty, category)
        self.destroy()
