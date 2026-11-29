import unittest

from src.shortener import URLShortener
from src.hash_table import HashTable, LinearHashTable


class URLShortenerTests(unittest.TestCase):
    def test_shortener_can_select_linear_probing_tables(self):
        shortener = URLShortener(table_type="linear")

        self.assertEqual(shortener.table_type, "linear")
        self.assertIsInstance(shortener._url_to_code, LinearHashTable)
        self.assertIsInstance(shortener._code_to_url, LinearHashTable)
        code = shortener.shorten("https://linear.example")
        self.assertEqual(shortener.expand(code), "https://linear.example")

    def test_shortener_accepts_table_class_and_alias(self):
        shortener = URLShortener(table_class=LinearHashTable)
        self.assertEqual(shortener.table_type, "linear")

    def test_switching_table_type_preserves_mappings(self):
        shortener = URLShortener()
        code = shortener.shorten("https://example.com")

        shortener.set_table_type("linear")

        self.assertEqual(shortener.table_type, "linear")
        self.assertIsInstance(shortener._url_to_code, LinearHashTable)
        self.assertEqual(shortener.shorten("https://example.com"), code)
        self.assertEqual(shortener.expand(code), "https://example.com")

    def test_shorten_and_expand_url(self):
        shortener = URLShortener()
        code = shortener.shorten("https://example.com/path?q=1")

        self.assertEqual(code, "0")
        self.assertEqual(shortener.expand(code), "https://example.com/path?q=1")

    def test_same_url_gets_same_code(self):
        shortener = URLShortener()
        first = shortener.shorten("https://example.com")

        self.assertEqual(shortener.shorten("https://example.com"), first)

    def test_distinct_urls_get_sequential_codes(self):
        shortener = URLShortener()

        self.assertEqual(shortener.shorten("https://one.example"), "0")
        self.assertEqual(shortener.shorten("https://two.example"), "1")

    def test_invalid_urls_are_rejected(self):
        shortener = URLShortener()
        invalid_urls = (
            "",
            "   ",
            "example.com",
            "ftp://example.com",
            "https://",
            "https://example.com:bad",
            "https://example.com/a b",
            "https:// example.com",
        )
        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    shortener.shorten(url)

    def test_non_string_url_is_rejected(self):
        shortener = URLShortener()
        for url in (None, 1, True):
            with self.subTest(url=url):
                with self.assertRaises(TypeError):
                    shortener.shorten(url)

    def test_query_fragment_and_http_url_are_preserved(self):
        shortener = URLShortener()
        url = "http://example.com/path?q=1#section"

        code = shortener.shorten(url)

        self.assertEqual(shortener.expand(code), url)

    def test_unknown_code_is_rejected(self):
        with self.assertRaises(KeyError):
            URLShortener().expand("missing")


if __name__ == "__main__":
    unittest.main()
