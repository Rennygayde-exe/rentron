"""Confirmed custom emoji clearing, registered only for the pinned dev bot/guild."""

import asyncio
import io
import logging
from collections import Counter

import discord
from discord import Interaction, app_commands
from discord.ext import commands

from deploy.dev_entrypoint import DEV_GUILD_ID
from commands.emoji_import import STORE_PATH
from utils.emoji_import import ImportStore, discord_call
from utils.emoji_clear import ClearTarget, clear_emojis, is_dev_bot, require_dev_target, validate_library

log = logging.getLogger(__name__)


def report_payload(results):
    counts = Counter(item.status for item in results)
    summary = (f"**Dev emoji clear results:** {counts['deleted']} deleted, {counts['skip']} skipped, "
               f"{counts['fail']} failed, {counts['pending']} pending.\n"
               "Target: tmh_dev only. Rerun /clearemojis to preview any remaining custom emoji.")
    body = summary + "\n\n" + "\n".join(
        f"{item.target.id} | {item.status} | {discord.utils.escape_markdown(item.target.name)}: "
        f"{discord.utils.escape_markdown(item.detail)}" for item in results)
    payload = {"content": body, "allowed_mentions": discord.AllowedMentions.none()}
    if len(body) > 1900:
        payload["content"] = summary + "\nFull per-item report attached."
        payload["file"] = discord.File(io.BytesIO(body.encode()), filename="emoji-clear-report.txt")
    return payload


async def _reply(interaction, message):
    kwargs = {"ephemeral": True, "allowed_mentions": discord.AllowedMentions.none()}
    if interaction.response.is_done():
        await interaction.followup.send(message, **kwargs)
    else:
        await interaction.response.send_message(message, **kwargs)


class ClearPreview(discord.ui.View):
    def __init__(self, cog, owner_id, approved):
        super().__init__(timeout=120)
        self.cog, self.owner_id, self.approved = cog, owner_id, tuple(approved)
        self.state, self.message = "ready", None

    def _finish(self, state):
        self.state = state
        for button in self.children:
            button.disabled = True
        self.stop()

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id:
            await _reply(interaction, "Only the user who initiated this preview can use these controls.")
            return False
        try:
            self.cog._target(interaction)
        except ValueError as exc:
            await _reply(interaction, str(exc))
            return False
        if self.state != "ready":
            await _reply(interaction, f"This clear preview is already {self.state}; run /clearemojis for a new preview.")
            return False
        return True

    async def _edit_controls(self):
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                log.warning("Could not update dev emoji clear controls", exc_info=True)

    @discord.ui.button(label="Delete all", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: Interaction, button: discord.ui.Button):
        if not await self.interaction_check(interaction):
            return
        self._finish("running")
        try:
            await interaction.response.defer(ephemeral=True, thinking=True)
            await self.cog._permissions(interaction)
            async def late(results):
                await interaction.followup.send(**report_payload(results), ephemeral=True)
            results = await clear_emojis(self.cog.bot, interaction.guild, self.approved, self.cog.store,
                                         f"Dev library clear confirmed by user {self.owner_id}", on_late_result=late)
            self.state = "finished"
            await interaction.followup.send(**report_payload(results), ephemeral=True)
        except Exception as exc:
            self.state = "failed"
            await self.cog._error(interaction, exc)
        finally:
            self.approved = ()
            await self._edit_controls()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        if not await self.interaction_check(interaction):
            return
        self._finish("cancelled")
        self.approved = ()
        await _reply(interaction, "Emoji clear cancelled. No emoji were deleted.")
        await self._edit_controls()

    async def on_timeout(self):
        if self.state == "ready":
            self._finish("expired")
            self.approved = ()
            if self.message is not None:
                try:
                    await self.message.edit(content="Clear preview expired. No emoji were deleted. Run /clearemojis again.",
                                            view=self)
                except discord.HTTPException:
                    log.warning("Could not update expired dev clear preview", exc_info=True)

    async def on_error(self, interaction, error, item):
        self._finish("failed")
        self.approved = ()
        await self.cog._error(interaction, error)
        await self._edit_controls()


class EmojiClear(commands.Cog):
    def __init__(self, bot, *, store=None):
        self.bot = bot
        importer = bot.get_cog("EmojiImport")
        self.store = store if store is not None else (importer.store if importer else ImportStore(STORE_PATH))

    def _target(self, interaction):
        require_dev_target(self.bot, interaction.guild)
        if interaction.guild_id != int(DEV_GUILD_ID):
            raise ValueError("Emoji clearing is restricted to tmh_dev.")

    async def _permissions(self, interaction):
        self._target(interaction)
        async with asyncio.timeout(30):
            for uid, label in [(interaction.user.id, "You"), (self.bot.user.id, "The bot")]:
                member = await discord_call(interaction.guild.fetch_member(uid))
                if not member.guild_permissions.manage_expressions:
                    raise ValueError(f"{label} must have **Manage Expressions** to clear custom emoji.")

    async def _error(self, interaction, error):
        original = getattr(error, "original", error)
        if isinstance(original, (ValueError, RuntimeError)):
            message = str(original)
        elif isinstance(original, app_commands.MissingPermissions):
            message = "You need **Manage Expressions** to clear custom emoji."
        elif isinstance(original, TimeoutError):
            message = "The dev clear request timed out. Check pending results, then run /clearemojis again."
        elif isinstance(original, discord.HTTPException):
            message = "Discord could not complete this request. Check dev permissions and try a fresh /clearemojis preview."
        else:
            log.error("Dev emoji clear failed", exc_info=(type(original), original, original.__traceback__))
            message = "The dev clear request failed and was logged. Run a fresh preview to check remaining emoji."
        try:
            await _reply(interaction, message)
        except discord.HTTPException:
            log.warning("Could not send dev emoji clear error", exc_info=True)

    async def cog_app_command_error(self, interaction, error):
        await self._error(interaction, error)

    @app_commands.command(name="clearemojis", description="DEV ONLY: preview clearing this server's custom emoji library")
    @app_commands.guilds(discord.Object(id=int(DEV_GUILD_ID)))
    @app_commands.default_permissions(manage_expressions=True)
    @app_commands.checks.has_permissions(manage_expressions=True)
    async def clearemojis(self, interaction: Interaction):
        await interaction.response.defer(ephemeral=True)
        view = None
        try:
            await self._permissions(interaction)
            async with asyncio.timeout(20):
                with self.store.guard(interaction.guild.id):
                    emojis = await discord_call(interaction.guild.fetch_emojis())
                    validate_library(emojis)
            if not emojis:
                await _reply(interaction, "The dev custom emoji library is already empty.")
                return
            approved = [ClearTarget(e.id, e.name, e.animated) for e in sorted(emojis, key=lambda e: e.id)]
            static = sum(not t.animated for t in approved)
            view = ClearPreview(self, interaction.user.id, approved)
            name = discord.utils.escape_markdown(interaction.guild.name)
            message = (f"**Clear DEV custom emoji library?**\n{name} ({DEV_GUILD_ID}): "
                       f"{len(approved)} emoji — {static} static, {len(approved) - static} animated.\n"
                       "**This deletes all approved custom emoji and cannot be undone.**\n"
                       "Nothing is deleted until you click Delete all. Cancel or a two-minute timeout deletes nothing. "
                       "A confirmed deletion may finish in the background after the work deadline; remaining items stop. "
                       "Import mappings are retained so deleted sources can be reimported with /yoink.")
            async with asyncio.timeout(15):
                view.message = await interaction.followup.send(message, view=view, ephemeral=True, wait=True,
                                                               allowed_mentions=discord.AllowedMentions.none())
        except Exception as exc:
            if view is not None:
                view._finish("failed")
                view.approved = ()
            await self._error(interaction, exc)


async def setup(bot):
    if is_dev_bot(bot):
        await bot.add_cog(EmojiClear(bot))
