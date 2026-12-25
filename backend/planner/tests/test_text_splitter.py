
from django.test import SimpleTestCase

from planner.services.rag.text_splitter import split_text


class TextSplitterTests(SimpleTestCase):

    def test_empty_text(self):
        self.assertEqual(split_text(""), [])

    def test_short_text(self):
        result = split_text("Hyderabad is a beautiful city.")

        self.assertEqual(
            result,
            ["Hyderabad is a beautiful city."]
        )

    def test_long_text_is_split(self):
        text = "Hyderabad is wonderful. " * 100

        result = split_text(
            text,
            chunk_size=100,
            overlap=20,
        )

        self.assertGreater(len(result), 1)

        for chunk in result:
            self.assertLessEqual(len(chunk), 100)

    def test_invalid_chunk_size(self):
        with self.assertRaises(ValueError):
            split_text("Hello", chunk_size=0)

    def test_invalid_overlap(self):
        with self.assertRaises(ValueError):
            split_text("Hello", chunk_size=100, overlap=100)
