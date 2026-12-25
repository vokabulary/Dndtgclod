import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import app

FORM = {"name": "Торин", "messenger": "Telegram", "nick": "@thorin",
        "about": "Играю дварфом-воином, свободен по субботам."}


class SignupTest(unittest.TestCase):
    def setUp(self):
        app.last_sent.clear()
        self.client = TestClient(app.app)

    def post(self, content):
        files = {"sheet": ("sheet.pdf", content, "application/pdf")}
        return self.client.post("/signup", data=FORM, files=files)

    def test_page(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    @patch("app.send_pdf")
    @patch("app.send_message")
    def test_signup(self, message, pdf):
        self.assertEqual(self.post(b"%PDF-1.4 test").status_code, 200)
        message.assert_called_once()
        pdf.assert_called_once()

    def test_not_pdf(self):
        self.assertEqual(self.post(b"hello").status_code, 400)


if __name__ == "__main__":
    unittest.main()
