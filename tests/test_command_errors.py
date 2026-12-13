import asyncio
import unittest
from types import SimpleNamespace
from unittest import mock

from discord import app_commands

from utils import command_errors


class FakeResponse:
    def __init__(self, done=False):
        self._done = done
        self.sent = []

    def is_done(self):
        return self._done

    async def send_message(self, content, ephemeral=False):
        self.sent.append((content, ephemeral))


class FakeFollowup:
    def __init__(self):
        self.sent = []

    async def send(self, content, ephemeral=False):
        self.sent.append((content, ephemeral))


def interaction(done=False, has_handler=False):
    command = SimpleNamespace(qualified_name="demo", _has_any_error_handlers=lambda: has_handler)
    return SimpleNamespace(
        command=command, user=SimpleNamespace(id=42), guild_id=7,
        response=FakeResponse(done), followup=FakeFollowup(),
    )


class CommandErrorTests(unittest.TestCase):
    def run_handler(self, inter, error):
        asyncio.run(command_errors.handle_app_command_error(inter, error))

    def test_missing_permissions_gets_friendly_ephemeral_reply(self):
        inter = interaction()
        self.run_handler(inter, app_commands.MissingPermissions(["ban_members"]))
        self.assertEqual(inter.response.sent,
                         [("You don't have permission to use this command.", True)])

    def test_unexpected_error_is_logged_with_traceback_and_uses_followup(self):
        inter = interaction(done=True)
        boom = app_commands.CommandInvokeError(SimpleNamespace(name="demo"), RuntimeError("boom"))
        with self.assertLogs("rentron.commands", level="ERROR") as logs:
            self.run_handler(inter, boom)
        self.assertIn("Unhandled error in /demo", logs.output[0])
        self.assertEqual(inter.followup.sent, [(command_errors.GENERIC_FAILURE, True)])

    def test_command_with_own_handler_is_left_alone(self):
        inter = interaction(has_handler=True)
        self.run_handler(inter, app_commands.MissingPermissions(["ban_members"]))
        self.assertEqual(inter.response.sent, [])
        self.assertEqual(inter.followup.sent, [])

    def test_install_sets_tree_hook(self):
        tree = SimpleNamespace(on_error=None)
        command_errors.install(tree)
        self.assertIs(tree.on_error, command_errors.handle_app_command_error)


if __name__ == "__main__":
    unittest.main()
