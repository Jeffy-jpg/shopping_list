import customtkinter as ctk

class discrepancies_panel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, width=250, corner_radius=10, fg_color= "yellow") #change to transparent when ready
        self.pack_propagate(False)

    #Temp placeholder. this is for the filter on the sidebar
    def filter_by_category(self, category_name: str):
        self.current_category = category_name