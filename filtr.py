class Filtr:

    def __init__(self, max_price):
        if max_price <= 0:
            raise ValueError('Максимальная цена должна быть положительной')
        self._max_price = max_price

    @property
    def max_price(self):
        # Условия готового фильтра можно читать, но нельзя случайно заменить.
        return self._max_price

    def podhodit(self, ad):
        return 0 < ad.price <= self._max_price


class FiltrPoKomnatam(Filtr):

    def __init__(self, max_price, how_rooms):
        super().__init__(max_price)
        if how_rooms not in (1, 2, 3, 4):
            raise ValueError('Выберите от 1 до 4 комнат')
        self._how_rooms = how_rooms

    @property
    def how_rooms(self):
        return self._how_rooms

    def podhodit(self, ad):
        # Используем проверку цены родителя, затем добавляем свою проверку.
        return super().podhodit(ad) and ad.rooms == self._how_rooms
