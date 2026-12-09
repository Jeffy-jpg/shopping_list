import customtkinter as ctk
from sidebar import CategorySidebar
from list import ShoppingListPanel
from tkinter import *
from history import HistoryPanel
from export import ExportPanel
from quick_update import quick_update_panel
from inventory_history import book_check


ctk.set_appearance_mode("dark")
#main window
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Shopping List")
        self.geometry("1000x600")
        self.resizable(True, True)

        #configure frames for window


        #configuring the grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(2, weight=9)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight = 9)

        self.showing_main = "main"

        #side_bar Frame
        self.sidebar_frame = CategorySidebar(self)
        self.sidebar_frame.grid(column =0, rowspan=2, sticky ="nsew", padx=(20,0), pady=20)

        #navigation bar
        self.nav_bar = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self.nav_bar.grid(row= 0, column =2, columnspan=2,  sticky ="nsew", padx=20, pady =(20, 0))

        self.noti_btn = ctk.CTkButton(self.nav_bar, text = "Notifications 🕭",
                                       font=("arial", 15, "bold"), corner_radius= 8)
        self.noti_btn.pack(side="right", pady = 10, padx = 10, ipadx = 10, ipady =5)

        self.quick_update_btn = ctk.CTkButton(self.nav_bar, text = "Edit Low Stock",
                                       font=("arial", 15, "bold"), corner_radius= 8,
                                         command=lambda: self.toggle_lists_panel("quick_update"))
        self.quick_update_btn.pack(side="right", pady = 10, padx = 10, ipadx = 10, ipady =5)        

        self.export_btn = ctk.CTkButton(self.nav_bar, text = "Export List",
                                       font=("arial", 15, "bold"), corner_radius= 8,
                                         command=lambda: self.toggle_lists_panel("export"))
        self.export_btn.pack(side="right", pady = 10, padx = 10, ipadx = 10, ipady =5)

        self.history_btn = ctk.CTkButton(self.nav_bar, text = "Item History",
                                       font=("arial", 15, "bold"), corner_radius= 8,
                                         command= lambda: self.toggle_lists_panel("history"))
        self.history_btn.pack(side="right", pady = 10, padx = 10, ipadx = 10, ipady =5)

        #item list frame
        self.list_frame = ShoppingListPanel(self)
        self.list_frame.grid(row =1, column = 2, rowspan=2, columnspan = 2, padx=20, pady=20, sticky ="nsew")

        self.history_frame = HistoryPanel(self)
        self.export_frame = ExportPanel(self)
        self.quick_update_frame = quick_update_panel(self)

        self.discrepancies: list[dict] = []
        self.after(100, self.load_discrepancies)
      
    def toggle_lists_panel(self, target):
        self.history_frame.refresh_hist()

        if self.showing_main == target:
            target = "main"
        self.list_frame.grid_remove()
        self.history_frame.grid_remove()
        self.export_frame.grid_remove()
        self.quick_update_frame.grid_remove()

        self.history_btn.configure(text="Item History")
        self.export_btn.configure(text="Export List")
        self.quick_update_btn.configure(text="Edit Low Stock")

        grid_args = dict(row =1, column = 2, rowspan=2, columnspan = 2, padx=20, pady=20, sticky ="nsew")

        if target == "history":
            self.history_frame.grid(**grid_args)
            self.history_btn.configure(text ="Home Page")

        elif target == "export":
            self.export_frame.grid(**grid_args)
            self.export_btn.configure(text = "Home Page")

        elif target == "update":
            self.quick_update_frame.grid(**grid_args)
            self.quick_update_btn.configure(text = "Home Page")

        else:
            self.list_frame.grid(**grid_args)

        self.showing_main = target

    def change_category(self, category_name):
        self.list_frame.refresh_list(category_name)

    def load_discrepancies(self):
        self.discrepancies = book_check()


app = App()
app.mainloop()