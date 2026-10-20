"""Run: python -m unittest discover -s tests -v (from learning_workbench)."""
import json
import math
from pathlib import Path
import tempfile
import unittest

import torch

from model import GPT, GPTConfig
from data import CharacterTokenizer, ToyBPE, make_windows, instruction_batch, load_instructions, make_tokenizer
from training import language_loss, save_checkpoint, load_checkpoint, train_steps
from lora import install_lora
from run import run_lesson


class ModelTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(123)
        torch.set_num_threads(1)
        self.tokenizer = CharacterTokenizer("学习模型。你好世界")
        self.model = GPT(GPTConfig(vocab_size=len(self.tokenizer), context_length=8,
                                   embedding_dim=16, num_heads=4, num_layers=2))
        self.x = torch.tensor([[3, 4, 5, 6], [6, 5, 4, 3]])

    def test_future_tokens_cannot_change_earlier_logits(self):
        self.model.eval()
        changed = self.x.clone()
        changed[:, 2:] = 8
        first, second = self.model(self.x), self.model(changed)
        self.assertEqual(tuple(first.shape), (2, 4, len(self.tokenizer)))
        torch.testing.assert_close(first[:, :2], second[:, :2], rtol=0, atol=1e-6)
        self.assertGreater(float((first[:, 2:] - second[:, 2:]).detach().abs().max()), 1e-4)

    def test_attention_has_zero_future_weight_and_normalized_rows(self):
        embeddings = self.model.embed(self.x)
        weights = self.model.blocks[0].attention.attention_weights(embeddings)
        self.assertEqual(tuple(weights.shape), (2, 4, 4, 4))
        self.assertEqual(float(weights.detach().triu(1).abs().max()), 0.0)
        torch.testing.assert_close(weights.sum(-1), torch.ones(2, 4, 4))

    def test_loss_matches_hand_computed_probability_and_ignores_mask(self):
        logits = torch.tensor([[[math.log(3), 0.0], [0.0, math.log(3)]]])
        target = torch.tensor([[0, -100]])
        self.assertAlmostEqual(float(language_loss(logits, target)), -math.log(0.75), places=6)

    def test_backward_does_not_update_parameters_but_step_does(self):
        parameter = self.model.output.weight
        before = parameter.detach().clone()
        optimizer = torch.optim.AdamW(self.model.parameters(), lr=0.01)
        loss = language_loss(self.model(self.x), self.x)
        loss.backward()
        torch.testing.assert_close(parameter, before, rtol=0, atol=0)
        self.assertGreater(float(parameter.grad.abs().sum()), 0)
        optimizer.step()
        self.assertGreater(float((parameter.detach() - before).abs().sum()), 0)

    def test_training_reduces_repeated_pattern_loss(self):
        x = torch.tensor([[3, 4, 3, 4], [3, 4, 3, 4]])
        y = torch.tensor([[4, 3, 4, 3], [4, 3, 4, 3]])
        before = float(language_loss(self.model(x), y).detach())
        train_steps(self.model, x, y, steps=20, learning_rate=0.01)
        after = float(language_loss(self.model(x), y).detach())
        self.assertLess(after, before * 0.5)

    def test_basic_training_does_not_clip_gradients_unless_requested(self):
        simple = torch.nn.Linear(1, 2, bias=False)
        torch.nn.init.zeros_(simple.weight)
        x, y = torch.tensor([[[100.0]]]), torch.tensor([[0]])
        train_steps(simple, x, y, steps=1, batch_size=1)
        self.assertGreater(float(simple.weight.grad.norm()), 50.0)
        torch.nn.init.zeros_(simple.weight)
        train_steps(simple, x, y, steps=1, batch_size=1, max_grad_norm=1.0)
        self.assertLessEqual(float(simple.weight.grad.norm()), 1.000001)

    def test_checkpoint_restores_logits_tokenizer_and_training_step(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "model.pt"
            save_checkpoint(file, self.model, self.tokenizer, {"step": 7})
            restored, tokenizer, metadata = load_checkpoint(file)
            torch.testing.assert_close(self.model(self.x), restored(self.x), rtol=0, atol=0)
            self.assertEqual(tokenizer.encode("学习。"), self.tokenizer.encode("学习。"))
            self.assertEqual(metadata["step"], 7)

    def test_lora_initially_preserves_logits_and_updates_only_adapters(self):
        expected = self.model(self.x).detach()
        install_lora(self.model, rank=2)
        torch.testing.assert_close(self.model(self.x), expected, rtol=0, atol=0)
        frozen = {n: p.detach().clone() for n, p in self.model.named_parameters() if not p.requires_grad}
        train_steps(self.model, self.x, self.x, steps=3, learning_rate=0.01)
        for name, parameter in self.model.named_parameters():
            if name in frozen:
                torch.testing.assert_close(parameter, frozen[name], rtol=0, atol=0)
        self.assertTrue(any(float(p.detach().abs().sum()) > 0 for n, p in self.model.named_parameters() if n.endswith("lora_b")))

    def test_trained_lora_checkpoint_restores_adapted_logits(self):
        install_lora(self.model, rank=2)
        train_steps(self.model, self.x, self.x, steps=3)
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "lora.pt"
            save_checkpoint(file, self.model, self.tokenizer, {"lora_rank": 2})
            restored, _, _ = load_checkpoint(file)
            torch.testing.assert_close(self.model(self.x), restored(self.x), rtol=0, atol=0)
            self.assertEqual(sum(p.numel() for p in restored.parameters() if p.requires_grad), 256)


class DataTests(unittest.TestCase):
    def test_windows_shift_one_token_without_crossing_split(self):
        x, y = make_windows([0, 1, 2, 3, 4, 5], context_length=3, stride=2)
        self.assertEqual(x.tolist(), [[0, 1, 2], [2, 3, 4]])
        self.assertEqual(y.tolist(), [[1, 2, 3], [3, 4, 5]])

    def test_character_and_bpe_tokenization_round_trip(self):
        text = "学习模型，学习模型。"
        character = CharacterTokenizer(text)
        self.assertEqual(character.decode(character.encode(text)), text)
        bpe = ToyBPE(text, merges=4)
        self.assertLess(len(bpe.encode(text)), len(text))
        self.assertEqual(bpe.decode(bpe.encode(text)), text)

    def test_instruction_loss_supervises_response_and_eos_only(self):
        tokenizer = CharacterTokenizer("问：1+1？答：2\n")
        x, y = instruction_batch([{"instruction": "1+1？", "response": "2"}], tokenizer, context_length=16)
        labels = y[y != -100].tolist()
        self.assertEqual(labels, tokenizer.encode("2") + [tokenizer.eos_id])
        self.assertEqual(tuple(x.shape), tuple(y.shape))

    def test_bundled_instruction_examples_fit_the_shared_model_context(self):
        x, y = instruction_batch(load_instructions(), make_tokenizer(), context_length=16)
        self.assertTrue(bool((y != -100).any(dim=1).all()))
        self.assertEqual(tuple(x.shape), (4, 16))


class LessonTests(unittest.TestCase):
    def test_original_course_numbers_and_small_network_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            first = run_lesson(1, artifact_dir=folder)
            self.assertIn('环境',first['title'])
            second = run_lesson(2, artifact_dir=folder)
            self.assertIn('自动微分',second['observations'])
            third = run_lesson(3, artifact_dir=folder)
            self.assertGreater(third['observations']['参数最大变化'],0)
            self.assertEqual(third['observations']['网络输出形状'],[8,2])
            fourth = run_lesson(4, artifact_dir=folder)
            self.assertIn('宏观',fourth['title'])
    def test_every_lesson_runs_without_prerequisite_and_persists_observation(self):
        # A fresh directory for each lesson catches hidden execution-order dependencies.
        for number in range(1, 27):
            with self.subTest(lesson=number), tempfile.TemporaryDirectory() as folder:
                result = run_lesson(number, artifact_dir=folder)
                self.assertEqual(result["lesson"], number)
                self.assertTrue(result["observations"])
                json.dumps(result, ensure_ascii=False, allow_nan=False)
                observation = Path(folder) / f"lesson_{number:02d}.json"
                self.assertTrue(observation.is_file())
                self.assertEqual(json.loads(observation.read_text())["lesson"], number)


if __name__ == "__main__":
    unittest.main()
