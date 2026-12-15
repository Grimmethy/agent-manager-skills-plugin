'''Tests for the chat handler script. Run with: python3 -m unittest tests.test_chat_handler'''
import importlib.util
import json
import os
import tempfile
import types
import unittest
from unittest import mock

PATH = os.path.join(os.path.dirname(__file__), '..', 'skills', 'chat-handler', 'scripts', 'handler.py')
spec = importlib.util.spec_from_file_location('chat_handler', PATH)
handler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handler)

CONFIG = {'token': 't', 'channel_id': '5', 'owner_user_id': '222'}


def passes(text):
    return types.SimpleNamespace(blocked=False, categories=[])


class HandlerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        env = mock.patch.dict(os.environ, {'CHAT_HANDLER_STATE': tmp.name})
        env.start()
        self.addCleanup(env.stop)
        self.calls = []

    def api(self, token, path, body=None):
        self.calls.append((path, body))
        if body is not None:
            return {'id': '99'}
        return [{'id': '11', 'author': {'id': '333', 'username': 'x'}, 'content': 'b'},
                {'id': '10', 'author': {'id': '222'}, 'content': 'a'},
                {'id': '12', 'author': {'id': '444', 'bot': True}, 'content': 'c'}]

    def log(self):
        with open(os.path.join(self.dir, 'log.jsonl')) as f:
            return [json.loads(line) for line in f]

    def test_new_messages_are_oldest_first_and_say_who_wrote_them(self):
        found = handler.new_messages(CONFIG, self.api)
        self.assertEqual([(m['id'], m['who']) for m in found], [('10', 'owner'), ('11', 'member:x'), ('12', 'bot')])
        self.assertEqual(self.calls[0][0], '/channels/5/messages?limit=100')

    def test_done_moves_the_cursor_forward_only(self):
        handler.done('11', 'answered', 'looked it up')
        handler.done('10', 'no-action', 'greeting')
        handler.new_messages(CONFIG, self.api)
        self.assertEqual(self.calls[-1][0], '/channels/5/messages?limit=100&after=11')
        self.assertEqual([e['outcome'] for e in self.log()], ['answered', 'no-action'])

    def test_done_needs_a_known_outcome_and_a_reason(self):
        for outcome, why in (('maybe', 'x'), ('did', '  ')):
            with self.assertRaises(ValueError):
                handler.done('1', outcome, why)
        self.assertEqual(handler.cursor(), 0)

    def test_a_reply_notifies_only_the_person_and_is_recorded_as_the_handlers(self):
        self.assertEqual(handler.reply(CONFIG, '10', ' done ', passes, self.api), '99')
        body = self.calls[0][1]
        self.assertEqual((body['content'], body['message_reference']['message_id']), ('done', '10'))
        self.assertEqual(body['allowed_mentions'], {'parse': [], 'replied_user': True})
        self.assertEqual((self.log()[0]['posted'], self.log()[0]['by']), ('99', 'handler'))

    def test_blocked_or_unfit_text_is_never_posted(self):
        def blocks(text):
            return types.SimpleNamespace(blocked=True, categories=['secret'])
        for text, check in (('a key', blocks), ('', passes), ('x' * (handler.LIMIT + 1), passes)):
            with self.assertRaises(ValueError):
                handler.reply(CONFIG, '10', text, check, self.api)
        self.assertEqual(self.calls, [])

    def listed(self, channel='77'):
        with open(os.path.join(self.dir, 'requests.jsonl'), 'w') as f:
            f.write(json.dumps({'id': '10', 'channel_id': channel, 'words': 'build it'}) + '\n')

    def test_a_listed_request_gets_one_reply_where_it_was_asked(self):
        self.listed()
        handler.reply(CONFIG, '10', 'built', passes, self.api)
        with self.assertRaises(ValueError):
            handler.reply(CONFIG, '10', 'built again', passes, self.api)
        self.assertEqual([path for path, _ in self.calls], ['/channels/77/messages'])

    def test_a_listed_request_cannot_be_closed_without_its_reply(self):
        self.listed()

        def down(token, path, body=None):
            raise OSError('discord is down')
        with self.assertRaises(OSError):
            handler.reply(CONFIG, '10', 'built', passes, down)
        with self.assertRaises(ValueError):
            handler.done('10', 'did', 'built it')
        handler.reply(CONFIG, '10', 'built', passes, self.api)
        handler.done('10', 'did', 'built it')
        self.assertEqual(self.log()[-1]['outcome'], 'did')
        self.assertEqual(handler.cursor(), 0)


if __name__ == '__main__':
    unittest.main()
