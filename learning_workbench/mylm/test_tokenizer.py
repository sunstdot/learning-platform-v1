import unittest

from mylm.tokenizer import Tokenizer, build_vocab

TEXT = "我在学习我在写字"


class BuildVocabTests(unittest.TestCase):
    def test_vocab_covers_every_char(self):
        vocab = build_vocab(TEXT)
        self.assertEqual(len(vocab) - 2, len(set(TEXT)))

    def test_ids_are_contiguous_from_zero(self):
        vocab = build_vocab(TEXT)
        self.assertEqual(sorted(vocab.values()), list(range(len(vocab))))

    def test_special_tokens_present(self):
        vocab = build_vocab(TEXT)
        self.assertIn("<unk>", vocab)
        self.assertIn("<eot>", vocab)

    def test_special_tokens_assigned_after_real_chars(self):
        vocab = build_vocab(TEXT)
        self.assertGreater(vocab["<unk>"], max(vocab[c] for c in set(TEXT)))
        self.assertGreater(vocab["<eot>"], vocab["<unk>"])


class RoundTripTests(unittest.TestCase):
    def setUp(self):
        self.tok = Tokenizer(build_vocab(TEXT))

    def test_roundtrip_known_text(self):
        self.assertEqual(self.tok.decode(self.tok.encode("我在学习")), "我在学习")

    def test_empty_string(self):
        self.assertEqual(self.tok.encode(""), [])
        self.assertEqual(self.tok.decode([]), "")

    def test_unknown_char_falls_back_to_unk(self):
        ids = self.tok.encode("我在学X习")
        self.assertIn(self.tok.unk, ids)

    def test_unknown_char_is_lossy_not_crashing(self):
        out = self.tok.decode(self.tok.encode("学习🙂"))
        self.assertNotIn("🙂", out)

    def test_long_text(self):
        text = ("学习" * 500)
        self.assertEqual(self.tok.decode(self.tok.encode(text)), text)
