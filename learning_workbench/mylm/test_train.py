import unittest
from unittest import mock

from torch.nn import functional as F

from mylm import run_part


def reference_train_batch(model, optimizer, inputs, targets):
    optimizer.zero_grad(set_to_none=True)
    loss = F.cross_entropy(model(inputs).flatten(0, 1), targets.flatten())
    loss.backward()
    optimizer.step()
    return loss.detach()


class TrainingPartTests(unittest.TestCase):
    def test_h22_records_real_parameter_updates_and_loss_history(self):
        with mock.patch.object(run_part.train, "train_batch", side_effect=reference_train_batch):
            result = run_part.CHECKS["h22"]()

        self.assertTrue(result["ok"])
        self.assertTrue(result["checks"]["parameter_updated"])
        self.assertTrue(result["checks"]["loss_decreased"])
        self.assertGreater(result["checks"]["parameter_max_change"], 0)
        self.assertGreater(result["checks"]["gradient_norm"], 0)
        self.assertEqual(len(result["checks"]["history"]), 40)
        self.assertNotEqual(result["checks"]["input_ids"], result["checks"]["target_ids"])

    def test_h22_fails_closed_while_training_loop_is_unwritten(self):
        result = run_part.CHECKS["h22"]()
        self.assertFalse(result["ok"])
        self.assertIn("reason", result["checks"])


if __name__ == "__main__":
    unittest.main()
