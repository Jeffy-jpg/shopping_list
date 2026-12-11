import customtkinter as ctk
from inventory_history import (
    book_check,
    resolve_del_in_hist_still_in_invent,
    resolve_dupl_inven_keep_current,
    resolve_missing_hist,
    resolve_missing_inven,
    resolve_qty_mismatch,
)

class discrepancies_panel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, width=250, corner_radius=10, fg_color="#1e1e1e")
        self.pack_propagate(False)

        self.discrepancies: list[dict] = []

        header = ctk.CTkFrame(self, fg_color='transparent')
        header.pack(fill='x', padx=16,pady=(12,8))

        left_header = ctk.CTkFrame(header, fg_color='transparent')
        left_header.pack(side='left')

        ctk.CTkLabel(
            left_header,
            text='Discrepancies',
            font=('Segoe UI', 13, 'bold'),
        ).pack(anchor='w')

        self.count_lbl = ctk.CTkLabel(
            left_header,
            text='0 items',
            font=('Segoe UI', 13, 'bold'),
            text_color=('gray40', 'gray65')
        )
        self.count_lbl.pack(anchor='w')

        self.refresh_btn = ctk.CTkButton(
            header,
            text='Refresh',
            width=84,
            height=30,
            command=self.load_discrepancies,
        )
        self.refresh_btn.pack(side='right')

        self.body = ctk.CTkScrollableFrame(
            self,
            fg_color=('gray92', 'gray17'),
            corner_radius=8,
        )
        self.body.pack(fill='both', expand=True, padx=16, pady=(0,16))

        self.load_discrepancies()
      
    def load_discrepancies(self):
        self.discrepancies = book_check()
        self.render_discrepancies()

    def render_discrepancies(self):
        for widg in self.body.winfo_children():
            widg.destroy()

        count = len(self.discrepancies)
        self.count_lbl.configure(text='No discrepancies found' if count == 0 else f'{count} discrepancy item(s)')

        if count == 0:
            ctk.CTkLabel(
                self.body,
                text='No discrepancies found.',
                font=('Segoe UI', 14),
                text_color=('gray45','gray65'),
            ).pack(pady=40)
            return

        for item in self.discrepancies:
            card = ctk.CTkFrame(
                self.body,
                corner_radius=8,
                fg_color=('white', 'gray22'),
            )
            card.pack(fill='x', padx=6,pady=6)
            card.grid_columnconfigure(0, weight=2)
            card.grid_columnconfigure(1, weight=2)
            card.grid_columnconfigure(2, weight=0)

            name_txt = item.get('name') or f'Item {item.get("item_key")}'
            category_txt = item.get('category') or 'Uncategorized'
            reason_txt = item.get('reason', 'Unknown issue')
            inven_qty = item.get('inventory_qty')
            inv_qty_txt = str(inven_qty) if inven_qty is not None else '-'
            his_qty = item.get('history_qty')
            his_qty_txt = str(his_qty) if his_qty is not None else '-'
            qty_text = (
                f'Inventory : {inv_qty_txt} |'
                f'History: {his_qty_txt}'
            )

            info_box = ctk.CTkFrame(card, fg_color='transparent')
            info_box.grid(row=0, column=0, sticky='w', padx=14,pady=10)
            ctk.CTkLabel(
                info_box,
                text=name_txt,
                font=('Segoe UI', 14, 'bold'),
                anchor='w'
            ).pack(anchor='w')

            ctk.CTkLabel(
                info_box,
                text=category_txt,
                font=('Segoe UI', 14),
                text_color=('gray45', 'gray65'),
                anchor='w',
            ).pack(anchor='w')

            status_box = ctk.CTkFrame(card, fg_color='transparent')
            status_box.grid(row=0, column=1, sticky='w', padx=14, pady=10)

            ctk.CTkLabel(
                status_box,
                text=reason_txt,
                font=('Segoe UI', 12, 'bold'),
                text_color=('#b45309', '#fbbf24'),
                anchor='w',
            ).pack(anchor='w')

            ctk.CTkLabel(
                status_box,
                text=qty_text,
                font=('Segoe UI', 12),
                anchor='w',
            ).pack(anchor='w')

            ctk.CTkButton(
                card,
                text='Resolve',
                width=96,
                height=30,
                command=lambda disc=item: self.on_resolve_click(disc),
            ).grid(row=0, column=2, sticky='e', padx=14, pady=10)

    def on_resolve_click(self, discrepancy: dict):
        ResolveDiscrepancyDialog(
            self,
            discrepancy=discrepancy,
            on_resolved=self.load_discrepancies
        )

#resolution popup
class ResolveDiscrepancyDialog(ctk.CTkToplevel):
    def __init__(self, master, discrepancy: dict, on_resolved):
        super().__init__(master)
        self.title('Resolve Discrepancy')
        reason = discrepancy.get('reason', 'Unknown issue')
        is_restore_case = reason == 'missing from inventory table'

        self.geometry('440x285' if is_restore_case else '420x230')
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()

        self.discrepancy = discrepancy
        self.on_resolved = on_resolved
        self.price_entry: ctk.CTkEntry | None = None

        name = discrepancy.get('name')
        inv_qty = discrepancy.get('inventory_qty')
        hist_qty = discrepancy.get('history_qty')

        ctk.CTkLabel(self, text=name, font=('Segoe UI', 15, 'bold')).pack(pady=(14,2))
        ctk.CTkLabel(
            self,
            text=(
                f'{reason} - Inv: {inv_qty if inv_qty is not None else "-"} | '
                f'Hist: {hist_qty if hist_qty is not None else "-"}'
            ),
            font=('Segoe UI', 12),
            text_color=('gray45', 'gray65'),
        ).pack(pady=(0,10))

        #price input for inventory restore
        if is_restore_case:
            price_row = ctk.CTkFrame(self, fg_color='transparent')
            price_row.pack(fill='x', padx=24, pady=(0,6))

            ctk.CTkLabel(
                price_row,
                text ='Price (for Restore):',
                font=('Segoe UI', 12, 'bold'),
            ).pack(side='left', padx=(0,10))

            self.price_entry = ctk.CTkEntry(
                price_row,
                placeholder_text='0.00',
                width=140,
            )
            self.price_entry.insert(0,'0.00')
            self.price_entry.pack(side='left')

        self.error_lbl = ctk.CTkLabel(
            self,
            text='',
            font=('Segoe UI', 11, 'bold'),
            text_color=('#dc2626', '#f87171'),
        )
        self.error_lbl.pack(pady=(0,6))

        opt_a_text, opt_b_text = self.labels_for_reason(reason)

        ctk.CTkButton(
            self,
            text=opt_a_text,
            height=34,
            command=lambda: self.apply('to_history'),
        ).pack(fill='x', padx=24, pady=(0,8))

        ctk.CTkButton(
            self,
            text=opt_b_text,
            height=34,
            fg_color=('#374151','#3f3f46'),
            hover_color=('#4b5563', '#52525b'),
            command=lambda: self.apply('to_inventory'),
        ).pack(fill='x', padx=24, pady=(0,10))

        ctk.CTkButton(
            self, text='Cancel',
            height=28,
            fg_color='transparent',
            border_width=1,
            command=self.destroy,
        ).pack(pady=(0,8))

    def labels_for_reason(self, reason:str) -> tuple[str, str]:
        if reason == 'quantity mismatch':
            return('Log Reconciliation in History', 'Update Inventory to History Qty')
        if reason == 'missing from history table':
            return('Log Baseline Entry in History', 'Remove Item from Inventory')
        if reason == 'missing from inventory table':
            return('Mark Deleted in History', 'Restore to Inventory')
        if reason == 'deleted in history but still in inventory':
            return('Log Restore entry in History', 'Delete Item from Inventory')
        if reason == 'duplicate inventory name':
            return('Log Reconciliation Note(No Delete)', 'Delete This Duplicate Row')
        return ('Reconcile in History', 'Adjust Inventory')

    def parse_price(self) -> float | None:
        if self.price_entry is None:
            return 0.0
        raw = self.price_entry.get().strip()
        if not raw:
            self.error_lbl.configure(text='Enter a price before restoring to inventory')
            return None

        try:
            price = float(raw)
        except ValueError:
            self.error_lbl.configure(text='Price must be a valid number (e.g. 25.25).')
            return None

        if price < 0:
            self.error_lbl.configure(text='Price Cannot be negative')
            return None

        self.error_lbl.configure(text='')
        return price

    def apply(self, direction: str):
        reason = self.discrepancy.get('reason')
        item_id = self.discrepancy.get('item_key')
        name = self.discrepancy.get('name')
        category = self.discrepancy.get('category') or 'Uncategorized'
        inv_qty = self.discrepancy.get('inventory_qty')
        hist_qty = self.discrepancy.get('history_qty')

        price = 0.0
        if reason == 'missing from inventory table' and direction == 'to_inventory':
            parsed_price = self.parse_price()
            if parsed_price is None:
                return
            price = parsed_price

        if reason == 'quantity mismatch':
            resolve_qty_mismatch(item_id, direction, inv_qty or 0, hist_qty or 0)
        elif reason == 'missing from history table':
            resolve_missing_hist(item_id, direction, inv_qty or 0)
        elif reason == 'missing from inventory table':
            resolve_missing_inven(
                item_id,
                direction,
                name=name,
                category=category,
                history_qty=hist_qty,
                price=price
            )
        elif reason == 'deleted in history but still in inventory':
            resolve_del_in_hist_still_in_invent(item_id, direction, inv_qty or 0)
        elif reason == 'duplicate inventory name' and direction == 'to_inventory':
            resolve_dupl_inven_keep_current(item_id)

        self.destroy()
        self.on_resolved()

    #Temp placeholder. this is for the filter on the sidebar
    def filter_by_category(self, category_name: str):
        self.current_category = category_name