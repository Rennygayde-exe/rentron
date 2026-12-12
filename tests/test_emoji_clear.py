import asyncio
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, patch

import discord
from discord.ext import commands
from PIL import Image

from deploy.dev_entrypoint import DEV_BOT_ID, DEV_GUILD_ID
from utils.emoji_import import ImportStore
from utils import emoji_import as importer
from utils import emoji_clear as clear
from commands import emoji_clear as command

DEV_BOT = int(DEV_BOT_ID)
DEV_GUILD = int(DEV_GUILD_ID)
PROD_BOT = 1435414302730489896
PROD_GUILD = 663035397416419351
ENV = {"HOME_GUILD_ID": DEV_GUILD_ID, "DEV_BOT_USER_ID": DEV_BOT_ID}


class Emoji:
    def __init__(self, guild, eid, *, animated=False, error=None):
        self.guild = guild
        self.guild_id, self.id = guild.id, eid
        self.name, self.animated, self.error = f"emoji_{eid}", animated, error

    async def delete(self, *, reason):
        self.guild.deleted.append(self.id)
        await asyncio.sleep(0)
        if self.error:
            raise self.error
        self.guild.emojis.remove(self)


class Guild:
    def __init__(self):
        self.id, self.name, self.deleted = DEV_GUILD, "tmh_dev", []
        self.emoji_limit = 50
        self.emojis = [Emoji(self, 101), Emoji(self, 102, animated=True)]
        self.members = {uid: NS(id=uid, guild_permissions=NS(manage_expressions=True))
                        for uid in [42, 43, DEV_BOT]}

    async def fetch_emojis(self):
        return list(self.emojis)

    async def fetch_member(self, uid):
        return self.members[uid]


class Response:
    def __init__(self):
        self.done, self.messages = False, []

    def is_done(self):
        return self.done

    async def defer(self, **kwargs):
        self.done = True

    async def send_message(self, content, **kwargs):
        self.done = True
        self.messages.append((content, kwargs))


class Followup:
    def __init__(self):
        self.messages = []

    async def send(self, content=None, **kwargs):
        self.messages.append((content, kwargs))
        return NS(edit=AsyncMock())


def interaction(guild, uid=42):
    return NS(guild=guild, guild_id=guild.id if guild else None, user=NS(id=uid),
              response=Response(), followup=Followup())


class ClearWorkerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = ImportStore(Path(self.tmp.name) / "imports.db")
        self.guild = Guild()
        self.bot = NS(user=NS(id=DEV_BOT), get_cog=lambda name: NS(store=self.store))
        self.env = patch.dict("os.environ", ENV)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.pace = patch.object(clear, "DELETE_PAUSE", 0)
        self.pace.start()
        self.addCleanup(self.pace.stop)

    def targets(self):
        return [clear.ClearTarget(e.id, e.name, e.animated) for e in self.guild.emojis]

    async def run_clear(self, targets=None, **kwargs):
        return await clear.clear_emojis(self.bot, self.guild,
                                        self.targets() if targets is None else targets,
                                        self.store, "dev test", **kwargs)

    async def test_deletes_confirmed_library_and_preserves_import_mappings(self):
        self.store.record(DEV_GUILD, 999, 101)
        self.store.record_server_cursor(DEV_GUILD, 888, 999)
        results = await self.run_clear()
        self.assertEqual([r.status for r in results], ["deleted", "deleted"])
        self.assertEqual(self.guild.emojis, [])
        self.assertEqual(self.store.mappings(DEV_GUILD), {999: 101})
        self.assertEqual(self.store.server_cursor(DEV_GUILD, 888), 999)
        image = io.BytesIO()
        Image.new("RGB", (8, 8), "red").save(image, "PNG")
        with patch.object(importer, "download", AsyncMock(return_value=(image.getvalue(), False))):
            items = await importer.prepare(self.guild, [importer.Candidate(999, "again", "test")], self.store, None)
        self.assertEqual(items[0].status, "ready")

    async def test_production_bot_target_and_configuration_are_rejected_without_deletes(self):
        for bot_id, guild_id, config in [
            (PROD_BOT, DEV_GUILD, ENV), (DEV_BOT, PROD_GUILD, ENV),
            (DEV_BOT, DEV_GUILD, dict(ENV, HOME_GUILD_ID=str(PROD_GUILD))),
            (DEV_BOT, DEV_GUILD, dict(ENV, DEV_BOT_USER_ID=str(PROD_BOT))),
            (DEV_BOT, DEV_GUILD, {}),
        ]:
            self.bot.user.id, self.guild.id = bot_id, guild_id
            with self.subTest(bot=bot_id, guild=guild_id, config=config), self.assertRaises(ValueError):
                await self.run_clear(config=config)
        self.assertEqual(self.guild.deleted, [])

    async def test_foreign_emoji_ownership_blocks_entire_batch(self):
        self.guild.emojis[1].guild_id = PROD_GUILD
        with self.assertRaises(ValueError):
            await self.run_clear()
        self.assertEqual(self.guild.deleted, [])

    async def test_busy_import_lock_prevents_clear(self):
        with self.store.guard(DEV_GUILD):
            with self.assertRaisesRegex(RuntimeError, "progress"):
                await self.run_clear()
        self.assertEqual(self.guild.deleted, [])

    async def test_new_ids_require_new_preview_and_missing_approved_ids_skip(self):
        targets = self.targets()
        self.guild.emojis.append(Emoji(self.guild, 103))
        with self.assertRaisesRegex(ValueError, "preview"):
            await self.run_clear(targets)
        self.assertEqual(self.guild.deleted, [])
        self.guild.emojis.pop()
        self.guild.emojis.pop(0)
        results = await self.run_clear(targets)
        self.assertEqual([r.status for r in results], ["skip", "deleted"])
        self.assertEqual(self.guild.deleted, [102])

    async def test_partial_failure_and_rate_limit_keep_successes(self):
        self.guild.emojis[0].error = discord.HTTPException(NS(status=400, reason="invalid"), "invalid")
        results = await self.run_clear()
        self.assertEqual([r.status for r in results], ["fail", "deleted"])
        self.guild = Guild()
        self.guild.emojis.append(Emoji(self.guild, 103))
        self.guild.emojis[1].error = discord.RateLimited(100)
        results = await self.run_clear()
        self.assertEqual([r.status for r in results], ["deleted", "fail", "skip"])
        self.assertIn("rate", results[1].detail)
        self.assertEqual(self.guild.deleted, [101, 102])

    async def test_forbidden_notfound_and_transport_failures(self):
        for error, expected in [
            (discord.Forbidden(NS(status=403, reason="denied"), "denied"), ["fail", "skip"]),
            (discord.NotFound(NS(status=404, reason="gone"), "gone"), ["skip", "deleted"]),
            (ConnectionResetError("lost response"), ["fail", "skip"]),
        ]:
            self.guild = Guild()
            self.guild.emojis[0].error = error
            results = await self.run_clear()
            self.assertEqual([r.status for r in results], expected)

    async def test_deadline_keeps_lock_and_notifies_when_current_delete_settles(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def slow_delete(*, reason):
            entered.set()
            await release.wait()
            self.guild.deleted.append(101)
            self.guild.emojis = [e for e in self.guild.emojis if e.id != 101]
        self.guild.emojis[0].delete = slow_delete
        late = []
        async def notify(results):
            late.extend(results)
        with patch.object(clear, "TIME_BUDGET", 0.02):
            results = await self.run_clear(on_late_result=notify)
        self.assertTrue(entered.is_set())
        self.assertEqual([r.status for r in results], ["pending", "skip"])
        with self.assertRaises(RuntimeError):
            with self.store.guard(DEV_GUILD):
                pass
        release.set()
        for _ in range(10):
            await asyncio.sleep(0)
        self.assertEqual(self.guild.deleted, [101])
        self.assertEqual([r.status for r in late], ["deleted", "skip"])
        with self.store.guard(DEV_GUILD):
            pass

    async def test_identity_change_stops_further_deletes_and_preserves_results(self):
        original = self.guild.emojis[0].delete
        async def change_identity(*, reason):
            await original(reason=reason)
            self.bot.user.id = PROD_BOT
        self.guild.emojis[0].delete = change_identity
        results = await self.run_clear()
        self.assertEqual([r.status for r in results], ["deleted", "skip"])
        self.assertEqual(self.guild.deleted, [101])

    async def test_initial_sdk_read_timeout_keeps_lock_until_settlement(self):
        entered, release = asyncio.Event(), asyncio.Event()
        snapshot = list(self.guild.emojis)
        async def slow_fetch():
            entered.set()
            await release.wait()
            return snapshot
        self.guild.fetch_emojis = slow_fetch
        with patch.object(clear, "TIME_BUDGET", 0.02):
            results = await self.run_clear()
        self.assertTrue(entered.is_set())
        self.assertTrue(all(r.status == "skip" for r in results))
        with self.assertRaises(RuntimeError):
            with self.store.guard(DEV_GUILD):
                pass
        release.set()
        for _ in range(10):
            await asyncio.sleep(0)
        self.assertEqual(self.guild.deleted, [])
        with self.store.guard(DEV_GUILD):
            pass

    async def test_external_cancellation_stops_after_current_delete(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def slow_delete(*, reason):
            entered.set()
            await release.wait()
            self.guild.deleted.append(101)
        self.guild.emojis[0].delete = slow_delete
        running = asyncio.create_task(self.run_clear())
        await entered.wait()
        running.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await running
        release.set()
        for _ in range(10):
            await asyncio.sleep(0)
        self.assertEqual(self.guild.deleted, [101])

    async def test_ownership_change_is_blocked_at_each_mutation(self):
        original = self.guild.emojis[0].delete
        second = self.guild.emojis[1]
        async def corrupt_ownership(*, reason):
            await original(reason=reason)
            second.guild_id = PROD_GUILD
        self.guild.emojis[0].delete = corrupt_ownership
        results = await self.run_clear()
        self.assertEqual([r.status for r in results], ["deleted", "fail"])
        self.assertEqual(self.guild.deleted, [101])


class ClearCommandTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await ClearWorkerTests.asyncSetUp(self)
        self.cog = command.EmojiClear(self.bot, store=self.store)

    async def invoke(self, *, guild=None):
        ctx = interaction(guild or self.guild)
        await self.cog.clearemojis.callback(self.cog, ctx)
        return ctx

    def view(self, ctx):
        return ctx.followup.messages[-1][1].get("view")

    async def click(self, view, label="Delete all", uid=42):
        ctx = interaction(self.guild, uid)
        if await view.interaction_check(ctx):
            await next(b for b in view.children if b.label == label).callback(ctx)
        return ctx

    async def test_preview_requires_explicit_confirmation_and_repeated_clicks_are_safe(self):
        ctx = await self.invoke()
        self.assertTrue(ctx.response.is_done())
        self.assertTrue(ctx.followup.messages[-1][1]["ephemeral"])
        self.assertIn("1 static", ctx.followup.messages[-1][0])
        self.assertIn("1 animated", ctx.followup.messages[-1][0])
        self.assertIn("cannot be undone", ctx.followup.messages[-1][0])
        view = self.view(ctx)
        self.assertEqual(self.guild.deleted, [])
        result = await self.click(view)
        self.assertIn("2 deleted", result.followup.messages[-1][0])
        await self.click(view)
        self.assertEqual(self.guild.deleted, [101, 102])

    async def test_cancel_timeout_noninitiator_and_simultaneous_clicks(self):
        view = self.view(await self.invoke())
        other = await self.click(view, uid=43)
        self.assertIn("initiated", other.response.messages[-1][0])
        await self.click(view, "Cancel")
        await self.click(view)
        timed = self.view(await self.invoke())
        await timed.on_timeout()
        await self.click(timed)
        self.assertEqual(self.guild.deleted, [])
        current = self.view(await self.invoke())
        await asyncio.gather(self.click(current), self.click(current))
        self.assertEqual(self.guild.deleted, [101, 102])

    async def test_requester_and_bot_permissions_and_confirmation_recheck(self):
        for uid in [42, DEV_BOT]:
            self.guild.members[uid].guild_permissions.manage_expressions = False
            ctx = await self.invoke()
            self.assertIsNone(self.view(ctx))
            self.assertIn("Manage Expressions", ctx.followup.messages[-1][0])
            self.guild.members[uid].guild_permissions.manage_expressions = True
        view = self.view(await self.invoke())
        self.guild.members[42].guild_permissions.manage_expressions = False
        result = await self.click(view)
        self.assertIn("Manage Expressions", result.followup.messages[-1][0])
        self.assertEqual(self.guild.deleted, [])

    async def test_production_callback_dm_and_config_change_delete_nothing(self):
        self.bot.user.id = PROD_BOT
        ctx = await self.invoke()
        self.assertIsNone(self.view(ctx))
        self.bot.user.id = DEV_BOT
        ctx = interaction(None)
        await self.cog.clearemojis.callback(self.cog, ctx)
        self.assertTrue(ctx.followup.messages[-1][0])
        view = self.view(await self.invoke())
        with patch.dict("os.environ", {"HOME_GUILD_ID": str(PROD_GUILD)}):
            result = await self.click(view)
        self.assertTrue(result.response.messages[-1][0])
        self.assertEqual(self.guild.deleted, [])

    async def test_busy_preview_and_new_items_after_preview_are_blocked(self):
        with self.store.guard(DEV_GUILD):
            ctx = await self.invoke()
        self.assertIsNone(self.view(ctx))
        self.assertIn("progress", ctx.followup.messages[-1][0])
        view = self.view(await self.invoke())
        self.guild.emojis.append(Emoji(self.guild, 103))
        result = await self.click(view)
        self.assertIn("preview", result.followup.messages[-1][0])
        self.assertEqual(self.guild.deleted, [])

    async def test_empty_library_and_unexpected_error_complete_response(self):
        self.guild.emojis = []
        ctx = await self.invoke()
        self.assertIsNone(self.view(ctx))
        self.assertIn("empty", ctx.followup.messages[-1][0])
        self.guild.fetch_emojis = AsyncMock(side_effect=ValueError("cannot fetch library"))
        ctx = await self.invoke()
        self.assertIn("cannot fetch", ctx.followup.messages[-1][0])

    async def test_result_report_retains_all_items_and_mentions_are_disabled(self):
        results = [clear.ClearResult(clear.ClearTarget(n, "wave", False), "fail", "reason " * 30)
                   for n in range(100)]
        payload = command.report_payload(results)
        self.assertLess(len(payload["content"]), 2000)
        self.assertFalse(payload["allowed_mentions"].everyone)
        self.assertIn("99 | fail", payload["file"].fp.read().decode())
        payload["file"].close()

    async def test_framework_error_completes_before_and_after_defer(self):
        for deferred in [False, True]:
            ctx = interaction(self.guild)
            if deferred:
                await ctx.response.defer(ephemeral=True)
            await self.cog.cog_app_command_error(ctx, discord.app_commands.MissingPermissions(["manage_expressions"]))
            messages = ctx.followup.messages if deferred else ctx.response.messages
            self.assertIn("Manage Expressions", messages[-1][0])

    async def test_actual_registration_is_dev_guild_only_and_survives_sync_copy(self):
        for bot_id, config, expected in [(DEV_BOT, ENV, True), (PROD_BOT, ENV, False),
                                          (DEV_BOT, {}, False)]:
            async with commands.Bot(command_prefix="!", intents=discord.Intents.none()) as bot:
                bot._connection.user = discord.ClientUser(state=bot._connection, data={
                    "id": str(bot_id), "username": "test", "discriminator": "0", "avatar": None, "bot": True})
                with patch.dict("os.environ", config, clear=True):
                    await command.setup(bot)
                dev = discord.Object(id=DEV_GUILD)
                bot.tree.copy_global_to(guild=dev)
                bot.tree.clear_commands(guild=None)
                self.assertEqual(bot.tree.get_command("clearemojis", guild=dev) is not None, expected)
                self.assertIsNone(bot.tree.get_command("clearemojis"))
                self.assertIsNone(bot.tree.get_command("clearemojis", guild=discord.Object(id=PROD_GUILD)))
