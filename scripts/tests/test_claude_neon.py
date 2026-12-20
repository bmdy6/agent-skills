import runpy
import unittest
from pathlib import Path

api = runpy.run_path(str(Path(__file__).resolve().parents[1] / "claude-neon"))


class Adapter(unittest.TestCase):
    def test_signed_tool_round_trip(self):
        part = {
            "functionCall": {
                "name": "Read",
                "args": {"file_path": "example"},
                "id": "sample",
            },
            "thoughtSignature": "test-signature",
        }
        msg = api["response"]({"candidates": [{"content": {"parts": [part]}}]})
        self.assertEqual(msg["stop_reason"], "tool_use")
        blocks = msg["content"]
        result = {
            "type": "tool_result",
            "tool_use_id": blocks[0]["id"],
            "content": "ok",
        }
        data = api["translate"](
            {
                "messages": [
                    {"role": "assistant", "content": blocks},
                    {"role": "user", "content": [result]},
                ]
            }
        )
        self.assertEqual(data["contents"][0]["parts"][0], part)
        self.assertEqual(
            data["contents"][1]["parts"][0]["functionResponse"]["id"], "sample"
        )
        self.assertEqual(list(api["events"](msg))[-1]["type"], "message_stop")

    def test_reject_nontext(self):
        with self.assertRaises(ValueError):
            api["translate"](
                {"messages": [{"role": "user", "content": [{"type": "image"}]}]}
            )

    def test_text(self):
        msg = api["response"](
            {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
        )
        self.assertEqual(list(api["events"](msg))[2]["delta"]["text"], "ok")
