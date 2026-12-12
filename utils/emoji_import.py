"""Shared, bounded emoji import planning, execution and durable source identity."""

import asyncio
import csv
import fcntl
import io
import logging
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp
import discord
from PIL import Image

EMOJI_RE = re.compile(r"<(a?):([A-Za-z0-9_]{2,32}):(\d{15,25})>")
CDN = "https://cdn.discordapp.com/emojis/{id}.{ext}"
MAX_BYTES = 256 * 1024
MAX_CSV_BYTES = 64 * 1024
MAX_ITEMS = 50
TIME_BUDGET = 120.0
MAX_RATE_WAIT = 20.0
CREATE_PAUSE = 1.0
log = logging.getLogger(__name__)
_background_tasks = set()


def import_max_items(config=None) -> int:
    """Load the operator's per-request limit; malformed settings keep the default."""
    config = os.environ if config is None else config
    value = config.get("EMOJI_IMPORT_MAX_ITEMS")
    if value is None:
        return MAX_ITEMS
    if re.fullmatch(r"[0-9]{1,4}", value.strip()):
        limit = int(value)
        if 1 <= limit <= 1000:
            return limit
    log.warning("EMOJI_IMPORT_MAX_ITEMS must be an integer from 1 to 1000; using %s", MAX_ITEMS)
    return MAX_ITEMS


def _retain(task):
    """Keep detached SDK requests alive and retrieve all background exceptions."""
    _background_tasks.add(task)
    def completed(done):
        _background_tasks.discard(done)
        if not done.cancelled() and done.exception() is not None:
            log.debug("Background emoji request failed: %s", type(done.exception()).__name__)
    task.add_done_callback(completed)
    return task


async def discord_call(awaitable):
    # discord.py 2.7.1 can leave its shared global-rate gate cleared if cancelled
    # during a 429 sleep. Let SDK requests settle even if their caller times out.
    return await asyncio.shield(_retain(asyncio.create_task(awaitable)))


@dataclass(frozen=True)
class Candidate:
    source_id: int | None
    name: str
    label: str
    error: str = ""
    animated: bool | None = None


@dataclass(frozen=True)
class Item:
    candidate: Candidate
    status: str
    detail: str = ""
    name: str = ""
    data: bytes = b""
    animated: bool = False
    destination_id: int | None = None
    duplicate: bool = False
    attempted: bool = False


@dataclass(frozen=True)
class ServerContext:
    source_id: int
    source_name: str
    route: str
    static_count: int
    animated_count: int
    free_static: int
    free_animated: int


def validate_mode(*, emojis=None, message=None, csv=None, server_id=None, name=None, channel=None,
                  export_csv=False):
    modes = {"emojis": emojis, "message": message, "csv": csv, "server_id": server_id}
    supplied = [key for key, value in modes.items() if value is not None]
    if len(supplied) != 1 or (isinstance(modes[supplied[0]], str)
                              and not modes[supplied[0]].strip()):
        raise ValueError("Supply exactly one input: emojis, message, csv, or server_id.")
    mode = supplied[0]
    if export_csv and mode != "server_id":
        raise ValueError("The export_csv option is only supported with server_id.")
    if name is not None and mode != "emojis":
        raise ValueError("A name override is only supported for one pasted emoji.")
    if channel is not None and mode != "message":
        raise ValueError("The channel option is only supported with a message reference.")
    return mode


def serialize_emoji_csv(emojis) -> bytes:
    """Export the complete metadata list in the existing import format."""
    rows = [(CDN.format(id=e.id, ext="gif" if e.animated else "png"),
             e.name or f"emoji_{e.id}", e.id) for e in emojis]
    rows.sort(key=lambda row: (row[1].casefold(), row[2]))
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["url", "name"])
    writer.writerows((url, name) for url, name, _ in rows)
    return output.getvalue().encode("utf-8")


def safe_name(raw: str, taken: set[str]) -> str:
    """Sanitize once, then choose a deterministic, case-insensitive suffix."""
    name = re.sub(r"[^A-Za-z0-9_]", "", raw or "")[:32]
    if not name:
        raise ValueError("name must contain an ASCII letter, number, or underscore")
    name = name.ljust(2, "_")
    candidate, number = name, 2
    while candidate.lower() in taken:
        suffix = f"_{number}"
        candidate = name[:32 - len(suffix)] + suffix
        number += 1
    return candidate


def _cdn_id(value: str) -> int:
    parsed = urlsplit(value)
    match = re.fullmatch(r"/emojis/(\d{15,25})\.(?:png|gif|webp|jpe?g)", parsed.path)
    if (parsed.scheme != "https" or parsed.netloc not in
            {"cdn.discordapp.com", "media.discordapp.net"} or not match or parsed.fragment):
        raise ValueError("use a Discord emoji CDN URL (https://cdn.discordapp.com/emojis/ID.png)")
    return int(match[1])


def _bounded(candidates, *, max_items=MAX_ITEMS):
    if not candidates:
        raise ValueError("No custom emoji supplied. Unicode emoji cannot be imported.")
    if max_items is not None and len(candidates) > max_items:
        raise ValueError(f"Submit at most {max_items} emoji at a time.")
    return candidates


def parse_pasted(text: str, name: str | None = None, *, max_items=MAX_ITEMS) -> list[Candidate]:
    candidates = []
    # Match complete tokens so an untrusted URL cannot be accepted by substring.
    for token in re.split(r"[\s,]+", text.strip()):
        if not token:
            continue
        # Discord's client can concatenate custom emoji without spaces.
        matches = list(EMOJI_RE.finditer(token))
        if matches and "".join(m[0] for m in matches) == token:
            candidates.extend([Candidate(int(m[3]), m[2], f"item {len(candidates) + i + 1}")
                               for i, m in enumerate(matches)])
        else:
            if re.fullmatch(r"(?:[0-9]{15,25}|<[0-9]{15,25}>)", token):
                eid = int(token.strip("<>"))
            else:
                eid = _cdn_id(token.strip("<>"))
            candidates.append(Candidate(eid, f"emoji_{eid}", f"item {len(candidates) + 1}"))
    _bounded(candidates, max_items=max_items)
    if name is not None:
        if len(candidates) != 1:
            raise ValueError("A name override requires exactly one pasted emoji, before deduplication.")
        safe_name(name, set())
        candidates[0] = replace(candidates[0], name=name)
    return candidates


def parse_csv(data: bytes, *, max_items=MAX_ITEMS) -> list[Candidate]:
    if len(data) > MAX_CSV_BYTES:
        raise ValueError("CSV attachment exceeds 64 KiB.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV must be UTF-8 text.") from exc
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        headers = next(reader, [])
        if len(headers) != 2 or set(headers) != {"url", "name"}:
            raise ValueError("CSV headers must be exactly url,name (either order).")
        candidates = []
        for row in reader:
            if not row or all(not value.strip() for value in row):
                continue
            label = f"CSV row {reader.line_num}"
            eid, name = None, ""
            try:
                if len(row) != 2:
                    raise ValueError("expected two cells: url,name")
                fields = dict(zip(headers, row))
                eid = _cdn_id(fields["url"].strip())
                name = fields["name"].strip() or f"emoji_{eid}"
                safe_name(name, set())
                candidates.append(Candidate(eid, name, label))
            except ValueError as exc:
                candidates.append(Candidate(eid, name, label, str(exc)))
            if len(candidates) > max_items:
                raise ValueError(f"Submit at most {max_items} emoji at a time.")
    except csv.Error as exc:
        raise ValueError(f"Malformed CSV near row {reader.line_num}: {exc}") from exc
    return _bounded(candidates, max_items=max_items)


class ImportStore:
    """SQLite per-guild identity mapping; flock serializes remote side effects."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as con, con:
            con.execute("""CREATE TABLE IF NOT EXISTS emoji_imports (
                guild_id TEXT NOT NULL, source_id TEXT NOT NULL,
                destination_id TEXT NOT NULL, PRIMARY KEY (guild_id, source_id))""")
            con.execute("""CREATE TABLE IF NOT EXISTS emoji_server_cursors (
                guild_id TEXT NOT NULL, source_server_id TEXT NOT NULL,
                cursor_id TEXT NOT NULL, PRIMARY KEY (guild_id, source_server_id))""")

    def server_cursor(self, guild_id: int, source_server_id: int) -> int | None:
        with closing(sqlite3.connect(self.path)) as con:
            row = con.execute("SELECT cursor_id FROM emoji_server_cursors WHERE guild_id=? AND source_server_id=?",
                              (str(guild_id), str(source_server_id))).fetchone()
        return int(row[0]) if row else None

    def record_server_cursor(self, guild_id: int, source_server_id: int, cursor_id: int):
        with closing(sqlite3.connect(self.path)) as con, con:
            con.execute("INSERT INTO emoji_server_cursors VALUES (?,?,?) "
                        "ON CONFLICT(guild_id,source_server_id) DO UPDATE SET cursor_id=excluded.cursor_id",
                        (str(guild_id), str(source_server_id), str(cursor_id)))

    def mappings(self, guild_id: int) -> dict[int, int]:
        with closing(sqlite3.connect(self.path)) as con:
            rows = con.execute("SELECT source_id,destination_id FROM emoji_imports WHERE guild_id=?",
                               (str(guild_id),)).fetchall()
        return {int(source): int(destination) for source, destination in rows}

    def record(self, guild_id: int, source_id: int, destination_id: int):
        with closing(sqlite3.connect(self.path)) as con, con:
            con.execute("INSERT INTO emoji_imports VALUES (?,?,?) ON CONFLICT(guild_id,source_id) "
                        "DO UPDATE SET destination_id=excluded.destination_id",
                        (str(guild_id), str(source_id), str(destination_id)))

    @contextmanager
    def guard(self, guild_id: int):
        # Do not unlink: another process may already have opened this inode.
        with self.path.with_name(f"{self.path.name}.{guild_id}.lock").open("a") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError("An emoji import or clear is already in progress in this server. "
                                   "Wait for the pending operation to finish, then try again.") from exc
            try:
                yield
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)


def _is_animated_gif(data: bytes) -> bool:
    """Retain GIF-first, actual-data animation detection from the original cog."""
    if data[:6] not in (b"GIF87a", b"GIF89a"):
        return False
    try:
        with Image.open(io.BytesIO(data)) as img:
            return getattr(img, "n_frames", 1) > 1
    except Exception:
        return b"NETSCAPE2.0" in data[:1024] or data.count(b"\x00\x21\xf9\x04") > 1


async def _get(session, emoji_id: int, ext: str) -> bytes | None:
    try:
        async with session.get(CDN.format(id=emoji_id, ext=ext), allow_redirects=False,
                               timeout=aiohttp.ClientTimeout(total=20)) as resp:
            if resp.status == 200:
                data = bytearray()
                async for chunk in resp.content.iter_chunked(16384):
                    data.extend(chunk)
                    if len(data) > MAX_BYTES:
                        raise ValueError("image exceeds the 256 KiB limit")
                return bytes(data)
            if resp.status == 429:
                raise ValueError("Discord CDN rate limited this image; try again later")
    except (aiohttp.ClientError, TimeoutError):
        return None
    return None


async def download(session, candidate: Candidate) -> tuple[bytes, bool] | None:
    # Markup flags and URL extensions can lie; always probe GIF before PNG.
    data = await _get(session, candidate.source_id, "gif")
    if data and _is_animated_gif(data):
        return data, True
    png = await _get(session, candidate.source_id, "png")
    if png:
        return png, False
    return (data, False) if data else None


def _duplicate(source_id, existing_ids, mappings):
    if source_id in existing_ids:
        return "source emoji is already in this server"
    if mappings.get(source_id) in existing_ids:
        return f"previously imported as destination {mappings[source_id]}"
    return ""


def _state(emojis):
    return ({e.id for e in emojis}, {e.name.lower() for e in emojis},
            {False: sum(not e.animated for e in emojis), True: sum(bool(e.animated) for e in emojis)})


async def prepare(guild, candidates, store, session, *, max_items=MAX_ITEMS,
                  destination_emojis=None) -> list[Item]:
    _bounded(candidates, max_items=max_items)
    if destination_emojis is None:
        async with asyncio.timeout(20):
            destination_emojis = await discord_call(guild.fetch_emojis())
    emojis = destination_emojis
    existing, taken, used = _state(emojis)
    mappings, seen, results = store.mappings(guild.id), set(), []
    deadline = asyncio.get_running_loop().time() + TIME_BUDGET
    for candidate in candidates:
        item = Item(candidate, "reject")
        if candidate.error:
            results.append(replace(item, detail=candidate.error))
            continue
        if candidate.source_id in seen:
            results.append(replace(item, status="skip", detail="duplicate source in this submission", duplicate=True))
            continue
        seen.add(candidate.source_id)
        duplicate = _duplicate(candidate.source_id, existing, mappings)
        if duplicate:
            results.append(replace(item, status="skip", detail=duplicate, duplicate=True))
            continue
        try:
            name = safe_name(candidate.name, taken)
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                results.append(replace(item, status="deferred", detail="preview time budget exhausted; rerun to continue"))
                continue
            item = replace(item, attempted=True)
            async with asyncio.timeout(remaining):
                got = await download(session, candidate)
            if not got:
                raise ValueError("image could not be downloaded")
            data, _ = got
            if len(data) > MAX_BYTES:
                raise ValueError("image exceeds the 256 KiB limit")
            with Image.open(io.BytesIO(data)) as image:
                if image.format not in {"PNG", "GIF", "JPEG", "WEBP"}:
                    raise ValueError("unsupported image format")
                image.verify()
            animated = _is_animated_gif(data)
            if candidate.animated is True and not animated:
                raise ValueError("source is animated but its animated image is unavailable; rerun to retry")
            item = replace(item, name=name, data=data, animated=animated)
            if used[animated] >= guild.emoji_limit:
                item = replace(item, status="skip", detail=f"{'animated' if animated else 'static'} slots full")
            else:
                used[animated] += 1
                taken.add(name.lower())
                note = f"rename {candidate.name!r} → {name!r}" if name != candidate.name else "name unchanged"
                item = replace(item, status="ready", detail=f"{note}; {'animated' if animated else 'static'}")
        except TimeoutError:
            item = replace(item, status="deferred", detail="preview timed out; rerun to continue")
        except Exception as exc:
            item = replace(item, detail=f"invalid image or name: {str(exc)[:160]}")
        results.append(item)
    return results


async def execute(guild, items, store, reason, *, on_late_result=None) -> list[Item]:
    """Bound the caller's wait without cancelling shared SDK HTTP operations.

    A retained worker owns the lock through any in-flight create and persistence.
    At the deadline only that request may finish; remaining items never start.
    """
    deadline = asyncio.get_running_loop().time() + TIME_BUDGET
    progress = {"results": [], "creating": None, "stop": False}
    worker = _retain(asyncio.create_task(_execute(guild, items, store, reason, deadline, progress)))
    try:
        async with asyncio.timeout(max(0, TIME_BUDGET)):
            return await asyncio.shield(worker)
    except TimeoutError:
        progress["stop"] = True
        results = list(progress["results"])
        for item in items[len(results):]:
            if item.status != "ready":
                results.append(item)
            elif progress["creating"] == item.candidate.source_id:
                results.append(replace(item, status="pending", detail=(
                    "deadline reached; current request may finish in the background; "
                    "imports are locked until it settles; a private update will follow")))
            else:
                results.append(replace(item, status="skip", detail="time budget exhausted; run a new preview"))
        if on_late_result is not None:
            async def notify_later():
                try:
                    final = await asyncio.shield(worker)
                    await on_late_result(final)
                except Exception:
                    log.exception("Could not deliver late emoji import results for guild %s", guild.id)
            _retain(asyncio.create_task(notify_later()))
        return results
    except asyncio.CancelledError:
        progress["stop"] = True
        raise


async def _execute(guild, items, store, reason, deadline, progress):
    results = progress["results"]
    with store.guard(guild.id):
        emojis = await guild.fetch_emojis()
        existing, taken, used = _state(emojis)
        mappings = store.mappings(guild.id)
        stop = ""
        for item in items:
            if item.status != "ready":
                results.append(item)
                continue
            duplicate = _duplicate(item.candidate.source_id, existing, mappings)
            if duplicate:
                results.append(replace(item, status="skip", detail=duplicate, duplicate=True))
                continue
            if not stop and (progress["stop"] or asyncio.get_running_loop().time() >= deadline):
                stop = "time budget exhausted; run a new preview for remaining items"
            if stop:
                results.append(replace(item, status="skip", detail=stop))
                continue
            if item.name.lower() in taken:
                results.append(replace(item, status="skip", detail="preview name is now occupied; run a new preview"))
                continue
            if used[item.animated] >= guild.emoji_limit:
                results.append(replace(item, status="skip", detail=f"{'animated' if item.animated else 'static'} slots now full"))
                continue
            made, detail = None, "creation failed"
            for attempt in range(3):
                remaining = deadline - asyncio.get_running_loop().time()
                if progress["stop"] or remaining <= 0:
                    detail = stop = "import stopped or time budget exhausted"
                    break
                try:
                    progress["creating"] = item.candidate.source_id
                    made = await guild.create_custom_emoji(name=item.name, image=item.data, reason=reason)
                    break
                except (TimeoutError, ConnectionError, aiohttp.ClientError, discord.DiscordServerError):
                    detail = "creation outcome uncertain after a network/server failure; check server emoji before retrying"
                    stop = "stopped after an uncertain creation outcome"
                    break
                except discord.Forbidden:
                    detail = stop = "bot no longer has permission to create emoji"
                    break
                except (discord.HTTPException, discord.RateLimited) as exc:
                    retry = getattr(exc, "retry_after", None)
                    if retry is not None or getattr(exc, "status", None) == 429:
                        try:
                            wait = float(retry) if retry is not None else MAX_RATE_WAIT + 1
                        except (TypeError, ValueError):
                            wait = MAX_RATE_WAIT + 1
                        if (not progress["stop"] and 0 <= wait <= MAX_RATE_WAIT
                                and attempt < 2 and wait + 1 < remaining):
                            await asyncio.sleep(wait + 1)
                            continue
                        detail = stop = "rate limited by Discord; try remaining items later"
                    else:
                        detail = f"Discord rejected creation: {str(exc)[:160]}"
                    break
                except Exception as exc:
                    detail = f"creation failed: {type(exc).__name__}: {str(exc)[:120]}"
                    break
            if made is None:
                progress["creating"] = None
                results.append(replace(item, status="fail", detail=detail))
                continue
            existing.add(item.candidate.source_id)
            taken.add(item.name.lower())
            used[item.animated] += 1
            mappings[item.candidate.source_id] = made.id
            detail = f"created :{item.name}: (destination {made.id})"
            try:
                store.record(guild.id, item.candidate.source_id, made.id)
            except Exception:
                detail += "; WARNING: duplicate mapping could not be saved; do not retry this source"
                stop = "persistence failed; further creation stopped"
                log.exception("Emoji mapping failed: guild=%s source=%s destination=%s",
                              guild.id, item.candidate.source_id, made.id)
            results.append(replace(item, status="ok", detail=detail, destination_id=made.id))
            progress["creating"] = None
            if CREATE_PAUSE:
                await asyncio.sleep(min(CREATE_PAUSE, max(0, deadline - asyncio.get_running_loop().time())))
    return results
