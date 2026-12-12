"""Small, credential-safe Discord webhook notifications for Rentron status."""

import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

CHANGELOG_PATH = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
RELEASE_SECTION = re.compile(
    r"^## \[(\d+\.\d+\.\d+)\] - \d{4}-\d{2}-\d{2}\n(.*?)(?=^## |\Z)",
    re.MULTILINE | re.DOTALL,
)
DISCORD_MESSAGE_LIMIT = 2000


class WebhookError(Exception):
    """A status notification failed; messages never include the webhook token."""


def validate_webhook_url(url):
    try:
        parts = urlsplit(url or "")
        port = parts.port
    except ValueError:
        raise WebhookError("Discord status webhook URL is missing or invalid") from None
    if (
        parts.scheme != "https"
        or parts.hostname != "discord.com"
        or port is not None
        or parts.username is not None
        or parts.password is not None
        or parts.query
        or parts.fragment
        or not re.fullmatch(r"/api/(?:v\d+/)?webhooks/\d+/[A-Za-z0-9._-]+", parts.path)
    ):
        raise WebhookError("Discord status webhook URL is missing or invalid")
    return url


def _read_release():
    try:
        changelog = CHANGELOG_PATH.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return "", ""
    section = RELEASE_SECTION.search(changelog)
    if section is None:
        return "", ""
    version, notes = section.groups()
    return version, notes.strip()


def build_payload(event, image):
    if event not in {"startup", "deploy"}:
        raise WebhookError("Unknown status event")
    match = re.search(r":(dev-)?sha-([0-9a-f]{40})\Z", image or "")
    if not match:
        raise WebhookError("Release image SHA is missing or invalid")
    dev_prefix, sha = match.groups()
    environment = "Development" if dev_prefix else "Production"
    label = "Bot started and ready" if event == "startup" else f"{environment} deploy healthy"
    version, notes = _read_release()
    build = f"`{sha[:12]}`"
    if version:
        suffix = "-dev" if dev_prefix else ""
        build = f"`v{version}{suffix}` · {build}"
    content = f"Rentron: {label} ({build})."
    if event == "startup" and notes:
        link = f"\n\n[Full changelog](<https://github.com/TheMilitaryHub/rentron/blob/{sha}/CHANGELOG.md>)"
        content += "\n\n"
        budget = DISCORD_MESSAGE_LIMIT * 2 - len((content + link).encode("utf-16-le"))
        encoded_notes = notes.encode("utf-16-le")
        if len(encoded_notes) > budget:
            notes = encoded_notes[:budget - 2].decode("utf-16-le", errors="ignore").rstrip() + "…"
        content += notes + link
    return {
        "content": content,
        "allowed_mentions": {"parse": []},
    }


def send_status_webhook(url, event, image, timeout=5):
    validate_webhook_url(url)
    payload = json.dumps(build_payload(event, image)).encode("utf-8")
    request = Request(
        url + "?wait=true",
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "Rentron-status/1"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            if response.status not in (200, 204):
                raise WebhookError(f"Discord status webhook returned HTTP {response.status}")
    except HTTPError as exc:
        raise WebhookError(f"Discord status webhook returned HTTP {exc.code}") from None
    except (URLError, TimeoutError, OSError):
        raise WebhookError("Discord status webhook request failed") from None


def send_from_environment(event):
    send_status_webhook(
        os.getenv("DISCORD_STATUS_WEBHOOK_URL", ""),
        event,
        os.getenv("RENTRON_IMAGE", ""),
    )


def main():
    try:
        if len(sys.argv) != 2:
            raise WebhookError("Use check or deploy")
        if sys.argv[1] == "check":
            validate_webhook_url(os.getenv("DISCORD_STATUS_WEBHOOK_URL", ""))
        elif sys.argv[1] == "deploy":
            send_from_environment("deploy")
        else:
            raise WebhookError("Use check or deploy")
    except WebhookError as exc:
        print(f"Status notification: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
