import unittest

from services.visual_specs import TODO_FORMS, VISUAL_KINDS, validate_todo, validate_visual


class VisualSpecTests(unittest.TestCase):
    def test_known_kind_with_required_params_passes(self):
        self.assertEqual(validate_visual({"kind": "state_compare", "params": {"steps": ["a", "b"]}}), [])

    def test_unknown_kind_is_rejected(self):
        self.assertTrue(validate_visual({"kind": "make_it_pretty", "params": {}}))

    def test_missing_required_param_is_rejected(self):
        self.assertTrue(validate_visual({"kind": "state_compare", "params": {}}))

    def test_todo_accepts_all_four_forms(self):
        for form in TODO_FORMS:
            self.assertEqual(validate_todo({"form": form, "reason": "需要演示", "suggestion": "手动拖动滑杆"}), [])

    def test_todo_rejects_unknown_form(self):
        self.assertTrue(validate_todo({"form": "audio", "reason": "x", "suggestion": "y"}))

    def test_todo_requires_reason(self):
        self.assertTrue(validate_todo({"form": "interactive", "suggestion": "x"}))

    def test_all_kinds_have_at_least_one_param(self):
        self.assertTrue(all(params for params in VISUAL_KINDS.values()))

    def test_todo_reason_none_is_error_not_exception(self):
        self.assertTrue(validate_todo({"form": "interactive", "reason": None, "suggestion": "x"}))

    def test_todo_reason_integer_is_error_not_exception(self):
        self.assertTrue(validate_todo({"form": "interactive", "reason": 123, "suggestion": "x"}))

    def test_visual_kind_list_is_error_not_exception(self):
        self.assertTrue(validate_visual({"kind": ["state_compare"], "params": {}}))

    def test_todo_non_string_form_is_error_not_exception(self):
        self.assertTrue(validate_todo({"form": ["interactive"], "reason": "x", "suggestion": "y"}))

    def test_todo_requires_suggestion(self):
        self.assertTrue(validate_todo({"form": "interactive", "reason": "需要演示"}))

    def test_todo_rejects_empty_suggestion(self):
        self.assertTrue(validate_todo({"form": "interactive", "reason": "需要演示", "suggestion": "   "}))


if __name__ == "__main__":
    unittest.main()
