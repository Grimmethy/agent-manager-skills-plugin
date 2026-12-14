"""batch_run against a fake PromptForge: nothing is rendered and nothing real is touched."""
import importlib.util
import os
import tempfile
import unittest
from unittest import mock

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "image-generation-handler", "scripts", "batch_run.py")
SPEC = importlib.util.spec_from_file_location("batch_run", PATH)
batch_run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(batch_run)


class Fake:
    def __init__(self, jobs, cards=None, running=False):
        self.jobs = jobs
        self.cards = cards or [{"id": "main", "canHost": True, "held_by": None}, {"id": "p40", "canHost": False, "held_by": None}]
        self.running = running
        self.posts = []

    def __call__(self, method, url, body=None):
        path = url.split("/api/", 1)[1]
        if method == "POST":
            self.posts.append((path, body))
            parts = path.split("/")
            if len(parts) == 3 and parts[2] in ("hold", "release"):
                next(j for j in self.jobs if j["id"] == parts[1])["state"] = "held" if parts[2] == "hold" else "queued"
            return {}
        if path == "jobs":
            return {"jobs": self.jobs}
        if path == "gpu/cards":
            return {"cards": self.cards, "default": "main"}
        if path == "jobs/run":
            return {"running": self.running}
        return {}


def job(jid, priority="normal", state="queued"):
    return {"id": jid, "priority": priority, "state": state, "requester": "r", "purpose": "p"}


class BatchRunTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = mock.patch.dict(os.environ, {"XDG_STATE_HOME": tmp.name})
        env.start()
        self.addCleanup(env.stop)

    def test_a_card_that_cannot_host_is_refused(self):
        fake = Fake([job("a")])
        self.assertEqual(batch_run.problems(fake, "p40"), ["card p40 cannot host a render"])
        self.assertEqual(batch_run.problems(fake), [])

    def test_preview_holds_only_the_others_and_release_puts_back_only_those(self):
        fake = Fake([job("a", "urgent"), job("b"), job("c", state="held")])
        batch_run.preview(fake)
        self.assertEqual([j["state"] for j in fake.jobs], ["queued", "held", "held"])
        batch_run.release(fake)
        self.assertEqual([j["state"] for j in fake.jobs], ["queued", "queued", "held"])

    def test_preview_without_a_test_picture_holds_nothing(self):
        fake = Fake([job("a")])
        with self.assertRaises(SystemExit):
            batch_run.preview(fake)
        self.assertEqual(fake.posts, [])

    def test_start_needs_the_owners_yes_and_a_clear_preflight(self):
        for fake, yes in ((Fake([job("a")]), ""), (Fake([job("a")], running=True), "run it"), (Fake([]), "run it")):
            with self.assertRaises(SystemExit):
                batch_run.start(fake, 2, yes)
            self.assertEqual(fake.posts, [])
        fake = Fake([job("a")])
        batch_run.start(fake, 1, "run it")
        self.assertEqual(fake.posts, [("jobs/run", {"hours": 1})])


if __name__ == "__main__":
    unittest.main()
