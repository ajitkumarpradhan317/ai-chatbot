import tempfile
import unittest
from pathlib import Path

from app import create_app
from chatbot import Chatbot


class ChatTest(unittest.TestCase):
    def test_context_and_logs(self):
        with tempfile.TemporaryDirectory() as folder:
            client = create_app(Path(folder) / "t.db", Chatbot(use_model=False)).test_client()
            first = client.post("/api/chat", json={"message": "What is your return policy?"}).get_json()
            self.assertEqual(first["intent"], "returns")
            sid = first["session_id"]
            second = client.post("/api/chat", json={"message": "tell me more", "session_id": sid}).get_json()
            self.assertIn("Refunds", second["reply"])
            self.assertEqual(len(client.get(f"/api/history/{sid}").get_json()), 2)
            self.assertEqual(client.post("/api/chat", json={}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
