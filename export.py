import customtkinter as ctk

class ExportPanel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, width=250, corner_radius=10, fg_color= "dark blue")
        self.pack_propagate(False)