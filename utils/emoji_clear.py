"""Pinned-dev-only emoji deletion, serialized with the emoji importer."""

import asyncio
import logging
import os
from dataclasses import dataclass

import aiohttp
import discord

from deploy.dev_entrypoint import DEV_BOT_ID, DEV_GUILD_ID
from utils.emoji_import import _retain

log = logging.getLogger(__name__)
TIME_BUDGET = 120.0
DELETE_PAUSE = 1.0


def is_dev_bot(bot, config=None):
    config = os.environ if config is None else config
    return (getattr(getattr(bot, "user", None), "id", None) == int(DEV_BOT_ID)
            and config.get("DEV_BOT_USER_ID") == DEV_BOT_ID
            and config.get("HOME_GUILD_ID") == DEV_GUILD_ID)


def require_dev_target(bot, guild, config=None):
    if not is_dev_bot(bot, config) or getattr(guild, "id", None) != int(DEV_GUILD_ID):
        raise ValueError("Emoji clearing is available only to the pinned dev bot in tmh_dev. No emoji were deleted by this check.")


def validate_library(emojis):
    if any(getattr(e, "guild_id", None) != int(DEV_GUILD_ID) for e in emojis):
        raise ValueError("Unexpected emoji ownership; further clearing is blocked.")


@dataclass(frozen=True)
class ClearTarget:
    id: int
    name: str
    animated: bool


@dataclass(frozen=True)
class ClearResult:
    target: ClearTarget
    status: str
    detail: str = ""


async def clear_emojis(bot, guild, approved, store, reason, *, on_late_result=None, config=None):
    require_dev_target(bot, guild, config)
    approved = tuple(approved)
    if len({t.id for t in approved}) != len(approved):
        raise ValueError("Invalid clear snapshot; run a new preview.")
    deadline = asyncio.get_running_loop().time() + TIME_BUDGET
    progress = {"results": [], "deleting": None, "stop": False}
    worker = _retain(asyncio.create_task(_clear(bot, guild, approved, store, reason, config, deadline, progress)))
    try:
        async with asyncio.timeout(max(0, TIME_BUDGET)):
            return await asyncio.shield(worker)
    except TimeoutError:
        progress["stop"] = True
        results = list(progress["results"])
        for target in approved[len(results):]:
            pending = progress["deleting"] == target.id
            results.append(ClearResult(target, "pending" if pending else "skip",
                                       "current deletion may finish in the background; wait for its private update"
                                       if pending else "time budget ended; rerun /clearemojis for remaining emoji"))
        if on_late_result is not None:
            async def notify_later():
                try:
                    await on_late_result(await asyncio.shield(worker))
                except Exception:
                    log.exception("Could not deliver late dev emoji clear results")
            _retain(asyncio.create_task(notify_later()))
        return results
    except asyncio.CancelledError:
        progress["stop"] = True
        raise


async def _clear(bot, guild, approved, store, reason, config, deadline, progress):
    results = progress["results"]
    with store.guard(guild.id):
        require_dev_target(bot, guild, config)
        # The worker owns the lock even if this SDK read outlives the caller.
        current = await guild.fetch_emojis()
        validate_library(current)
        by_id = {e.id: e for e in current}
        if set(by_id) - {target.id for target in approved}:
            raise ValueError("New emoji appeared after the preview. Run /clearemojis for a fresh preview; nothing was deleted.")
        stop = ""
        for target in approved:
            if not stop and (progress["stop"] or asyncio.get_running_loop().time() >= deadline):
                stop = "clearing stopped or time budget ended; rerun /clearemojis"
            if not stop:
                try:
                    require_dev_target(bot, guild, config)
                except ValueError:
                    stop = "dev identity/configuration changed; further deletions stopped"
            if stop:
                results.append(ClearResult(target, "skip", stop))
                continue
            emoji = by_id.get(target.id)
            if emoji is None:
                results.append(ClearResult(target, "skip", "already absent"))
                continue
            progress["deleting"] = target.id
            try:
                validate_library([emoji])
                await emoji.delete(reason=reason)
                result = ClearResult(target, "deleted")
            except discord.NotFound:
                result = ClearResult(target, "skip", "already absent")
            except ValueError as exc:
                stop = str(exc)
                result = ClearResult(target, "fail", stop)
            except discord.Forbidden:
                stop = "bot no longer has permission to delete emoji"
                result = ClearResult(target, "fail", stop)
            except (TimeoutError, ConnectionError, aiohttp.ClientError, discord.DiscordServerError):
                stop = "deletion outcome uncertain after a network/server error; rerun a fresh preview to check remaining emoji"
                result = ClearResult(target, "fail", stop)
            except (discord.HTTPException, discord.RateLimited) as exc:
                if isinstance(exc, discord.RateLimited) or getattr(exc, "status", None) == 429:
                    stop = "rate limited by Discord; rerun /clearemojis later for remaining emoji"
                    result = ClearResult(target, "fail", stop)
                else:
                    result = ClearResult(target, "fail", f"Discord rejected deletion: {str(exc)[:150]}")
            except Exception as exc:
                result = ClearResult(target, "fail", f"deletion failed: {type(exc).__name__}")
            results.append(result)
            progress["deleting"] = None
            log.info("Dev emoji clear: guild=%s user_reason=%s emoji=%s result=%s",
                     guild.id, reason, target.id, result.status)
            if DELETE_PAUSE:
                await asyncio.sleep(min(DELETE_PAUSE, max(0, deadline - asyncio.get_running_loop().time())))
    return results
