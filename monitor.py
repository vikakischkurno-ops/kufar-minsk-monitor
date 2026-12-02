from pathlib import Path
from kufar import IstochnikKufar
from database import AdDatabase
from filtr import Filtr, FiltrPoKomnatam
from datetime import datetime
from threading import Thread
from queue import Queue, Empty


class Monitor:
    def __init__(self, okno, proverka, uvedomitel):
        self.okno = okno
        self.proverka = proverka
        self.uvedomitel = uvedomitel
        self.rabotaet = False
        self.zagruzka = False
        self.taimer = None
        self.ochered = Queue()
        self.interval = 60

    def zapustit(self, cena, komnaty):
        if self.rabotaet or self.zagruzka:
            return
        self.cena = cena
        self.komnaty = komnaty
        self.rabotaet = True
        self.proverit()

    def proverit(self):
        self.taimer = None
        if not self.rabotaet:
            return
        self.zagruzka = True
        self.okno.pokazat_sostoyanie(True, 'Проверяем объявления…')
        self.potok = Thread(target=self.vypolnit_proverku, daemon=True) #поток не будет удерживать программу запущенной после завершения главного потока
        self.potok.start()
        self.taimer = self.okno.after(200, self.proverit_zavershenie)
        #через 200 миллисекунд вызвать метод проверки результата.

    # Рабочий поток передаёт данные через очередь, не изменяя окно.
    def peredat_rezultat(self, rezultat):
        if not self.rabotaet:
            return False
        self.ochered.put((rezultat, None))
        return True

    def vypolnit_proverku(self):
        try:
            rezultat = self.proverka(self.cena, self.komnaty, self.peredat_rezultat)
            self.ochered.put((rezultat, None))
        except Exception as error:
            self.ochered.put((None, str(error)))

    # Главный поток читает очередь и обновляет интерфейс.
    def proverit_zavershenie(self):
        self.taimer = None
        try:
            rezultat, oshibka = self.ochered.get_nowait()
        except Empty: #Empty — исключение, которое возникает, если get_nowait() вызван у пустой очереди.
            self.taimer = self.okno.after(200, self.proverit_zavershenie)
            return
        if oshibka is not None:
            self.zagruzka = False
            self.rabotaet = False
            self.okno.pokazat_sostoyanie(False, 'Ошибка: ' + oshibka)
            return
        if self.rabotaet:
            self.okno.rezultat = rezultat
            self.okno.pokazat_rezultat()
        if not rezultat['gotovo']:
            # Получена часть данных: ждём следующую, кнопки уже настроены.
            self.taimer = self.okno.after(200, self.proverit_zavershenie)
            return
        self.zagruzka = False
        if not self.rabotaet:
            self.okno.pokazat_sostoyanie(False, 'Мониторинг остановлен')
            return
        vremya = datetime.now().strftime('%H:%M:%S')
        self.okno.vremya_proverki.configure(text=f'Последняя проверка: {vremya}')
        self.okno.pokazat_sostoyanie(True, f"Проверка завершена. Новых: {rezultat['novyh']}. Повтор через 60 сек.")
        if rezultat['novyh'] > 0:
            self.uvedomitel.pokazat(rezultat['novyh'])
        self.taimer = self.okno.after(self.interval * 1000, self.proverit)

    def ostanovit(self):
        self.rabotaet = False
        if self.zagruzka:
            self.okno.pokazat_sostoyanie(True, 'Завершаем текущий запрос...')
            self.okno.knopka_stop.configure(state='disabled')
            return
        if self.taimer is not None:
            self.okno.after_cancel(self.taimer)
            self.taimer = None
        self.okno.pokazat_sostoyanie(False, 'Мониторинг остановлен')

    def zakryt(self):
        self.rabotaet = False
        if self.taimer is not None:
            self.okno.after_cancel(self.taimer)
            self.taimer = None


# Функции получения и обработки объявлений.
KUFAR_URL = 'https://api.kufar.by/search-api/v2/search/rendered-paginated'
DB_PATH = Path(__file__).with_name('ads.db')


def obrabotat_porciyu(obyavleniya, database, filtr, pervyj_zapusk):
    # Одна порция: сохранить, отфильтровать, посчитать новые.
    podhodyaschie = {}
    novyh = 0
    for ad in obyavleniya:
        novoe = not database.exists(ad.url)
        if novoe:
            database.save(ad)
        if filtr.podhodit(ad):
            podhodyaschie[ad.url] = ad
            if novoe and not pervyj_zapusk:
                novyh += 1
    database.commit()
    return podhodyaschie, novyh


def proverit_obyavleniya(max_price, how_rooms, peredat=None):
    istochnik = IstochnikKufar(KUFAR_URL)
    # Выбираем разновидность один раз; дальше код работает с ними одинаково.
    if how_rooms is None:
        filtr = Filtr(max_price)
    else:
        filtr = FiltrPoKomnatam(max_price, how_rooms)
    database = AdDatabase(DB_PATH)
    podhodyaschie = {}  # url -> объявление; повторы с разных страниц отсеиваются сами
    tokeny = set()
    novyh = 0
    cursor = None

    try:
        # Если база пустая, это первый запуск: старые объявления не считаем новыми.
        pervyj_zapusk = database.is_empty()
        while True:
            obyavleniya, cursor = istochnik.poluchit_stranicu(cursor)
            podhodyaschie_porcii, novyh_porcii = obrabotat_porciyu(
                obyavleniya, database, filtr, pervyj_zapusk
            )
            # update объединяет два словаря по ссылкам объявлений.
            podhodyaschie.update(podhodyaschie_porcii)
            novyh += novyh_porcii

            rezultat = {
                'obyavleniya': sorted(podhodyaschie.values(),
                key=lambda ad: istochnik.daty[ad.url], reverse=True),
                'novyh': novyh,
                'gotovo': False,
            }
            if not cursor:
                break
            if cursor in tokeny:
                raise ValueError('Kufar повторил страницу; получена не вся выдача')
            tokeny.add(cursor)
            # Показываем уже полученные объявления, пока загружаются остальные.
            if peredat is not None and peredat(rezultat) is False:
                break
    finally:
        database.close()

    rezultat['gotovo'] = True
    return rezultat
