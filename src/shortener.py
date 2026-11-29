"""URL shortening backed by custom hash tables."""

from urllib.parse import urlsplit

from src.base62 import encode_base62
from src.hash_table import HashTable, LinearHashTable


class URLShortener:
    def __init__(self, table_type="chaining", table_class=None, linear=False):
        if table_class is not None:
            table_type = table_class
        if linear:
            table_type = LinearHashTable
        table_class = self._resolve_table_class(table_type)
        self.table_type = "linear" if table_class is LinearHashTable else "chaining"
        self._url_to_code = table_class()
        self._code_to_url = table_class()
        self._next_id = 0

    @staticmethod
    def _resolve_table_class(table_type):
        if table_type in (HashTable, "chaining", "chain", "separate_chaining"):
            return HashTable
        if table_type in (
            LinearHashTable,
            "linear",
            "linear_probing",
            "linear-probing",
        ):
            return LinearHashTable
        raise ValueError(
            "table_type must be 'chaining' or 'linear', or a table class"
        )

    def set_table_type(self, table_type):
        """Switch both tables while preserving every existing mapping."""
        table_class = self._resolve_table_class(table_type)
        new_type = "linear" if table_class is LinearHashTable else "chaining"
        if new_type == self.table_type:
            return

        old_url_to_code = self._url_to_code
        old_code_to_url = self._code_to_url
        self._url_to_code = table_class()
        self._code_to_url = table_class()
        for url, code in old_url_to_code.items():
            self._url_to_code[url] = code
        for code, url in old_code_to_url.items():
            self._code_to_url[code] = url
        self.table_type = new_type

    def shorten(self, url):
        self._validate_url(url)
        existing_code = self._url_to_code.get(url)
        if existing_code is not None:
            return existing_code

        code = encode_base62(self._next_id)
        self._next_id += 1
        self._url_to_code[url] = code
        self._code_to_url[code] = url
        return code

    def expand(self, code):
        if not isinstance(code, str):
            raise KeyError(code)
        return self._code_to_url[code]

    @staticmethod
    def _validate_url(url):
        if not isinstance(url, str):
            raise TypeError("url must be a string")
        if (
            not url
            or url != url.strip()
            or any(character.isspace() or ord(character) < 32 or ord(character) == 127
                   for character in url)
            or "\\" in url
        ):
            raise ValueError("url must be an absolute HTTP or HTTPS URL")
        try:
            parsed = urlsplit(url)
            hostname = parsed.hostname
            parsed.port
        except ValueError as error:
            raise ValueError("url must be a valid absolute HTTP or HTTPS URL") from error
        if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc or not hostname:
            raise ValueError("url must be an absolute HTTP or HTTPS URL")
