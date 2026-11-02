import unittest

from services.book_parser import split_markdown


class MarkdownLineTests(unittest.TestCase):
    def test_chunk_records_inclusive_line_range(self):
        text = "# 第一章\n第一段\n\n## 1.1 小节\n第二段\n第三段\n"
        chunks = split_markdown(text)
        self.assertEqual(len(chunks), 2)
        self.assertEqual((chunks[0]["start_line"], chunks[0]["end_line"]), (1, 3))
        self.assertEqual((chunks[1]["start_line"], chunks[1]["end_line"]), (4, 6))

    def test_content_line_range_excludes_heading_line(self):
        text = "## 标题\n正文第一行\n正文第二行\n"
        chunk = split_markdown(text)[0]
        self.assertEqual(chunk["content_start_line"], 2)
        self.assertEqual(chunk["content_end_line"], 3)


if __name__ == "__main__":
    unittest.main()
