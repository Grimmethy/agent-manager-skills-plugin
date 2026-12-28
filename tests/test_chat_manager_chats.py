import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/chat-manager/scripts"))
import chats  # noqa: E402


def chat(cid, log, **more):
    return {"id": cid, "status": "active", "provider": "claude", "model": "sonnet", "readOnly": False, "transcript": log, **more}


class Chats(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Path(self.tmp.name)

    def save(self, c):
        (self.store / f"{c['id']}.json").write_text(json.dumps(c))

    def test_an_older_answer_is_never_taken_for_the_reply(self):
        log = [{"role": "user", "text": "piece one"}, {"role": "assistant", "text": "old"}, {"role": "user", "text": "piece two"}, {"role": "assistant", "text": ""}]
        self.assertIsNone(chats.reply_after(chat("chat-1", log), "piece two"))
        log[-1]["text"] = "new"
        self.assertEqual(chats.reply_after(chat("chat-1", log), "piece two")["text"], "new")

    def test_the_newest_message_with_the_words_counts(self):
        log = [{"role": "user", "text": "next"}, {"role": "assistant", "text": "first"}, {"role": "user", "text": "next"}]
        self.assertIsNone(chats.reply_after(chat("chat-1", log), "next"))

    def test_wait_ends_with_the_error_and_its_own_code(self):
        self.save(chat("chat-1", [{"role": "user", "text": "go"}, {"role": "assistant", "text": "", "error": "Reached maximum number of turns"}]))
        out = []
        self.assertEqual(chats.wait(self.store, "chat-1", "go", 1, out.append), 3)
        self.assertIn("maximum number of turns", out[0])

    def test_wait_gives_up_after_its_time(self):
        self.save(chat("chat-1", [{"role": "user", "text": "go"}]))
        now = iter([0, 30, 61])
        self.assertEqual(chats.wait(self.store, "chat-1", "go", 1, lambda _: None, lambda _: None, lambda: next(now)), 1)
        self.assertEqual(chats.wait(self.store, "chat-9", "go", 1, lambda _: None), 2)

    def test_list_shows_live_chats_newest_first_and_who_is_busy(self):
        self.save(chat("chat-1", [{"role": "user", "text": "a"}, {"role": "assistant", "text": "b"}], lastActivityAt="2026-01-01T00:00:00Z"))
        self.save(chat("chat-2", [{"role": "user", "text": "c"}, {"role": "assistant", "text": ""}], lastActivityAt="2026-01-02T00:00:00Z", readOnly=True))
        self.save(chat("chat-3", [], status="ended"))
        (self.store / "chat-4.json").write_text("{half")
        out = []
        chats.list_chats(self.store, out.append)
        self.assertEqual([line.split(" | ")[0] for line in out], ["chat-2", "chat-1"])
        self.assertIn("BUSY", out[0])
        self.assertIn("read only", out[0])
        self.assertIn("idle", out[1])


if __name__ == "__main__":
    unittest.main()
