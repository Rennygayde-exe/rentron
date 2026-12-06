# Guided Discord handoff and token rotation

The administrator performs every Developer Portal and secret-file step. Do not send the bot token in chat or commit it to GitHub.

## 1. Confirm control before the cutover

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and select the existing Rentron application. In **General Information**, copy the Application ID. In Discord, enable Developer Mode, right-click the existing Rentron bot, and copy its ID. They must match. If they do, the bot is already installed; do not invite a replacement.
2. Check which developer team owns the application and your role on that team. Admin or developer access may permit app configuration; team ownership is a separate role. If **Reset Token** is unavailable to you, stop here and ask a team owner/admin or [Discord Developer Support](https://support-dev.discord.com/hc/en-us/categories/360000656531-Application-Ownership) for access.
3. In **Bot**, confirm the privileged intents used by Rentron are enabled: Server Members, Message Content, and Presence (the code currently requests all intents). Check the bot's server role can read, send, manage tickets, and manage the roles it needs, and that it is above those roles in Discord's role order.
4. Record the server ID, staff role ID, review channel ID, ticket category and log channel IDs, and verification roles in the VM `.env`. Check staff can view pending applications and tickets in Discord; the old local databases will not transfer.

## 2. Prepare the new host without the token

Complete [VM preparation](deployment.md#one-time-vm-preparation), merge/build the chosen `main` image, and confirm its CI and publish jobs succeeded. Run [the tokenless VM preflight](deployment.md#manual-production-release) for that SHA and resolve any failure before proceeding. Keep the old bot running until a maintenance window. Tell staff that pending application and ticket state must be reviewed manually after cutover; XP and other local history will begin fresh.

## 3. Rotate the token manually

1. In Developer Portal → existing application → **Bot**, choose **Reset Token**. Discord may ask for a 2FA code. This immediately invalidates the prior token, so the old host loses access.
2. Copy the new token once. On `maynard-doc-vm`, run `sudoedit /srv/rentron/.env` and set `DISCORD_BOT_TOKEN=<new token>` there. Save, then run `sudo chmod 600 /srv/rentron/.env`. Do not paste the token into a terminal command, shell history, Actions secret, issue, PR, or chat.
3. Run **Preflight or deploy Rentron production** on branch `main` in **deploy** mode with the same full SHA that passed preflight. Watch the workflow and VM logs. The workflow uses the token from the VM file; it never reads or prints the token value.

## 4. Verify with staff

Confirm the bot is online with the same application ID, startup logs show command sync and `Admin API listening on 127.0.0.1:8765`, and the container becomes healthy. Try a harmless slash command, then test verification, staff review, a new ticket, and a role action with staff. Re-create panels whose message IDs were stored only on the old host. Check logs for missing integration credentials; optional calendar, Airtable, Minecraft, OSINT, music, and GPG services can be configured later.

If the new bot fails to start, fix the VM configuration or run the last known good image using the **new** token. The old host cannot be used with its invalid token. Do not reset the token a second time merely to retry deployment.

## Ownership follow-up

Token rotation removes the old host's credential; it does not change who owns the developer team. Ask the team owner to confirm your long-term role and add a second trusted administrator. If the absent maintainer is the only team owner, use Discord's official [team ownership process](https://support-dev.discord.com/hc/en-us/articles/34905402845591-How-to-Transfer-Ownership-of-a-Developer-Team) and Developer Support; do not attempt to access their account.
