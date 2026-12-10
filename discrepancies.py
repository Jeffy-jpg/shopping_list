import customtkinter as ctk
from inventory_history import book_check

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

    def on_resolve_click(self, discrepency: dict):
        #resolution functions; to do
        pass

    #Temp placeholder. this is for the filter on the sidebar
    def filter_by_category(self, category_name: str):
        self.current_category = category_name