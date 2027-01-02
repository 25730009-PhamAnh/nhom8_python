"""Unit test cho trang Quiz Manager. Không cần MySQL. Chạy ở thư mục gốc: `python -m unittest -v`."""

import re
import unittest

from quiz_manager.app import create_app


class PageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = create_app().test_client()

    def test_page_only_uses_local_files(self) -> None:
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)

        links = re.findall(r'(?:src|href)="([^"#]+)"', page.get_data(as_text=True))
        files = [link for link in links if link != "/"]
        self.assertTrue(files)
        for file in files:
            with self.subTest(file=file):
                self.assertTrue(file.startswith("/static/"))  # mở trang không cần mạng
                with self.client.get(file) as response:
                    self.assertEqual(response.status_code, 200)

    def test_old_form_links_are_gone(self) -> None:
        for link in ("/questions/new", "/questions/1/edit"):
            with self.subTest(link=link):
                self.assertEqual(self.client.get(link).status_code, 404)


if __name__ == "__main__":
    unittest.main()
