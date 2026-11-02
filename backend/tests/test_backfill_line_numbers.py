import unittest

from scripts import backfill_line_numbers as script


class BackfillTests(unittest.TestCase):
    def test_skips_chunks_that_already_have_lines(self):
        book = {"chunks": [{"id": "c1", "heading": "1.1", "start_line": 3}]}
        self.assertEqual(script.backfill(book), (0, 1))

    def test_fills_lines_for_chunk_under_md_heading(self):
        book = {"chunks": [
            {"id": "c0", "heading": "1.md", "content": "# 一\n正文\n"},
            {"id": "c1", "heading": "一", "content": "正文"},
        ]}
        updated, skipped = script.backfill(book)
        self.assertEqual((updated, skipped), (1, 1))
        self.assertEqual(book["chunks"][1]["start_line"], 1)


if __name__ == "__main__":
    unittest.main()
