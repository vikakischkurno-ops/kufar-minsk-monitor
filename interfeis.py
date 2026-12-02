from customtkinter import (
    CTk, CTkFrame, CTkLabel, CTkEntry,
    CTkButton, CTkOptionMenu, set_appearance_mode #тема
)
from tkinter import ttk
from monitor import Monitor
from uvedomitel import Uvedomitel
import webbrowser


class WindowApp(CTk):
    def __init__(self, proverka):
        super().__init__()
        set_appearance_mode('light')
        self.title('Kufar Минск — мониторинг аренды')
        self.geometry('1100x650')
        self.minsize(900, 500)
        self.configure(fg_color='#F1F5FB')
        self.rezultat = None
        self.tekuschie_filtry = None
        
        self.sozdat_paneli()
        self.sozdat_filtry()
        self.sozdat_spisok()
        self.uvedomitel = Uvedomitel(self)
        self.monitor = Monitor(self, proverka, self.uvedomitel)
        self.protocol('WM_DELETE_WINDOW', self.zakryt)

    # СОЗДАНИЕ ЭЛЕМЕНТОВ ОКНА

    def sozdat_paneli(self):
        # Заголовок, левая панель фильтров и правая панель таблицы.
        CTkLabel(
            self,
            text='Kufar Минск · Аренда квартир',
            font=('Segoe UI', 22, 'bold'),
            text_color='#152B49',
        ).pack(anchor='w', padx=20, pady=16)
        self.panel_filtrov = CTkFrame(self, width=240, fg_color='#FFFFFF')
        self.panel_filtrov.pack(side='left', fill='y', padx=(16, 8), pady=(0, 16))
        self.panel_filtrov.pack_propagate(False)
        self.panel_obyavleniy = CTkFrame(self, fg_color='#FFFFFF')
        self.panel_obyavleniy.pack(side='left', fill='both', expand=True, padx=(8, 16), pady=(0, 16))

    def sozdat_filtry(self):
        CTkLabel(
            self.panel_filtrov,
            text='Фильтры поиска',
            font=('Segoe UI', 18, 'bold'),
            text_color='#152B49',
        ).pack(pady=18)
        CTkLabel(self.panel_filtrov, text='Максимальная цена, BYN', text_color='#152B49').pack(pady=(8, 4))
        self.pole_ceny = CTkEntry(self.panel_filtrov, height=38)
        self.pole_ceny.pack(fill='x', padx=18)
        CTkLabel(self.panel_filtrov, text='Количество комнат', text_color='#152B49').pack(pady=(16, 4))
        self.vybor_komnat = CTkOptionMenu(
            self.panel_filtrov,
            values=['Любое', '1', '2', '3', '4'],
            fg_color='#2F80ED',
        )
        self.vybor_komnat.set('')
        self.vybor_komnat.pack(fill='x', padx=18)
        CTkLabel(self.panel_filtrov, text='Проверка каждые 60 секунд', text_color='#64748B').pack(pady=18)
        self.knopka = CTkButton(
            self.panel_filtrov,
            text='Запустить мониторинг',
            command=self.zapustit_proverku,
            fg_color='#2F80ED',
        )
        self.knopka.pack(fill='x', padx=18, pady=(0, 10))
        self.knopka_stop = CTkButton(
            self.panel_filtrov,
            text='Остановить',
            command=self.ostanovit_monitor,
            state='disabled',
            fg_color='#F45164',
        )
        self.knopka_stop.pack(fill='x', padx=18)
        self.status = CTkLabel(
            self.panel_filtrov,
            text='Мониторинг остановлен',
            wraplength=200,
            text_color='#64748B',
        )
        self.status.pack(padx=18, pady=18)

    def sozdat_spisok(self):
        self.schetchik = CTkLabel(
            self.panel_obyavleniy,
            text='Задайте фильтры и запустите мониторинг',
            text_color='#152B49',
        )
        self.schetchik.pack(anchor='w', padx=14, pady=10)
        CTkLabel(
            self.panel_obyavleniy,
            text='Сначала новые. Двойной щелчок — открыть объявление.',
            text_color='#64748B',
        ).pack(anchor='w', padx=14)
        self.vremya_proverki = CTkLabel(
            self.panel_obyavleniy,
            text='Проверок ещё не было',
            text_color='#64748B',
        )
        self.vremya_proverki.pack(side='bottom', anchor='w', padx=14, pady=8)
        oblast = CTkFrame(self.panel_obyavleniy, fg_color='transparent')
        oblast.pack(fill='both', expand=True, padx=12, pady=10)

        stil = ttk.Style(self)
        stil.configure('Obyavleniya.Treeview', font=('Segoe UI', 14), rowheight=38)
        stil.configure('Obyavleniya.Treeview.Heading', font=('Segoe UI', 13, 'bold'))
        self.tablitsa = ttk.Treeview( 
            oblast,
            columns=('title', 'price', 'rooms', 'url'),
            show='headings',
            style='Obyavleniya.Treeview',
        )
        self.tablitsa.heading('title', text='Название')
        self.tablitsa.heading('price', text='Цена, BYN')
        self.tablitsa.heading('rooms', text='Комнат')
        self.tablitsa.heading('url', text='Ссылка')
        self.tablitsa.column('title', width=300, minwidth=150)
        self.tablitsa.column('price', width=110, minwidth=100, stretch=False)
        self.tablitsa.column('rooms', width=90, minwidth=80, stretch=False)
        self.tablitsa.column('url', width=240, minwidth=100)
        polosa = ttk.Scrollbar(oblast, orient='vertical', command=self.tablitsa.yview)
        self.tablitsa.configure(yscrollcommand=polosa.set)
        polosa.pack(side='right', fill='y')
        self.tablitsa.pack(side='left', fill='both', expand=True)
        self.tablitsa.bind('<Double-1>', self.otkryt_obyavlenie)

    # ДЕЙСТВИЯ ПОЛЬЗОВАТЕЛЯ И ВЫВОД ДАННЫХ

    def zapustit_proverku(self):
        try:
            cena = int(self.pole_ceny.get())
            vybor = self.vybor_komnat.get()
            if vybor == 'Любое':
                komnaty = None
            else:
                komnaty = int(vybor)
            if cena <= 0:
                raise ValueError
        except ValueError:
            self.status.configure(text='Укажите корректную цену и количество комнат.')
            return
        # Очищаем таблицу только когда пользователь изменил фильтры.
        if self.monitor.rabotaet or self.monitor.zagruzka:
            return
        if self.tekuschie_filtry != (cena, komnaty):
            for stroka in self.tablitsa.get_children():
                self.tablitsa.delete(stroka)
            self.tekuschie_filtry = (cena, komnaty)
        self.monitor.zapustit(cena, komnaty)

    def pokazat_rezultat(self):
        verhnyaya_stroka = self.zapomnit_prokrutku()

        dobavleno = False
        for nomer, ad in enumerate(self.rezultat['obyavleniya']):
            # Адрес — уникальное имя строки. Существующие строки не трогаем.
            if not self.tablitsa.exists(ad.url):
                self.tablitsa.insert(
                    '', nomer, iid=ad.url,
                    values=(ad.title, f'{ad.price:g}', ad.rooms, ad.url)
                )
                dobavleno = True

        kolichestvo = len(self.tablitsa.get_children())
        if dobavleno:
            self.vosstanovit_prokrutku(verhnyaya_stroka)
        self.schetchik.configure(text=f"Показано: {kolichestvo}. Новых: {self.rezultat['novyh']}")

    def zapomnit_prokrutku(self):
        # Запоминаем адрес объявления, которое сейчас находится сверху.
        stroki = self.tablitsa.get_children()
        polozhenie = self.tablitsa.yview()[0]
        if not stroki or polozhenie == 0:
            return None
        nomer = round(polozhenie * len(stroki))
        nomer = min(nomer, len(stroki) - 1)
        return stroki[nomer]

    def vosstanovit_prokrutku(self, verhnyaya_stroka):
        if verhnyaya_stroka is None:
            return
        nomer = self.tablitsa.index(verhnyaya_stroka)
        kolichestvo = len(self.tablitsa.get_children())
        self.tablitsa.yview_moveto(nomer / kolichestvo)

    def otkryt_obyavlenie(self, event):
        stroka = self.tablitsa.identify_row(event.y)
        if stroka:
            url = self.tablitsa.item(stroka, 'values')[3]
            webbrowser.open(url)

    def pokazat_sostoyanie(self, rabotaet, text):
        self.status.configure(text=text)
        if rabotaet:
            sostoyanie = 'disabled'
            sostoyanie_stop = 'normal'
        else:
            sostoyanie = 'normal'
            sostoyanie_stop = 'disabled'
        self.knopka.configure(state=sostoyanie)
        self.pole_ceny.configure(state=sostoyanie)
        self.vybor_komnat.configure(state=sostoyanie)
        self.knopka_stop.configure(state=sostoyanie_stop)

    def ostanovit_monitor(self):
        self.monitor.ostanovit()

    def zakryt(self):
        self.monitor.zakryt()
        self.destroy()
