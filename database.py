import sqlite3


class AdDatabase:
    def __init__(self, path):
        self._connection = sqlite3.connect(path)

        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS ads (
                url TEXT PRIMARY KEY,
                title TEXT,
                price REAL,
                rooms INTEGER
            )
        """)

    def exists(self, url):
        row = self._connection.execute(
            "SELECT url FROM ads WHERE url = ?", (url,)
        ).fetchone()
        return row is not None

    def is_empty(self):
        row = self._connection.execute("SELECT COUNT(*) FROM ads").fetchone() #возвр строку в виде кортежа
        count = row[0]
        return count == 0

    def save(self, ad):
        self._connection.execute(
            "INSERT INTO ads (url, title, price, rooms) VALUES (?, ?, ?, ?)",
            (ad.url, ad.title, ad.price, ad.rooms),
        )

    def commit(self):
        self._connection.commit()

    def close(self):
        self._connection.close()