"""Private, confirmed custom emoji imports through /yoink and /importemoji."""

import asyncio
import io
import logging
import re
from collections import Counter
from pathlib import Path

import aiohttp
import discord
from discord import Interaction, app_commands
from discord.ext import commands

from utils.emoji_import import (
    Candidate, EMOJI_RE, ImportStore, MAX_CSV_BYTES, ServerContext,
    discord_call, execute, import_max_items, parse_csv, parse_pasted, prepare,
    serialize_emoji_csv, validate_mode,
)

log = logging.getLogger(__name__)
LINK_RE = re.compile(
    r"https://(?:(?:ptb|canary)\.)?discord(?:app)?\.com/channels/(\d+)/(\d+)/(\d+)/?"
)
STORE_PATH = Path(__file__).resolve().parents[1] / "data" / "emoji_imports.db"
SERVER_LOOKUP_TIMEOUT = 10


def extract_emojis(message: discord.Message) -> list[Candidate]:
    """Collect all occurrences; the planner reports duplicate source IDs."""
    found = []

    def scan(text):
        for _, name, eid in EMOJI_RE.findall(text or ""):
            found.append(Candidate(int(eid), name, f"message item {len(found) + 1}"))

    scan(message.content)
    for embed in message.embeds:
        scan(embed.title)
        scan(embed.description)
        scan(getattr(embed.footer, "text", None))
        scan(getattr(embed.author, "name", None))
        for field in embed.fields:
            scan(field.name)
            scan(field.value)
    for reaction in message.reactions:
        emoji = reaction.emoji
        if isinstance(emoji, (discord.Emoji, discord.PartialEmoji)) and emoji.id:
            found.append(Candidate(emoji.id, emoji.name or f"emoji_{emoji.id}",
                                   f"reaction {emoji.id}"))
    return found


def report_payload(items, *, preview=False, context: ServerContext | None = None):
    counts = Counter(item.status for item in items)
    if preview:
        summary = (f"**Emoji import preview:** {counts['ready']} ready, "
                   f"{counts['skip']} skipped, {counts['reject']} rejected, {counts['deferred']} deferred.\n"
                   "Review all items below. Import confirms only ready items. "
                   "Cancel or wait two minutes to create nothing.")
    else:
        summary = (f"**Emoji import results:** {counts['ok']} added, {counts['skip']} skipped, "
                   f"{counts['reject']} rejected, {counts['fail']} failed, {counts['pending']} pending, "
                   f"{counts['deferred']} deferred.")
    if context is not None:
        total = context.static_count + context.animated_count
        source_name = discord.utils.escape_markdown(context.source_name)
        summary += (f"\n**Source server:** {source_name} ({context.source_id}, {context.route})."
                    f"\nSource emoji: {total} total — {context.static_count} static, {context.animated_count} animated."
                    f"\nDuplicates: {sum(item.duplicate for item in items)}. "
                    f"Destination slots available at preview: {context.free_static} static, {context.free_animated} animated."
                    "\nAll ready emoji are included. Capacity and time/rate limits may stop this run; "
                    "rerun server_id to continue, skipping successful imports.")
        if total == 0:
            summary += "\nThis source server has no custom emoji."
    lines = []
    for item in items:
        label = discord.utils.escape_markdown(item.candidate.label)
        source = item.candidate.source_id or "invalid source"
        name = discord.utils.escape_markdown(item.name or item.candidate.name)
        detail = discord.utils.escape_markdown(item.detail)
        lines.append(f"{label} | {source} | {item.status} | {name}: {detail}")
    body = summary + "\n\n" + "\n".join(lines)
    payload = {"content": body, "allowed_mentions": discord.AllowedMentions.none()}
    if len(body) > 1900:
        payload["content"] = summary + "\nFull per-item report attached."
        payload["file"] = discord.File(io.BytesIO(body.encode("utf-8")), filename="emoji-import-report.txt")
    return payload


async def _private_error(interaction, message):
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
    else:
        await interaction.response.send_message(message, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())


class ImportPreview(discord.ui.View):
    def __init__(self, cog, owner_id, guild_id, items, source_channel_id=None, *, context=None):
        super().__init__(timeout=120)
        self.cog, self.owner_id, self.guild_id = cog, owner_id, guild_id
        self.items, self.source_channel_id = items, source_channel_id
        self.context = context
        self.state = "ready"
        self.message = None

    def _finish(self, state):
        self.state = state
        for button in self.children:
            button.disabled = True
        self.stop()

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id:
            await _private_error(interaction, "Only the user who initiated this preview can use these controls.")
            return False
        if interaction.guild_id != self.guild_id:
            await _private_error(interaction, "This preview belongs to another server.")
            return False
        if self.state != "ready":
            await _private_error(interaction, f"This preview is already {self.state}; run /yoink for a new preview.")
            return False
        return True

    async def _edit_controls(self):
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                log.warning("Could not disable emoji preview controls", exc_info=True)

    @discord.ui.button(label="Import", style=discord.ButtonStyle.green)
    async def confirm(self, interaction: Interaction, button: discord.ui.Button):
        # Check again in the callback: two dispatched checks can both see ready.
        if not await self.interaction_check(interaction):
            return
        self._finish("running")  # No await before the terminal transition.
        try:
            await interaction.response.defer(ephemeral=True, thinking=True)
            async with asyncio.timeout(30):
                await self.cog._destination_permissions(interaction)
                if self.source_channel_id is not None:
                    source = await discord_call(self.cog.bot.fetch_channel(self.source_channel_id))
                    await self.cog._source_permissions(source, self.owner_id)
            async def late_results(results):
                await interaction.followup.send(**report_payload(results, context=self.context), ephemeral=True)
            results = await execute(interaction.guild, self.items, self.cog.store,
                                    f"Emoji imported by user {self.owner_id} using /yoink",
                                    on_late_result=late_results)
            self.state = "imported"
            await interaction.followup.send(**report_payload(results, context=self.context), ephemeral=True)
        except Exception as exc:
            self.state = "failed"
            await self.cog._error(interaction, exc)
        finally:
            self.items = []
            await self._edit_controls()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        if not await self.interaction_check(interaction):
            return
        self._finish("cancelled")
        self.items = []
        await interaction.response.send_message("Import cancelled. No emoji were created.", ephemeral=True)
        await self._edit_controls()

    async def on_timeout(self):
        if self.state == "ready":
            self._finish("expired")
            self.items = []
            if self.message is not None:
                try:
                    await self.message.edit(content="Emoji preview expired. No emoji were created. Run /yoink again.",
                                            view=self, attachments=[])
                except discord.HTTPException:
                    log.warning("Could not update expired emoji preview", exc_info=True)

    async def on_error(self, interaction, error, item):
        self._finish("failed")
        self.items = []
        await self.cog._error(interaction, error)
        await self._edit_controls()


class EmojiImport(commands.Cog):
    def __init__(self, bot: commands.Bot, *, store=None):
        self.bot = bot
        self.store = store if store is not None else ImportStore(STORE_PATH)
        self.max_items = import_max_items()

    async def _error(self, interaction, error):
        original = getattr(error, "original", error)
        if isinstance(original, (ValueError, RuntimeError)):
            message = str(original)
        elif isinstance(original, app_commands.MissingPermissions):
            message = "You need **Manage Expressions** to import emoji."
        elif isinstance(original, discord.Forbidden):
            message = "Discord denied access. Check your and the bot's channel and Manage Expressions permissions."
        elif isinstance(original, discord.NotFound):
            message = "The source channel, message or member was not found. Check the message link or ID and channel."
        elif isinstance(original, TimeoutError):
            message = "This request timed out. Run /yoink again with a smaller batch."
        else:
            log.error("Emoji import failed", exc_info=(type(original), original, original.__traceback__))
            message = "Emoji import failed unexpectedly. The error was logged; check server emoji before retrying."
        try:
            await _private_error(interaction, message)
        except discord.HTTPException:
            log.warning("Could not deliver emoji import error", exc_info=True)

    async def cog_app_command_error(self, interaction: Interaction, error: Exception):
        await self._error(interaction, error)

    async def _destination_permissions(self, interaction):
        guild = interaction.guild
        if guild is None:
            raise ValueError("Run this command in the destination server.")
        requester = await discord_call(guild.fetch_member(interaction.user.id))
        bot_member = await discord_call(guild.fetch_member(self.bot.user.id))
        if not requester.guild_permissions.manage_expressions:
            raise ValueError("You need **Manage Expressions** to import emoji.")
        if not bot_member.guild_permissions.manage_expressions:
            raise ValueError("I need **Manage Expressions** to import emoji.")

    async def _source_permissions(self, target, requester_id):
        guild = getattr(target, "guild", None)
        if guild is None or not hasattr(target, "fetch_message"):
            raise ValueError("The source must be a server message channel.")
        try:
            requester = await discord_call(guild.fetch_member(requester_id))
            bot_member = await discord_call(guild.fetch_member(self.bot.user.id))
        except (discord.HTTPException, KeyError) as exc:
            raise ValueError("Both you and the bot must be members of the source server.") from exc
        for who, label in [(requester, "You"), (bot_member, "The bot")]:
            permissions = target.permissions_for(who)
            if not (permissions.view_channel and permissions.read_message_history):
                raise ValueError(f"{label} cannot access the source channel (View Channel and Read Message History required).")
            if isinstance(target, discord.Thread) and target.is_private() and not permissions.manage_threads:
                try:
                    await discord_call(target.fetch_member(who.id))
                except discord.HTTPException as exc:
                    raise ValueError(f"{label} must be a member of the private source thread.") from exc

    async def _resolve_message(self, interaction, ref, channel):
        ref = ref.strip().strip("<>")
        link = LINK_RE.fullmatch(ref)
        source_guild_id = None
        if link:
            source_guild_id, channel_id, message_id = map(int, link.groups())
        else:
            if not ref.isdigit():
                raise ValueError("Give a full Discord message link or a message ID.")
            target = channel or interaction.channel
            if target is None:
                raise ValueError("Provide a channel for that message ID.")
            channel_id, message_id = target.id, int(ref)
        target = await discord_call(self.bot.fetch_channel(channel_id))
        if source_guild_id is not None and getattr(getattr(target, "guild", None), "id", None) != source_guild_id:
            raise ValueError("The message link does not match its source server.")
        await self._source_permissions(target, interaction.user.id)
        return await discord_call(target.fetch_message(message_id)), target.id

    async def _resolve_server(self, server_id):
        value = server_id.strip()
        if not re.fullmatch(r"[0-9]{15,20}", value) or not 0 < int(value) < 2**64:
            raise ValueError("Give a valid numeric source server ID (Copy Server ID in Discord).")
        guild_id = int(value)
        source = self.bot.get_guild(guild_id)
        if source is not None:
            try:
                async with asyncio.timeout(SERVER_LOOKUP_TIMEOUT):
                    emojis = await discord_call(source.fetch_emojis())
                return source, emojis, "member server"
            except (discord.HTTPException, discord.RateLimited, TimeoutError, aiohttp.ClientError, OSError):
                pass
        try:
            async with asyncio.timeout(SERVER_LOOKUP_TIMEOUT):
                source = await discord_call(self.bot.fetch_guild_preview(guild_id))
            return source, list(source.emojis), "guild preview"
        except (discord.HTTPException, discord.RateLimited, TimeoutError, aiohttp.ClientError, OSError) as exc:
            raise ValueError(
                "Server-ID import is unavailable for that server right now. The bot must belong "
                "to it or Discord must expose its Discoverable guild preview. "
                "Try pasted emoji, Discord emoji CDN links, or CSV instead; retry later if Discord is rate limited."
            ) from exc

    async def _start(self, interaction, *, emojis=None, message=None, csv=None, server_id=None,
                     name=None, channel=None, export_csv=False):
        await interaction.response.defer(ephemeral=True)
        view = None
        try:
            # Setup gets its own budget; a slow lookup must not discard the
            # planner's complete ready/skipped/rejected/deferred accounting.
            async with asyncio.timeout(60):
                mode = validate_mode(emojis=emojis, message=message, csv=csv, server_id=server_id,
                                     name=name, channel=channel, export_csv=export_csv)
                await self._destination_permissions(interaction)
                source_channel_id, context, destination_emojis = None, None, None
                if mode == "emojis":
                    candidates = parse_pasted(emojis, name, max_items=self.max_items)
                elif mode == "csv":
                    if csv.size > MAX_CSV_BYTES:
                        raise ValueError("CSV attachment exceeds 64 KiB.")
                    candidates = parse_csv(await csv.read(), max_items=self.max_items)
                elif mode == "message":
                    source, source_channel_id = await self._resolve_message(interaction, message, channel)
                    candidates = extract_emojis(source)
                else:
                    source, source_emojis, route = await self._resolve_server(server_id)
                    if export_csv:
                        source_name = discord.utils.escape_markdown(source.name)
                        summary = (
                            f"**Emoji CSV export:** {len(source_emojis)} custom emoji.\n"
                            f"**Source server:** {source_name} ({source.id}, {route}).\n"
                            "Delete unwanted rows or edit names, keep the url,name header, "
                            "and save as UTF-8 CSV. Upload with /yoink csv: to preview and confirm.\n"
                            f"Each upload may contain at most {self.max_items} emoji and be at most "
                            "64 KiB. Split larger selections into multiple files."
                        )
                        if not source_emojis:
                            summary += "\nThis source server has no custom emoji; the CSV contains only the header."
                        await interaction.followup.send(
                            summary, file=discord.File(io.BytesIO(serialize_emoji_csv(source_emojis)),
                                                       filename=f"emoji-{source.id}.csv"),
                            ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
                        return
                    candidates = sorted(
                        (Candidate(e.id, e.name or f"emoji_{e.id}", f"server emoji {e.id}",
                                   animated=bool(e.animated)) for e in source_emojis),
                        key=lambda c: c.source_id)
                    cursor = self.store.server_cursor(interaction.guild.id, source.id)
                    if cursor is not None:
                        candidates = ([c for c in candidates if c.source_id > cursor]
                                      + [c for c in candidates if c.source_id <= cursor])
                    destination_emojis = await discord_call(interaction.guild.fetch_emojis())
                    static = sum(not e.animated for e in source_emojis)
                    used_static = sum(not e.animated for e in destination_emojis)
                    used_animated = sum(bool(e.animated) for e in destination_emojis)
                    context = ServerContext(source.id, source.name, route, static, len(source_emojis) - static,
                                            max(0, interaction.guild.emoji_limit - used_static),
                                            max(0, interaction.guild.emoji_limit - used_animated))
                if not candidates and mode != "server_id":
                    raise ValueError("No custom emoji found. Default emoji like 😀 cannot be imported.")
                if mode != "server_id" and len(candidates) > self.max_items:
                    raise ValueError(f"Submit at most {self.max_items} emoji at a time.")
            items = []
            if candidates:
                async with aiohttp.ClientSession() as session:
                    items = await prepare(interaction.guild, candidates, self.store, session,
                                          max_items=None if mode == "server_id" else self.max_items,
                                          destination_emojis=destination_emojis)
            if context is not None:
                attempted = [item for item in items if item.attempted]
                if attempted:
                    self.store.record_server_cursor(interaction.guild.id, context.source_id,
                                                    attempted[-1].candidate.source_id)
            if any(item.status == "ready" for item in items):
                view = ImportPreview(self, interaction.user.id, interaction.guild.id, items,
                                     source_channel_id, context=context)
            async with asyncio.timeout(15):
                sent = await interaction.followup.send(**report_payload(items, preview=True, context=context),
                                                       view=view, ephemeral=True, wait=True)
            if view is not None:
                view.message = sent
        except Exception as exc:
            if view is not None:
                view._finish("failed")
            await self._error(interaction, exc)

    @app_commands.command(name="yoink", description="Preview and import emoji, or export a server's emoji as CSV")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_expressions=True)
    @app_commands.checks.has_permissions(manage_expressions=True)
    @app_commands.describe(
        emojis="Custom emoji, raw emoji IDs, or Discord emoji CDN links (commas/spaces allowed)",
        message="Message link, or message ID (use channel if elsewhere)",
        csv="UTF-8 CSV attachment with url,name headers",
        name="Optional destination name, only for one pasted emoji",
        channel="Source channel for a bare message ID",
        server_id="Source server ID: import its emoji (bot membership or Discoverable preview required)",
        export_csv="With server_id: download an editable emoji CSV instead of preparing an import",
    )
    async def yoink(self, interaction: Interaction, emojis: str | None = None,
                    message: str | None = None, csv: discord.Attachment | None = None,
                    name: str | None = None, channel: discord.TextChannel | None = None,
                    server_id: str | None = None, export_csv: bool = False):
        await self._start(interaction, emojis=emojis, message=message, csv=csv, server_id=server_id,
                          name=name, channel=channel, export_csv=export_csv)

    @app_commands.command(name="importemoji", description="Preview and copy custom emoji from a message into this server")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_expressions=True)
    @app_commands.checks.has_permissions(manage_expressions=True)
    @app_commands.describe(
        message="Message link, or a message ID if it's in this channel",
        channel="Where that message is, if you gave an ID and it's elsewhere",
    )
    async def importemoji(self, interaction: Interaction, message: str,
                          channel: discord.TextChannel | None = None):
        await self._start(interaction, message=message, channel=channel)


async def setup(bot: commands.Bot):
    await bot.add_cog(EmojiImport(bot))
