import customtkinter as ctk
from datetime import datetime
from inventory_history import load_hist_and_cat

class HistoryPanel(ctk.CTkFrame):
    COLUMNS = [
        ('Item', 2, 80),
        ('Category', 2, 100),
        ('Action', 2, 130),
        ('Change', 1, 80),
        ('Stock After', 1, 95),
        ('Log Time', 2, 125),
        ('Comments', 3, 150)
    ]

    def __init__(self, master, on_data_changed=None):
        super().__init__(master, corner_radius=8, width = 690, height= 400, fg_color="#1e1e1e")
        self.grid_propagate(False)
        self.on_data_changed = on_data_changed
        self.rows: list[dict] =[]

        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.category_var = ctk.StringVar(value='All')
    

        #filter control bar
        filter_controls = ctk.CTkFrame(self, fg_color='transparent')
        filter_controls.grid(row=1, column = 0, sticky='ew', padx=8, pady=(0,6))

        ctk.CTkLabel(filter_controls, text='Search Item').pack(side='left', padx=(0,6))
        self.search_entry = ctk.CTkEntry(
            filter_controls,
            placeholder_text='Type item name...',
            width=170,
        )
        self.search_entry.pack(side='left',padx=(0,10))
        self.search_entry.bind('<KeyRelease>', lambda e: self.render_rows())

        ctk.CTkLabel(filter_controls, text='From:').pack(side='left', padx=(0,4))
        self.start_date_entry = ctk.CTkEntry(
            filter_controls,
            placeholder_text='YYYY-MM-DD',
            width=105,
        )
        self.start_date_entry.pack(side='left', padx=(0,10))
        self.start_date_entry.bind('<KeyRelease>', lambda e: self.render_rows())

        ctk.CTkLabel(filter_controls, text='To:').pack(side='left', padx=(0,4))
        self.end_date_entry = ctk.CTkEntry(
            filter_controls,
            placeholder_text='YYYY-MM-DD',
            width=105
        )
        self.end_date_entry.pack(side='left', padx=(0,10))
        self.end_date_entry.bind('<KeyRelease>', lambda e: self.render_rows())

        ctk.CTkButton(
            filter_controls,
            text='Clear',
            width=65,
            command=self.clear_filters,
        ).pack(side='left')


        controls = ctk.CTkFrame(filter_controls, fg_color='transparent')
        controls.pack(side="right", padx=8, pady=(8, 4))

        ctk.CTkLabel(controls, text='Sort by:').pack(side='left', padx=(0,6))
        self.sort_var = ctk.StringVar(value='Newest')
        self.sort_menu = ctk.CTkOptionMenu(
            controls,
            values = ['Newest', 'Oldest', 'Item(A-Z)', 'Largest Change'],
            variable = self.sort_var,
            command = lambda choice: self.render_rows(),
            width=145
        )
        self.sort_menu.pack(side='right')

        #table headers
        header= ctk.CTkFrame(self, corner_radius=0, fg_color=('gray85', 'gray20'))
        header.grid(row=2, column= 0, sticky='ew', padx=(8,25), pady=(2,0))
        self.apply_column_weights(header)

        for col_idx, (title, weight, minsize) in enumerate(self.COLUMNS):
            cell = ctk.CTkFrame(
                header,
                corner_radius=0,
                border_width=1,
                border_color=('Gray70', 'gray30'),
                fg_color='transparent',
            )
            cell.grid(row=0, column=col_idx, sticky='nsew')
            ctk.CTkLabel(
                cell, 
                text=title,
                font=('Segoe UI', 13, 'bold'),
                anchor='w',
            ).pack(fill='x', padx=8, pady=6)

        #table body frame
        self.body = ctk.CTkScrollableFrame(self, corner_radius=0)
        self.body.grid(row=3, column=0, sticky='nsew', padx=8, pady=(0,8))

        self.apply_column_weights(header)
        self.apply_column_weights(self.body)

        rows, categories = load_hist_and_cat()
        self.set_hist_data(rows, categories)

    def apply_column_weights(self, container: ctk.CTkFrame | ctk.CTkScrollableFrame):
        for col_idx, (title, weight, minsize) in enumerate(self.COLUMNS):
            container.grid_columnconfigure(col_idx, weight=weight, minsize=minsize, uniform='hist_cols')

    def clear_filters(self):
        self.category_var.set('All')
        self.sort_var.set('Newest')
        self.search_entry.delete(0, 'end')
        self.start_date_entry.delete(0, 'end')
        self.end_date_entry.delete(0, 'end')
        self.render_rows()

    #accept lists imported from database assign values to category sort/menu button and trigger generation of history entry rows
    def set_hist_data(self, rows: list[dict], categories: list[str] | None = None):
        self.rows = list(rows)

        if categories is not None:
            values = categories if categories and categories[0] == 'All' else['All', *dict.fromkeys(categories)]
        else:
            derived = sorted({(r.get('category') or '').strip() for r in self.rows if r.get('category')})
            values = ['All', *derived]

        if self.category_var.get() not in values:
            self.category_var.set('All')

        self.render_rows()

    #helper function to make filtering according to date simpler
    @staticmethod
    def extract_date(raw_value: str | None) -> str | None:
        if not raw_value:
            return None
        text = str(raw_value).strip()
        date_pt = text[:10]
        try:
            datetime.strptime(date_pt, '%Y-%m-%d')
            return date_pt
        except ValueError:
            return None

    #filter then sort history entries according to selections
    def filtered_sorted_rows(self) -> list[dict]:
        selected_cat = self.category_var.get().strip().lower()
        query = self.search_entry.get().strip().lower()
        start_str = self.start_date_entry.get().strip()
        end_str = self.end_date_entry.get().strip()

        start_date = self.extract_date(start_str) if start_str else None
        end_date = self.extract_date(end_str) if end_str else None

        filtered: list[dict] = []
        for row in self.rows:
            row_cat = str(row.get('category') or '').strip().lower()
            if selected_cat != 'all' and row_cat != selected_cat:
                continue

            row_name = str(row.get('item_name') or '').lower()
            if query and query not in row_name:
                continue

            if start_date or end_date:
                row_date = self.extract_date(row.get('logged_at'))
                if row_date is None:
                    continue
                if start_date and row_date < start_date:
                    continue
                if end_date and row_date > end_date:
                    continue

            filtered.append(row)

        sort_mode = self.sort_var.get()
        if sort_mode == 'Item(A-Z)':
            filtered.sort(key=lambda row: str(row.get('item_name') or '').lower())
        elif sort_mode == 'Largest Change':
            filtered.sort(key=lambda row: abs(row.get('quantity_change') or 0), reverse=True)
        elif sort_mode == 'Oldest':
            filtered.sort(key=lambda row: row.get('id') or 0)
        else:
            filtered.sort(key=lambda row: row.get('id') or 0, reverse=True)

        return filtered

    #generate each row in history table
    def render_rows(self):
        for widg in self.body.winfo_children():
            widg.destroy()

        rows = self.filtered_sorted_rows()
        if not rows:
            ctk.CTkLabel(self.body, text='No matching history records found').grid(row=0,column=0,columnspan=len(self.COLUMNS),pady=20)
            return

        for row_idx, item in enumerate(rows):
            diff = item.get('quantity_change')
            diff_text = f'{diff:+d}' if isinstance(diff, int) else '-'
            after_val = item.get('new_quantity')
            after_text = str(after_val) if after_val is not None else '-'
            comment_text = str(item.get('comment') or '').strip() or '-'

            values = [
                str(item.get('item_name') or ''),
                str(item.get('category') or ''),
                str(item.get('action') or ''),
                diff_text,
                after_text,
                str(item.get('logged_at') or ''),
                comment_text,
            ]

            row_bg = ('gray5','gray17') if row_idx % 2 == 0 else ('grey90', 'grey22')
            for col_idx, text in enumerate(values):
                cell = ctk.CTkFrame(
                    self.body,
                    corner_radius=0,
                    border_width=1,
                    border_color=('gray75', 'gray30'),
                    fg_color=row_bg,
                )
                cell.grid(row=row_idx, column = col_idx, sticky='nsew')
                lbl = ctk.CTkLabel(cell, text=text, anchor='w')
                lbl.pack(fill='x', padx=8, pady=5)
                ToolTip(lbl, text)

    #fetch up to date history info
    def refresh_hist(self):
        rows, categories = load_hist_and_cat()
        self.set_hist_data(rows, categories)

    def filter_by_category(self, category_name: str):
        #converting the current 'all categories' to the button selection
        target = "All" if category_name == "All Categories" else category_name
        self.category_var.set(target)
        self.render_rows()

class ToolTip:
    def __init__(self, widget, text:str,delay: int = 300):
        self.widget = widget
        self.text = text
        self.delay = delay 
        self.tooltip_window = None
        self.after_id = None

        self.widget.bind("<Enter>", self.schedule_tip, add = "+")
        self.widget.bind("<Leave>", self.cancel_and_hide, add = "+")
        self.widget.bind("<ButtonPress>", self.cancel_and_hide, add = "+")
        self.widget.bind("<Destroy>", self.cancel_and_hide, add = "+")


    def schedule_tip(self, event = None):
        self.cancel_timer()
        self.after_id = self.widget.after(self.delay, self.show_tip)

    def cancel_timer(self):
        if self.after_id:
            self.widget.after_cancel(self.after_id)
            self.after_id = None

    def show_tip(self, event = None):
        if self.tooltip_window or not self.text or self.text == "-":
            return

        #verify mouse position
        x_root, y_root = self.widget.winfo_pointerxy()
        hovered = self.widget.winfo_containing(x_root, y_root)
        if hovered is not self.widget and hovered not in self.widget.winfo_children():
            return

        #cursor position
        x = self.widget.winfo_rootx() + 15
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4

        self.tooltip_window = tw = ctk.CTkToplevel(self.widget)
        tw.wm_overrideredirect(True) #remove window borders
        tw.attributes("-topmost", True)
        tw.wm_geometry(f"+{x}+{y}")

        tw.bind("<Leave>", self. cancel_and_hide)

        label = ctk.CTkLabel(tw, text = self.text, fg_color="#0F172A", text_color="#F8FAFC",
                             corner_radius=6, padx=10, pady=5, font=("Segoe UI", 12), 
                             wraplength=260, justify = "left")
        label.pack()

    def hide_tip(self, event=None):
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None

    def cancel_and_hide(self, event = None):
        self.cancel_timer()
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None