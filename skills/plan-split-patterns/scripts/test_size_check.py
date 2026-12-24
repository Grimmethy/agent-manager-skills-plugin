#!/usr/bin/env python3
"""Tests for named_files: each repo's own layout, read from its tracked paths. No live repo is touched."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from size_check import named_files

CHAT_PLUGIN = ["app.py", "item_chats.py", "static/response-queue-view.js", "templates/chat.html", "README.md"]
FEATURE_FORGE = ["ui/featureforge-tab.js", "ui/featureforge-tab.test.js", "server/core/item_chat.py"]


class ChatPluginLayout(unittest.TestCase):
    def test_one_file_in_unlisted_folder_counts_one(self):
        self.assertEqual(named_files("Show the queue in static/response-queue-view.js.", CHAT_PLUGIN), ["static/response-queue-view.js"])

    def test_untracked_file_in_tracked_folder_counts(self):
        self.assertEqual(named_files("Add static/new-chip.js.", CHAT_PLUGIN), ["static/new-chip.js"])

    def test_untracked_folder_counts_nothing(self):
        self.assertEqual(named_files("Edit vendor/lib.js.", CHAT_PLUGIN), [])


class FeatureForgeLayout(unittest.TestCase):
    def test_one_file_in_ui_folder_counts_one(self):
        self.assertEqual(named_files("Change ui/featureforge-tab.js only.", FEATURE_FORGE), ["ui/featureforge-tab.js"])

    def test_nested_server_file_counts_one(self):
        self.assertEqual(named_files("Touch server/core/item_chat.py.", FEATURE_FORGE), ["server/core/item_chat.py"])

    def test_test_file_is_not_counted(self):
        self.assertEqual(named_files("Change ui/featureforge-tab.js and ui/featureforge-tab.test.js.", FEATURE_FORGE), ["ui/featureforge-tab.js"])


if __name__ == "__main__":
    unittest.main()
