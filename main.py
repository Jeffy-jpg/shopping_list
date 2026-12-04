import customtkinter as ctk
from sidebar import CategorySidebar
from list import ShoppingListPanel
from tkinter import *
from history import HistoryPanel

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

        self.showing_history = False

        #side_bar Frame
        self.sidebar_frame = CategorySidebar(self)
        self.sidebar_frame.grid(column =0, rowspan=2, sticky ="nsew", padx=(20,0), pady=20)

        #navigation bar
        self.nav_bar = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self.nav_bar.grid(row= 0, column =2, columnspan=2,  sticky ="nsew", padx=20, pady =(20, 0))

        self.noti_btn = ctk.CTkButton(self.nav_bar, text = "Notifications 🕭",
                                       font=("arial", 15, "bold"), corner_radius= 8)
        self.noti_btn.pack(side="right", pady = 10, padx = 10, ipadx = 10, ipady =5)

        self.import_btn = ctk.CTkButton(self.nav_bar, text = "Edit Low Stock",
                                       font=("arial", 15, "bold"), corner_radius= 8,
                                         command=self.toggle_history_panel)
        self.import_btn.pack(side="right", pady = 10, padx = 10, ipadx = 10, ipady =5)        

        self.export_btn = ctk.CTkButton(self.nav_bar, text = "Export List",
                                       font=("arial", 15, "bold"), corner_radius= 8,
                                         command=self.toggle_history_panel)
        self.export_btn.pack(side="right", pady = 10, padx = 10, ipadx = 10, ipady =5)

        self.history_btn = ctk.CTkButton(self.nav_bar, text = "Item History",
                                       font=("arial", 15, "bold"), corner_radius= 8,
                                         command=self.toggle_history_panel)
        self.history_btn.pack(side="right", pady = 10, padx = 10, ipadx = 10, ipady =5)

        #item list frame
        self.list_frame = ShoppingListPanel(self)
        self.list_frame.grid(row =1, column = 2, rowspan=2, columnspan = 2, padx=20, pady=20, sticky ="nsew")

        self.history_frame = HistoryPanel(self)

    def toggle_history_panel(self):
        if not self.showing_history:
            self.list_frame.grid_remove()

            self.history_frame.grid(row =1, column = 2, rowspan=2, columnspan = 2, padx=20, pady=20, sticky ="nsew")
            self.history_btn.configure(text = "Home Page")
            self.showing_history = True
        else:
            self.history_frame.grid_remove()
            self.sidebar_frame.grid()
            self.list_frame.grid()

            self.history_btn.configure(text = "Item History")
            self.showing_history = False


    def change_category(self, category_name):
        self.list_frame.refresh_list(category_name)


app = App()
app.mainloop()