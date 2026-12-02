from urllib.request import urlopen
from urllib.parse import urlencode
import json
from ad import Ad


class IstochnikKufar:
    def __init__(self, url):
        self.url = url
        self.daty = {}

    def poluchit_stranicu(self, cursor=None):
        # Один запрос получает одну порцию, а не весь каталог сразу.
        params = {
            'cat': '1010', 'typ': 'let', 'rgn': '7', 'size': '200',
            'gtsy': 'country-belarus~province-minsk~locality-minsk', 'cur': 'BYN'
        }
        
        if cursor is not None:
            params['cursor'] = cursor
        with urlopen(self.url + '?' + urlencode(params), timeout=15) as response:
            dannye = json.load(response)

        obyavleniya = []
        for slovar in dannye['ads']:
            komnaty = None
            for parametr in slovar.get('ad_parameters', []): #Если ключа ad_parameters нет, .get() вернёт указанный нами пустой список
                if parametr['p'] == 'rooms':
                    try:
                        komnaty = int(parametr['v'])
                    except (ValueError, TypeError):
                        komnaty = None
            try:
                cena = int(slovar['price_byn']) / 100
            except (KeyError, ValueError, TypeError):
                continue
            ad = Ad(slovar['subject'], cena, komnaty, slovar['ad_link'])
            obyavleniya.append(ad)
            self.daty[ad.url] = slovar.get('list_time') or ''

        cursor = None
        for stranica in dannye['pagination']['pages']:
            if stranica['label'] == 'next':
                cursor = stranica['token']

        return obyavleniya, cursor
