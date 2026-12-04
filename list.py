import customtkinter as ctk
import inventory_db
from tkinter import Listbox
from tkinter import messagebox
from datetime import datetime

DATE_FMT = "%Y-%m-%d %H:%M:%S"


def current_timestamp() -> str:
    return datetime.now().strftime(DATE_FMT)


def parse_low_stock(value) -> int:
    try:
        return max(0, int(str(value).strip()))
    except (TypeError, ValueError):
        return 0


def get_stock_status(item: dict) -> str:
    qty = item.get("quantity", 0)
    threshold = parse_low_stock(item.get("low_stock", 0))

    if qty <= 0:
        return "Out of Stock"
    if threshold > 0 and qty <= threshold:
        return "Low Stock"
    return "In Stock"


def notify_stock_changes(prev_status: str | None, item: dict):
    curr_status = get_stock_status(item)
    if curr_status == prev_status:
        return

    name = item.get("name", "Item")
    qty = item.get("quantity", 0)
    threshold = parse_low_stock(item.get("low_stock", 0))

    if curr_status == "Out of Stock":
        messagebox.showwarning(
            "Out of Stock",
            f"'{name}' is Out of Stock (Current Stock: {qty}).",
        )
    elif curr_status == "Low Stock":
        messagebox.showwarning(
            "Low Stock",
            f"'{name}' is Low on Stock (Current Stock: {qty}, Low Stock Limit: {threshold}).",
        )

class ShoppingListPanel (ctk.CTkFrame):
    def __init__(self,master):
        super().__init__(master, width = 500, corner_radius=8, fg_color="#1e1e1e")

        inventory_db.init_db()
        categories = inventory_db.get_categories()
        self.current_category = categories[0] if categories else None
        self.row_frames = []

        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(fill="x", pady=15, padx=20)

        self.title_label = ctk.CTkLabel(self.header_frame, text=f"{self.current_category} Stock",
                                        font=("Segoe UI", 18, "bold"))
        self.title_label.pack(side="left", anchor="w")

        #TODO add commands to the import button salomo 
        #This passes the list from export to be adjusted based on what you bought
        self.import_btn = ctk.CTkButton(self.header_frame, text = "Edit Low Stock", width=90,
                                          fg_color="#10B981", hover_color="#059669",
                                          font=("Segoe UI", 12, "bold"),
                                            command = self.open_edit_stock)
        self.import_btn.pack(side="right", padx=10)

        #TODO add command to the export button salomo 
        self.export_btn = ctk.CTkButton(self.header_frame, text= "Export List", width=90,
                                          fg_color="#10B981", hover_color="#059669",
                                          font=("Segoe UI", 12, "bold"),
                                           command= self.open_export_popup)
        self.export_btn.pack(side="right", padx=10)

        self.open_add_btn = ctk.CTkButton(self.header_frame, text= "Add Item", width=90,
                                          fg_color="#10B981", hover_color="#059669",
                                          font=("Segoe UI", 12, "bold"), 
                                          command=self.open_add_popup)
        self.open_add_btn.pack(side="right", padx=10)

        self.scroll_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_frame.pack(fill="both", expand = True, padx = 15, pady = (0,10))  
        
        self.refresh_list("Groceries")

    def refresh_list(self, category_name):
        category_name = category_name.capitalize()
        self.current_category = category_name
        self.title_label.configure(text=f"{category_name} List")

        for frame in self.row_frames:
            frame.destroy()
        self.row_frames.clear()
        items = inventory_db.get_items_by_category(category_name)

        for item in items:
            item_name = item["name"]
            qty = item["quantity"]
            price = item["price"]

            item_row = ctk.CTkFrame(self.scroll_frame, fg_color="#4a4a4a")
            item_row.pack(pady=10, padx=5, fill="x")
            self.row_frames.append(item_row)


            item_label = ctk.CTkLabel(item_row, text =item_name, font =("segoe UI", 15, "bold"))
            item_label.pack(side="left", fill="x", expand=False, padx=10, pady=10)


            total_cost = qty * price
            info_text = f"Current Stock:{qty} || UnitPrice: {price}" 


            edit_btn = ctk.CTkButton(item_row, text ="✎", width=28, height=28,
                                     fg_color="#3B82F6", hover_color="#2563EB",
                                     font=("Segoe UI", 12),
                                     command=lambda  it=item: self.open_edit_popup(it))
            edit_btn.pack(side="right", padx=(10), pady=10)

            info_label = ctk.CTkLabel(item_row, text = info_text,
                                      font=("Segoe UI", 12, "italic"),
                                      text_color="white")
            info_label.pack(side="right", padx=10, pady=10)

    def open_add_popup(self):
        AddItemModal(self)

    def open_edit_popup(self, item_dict):
        EditItemModal(self, item_dict)

    def open_export_popup(self):
        export_list_modal (self)

    def open_edit_stock(self):
        edit_stock_modal(self) 
           

class AddItemModal(ctk.CTkToplevel):
    def __init__(self, parent_panel):
        super().__init__(parent_panel)
        self.parent_panel = parent_panel

        self.title("Add Item To List")
        self.resizable(False, False)

        self.attributes("-topmost", True)
        self.grab_set()

        lbl = ctk.CTkLabel(self, text="New Item Details", font=("Segoe UI", 16, "bold"))
        lbl.pack(pady=10)

        #NAME ENTRY AND LABEL
        self.name_label =ctk.CTkLabel(self, text="Item Name:", font=("Segoe UI", 12, "bold"))
        self.name_label.pack(anchor = "w", expand=True, padx=30, pady=(5,0))
        self.name_entry = ctk.CTkEntry(self,placeholder_text="Item Name")
        self.name_entry.pack(fill="x", padx=30, pady=(0,5))  

        #QUANTITY ENTRY AND LABEL
        self.qty_label = ctk.CTkLabel(self,  text="Quantity:", font=("Segoe UI", 12, "bold"))
        self.qty_label.pack(anchor = "w", expand=True, padx=30, pady=(5,0))
        self.qty_entry = ctk.CTkEntry(self, placeholder_text="Quantity")
        self.qty_entry.insert(0,"1")
        self.qty_entry.pack(fill="x", padx=30, pady=(0,5))

        #PRICE ENTRY AND LABEL
        self.price_label = ctk.CTkLabel(self,  text="Price:", font=("Segoe UI", 12, "bold"))
        self.price_label.pack(anchor = "w", expand=True, padx=30, pady=(5,0))        
        self.price_entry = ctk.CTkEntry(self, placeholder_text="Price ($)")
        self.price_entry.pack(fill="x", pady=(0,5), padx=30, expand =False)

        #LOW STOCK ENTRY AND LABEL
        self.lowstock_label = ctk.CTkLabel(self,  text="Low Stock Treshold:",
                                            font=("Segoe UI", 12, "bold"))
        self.lowstock_label.pack(anchor = "w", expand=True, padx=30, pady=(5,0))        
        self.lowstock_entry = ctk.CTkEntry(self, placeholder_text="Low Stock")
        self.lowstock_entry.insert(0, "0")
        self.lowstock_entry.pack(fill="x", pady=(0,5), padx=30, expand =False)


        self.created_timestamp = current_timestamp()
        self.date_label = ctk.CTkLabel(self, text = f"Date Created: {self.created_timestamp}",
                                        font=("Segoe UI", 12, "bold"))
        self.date_label.pack(anchor = "w", expand=True, padx=30, pady=(5,0))
        

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=30, pady=20)

        cancel_btn = ctk.CTkButton(btn_frame, text="Cancel", width=110, fg_color="#64748B",
                                   command=self.destroy)
        cancel_btn.pack(side="left", padx=(0,5))

        save_btn = ctk.CTkButton(btn_frame, text = "Add Item", width=110, fg_color="#059669",
                               command=self.add_data)
        save_btn.pack(side="right", padx=(5,0))

    def add_data(self):  
        name = self.name_entry.get().strip()
        if not name:
            return
        try:
            quantity = int(self.qty_entry.get().strip() or 1)
        except ValueError:
            quantity = 1

        try:
            price = float(self.price_entry.get().strip() or 0.0)
        except ValueError:
            price = 0.0

        low_stock = parse_low_stock(self.lowstock_entry.get())

        new_id = inventory_db.add_item(
            self.parent_panel.current_category,
            name,
            quantity,
            price,
            date_created=self.created_timestamp,
            low_stock=low_stock,
        )
        new_item = inventory_db.get_item_by_id(new_id)
        if new_item:
            notify_stock_changes(None, new_item)
                
        self.parent_panel.refresh_list(self.parent_panel.current_category)
        self.destroy()

class EditItemModal(ctk.CTkToplevel):
    def __init__(self, parent_panel, item_dict):
        super().__init__(parent_panel)
        self.item_dict = item_dict
        self.parent_panel = parent_panel


        self.title("Edit Item Details")
        self.resizable(False, False)

        self.attributes("-topmost", True)
        self.grab_set()

        self.mainframe = ctk.CTkFrame(self, fg_color= "transparent", corner_radius=0)
        self.mainframe.pack(padx=10, pady=10, fill ="both", expand=True)

        lbl = ctk.CTkLabel(self.mainframe, text="Modify Item", font=("Segoe UI", 16, "bold"))
        lbl.pack(pady=10)

        #Item name section
        self.name_label=ctk.CTkLabel(self.mainframe, text="Item Name:",
                                      font=("Segoe UI", 12, "bold"))
        self.name_label.pack(anchor="w", expand=True, padx=30, pady=(5,0))
        self.name_entry = ctk.CTkEntry(self.mainframe, placeholder_text="Item Name")
        self.name_entry.insert(0, item_dict["name"])
        self.name_entry.pack(fill="x", padx=30, pady=(0,5))

        #quantity section
        self.qty_label=ctk.CTkLabel(self.mainframe, text="Quantity:",
                                      font=("Segoe UI", 12, "bold"))
        self.qty_label.pack(anchor="w", expand=True, padx=30, pady=(5,0))
        self.qty_entry = ctk.CTkEntry(self.mainframe, placeholder_text="Quantity")
        self.qty_entry.insert(0, str(item_dict["quantity"]))
        self.qty_entry.pack(fill="x", padx=30, pady=(0,5))

        #price section
        self.price_label=ctk.CTkLabel(self.mainframe, text="Price:",
                                      font=("Segoe UI", 12, "bold"))
        self.price_label.pack(anchor="w", expand=True, padx=30, pady=(5,0))
        self.price_entry = ctk.CTkEntry(self.mainframe, placeholder_text="Price ($)")
        self.price_entry.insert(0, str(item_dict["price"]))
        self.price_entry.pack(fill="x", padx=30, pady=(0,5))

        self.lowstock_label = ctk.CTkLabel(self.mainframe,  text="Low Stock Treshold:",
                                            font=("Segoe UI", 12, "bold"))
        self.lowstock_label.pack(anchor = "w", expand=True, padx=30, pady=(5,0))        
        self.lowstock_entry = ctk.CTkEntry(self.mainframe, placeholder_text="Low Stock")
        self.lowstock_entry.insert(0, "0")
        self.lowstock_entry.pack(fill="x", pady=(0,5), padx=30, expand =False)

        self.lowstock_entry.delete(0, "end")
        self.lowstock_entry.insert(0, str(parse_low_stock(item_dict.get("low_stock", 0))))

        last_modified = (
            inventory_db.get_last_modified(item_dict["id"])
            or item_dict.get("date_added")
            or "N/A"
        )
        self.mod_date_label = ctk.CTkLabel(
            self.mainframe,
            text=f"Date Modified: {last_modified}",
            font=("Segoe UI", 12, "bold"),
        )

        self.mod_date_label.pack(anchor="w", expand=True, padx=30, pady=(5,0))

        btn_frame = ctk.CTkFrame(self.mainframe, fg_color="transparent")
        btn_frame.pack(fill="x", padx=30, pady=(15,5))

        cancel_btn = ctk.CTkButton(btn_frame, text="cancel", width = 110,
                                  fg_color="#64748B", command=self.destroy)
        cancel_btn.pack(side="left", padx=(0,5))

        save_btn = ctk.CTkButton(btn_frame, text="Save Changes", width=110, fg_color="#10B981",
                                 hover_color="#059669", command=self.save_data)
        save_btn.pack(side="right", padx= (5,0))

        del_frame =ctk.CTkFrame(self.mainframe, fg_color="transparent")
        del_frame.pack(fill="x", padx=30, pady=5)

        del_btn= ctk.CTkButton(del_frame, text="🗑 Delete Item", fg_color="#EF4444",
                               hover_color="#DC2626", font=("Segoe UI", 12, "bold"),
                               command=self.delete_data)
        del_btn.pack(fill="x")

    def save_data(self):
        name = self.name_entry.get().strip()
        if not name:
            return
        
        prev_status = get_stock_status(self.item_dict)

        try:
            quantity = int(self.qty_entry.get().strip() or 1)
        except ValueError:
            quantity = 1

        try:
            price = float(self.price_entry.get().strip() or 0.0)
        except ValueError:
            price = 0.0

        low_stock = parse_low_stock(self.lowstock_entry.get())

        no_changes = (
            name == self.item_dict["name"]
            and quantity == self.item_dict["quantity"]
            and price == self.item_dict["price"]
            and low_stock == parse_low_stock(self.item_dict.get("low_stock", 0))
        )    

        if no_changes: 
            self.destroy()
            return

        
        inventory_db.update_item(
            self.item_dict["id"],
            name,
            self.item_dict["quantity"],
            quantity,
            price,
            low_stock
        )
        updated_item = inventory_db.get_item_by_id(self.item_dict["id"])
        if updated_item:
            notify_stock_changes(prev_status, updated_item)
            
        self.parent_panel.refresh_list(self.parent_panel.current_category)
        self.destroy()

    def delete_data(self):
        confirm = messagebox.askyesno("Confirmation",
                                      f"Are you sure you want to delete this item?")
        if confirm: 
            inventory_db.delete_item(self.item_dict["id"])
            self.parent_panel.refresh_list(self.parent_panel.current_category)
            self.destroy()

class export_list_modal(ctk.CTkToplevel):
    def __init__(self, parent_panel):
        super().__init__(parent_panel)
        self.parent_panel = parent_panel
        self.geometry("500x300")
        self.title ("Export List for Shopping")
        self.attributes("-topmost", True)
        self.grab_set()

        #FRAME CREATION
        self.mainframe = ctk.CTkFrame(self, fg_color="transparent")
        self.mainframe.pack(fill="both", expand = True, padx = 10, pady = 10)
        self.topframe = ctk.CTkFrame(self.mainframe, fg_color="blue")
        self.topframe.pack(side = "top", fill = "x", expand = False)
        self.bottomframe = ctk.CTkFrame(self.mainframe, fg_color= "red")
        self.bottomframe.pack(side = "bottom", fill = "x", expand = True)

        #Inside top frame
        #TODO salomo
        #this is the drop down to select the categories you want from the low stock
        options = ['test 1', 'text 2']
        self.item_search = ctk.CTkEntry(self.topframe, fg_color="transparent")
        self.item_search.pack(side = "left", fill = "x", expand = False, padx = 5, pady=5) 


        #this is to add everything that is outside of the low stock count
        self.add_btn = ctk.CTkButton(self.topframe, fg_color="#10B981", hover_color="#059669",
                                        text="Add Item", font=("Segoe UI", 12, "bold"))
        self.add_btn.pack(side = "right", ipadx=10, ipady=10)
        #add the list itself below here anchored in self.bottonframe

        
class edit_stock_modal(ctk.CTkToplevel):
    def __init__(self, parent_panel):
        super().__init__(parent_panel)
        self.parent_panel = parent_panel
        self.title("Edit Recent Export List as Import")
        self.attributes("-topmost", True)
        self.grab_set()

        #FRAME CREATION
        self.mainframe = ctk.CTkFrame(self, fg_color="transparent")
        self.mainframe.pack(fill="both", expand = True, padx = 10, pady = 10)
        self.topframe = ctk.CTkFrame(self.mainframe, fg_color="red")
        self.topframe.pack(side = "top", fill = "x", expand = False)
        self.bottomframe = ctk.CTkFrame(self.mainframe, fg_color= "blue")
        self.bottomframe.pack(side = "bottom", fill = "x", expand = True)
        #TODO salomo you can put you stuff there

        

    

        