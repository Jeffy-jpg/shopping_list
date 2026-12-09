import customtkinter as ctk

class quick_update_panel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, width=250, corner_radius=10, fg_color= "white")
        self.pack_propagate(False)