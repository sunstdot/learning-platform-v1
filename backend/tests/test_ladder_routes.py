import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

import main
from routers import ladder as ladder_router


class LadderRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.mylm = Path(self.temp.name)
        (self.mylm / "artifacts" / "album").mkdir(parents=True)
        (self.mylm / "cards").mkdir()
        patcher = mock.patch.dict("os.environ", {"MYLM_DIR": str(self.mylm)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = TestClient(main.app)

    def test_overview(self):
        resp = self.client.get("/api/ladder")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(len(body["parts"]), 30)
        self.assertEqual(body["parts"][0]["status"], "todo")

    def test_part_detail_and_404(self):
        self.assertEqual(self.client.get("/api/ladder/parts/h01").status_code, 200)
        self.assertEqual(self.client.get("/api/ladder/parts/h99").status_code, 404)

    def test_album_empty_when_no_shots(self):
        body = self.client.get("/api/ladder/album").json()
        self.assertEqual(body["prompt"], "Every effort moves you")
        self.assertEqual(body["shots"], [])

    def test_album_empty_when_directory_missing(self):
        bare = tempfile.TemporaryDirectory()
        self.addCleanup(bare.cleanup)
        with mock.patch.dict("os.environ", {"MYLM_DIR": bare.name}):
            resp = self.client.get("/api/ladder/album")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["shots"], [])

    def test_album_lists_shots_by_name_order(self):
        for name, text in [("h19.txt", "b"), ("h08.txt", "a")]:
            (self.mylm / "artifacts" / "album" / name).write_text(text, encoding="utf-8")
        shots = self.client.get("/api/ladder/album").json()["shots"]
        self.assertEqual([s["part"] for s in shots], ["h08", "h19"])
        self.assertEqual(shots[0]["text"], "a")

    def test_album_skips_undecodable_shot(self):
        album = self.mylm / "artifacts" / "album"
        (album / "h01.txt").write_bytes(b"\xff\xfe\x00")
        (album / "h02.txt").write_text("ok", encoding="utf-8")
        resp = self.client.get("/api/ladder/album")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["shots"], [{"part": "h02", "text": "ok"}])

    def test_card_route_saves_and_restores_card(self):
        text = "我以为 backward 会改参数。\n实际只写梯度。\n所以还要 step。"
        response = self.client.put("/api/ladder/parts/h22/card", json={"text": text})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["card"], text)
        detail = self.client.get("/api/ladder/parts/h22").json()
        self.assertEqual(detail["card"], text)
        self.assertTrue((self.mylm / "cards" / "h22.md").is_file())

    def test_card_route_rejects_blank_text_and_unknown_part(self):
        self.assertEqual(self.client.put("/api/ladder/parts/h22/card", json={"text": " "}).status_code, 400)
        self.assertEqual(self.client.put("/api/ladder/parts/h99/card", json={"text": "x"}).status_code, 404)

    def test_coach_rejects_unknown_action(self):
        resp = self.client.post("/api/ladder/coach", json={"action": "nope", "part_id": "h01"})
        self.assertEqual(resp.status_code, 400)

    def test_coach_returns_model_answer(self):
        async def fake_chat(messages, system_prompt, model=None):
            assert "h01" in messages[-1]["content"]
            return "直接开始 h01。"
        with mock.patch.object(ladder_router, "chat_fn", fake_chat):
            resp = self.client.post("/api/ladder/coach", json={"action": "resume", "part_id": "h01"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["answer"], "直接开始 h01。")

    def test_coach_maps_missing_error_to_400(self):
        resp = self.client.post("/api/ladder/coach", json={"action": "diagnose", "part_id": "h01"})
        self.assertEqual(resp.status_code, 400)

    def test_coach_maps_unknown_part_to_400(self):
        resp = self.client.post("/api/ladder/coach", json={"action": "resume", "part_id": "h99"})
        self.assertEqual(resp.status_code, 400)

    def test_coach_maps_empty_answer_to_502(self):
        async def empty_chat(**kwargs):
            return ""
        with mock.patch.object(ladder_router, "chat_fn", empty_chat):
            resp = self.client.post("/api/ladder/coach", json={"action": "resume", "part_id": "h01"})
        self.assertEqual(resp.status_code, 502)

    def test_coach_reports_503_when_model_fails(self):
        async def broken_chat(**kwargs):
            raise RuntimeError("down")
        with mock.patch.object(ladder_router, "chat_fn", broken_chat):
            resp = self.client.post("/api/ladder/coach", json={"action": "resume", "part_id": "h01"})
        self.assertEqual(resp.status_code, 503)
        self.assertIn("阶梯", resp.json()["detail"])


if __name__ == "__main__":
    unittest.main()
