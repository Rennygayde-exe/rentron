"""Build 'Rentron - Scheduled Jobs and Automation.docx'. Reuses styling from build_docs.py.

Run:  uv run --with python-docx python docs/word/build_schedules.py
Facts: docs/rentron-scheduled-jobs.md (commit 5be1c82).
"""

from build_docs import Doc


def build():
    doc = Doc(
        "Rentron: Scheduled Jobs and Automation",
        "What the bot does on its own, when, and what to do if something looks wrong",
        "Rentron Scheduled Jobs  |  Draft v0.1  |  December 2026",
    )
    doc.table(
        ["Who this is for", "What it covers"],
        [["Staff and admins who need to know what the bot does without being asked.",
          "Every timed job, what happens when the bot starts, how updates reach the live bot, and how to spot problems."]],
        widths=[5.5, 12],
    )

    doc.h1("1. The short version")
    doc.bullets([
        "Every timed job runs **inside the bot**. There is no separate scheduler. **If the bot is down, all of these jobs stop.**",
        "Most jobs run **a set time after they last ran**, not at a fixed time of day. "
        "\u201cEvery 2 days\u201d means 2 days after the last run, whatever time that was.",
        "When the bot restarts, every job checks straight away whether it is due.",
        "Code updates reach the live bot **automatically** after they are approved and merged. The bot goes offline for a few minutes during each update.",
    ])

    doc.h1("2. Jobs that run on a timer")
    doc.table(
        ["Job", "How often", "What it does", "Where you see it"],
        [
            ["**Scheduled messages**",
             "Checks every 30 seconds",
             "Sends messages and reminders made with /schedulemsg and !remind when they are due. Each one is tried once. If it fails, the person who scheduled it gets a direct message.",
             "The target channel"],
            ["**File clean-up**",
             "As set by an admin with /set_prune_config",
             "Deletes **messages that contain files** older than the set period, in one chosen channel.",
             "A list of what was deleted, in the chosen log channel"],
            ["**Message clean-up**",
             "Every 2 days",
             "Deletes **every message older than 14 days**, **pinned messages too**, in the clean-up channel.",
             "A list of what was deleted, in [[clean-up log channel]]"],
            ["**Weekly backup**",
             "Every 7 days",
             "Saves a copy of the server\u2019s roles, channels and permissions.",
             "A file posted in [[backup log channel]]"],
            ["**Minecraft money role**",
             "Every 90 seconds",
             "Gives the money role to the top 10 richest Minecraft players and takes it from everyone else.",
             "Members\u2019 roles change"],
            ["**Practice drill messages**",
             "Checks every 10 seconds",
             "Posts the timed \u201cInject\u201d messages during a /drill practice.",
             "The drill thread"],
            ["**Error reports**",
             "When the same error happens 5 times",
             "Reports repeated bot problems. The same problem is reported at most once an hour.",
             "[[bug report channel]]"],
        ],
        widths=[3.4, 3.3, 7.3, 3.5],
    )
    doc.callout("important", [
        "The **message clean-up** deletes pinned messages too. Do not keep anything important in the clean-up channel.",
        "Changing the file clean-up with **/set_prune_config** runs a clean-up **straight away**.",
    ])

    doc.h2("Short timers that are lost on restart")
    doc.para("These only live in the bot\u2019s memory. A restart wipes them.")
    doc.bullets([
        "**Delayed anonymous feedback.** Some feedback panels wait 1\u201390 minutes before posting. If the bot restarts during the wait, "
        "that feedback is **never posted**, even though the member was told it was sent.",
        "**Cooldowns**, such as how often someone can press Apply or use /whitelist. These reset to zero.",
    ])

    doc.h1("3. What happens when the bot starts")
    doc.para("Every time the bot starts, whether after an update, a restart or a crash, it does the following in order. "
             "It usually takes a minute or two.")
    doc.steps([
        ("Loads all its features and starts the timed jobs above.", []),
        ("Refreshes the list of slash commands in the server.", []),
        ("Reconnects every button.",
         ["Apply, Verify, ticket buttons, role panels and feedback panels.",
          "Application cards waiting for review get their buttons back."]),
        ("Starts its health check.", ["This tells the server the bot is ready."]),
        ("Posts \u201cRentron: Bot started and ready\u201d in [[status channel]].", []),
    ])
    doc.callout("tip", "If the bot shows as online but buttons say \u201cThis interaction failed\u201d, it has not finished starting. "
                       "Wait 5 minutes. If you still see no \u201cstarted and ready\u201d message in [[status channel]], tell the bot maintainer.")

    doc.h1("4. How updates reach the live bot")
    doc.para("Changes to the bot go through these stages. Everything after the merge is automatic.")
    doc.steps([
        ("A developer makes a change and asks for it to be reviewed.", []),
        ("Automatic checks test the change.", ["The change cannot be merged until they pass."]),
        ("A reviewer approves it and it is merged into the main version.", []),
        ("The new version is built and tested again.", []),
        ("The live bot is updated.",
         ["The bot **goes offline for a few minutes**.",
          "A backup of all its saved data is made first.",
          "If the new version does not start properly within 12 minutes, the old version is put back automatically."]),
        ("Rentron posts \u201cProduction deploy healthy\u201d in [[status channel]].", []),
    ])
    doc.callout("note", "If you see the bot go offline briefly and then a \u201cdeploy healthy\u201d message, that was a normal update. "
                        "Nothing needs doing.")

    doc.h1("5. Spotting problems")
    doc.table(
        ["What you notice", "What it probably means", "What to do"],
        [
            ["The bot is offline and no \u201cstarted and ready\u201d message appears for more than 15 minutes",
             "The bot is stuck or failing to start. It will **not** fix itself if it is stuck.",
             "Tell the bot maintainer. Follow SOP-04 (bot outage)."],
            ["A pile of old scheduled messages suddenly posts at once",
             "The bot was down and is catching up. It sends 10 every 30 seconds.",
             "Normal after an outage. Delete any that are no longer relevant."],
            ["Lots of messages vanish from the clean-up channel",
             "The 2-day message clean-up ran, or ran early after a restart.",
             "Normal. Check the deleted-messages list in the log channel if needed."],
            ["Everyone lost the Minecraft money role",
             "The bot cannot read the Minecraft money list.",
             "Tell the bot maintainer. The roles come back once the list is readable."],
            ["The same \u201cRepeated Malfunction\u201d keeps appearing in [[bug report channel]]",
             "Something in the bot keeps failing.",
             "Tell the bot maintainer, and include the message."],
            ["A scheduled message never arrived",
             "Sending failed (the bot was down for too long, or lacked permission). The person who scheduled it should have received a direct message.",
             "Post it by hand."],
            ["Someone says their anonymous feedback never appeared",
             "The bot restarted during the feedback\u2019s delay.",
             "Ask them to send it again. Do **not** try to find out who sent it."],
        ],
        widths=[5.5, 6, 6],
    )

    doc.h1("6. After a long outage: what to expect")
    doc.para("When the bot comes back after being down for a while:")
    doc.checklist([
        "Overdue scheduled messages post in a burst. Decide whether any should be deleted.",
        "The clean-up jobs and the weekly backup run within about 30 minutes if they were due.",
        "Members who were given or lost the Minecraft money role while the bot was down are corrected within 90 seconds.",
        "Delayed anonymous feedback that was waiting when the bot went down is gone.",
        "Nothing missed while it was down is caught up: chat levels, leave logs, keyword alerts, modmail.",
    ])
    doc.callout("important", "On a **brand-new install** with no saved history, the clean-up and backup jobs run on the very first start, "
                             "because the bot has no record of when they last ran.")

    doc.h1("7. Who can change the schedules")
    doc.table(
        ["Schedule", "How it is changed", "Who"],
        [
            ["File clean-up", "/set_prune_config in Discord", "Admins"],
            ["Message clean-up: channel, age, how often", "Bot settings on the server", "Bot maintainer"],
            ["Weekly backup: how often, where it posts", "Bot settings on the server", "Bot maintainer"],
            ["Scheduled messages", "Created with /schedulemsg or !remind. There is no cancel command, so the bot maintainer must remove them", "Anyone creates; maintainer cancels"],
            ["Check timings, batch sizes, drill data kept for 30 days", "A code change", "Developer"],
        ],
        widths=[5.5, 8, 4],
    )

    doc.page_break()
    doc.h1("For reviewers: items to confirm before publishing")
    doc.para("Remove this page once everything is settled.", italic=True)
    doc.checklist([
        "Names of the status, bug report, clean-up log and backup log channels",
        "Which channel the message clean-up applies to. If the setting is missing, the bot uses a built-in channel from the old setup",
        "Whether the file clean-up is still wanted, and on which channel",
        "That the Minecraft money list file is set up on the new host (otherwise everyone loses the role)",
        "The time zone used for scheduled messages",
        "A clean-up plan for old backups, which are never deleted automatically",
        "Contacts for the bot maintainer",
    ])
    doc.save("Rentron - Scheduled Jobs and Automation.docx")


if __name__ == "__main__":
    build()
