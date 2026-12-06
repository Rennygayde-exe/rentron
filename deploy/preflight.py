"""Validate VM configuration without printing or requiring the bot token."""

import os
import sys
from collections.abc import Mapping


REQUIRED_IDS = (
    "HOME_GUILD_ID",
    "STAFF_ROLE_ID",
    "STAFF_REVIEW_CHANNEL_ID",
    "TICKET_CATEGORY_ID",
    "TICKET_LOG_CHANNEL_ID",
    "VERIFIED_ROLE_ID",
    "PENDING_ROLE_ID",
)

OPTIONAL_NUMBERS = (
    "GUILD_ID",
    "APPLICATION_FOLLOWUP_CATEGORY_ID",
    "WELCOME_CHANNEL_ID",
    "ARMY_ROLE_ID",
    "NAVY_ROLE_ID",
    "MARINES_ROLE_ID",
    "AIR_FORCE_ROLE_ID",
    "COAST_GUARD_ROLE_ID",
    "SPACE_FORCE_ROLE_ID",
    "FAMILY_ROLE_ID",
    "XP_NOTIFICATION_CHANNEL_ID",
    "STAFF_ALERT_CHANNEL_ID",
    "TICKET_WAITING_CHANNEL_ID",
    "BLACKBIRDLOGS_ID",
    "USEREXITLOGS",
    "CONTENT_PRUNE_CHANNEL_ID",
    "BUG_REPORT_CHANNEL_ID",
    "BOT_CONTROL_PORT",
    "MC_WHITELIST_PORT",
)


def validate_config(config: Mapping[str, str]) -> list[str]:
    errors = []
    for name in REQUIRED_IDS:
        try:
            if int(config.get(name, "")) <= 0:
                errors.append(f"{name} must be a positive Discord ID")
        except (TypeError, ValueError):
            errors.append(f"{name} must be a positive Discord ID")
    for name in OPTIONAL_NUMBERS:
        if name in config:
            try:
                int(config[name])
            except (TypeError, ValueError):
                errors.append(f"{name} must be a number; use 0 when unused")
    if config.get("BOT_CONTROL_HOST", "127.0.0.1") != "127.0.0.1":
        errors.append("BOT_CONTROL_HOST must be 127.0.0.1")
    return errors


if __name__ == "__main__":
    problems = validate_config(os.environ)
    if problems:
        print("Rentron configuration needs attention:")
        for problem in problems:
            print(f"- {problem}")
        sys.exit(1)
    print("Rentron core configuration is ready; token was not checked or printed.")
