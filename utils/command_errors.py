"""Global slash-command error handler.

Without this, an unhandled error leaves the user with Discord's generic
"The application did not respond" and nothing actionable in the logs.
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands

logger = logging.getLogger("rentron.commands")

GENERIC_FAILURE = "Something went wrong running that command. The error has been logged for staff."


def user_message_for(error: app_commands.AppCommandError) -> str:
    if isinstance(error, app_commands.CommandOnCooldown):
        return f"That command is on cooldown. Try again in {error.retry_after:.0f}s."
    if isinstance(error, (app_commands.MissingPermissions, app_commands.MissingRole,
                          app_commands.MissingAnyRole)):
        return "You don't have permission to use this command."
    if isinstance(error, app_commands.BotMissingPermissions):
        missing = ", ".join(error.missing_permissions)
        return f"I'm missing permissions to do that: {missing}."
    if isinstance(error, app_commands.NoPrivateMessage):
        return "This command can only be used in a server."
    if isinstance(error, app_commands.CheckFailure):
        return "You can't use this command here."
    return GENERIC_FAILURE


def is_expected(error: app_commands.AppCommandError) -> bool:
    return isinstance(error, (app_commands.CheckFailure, app_commands.CommandOnCooldown))


async def handle_app_command_error(
    interaction: discord.Interaction, error: app_commands.AppCommandError
) -> None:
    command = interaction.command
    # Match discord.py's default: commands with their own handler manage it.
    if command is not None and command._has_any_error_handlers():
        return

    name = getattr(command, "qualified_name", None) or "<unknown>"
    if is_expected(error):
        logger.info("Command /%s rejected for user %s: %s", name,
                    getattr(interaction.user, "id", "?"), type(error).__name__)
    else:
        original = getattr(error, "original", error)
        logger.error("Unhandled error in /%s (guild %s, user %s)", name,
                     interaction.guild_id, getattr(interaction.user, "id", "?"),
                     exc_info=original)

    message = user_message_for(error)
    try:
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
    except discord.HTTPException:
        # Interaction expired or already acknowledged elsewhere; nothing to do.
        pass


def install(tree: app_commands.CommandTree) -> None:
    tree.on_error = handle_app_command_error
