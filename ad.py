class Ad:
    def __init__(self, title, price, rooms, url):
        self.title = title
        self.price = price
        self.rooms = rooms
        self._url = url 

    @property
    def url(self):
        # Внешний код читает ad.url; публичного способа заменить ссылку нет.
        return self._url
