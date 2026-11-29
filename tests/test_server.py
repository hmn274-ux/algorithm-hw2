import http.client
import os
import threading
import unittest
from urllib.parse import urlencode
from unittest.mock import patch

from src.hash_table import HashTable
from src.hash_table import LinearHashTable
from src.server import create_server
from src.shortener import URLShortener


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.codespaces_env = patch.dict(
            os.environ,
            {
                "CODESPACE_NAME": "",
                "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "",
            },
        )
        self.codespaces_env.start()
        self.shortener = URLShortener()
        self.server = create_server(port=0, shortener=self.shortener)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.host, self.port = self.server.server_address

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.codespaces_env.stop()

    def _request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        response_body = response.read().decode("utf-8")
        response_headers = response.headers
        status = response.status
        connection.close()
        return status, response_headers, response_body

    def test_home_page_has_url_form(self):
        status, headers, body = self._request("GET", "/")

        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn('<form method="post" action="/">', body)
        self.assertIn('name="url"', body)
        self.assertIn('name="table_type"', body)
        self.assertIn("개별 체이닝", body)
        self.assertIn("선형 탐지", body)

    def test_post_switches_table_type_from_home_form(self):
        body = urlencode({
            "url": "https://linear.example",
            "table_type": "linear",
        })
        status, _, result_page = self._request(
            "POST",
            "/",
            body,
            {"Content-Type": "application/x-www-form-urlencoded"},
        )

        self.assertEqual(status, 200)
        self.assertIsInstance(
            self.shortener._url_to_code,
            LinearHashTable,
        )
        self.assertIn("선형 탐지", result_page)

    def test_post_displays_short_link_and_code_redirects(self):
        original_url = "https://example.com/path?q=1"
        body = urlencode({"url": original_url})
        status, _, result_page = self._request(
            "POST",
            "/",
            body,
            {"Content-Type": "application/x-www-form-urlencoded"},
        )
        expected_link = "/0"

        self.assertEqual(status, 200)
        self.assertIn(expected_link, result_page)
        self.assertNotIn("localhost", result_page)
        self.assertIn(original_url, result_page)

        status, headers, _ = self._request("GET", "/0")
        self.assertEqual(status, 302)
        self.assertEqual(headers["Location"], original_url)

    def test_localhost_host_gets_relative_short_link(self):
        body = urlencode({"url": "https://example.net"})
        status, _, result_page = self._request(
            "POST",
            "/",
            body,
            {
                "Content-Type": "application/x-www-form-urlencoded",
                "Host": "localhost:8000",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn('href="/0"', result_page)
        self.assertNotIn("localhost", result_page)

    def test_public_url_overrides_request_host_in_generated_links(self):
        server = create_server(
            port=0,
            shortener=self.shortener,
            public_url="http://192.168.1.10:8000/",
        )
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            connection = http.client.HTTPConnection(
                "127.0.0.1", server.server_port
            )
            body = urlencode({"url": "https://example.com"})
            connection.request(
                "POST",
                "/",
                body=body,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            response = connection.getresponse()
            result_page = response.read().decode("utf-8")
            connection.close()

            self.assertEqual(response.status, 200)
            self.assertIn("http://192.168.1.10:8000/0", result_page)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_codespaces_public_url_is_detected_automatically(self):
        with patch.dict(
            os.environ,
            {
                "CODESPACE_NAME": "my-codespace",
                "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "app.github.dev",
            },
        ):
            server = create_server(port=0, shortener=self.shortener)
        try:
            expected_url = (
                f"https://my-codespace-{server.server_port}.app.github.dev"
            )
            self.assertEqual(server.public_url, expected_url)
        finally:
            server.server_close()

    def test_forwarded_host_and_scheme_are_used_for_generated_links(self):
        body = urlencode({"url": "https://example.com"})
        status, _, result_page = self._request(
            "POST",
            "/",
            body,
            {
                "Content-Type": "application/x-www-form-urlencoded",
                "Host": "localhost:8000",
                "X-Forwarded-Host": "vm.example:8000",
                "X-Forwarded-Proto": "https",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn("https://vm.example:8000/0", result_page)

    def test_public_url_must_be_an_origin(self):
        with self.assertRaises(ValueError):
            create_server(port=0, public_url="http://192.168.1.10:8000/path")

    def test_linear_table_can_be_selected_and_rendered(self):
        server = create_server(port=0, table_type="linear")
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            connection = http.client.HTTPConnection(
                "127.0.0.1", server.server_port
            )
            body = urlencode({"url": "https://linear.example"})
            connection.request(
                "POST",
                "/",
                body=body,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            response = connection.getresponse()
            response.read()
            connection.close()

            connection = http.client.HTTPConnection(
                "127.0.0.1", server.server_port
            )
            connection.request("GET", "/table")
            response = connection.getresponse()
            page = response.read().decode("utf-8")
            connection.close()

            self.assertIsInstance(
                server.shortener._url_to_code,
                LinearHashTable,
            )
            self.assertEqual(response.status, 200)
            self.assertIn("선형 탐지", page)
            self.assertIn("선형 탐지 경로 펼치기", page)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_invalid_submission_and_unknown_code_return_errors(self):
        body = urlencode({"url": "not a URL"})
        status, _, error_page = self._request(
            "POST",
            "/",
            body,
            {"Content-Type": "application/x-www-form-urlencoded"},
        )
        self.assertEqual(status, 400)
        self.assertIn("주소를 줄이지 못했어요", error_page)

        status, _, missing_page = self._request("GET", "/missing")
        self.assertEqual(status, 404)
        self.assertIn("링크를 찾을 수 없습니다", missing_page)

    def test_table_shows_chained_nodes_and_horner_calculations(self):
        urls = ("https://a.example", "https://i.example")
        table = self.shortener._url_to_code
        self.assertIsInstance(table, HashTable)
        self.assertEqual(table.hash_index(urls[0]), table.hash_index(urls[1]))
        for url in urls:
            self.shortener.shorten(url)

        status, _, body = self._request("GET", "/table")

        self.assertEqual(status, 200)
        self.assertIn("URL 키", body)
        self.assertIn("짧은 코드", body)
        self.assertIn("짧은 링크", body)
        self.assertIn("&rarr;", body)
        self.assertEqual(body.count("<details>"), 2)
        self.assertIn("호너 해시 계산 펼치기", body)
        self.assertIn("× 31", body)
        self.assertIn("최종 칸", body)


if __name__ == "__main__":
    unittest.main()
