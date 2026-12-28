import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import bot  # noqa: E402
from storage import load_state, save_state  # noqa: E402


class FakeMessage:
    def __init__(self, text="reminder"):
        self.text = text


class FakeQuery:
    def __init__(self, data, answer_error=None, edit_error=None):
        self.data = data
        self.id = "query-1"
        self.message = FakeMessage()
        self._answer_error = answer_error
        self._edit_error = edit_error
        self.answer_calls = 0
        self.edit_calls = 0

    async def answer(self):
        self.answer_calls += 1
        if self._answer_error is not None:
            raise self._answer_error

    async def edit_message_text(self, **kwargs):
        self.edit_calls += 1
        if self._edit_error is not None:
            raise self._edit_error


class FakeUpdate:
    def __init__(self, query):
        self.callback_query = query


class TestButtonHandlerDone(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.state_file = str(Path(self._tmp.name) / "state.json")
        self._orig_state_file, self._orig_app_state = bot.STATE_FILE, bot.app_state
        bot.STATE_FILE = self.state_file
        self.addCleanup(self._restore)

    def _restore(self):
        bot.STATE_FILE = self._orig_state_file
        bot.app_state = self._orig_app_state

    def _seed(self, state_key="task_1_2026-12-28"):
        bot.app_state = {
            state_key: {
                "task_id": "task_1",
                "date": "2026-12-28",
                "done": False,
                "last_sent": "2026-12-28T09:00:00",
                "last_message_id": 42,
            }
        }
        return state_key

    def _run(self, query):
        asyncio.run(bot.button_handler(FakeUpdate(query), context=None))

    def test_done_saved_when_answer_raises(self):
        # Regression: answer() (PoolTimeout/TimedOut/BadRequest) used to
        # abort the handler before `done` was persisted.
        key = self._seed()
        query = FakeQuery(f"done:{key}", answer_error=TimeoutError("Pool timeout"))
        self._run(query)
        self.assertTrue(bot.app_state[key]["done"])
        self.assertIn("done_at", bot.app_state[key])
        self.assertTrue(load_state(self.state_file)[key]["done"])

    def test_done_saved_when_edit_raises(self):
        key = self._seed()
        query = FakeQuery(f"done:{key}", edit_error=RuntimeError("Bad Request"))
        self._run(query)
        self.assertTrue(bot.app_state[key]["done"])
        self.assertTrue(load_state(self.state_file)[key]["done"])

    def test_done_saved_when_both_answer_and_edit_raise(self):
        key = self._seed()
        query = FakeQuery(
            f"done:{key}",
            answer_error=RuntimeError("400 Bad Request"),
            edit_error=RuntimeError("Bad Request"),
        )
        self._run(query)
        self.assertTrue(bot.app_state[key]["done"])
        self.assertTrue(load_state(self.state_file)[key]["done"])

    def test_happy_path_answers_and_edits(self):
        key = self._seed()
        query = FakeQuery(f"done:{key}")
        self._run(query)
        self.assertTrue(bot.app_state[key]["done"])
        self.assertEqual(query.answer_calls, 1)
        self.assertEqual(query.edit_calls, 1)

    def test_unknown_state_key_does_not_crash(self):
        bot.app_state = {}
        query = FakeQuery("done:missing_2026-12-28",
                          answer_error=RuntimeError("400 Bad Request"))
        self._run(query)  # must not raise
        self.assertEqual(bot.app_state, {})

    def test_non_done_data_does_not_touch_state(self):
        key = self._seed()
        query = FakeQuery("other:payload")
        self._run(query)
        self.assertFalse(bot.app_state[key]["done"])
        self.assertEqual(query.edit_calls, 0)


class TestSaveState(unittest.TestCase):
    def test_save_returns_true_and_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "state.json")
            self.assertTrue(save_state(path, {"a": {"done": True}}))
            self.assertEqual(load_state(path), {"a": {"done": True}})
            # No temp file left behind after atomic replace.
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()),
                             ["state.json"])

    def test_save_to_directory_returns_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(save_state(tmp, {}))


if __name__ == "__main__":
    unittest.main()
