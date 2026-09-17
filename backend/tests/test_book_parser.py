import unittest

from services.book_parser import repair_parsed_book, split_markdown


class SplitMarkdownTests(unittest.TestCase):
    def test_ignores_markdown_headings_inside_fenced_code(self):
        markdown = """# Chapter

Intro.

## Training

```python
# Remove white spaces from file name
value = 1
```

Training text.
"""

        chunks = split_markdown(markdown)

        self.assertEqual([chunk["heading"] for chunk in chunks], ["Chapter", "Training"])
        self.assertIn("# Remove white spaces from file name", chunks[1]["content"])
        self.assertEqual(chunks[1]["chapter_path"], ["Chapter"])

    def test_listing_inherits_the_current_section_path(self):
        markdown = """# Chapter 5

## 5.2 Training LLMs

Short introduction.

# Listing 5.3 The main training function

```python
def train():
    pass
```

## 5.3 Sampling

Sampling text.
"""

        chunks = split_markdown(markdown)
        listing = next(chunk for chunk in chunks if chunk["heading"].startswith("Listing 5.3"))
        sampling = next(chunk for chunk in chunks if chunk["heading"] == "5.3 Sampling")

        self.assertEqual(listing["chapter_path"], ["Chapter 5", "5.2 Training LLMs"])
        self.assertGreater(listing["level"], 2)
        self.assertEqual(sampling["chapter_path"], ["Chapter 5"])

    def test_consecutive_listings_are_siblings(self):
        markdown = """# Chapter 5

## 5.2 Training LLMs

Section intro.

# Listing 5.3 Training

First example.

# Listing 5.4 Evaluation

Second example.
"""

        chunks = split_markdown(markdown)
        listings = [chunk for chunk in chunks if chunk["heading"].startswith("Listing")]

        self.assertEqual(listings[0]["chapter_path"], ["Chapter 5", "5.2 Training LLMs"])
        self.assertEqual(listings[1]["chapter_path"], ["Chapter 5", "5.2 Training LLMs"])

    def test_empty_file_wrapper_is_not_emitted(self):
        markdown = """# chapter.md

# Chapter

Content.
"""

        chunks = split_markdown(markdown)

        self.assertEqual([chunk["heading"] for chunk in chunks], ["Chapter"])

    def test_repairs_legacy_chunks_without_losing_code_comments(self):
        legacy = {
            "book_id": "book",
            "title": "Book",
            "chunks": [
                {
                    "id": "chunk_001",
                    "heading": "Chapter",
                    "level": 1,
                    "chapter_path": [],
                    "content": "Intro",
                    "content_type": "concept",
                },
                {
                    "id": "chunk_002",
                    "heading": "5.2 Training",
                    "level": 2,
                    "chapter_path": ["Chapter"],
                    "content": "```python",
                    "content_type": "concept",
                },
                {
                    "id": "chunk_003",
                    "heading": "fake code comment",
                    "level": 1,
                    "chapter_path": [],
                    "content": "value = 1\n```",
                    "content_type": "example",
                },
                {
                    "id": "chunk_004",
                    "heading": "Listing 5.3 Main training function",
                    "level": 1,
                    "chapter_path": [],
                    "content": "```python\ndef train(): pass\n```",
                    "content_type": "example",
                },
            ],
        }

        repaired = repair_parsed_book(legacy)

        self.assertEqual(
            [chunk["heading"] for chunk in repaired["chunks"]],
            ["Chapter", "5.2 Training", "Listing 5.3 Main training function"],
        )
        training = repaired["chunks"][1]
        listing = repaired["chunks"][2]
        self.assertIn("# fake code comment", training["content"])
        self.assertEqual(listing["chapter_path"], ["Chapter", "5.2 Training"])
        self.assertEqual(listing["content_type"], "example")

    def test_repaired_section_with_embedded_listing_is_an_example(self):
        legacy = {
            "book_id": "book",
            "title": "Book",
            "chunks": [
                {
                    "id": "chunk_001",
                    "heading": "5.2 Training",
                    "level": 2,
                    "chapter_path": ["Chapter"],
                    "content": "Training intro.\n\n```python",
                    "content_type": "concept",
                },
                {
                    "id": "chunk_002",
                    "heading": "Listing 5.3 Main training function",
                    "level": 1,
                    "chapter_path": [],
                    "content": "def train(): pass\n```",
                    "content_type": "example",
                },
            ],
        }

        repaired = repair_parsed_book(legacy)

        self.assertEqual(len(repaired["chunks"]), 1)
        self.assertIn("# Listing 5.3", repaired["chunks"][0]["content"])
        self.assertEqual(repaired["chunks"][0]["content_type"], "example")

    def test_repair_is_idempotent_after_parser_version_is_set(self):
        repaired = {
            "book_id": "book",
            "title": "Book",
            "parser_version": 2,
            "chunks": [
                {
                    "id": "chunk_001",
                    "heading": "练习 2.1",
                    "level": 3,
                    "chapter_path": ["附录C", "第二章"],
                    "content": "答案",
                    "content_type": "example",
                }
            ],
        }

        self.assertIs(repair_parsed_book(repaired), repaired)


if __name__ == "__main__":
    unittest.main()
