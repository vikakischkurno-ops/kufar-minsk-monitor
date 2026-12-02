from customtkinter import CTkToplevel, CTkLabel, CTkButton


class Uvedomitel:
    def __init__(self, okno):
        self.okno = okno
        self.uvedomlenie = None

    def pokazat(self, kolichestvo):
        if self.uvedomlenie is not None and self.uvedomlenie.winfo_exists(): #существует ли окно
            self.uvedomlenie.destroy()

        self.uvedomlenie = CTkToplevel(self.okno)
        self.uvedomlenie.title('Новые объявления')
        self.uvedomlenie.geometry('360x150')
        self.uvedomlenie.attributes('-topmost', True)
        CTkLabel(self.uvedomlenie, text=f'Новых квартир по фильтру: {kolichestvo}').pack(pady=24)
        CTkButton(self.uvedomlenie, text='Понятно', command=self.uvedomlenie.destroy).pack()
        self.uvedomlenie.after(250, self.podnyat)
        self.okno.bell()

    def podnyat(self):
        if self.uvedomlenie is not None and self.uvedomlenie.winfo_exists():
            self.uvedomlenie.lift()
