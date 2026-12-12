"""Build 'Rentron User Manual.docx'. Reuses the styling helpers in build_docs.py.

Run:  uv run --with python-docx python docs/word/build_manual.py
Command list verified against the loaded cogs at commit 5be1c82 (111 commands).
"""

from build_docs import Doc

EVERYONE = "Everyone"
STAFFROLE = "Staff role"
MODS = "Moderators"
SENIOR = "Senior staff"
ROLEMGR = "Role managers"
ADMINS = "Admins"


def build_manual():
    doc = Doc(
        "Rentron User Manual",
        "Everything the bot can do, and how to use it",
        "Rentron User Manual  |  Draft v0.1  |  December 2026",
    )
    doc.table(
        ["Who this is for", "How it is organised"],
        [["Members, staff and admins of the TMH Discord server.",
          ["**Part 1:** the basics. Read this first.",
           "**Part 2:** for every member.",
           "**Part 3:** for staff.",
           "**Part 4:** for admins.",
           "**Part 5:** an A\u2013Z list of every command."]]],
        widths=[5.5, 12],
    )

    # ================================================================ PART 1
    doc.h1("Part 1: The basics")
    doc.h2("What Rentron is")
    doc.para("Rentron is our server\u2019s helper bot. It lets new members in, hands out roles, runs help "
             "tickets, passes private messages to staff, and does many smaller jobs. Some things it does "
             "automatically. Others you ask it to do.")

    doc.h2("Three ways to use Rentron")
    doc.table(
        ["Way", "What it looks like", "Example"],
        [
            ["**Buttons and menus**", "Buttons under bot messages. You click them.", "The **Apply** button, the **Choose your roles** button"],
            ["**Slash commands**", "Type / in the message box and a list of commands appears.", "/leaderboard, /calendar"],
            ["**Direct messages**", "The bot sends you a private message, or you send it one.", "The welcome check, modmail"],
        ],
        widths=[4, 7.5, 6],
    )

    doc.h2("How to use a slash command")
    doc.steps([
        ("Click in the message box of any channel and type a forward slash: /", []),
        ("Start typing the command name, for example calendar.", ["A list of matching commands appears."]),
        ("Click the command you want.", []),
        ("Fill in any boxes the command asks for.",
         ["Some boxes are optional. Discord shows them as extra choices after the required ones."]),
        ("Press Enter.", []),
    ])
    doc.callout("tip", [
        "Many replies say **\u201cOnly you can see this\u201d**. Nobody else sees them, so it is safe to try commands.",
        "If you do not see a command in the list, you probably do not have permission to use it.",
    ])

    doc.h2("Who can use what")
    doc.para("Throughout this manual, each command is labelled with who can use it.")
    doc.table(
        ["Label", "Means"],
        [
            [f"**{EVERYONE}**", "Any member of the server."],
            [f"**{STAFFROLE}**", "Members with the Staff role. Some ticket commands also work for the Ember or Medic roles."],
            [f"**{MODS}**", "Staff who can manage messages, kick or ban members."],
            [f"**{SENIOR}**", "Staff with the **Manage Server** permission."],
            [f"**{ROLEMGR}**", "Staff with the **Manage Roles** permission."],
            [f"**{ADMINS}**", "Staff with the **Administrator** permission."],
        ],
        widths=[4, 13.5],
    )
    doc.callout("note", "Some commands check for a role **by its name**, such as \u201cStaff\u201d. "
                        "Renaming those roles stops the commands working. See Part 5.")

    # ================================================================ PART 2
    doc.page_break()
    doc.h1("Part 2: For every member")

    doc.h2("2.1 Joining the server")
    doc.para("New members go through these steps to become full members.")
    doc.steps([
        ("Check your direct messages after joining.",
         ["Rentron sends a message titled **Welcome to TMH** with a **Verify** button.",
          "If nothing arrives, turn on direct messages for the server: right-click the server icon \u2192 "
          "**Privacy Settings** \u2192 turn on **Direct Messages**."]),
        ("Click Verify and answer the simple maths question.", ["This proves you are a person, not a bot. You can try again if you get it wrong."]),
        ("Go back to the server and click Apply.",
         ["You will find it in [[apply channel]]."]),
        ("Fill in the application form that arrives in your direct messages.",
         ["Click each button to answer: name, pronouns, where you heard about us, who invited you, and your connection to the community.",
          "Pick your branch and status from the two menus.",
          "Click **Submit**."]),
        ("Wait for staff to review your application.",
         ["Staff may open a private channel to ask you for proof of service. Follow the instructions they post there."]),
        ("Check your direct messages for the result.",
         ["If approved, you get your branch role, your nickname is set to your name and pronouns, and you are welcomed in the server."]),
    ])
    doc.callout("tip", "If you get stuck at any point, message the bot directly. Your message goes to staff (see 2.4).")

    doc.h2("2.2 Choosing your roles")
    doc.para("Roles decide which channels and pings you get. You can change them at any time.")
    doc.steps([
        ("Find the role panel in [[roles channel]] and click Choose your roles.", []),
        ("A private menu opens with your current roles already ticked.", []),
        ("Tick the roles you want and untick the ones you don\u2019t.",
         ["**Community & Interests** and **Service Branch**: choose as many as you like.",
          "**Name Colour**: choose one. Choosing a new colour replaces the old one. Click **Remove** to have no colour."]),
        ("The bot confirms each change.", []),
    ])
    doc.para("Some older role menus (drop-down lists, or reacting with an emoji) may still be in use. They work the same way: "
             "pick or react to get the role, and unpick or remove your reaction to drop it.")
    doc.h3("Your own name colour")
    doc.bullets([
        "**/rolecolor**: type a colour code (for example **#FF8800**) to get a personal name colour. "
        "If someone already has a very similar colour, the bot suggests a different one.",
        "**/resetcolor**: removes your personal colour.",
    ])

    doc.h2("2.3 Getting help: tickets")
    doc.steps([
        ("Find the ticket panel in [[ticket channel]] and click Create Ticket.", []),
        ("Choose who you need.",
         ["**Staff**: general help and server issues.",
          "**Ember**: [[what Ember tickets are for]]",
          "**Medic**: [[what Medic tickets are for]]"]),
        ("Give your ticket a short title and describe what you need, then submit.",
         ["Your ticket joins a queue. The right team is told a new ticket is waiting."]),
        ("When someone takes your ticket, a private channel opens and you are mentioned in it.",
         ["Only you, that team and the person helping you can see it."]),
        ("When your issue is sorted, staff close the ticket and the channel is deleted.", []),
    ])

    doc.h2("2.4 Messaging staff privately (modmail)")
    doc.bullets([
        "Send a direct message to Rentron. It is passed to the staff team, and the bot confirms it was sent.",
        "Staff replies arrive in your direct messages from Rentron, showing the name of the staff member who replied.",
        "You can attach pictures and files.",
    ])

    doc.h2("2.5 Anonymous feedback")
    doc.bullets([
        "Click the button on a feedback panel, type your feedback, and submit.",
        "Your name is not shown to anyone in Discord. Some panels wait a random amount of time before posting, "
        "so the timing does not give you away.",
        "There is a short minimum length, and a limit on how often you can send.",
    ])
    doc.callout("note", "For safety, a private record of who sent each message is kept on the bot\u2019s server. "
                        "Only [[who can access the feedback record]] can see it.")

    doc.h2("2.6 Suggesting a resource")
    doc.para("Know a helpful shelter, clinic, food bank or organisation? Suggest it for our public resource map.")
    doc.steps([
        ("Click Submit a resource on the resource panel.", []),
        ("Fill in the name, US state (or \u201cNational\u201d), address, phone or website, and any notes.", []),
        ("Staff review it. You get a direct message when it is added, or if it is not used.", []),
    ])

    doc.h2("2.7 Minecraft")
    doc.steps([
        ("Type /whitelist, then enter your Minecraft username.", []),
        ("Choose Java Edition (PC) or Bedrock Edition (console, phone, Windows app).", []),
        ("The bot adds you to the server\u2019s allowed-players list. You can then join.", []),
    ])
    doc.callout("important", "Each Discord account can link **one** Minecraft account. To change it, ask staff.")

    doc.h2("2.8 Everything else")
    doc.table(
        ["Command", "What it does"],
        [
            ["/leaderboard", "Shows the top 20 members by chat level (XP). You earn XP by chatting."],
            ["/xp_optout  /xp_optin", "Stop or restart earning XP."],
            ["/calendar", "Shows this month\u2019s community events. Add a number to see later months (1 = next month)."],
            ["/outofoffice", "Set **status** to True and add a message. When someone mentions you, the bot replies with your message. Set it to False to turn it off."],
            ["/schedulemsg", "Schedule a message to post in a channel at a set date and time."],
            ["!remind", "Remind a role later today. Type: **!remind @Role 20:00 Movie night!** (24-hour time)."],
            ["/play, /queue, /skip \u2026", "Play music in a voice channel. See the music table in Part 5."],
            ["/tts", "The bot reads your text aloud in a voice channel. /tts_voices lists voices."],
            ["/vsp", "Works out Army Voluntary Separation Pay from your pay and years of service."],
            ["/encode  /decode", "Scramble a message into a code, and turn a code back into text."],
            ["/gitissue", "Report a bug or idea for the bot to its developers."],
            ["/help", "Lists every command and what it does."],
            ["/privacy", "Shows the bot\u2019s privacy policy."],
            ["/botstats", "Shows how long the bot has been running, its response speed and member counts."],
        ],
        widths=[4.5, 13],
    )

    # ================================================================ PART 3
    doc.page_break()
    doc.h1("Part 3: For staff")

    doc.h2("3.1 Reviewing applications")
    doc.para(f"Who: **{STAFFROLE}** for the buttons. Some commands need **{SENIOR}**.")
    doc.para("New applications appear in [[staff review channel]] as a card titled **New Application**.")
    doc.h3("Reading the card")
    doc.bullets([
        "The applicant\u2019s answers.",
        "**Invited By**: \u2705 means the name matches a real member. \u26a0\ufe0f means no member with that name was found.",
        "**Account Signals**: the age of their Discord account (marked **NEW** if under 30 days old), when they joined, "
        "and whether they have a default picture. These are warning signs only. They do not decide anything on their own.",
    ])
    doc.h3("The buttons")
    doc.table(
        ["Button", "What happens"],
        [
            ["**View Application**", "Shows everything privately, including whether they are still in the server."],
            ["**Open Ticket**", "Opens a private channel with the applicant and asks for proof of service. "
                                "When done, click **Close Ticket** and give a reason. A written record is saved and the channel is deleted."],
            ["**Approve**", "Asks for a reason, then gives their branch role and Verified, removes Pending, sets their nickname, "
                            "messages them, posts a welcome and saves a record."],
            ["**Deny**", "Asks for a reason, then removes Pending, messages them and saves a record."],
        ],
        widths=[4, 13.5],
    )
    doc.callout("important", "The reason you type for **Approve** or **Deny** is sent to the applicant. Write it for them to read.")
    doc.h3("Application commands")
    doc.para(f"Who: **{SENIOR}**.")
    doc.table(
        ["Command", "Use it to\u2026"],
        [
            ["/list_pending", "See every application waiting for review, open one, or close the ones from people who left."],
            ["/app_reset", "Clear someone\u2019s application so they can apply again. This is the only way to undo a denial."],
            ["/verify_user", "Let someone apply without the maths check, for example if they cannot get direct messages."],
            ["/app_gaps", "Find people who joined but never verified, never applied, or gave up halfway."],
            ["/app_repost", "Post the Apply button in a channel."],
            ["/refreshview", "Fix an application card whose buttons stopped working. Needs the message ID."],
            ["/remove_pending", "Removes a card\u2019s record only. **Usually not what you want.** Use /app_reset instead."],
        ],
        widths=[4, 13.5],
    )
    doc.h3("Letting someone apply again")
    doc.para("Example: **/app_reset user:@TestUser reason:Retesting after declined application**")
    doc.bullets([
        "Works on anyone whose application is waiting, approved or turned down.",
        "Always fill in the reason: who agreed and why. It **replaces** the bot\u2019s record of the original decision, "
        "so copy the link to the original decision post in #ticket-logs into the reason first.",
        "It does **not** message the member, and does **not** change their roles. Tell them yourself, and remove "
        "Verified and their branch role by hand if they were approved before.",
        "They do not redo the maths check. Their next press of **Apply** sends the form.",
    ])
    doc.para("Full steps and the message to send are in SOP-01.", italic=True)

    doc.h2("3.2 Handling help tickets")
    doc.para("Who: **Staff**, **Ember** or **Medic** roles. Staff can take any ticket. Ember and Medic take their own type.")
    doc.steps([
        ("Type /viewtickets.", ["A private list shows the waiting tickets you are allowed to take."]),
        ("Choose a ticket and click Claim Selected.", ["A private channel opens for you, the member and your team."]),
        ("Help the member in that channel.", []),
        ("When finished, click Close Ticket.",
         ["Only **Admin**, **Moderator** or **Staff** roles can close tickets. Ember and Medic should ask a Staff member.",
          "A record of the conversation is saved, and the channel is deleted after 5 seconds."]),
    ])

    doc.h2("3.3 Answering modmail")
    doc.steps([
        ("Member messages appear in [[modmail channel]] with a Staff ping.", []),
        ("To answer, use Discord\u2019s Reply on that message: hover over it \u2192 click Reply.",
         ["Your reply is sent to the member as a direct message, with your name and picture."]),
        ("Check for the tick.", ["\u2705 means it was delivered. \u274c means it failed, usually because their direct messages are closed."]),
    ])
    doc.callout("stop", "**Any** reply to a member\u2019s message in the modmail channel is sent to them, even a comment meant for other staff. "
                        "Talk among yourselves in a thread or another channel.")

    doc.h2("3.4 Reviewing resource suggestions")
    doc.para(f"Who: **{STAFFROLE}**.")
    doc.steps([
        ("Open the suggestion card in [[resource review channel]].", []),
        ("Choose the right list (table) from the drop-down menu.",
         ["For example Food Resources, Mental Health Resources, or National Help."]),
        ("Click Approve or Deny.",
         ["Approve adds it to the public resource map. If a matching entry already exists, that entry is updated instead.",
          "The member is told either way."]),
    ])
    doc.callout("important", "When the card says it **updated an existing entry**, check in Airtable that the right entry was changed.")

    doc.h2("3.5 Staff notes on members")
    doc.para(f"Who: **{MODS}**. Notes are private to staff.")
    doc.table(
        ["Command", "What it does"],
        [
            ["/note add", "Add a note about a member, with optional tags."],
            ["/note list", "See a member\u2019s notes, 10 per page."],
            ["/note search", "Search notes by words, member or author."],
            ["/note edit", "Change a note (needs its number)."],
            ["/note remove", "Delete a note permanently. There is no undo."],
            ["/note export", "Download notes as a file."],
        ],
        widths=[4, 13.5],
    )

    doc.h2("3.6 Other staff tools")
    doc.table(
        ["Command", "Who", "What it does"],
        [
            ["/say", f"{MODS} or Staff role", "Post a message (and up to 5 files) as the bot. Can reply to a message. Pings are off unless you turn them on."],
            ["/keyword alert add / remove / list", MODS, "Get alerted when certain words are posted. Alerts go to a channel you choose and ping Staff."],
            ["/massmove", "Staff who can move members", "Move everyone from one voice channel to another."],
            ["/drill start / inject / action / end / report", MODS, "Run a practice emergency (for example a raid) in a private thread, then get a debrief. Nothing real is changed. Always finish with /drill end."],
            ["/deadweight scan / report / sunset", MODS, "See which bot features are rarely used, and warn users before a feature is retired."],
            ["/importemoji", "Staff who can manage emoji", "Copy custom emoji from a message into our server."],
        ],
        widths=[4.5, 3.5, 9.5],
    )

    doc.h2("3.7 Things the bot does automatically")
    doc.table(
        ["What", "Details"],
        [
            ["Leave log", "Posts in [[exit log channel]] whenever someone leaves, is kicked or is banned."],
            ["Keyword alerts", "Watches messages for the words set up with /keyword alert."],
            ["Out-of-office replies", "Replies when someone mentions a member who is away."],
            ["Chat levels", "Gives XP for chatting (not for Staff) and announces new levels."],
            ["Scheduled posts", "Sends scheduled messages and reminders on time."],
            ["Channel clean-up", "Deletes old files and messages in chosen channels on a schedule, and saves a list of what was deleted."],
            ["Weekly backup", "Saves a copy of the server\u2019s roles and channel settings every week."],
            ["Error reports", "Posts repeated bot problems to [[bug report channel]]."],
        ],
        widths=[4, 13.5],
    )

    # ================================================================ PART 4
    doc.page_break()
    doc.h1("Part 4: For admins")
    doc.callout("important", "Some commands in this part **delete things permanently**. They are marked \u26a0\ufe0f. "
                             "Read the warnings before you use them.")

    doc.h2("4.1 Setting up the panels")
    doc.para("Each button members use comes from a panel posted by a command. Post them again if a panel is deleted, "
             "or after the bot moves to a new home.")
    doc.table(
        ["Panel", "Command", "Who"],
        [
            ["Apply button", "/app_repost", SENIOR],
            ["Help tickets", "/setup_ticket_panel", SENIOR],
            ["Role picker", "/roles post (choose the panel)", ROLEMGR],
            ["Resource suggestions", "/resource panel", SENIOR],
            ["Anonymous feedback", "/feedback_panel create", SENIOR],
        ],
        widths=[5, 8, 4.5],
    )

    doc.h2("4.2 Managing role panels")
    doc.para(f"Who: **{ROLEMGR}**. The bot\u2019s own role must sit **above** every role it hands out.")
    doc.table(
        ["Command", "What it does"],
        [
            ["/roles setup", "Builds or refreshes the three panels (Community & Interests, Service Branch, Name Colour). Does not post them."],
            ["/roles add", "Add a role to a panel, with an optional emoji and description. A panel that is already posted updates itself."],
            ["/roles remove", "Take a role off a panel. Nobody loses the role."],
            ["/roles post", "Post a panel in a channel."],
            ["/roles panels", "List the panels."],
            ["/roles migrate", "Copy the old-style role menus into the new system. Shows a preview unless you set **commit** to True."],
            ["/rolemenu, /reactrole", "Older ways to build role menus. Use **/roles** for anything new."],
        ],
        widths=[4, 13.5],
    )

    doc.h2("4.3 Managing feedback panels")
    doc.para(f"Who: **{SENIOR}**.")
    doc.bullets([
        "**/feedback_panel create**: choose where feedback is delivered (must be a different channel), plus optional title, "
        "wording, button label, how often people can send, a random delay (none, 1\u201310 minutes or 15\u201390 minutes) and minimum length. "
        "Make a note of the message number the bot gives you.",
        "**/feedback_panel close**: closes a panel using that number. Set **reopen** to True to open it again.",
        "**/feedback_panel list**: shows all panels.",
    ])

    doc.h2("4.4 Resource directory")
    doc.bullets([
        "**/resource panel**: posts the suggestion button.",
        "**/resource tables**: lists the Airtable lists suggestions can go into. Run this after adding a new list in Airtable.",
    ])

    doc.h2("4.5 Channel clean-up")
    doc.para(f"Who: **{ADMINS}**.")
    doc.table(
        ["Command", "What it does"],
        [
            ["\u26a0\ufe0f /set_prune_config", "Sets which channel loses old files, and how often. **It runs a clean-up straight away.**"],
            ["\u26a0\ufe0f /prune  /forcerun", "Run the file clean-up now (/prune waits for the schedule, /forcerun does not)."],
            ["\u26a0\ufe0f /prune_attachments", "One-off: delete messages with files older than a number of days in a channel."],
            ["/next_prune", "When the next file clean-up will run."],
            ["\u26a0\ufe0f /content_prune_forcerun", "Delete **every** message older than 14 days in the clean-up channel, **pinned messages included**."],
            ["/content_prune_next", "When the next message clean-up will run."],
        ],
        widths=[5, 12.5],
    )

    doc.h2("4.6 Server backup")
    doc.para(f"Who: **{ADMINS}**.")
    doc.bullets([
        "**/snapshot**: save a copy of the server\u2019s roles, channels and permissions now, with a name you choose.",
        "**/restore**: recreate roles and channels that are missing, from a saved copy. It does **not** put members\u2019 roles back.",
    ])

    doc.h2("4.7 Moderation power tools")
    doc.table(
        ["Command", "Who", "What it does"],
        [
            ["\u26a0\ufe0f /massshadowgenerator", "Staff who can ban", "Bans everyone on an uploaded list. **No preview and no confirmation.** Check the list carefully first."],
            ["/parse_zip", "Staff who can ban", "Turns a zip of text files into a ban list. Bans nobody by itself. The result is posted publicly."],
            ["\u26a0\ufe0f /purgechannel", ADMINS, "Deletes all messages in a channel, either by rebuilding the channel or by deleting everything except pinned messages. **Cannot be undone.**"],
            ["/regexscan", ADMINS, "Searches every channel\u2019s history for patterns from an uploaded file. Can take a long time."],
            ["/trace_act", ADMINS, "Lists members who have not posted in a number of days. Removes nobody."],
            ["/attach_search", "Staff", "Finds files posted in a channel by name, type, size or person."],
            ["\u26a0\ufe0f /clearleaderboard", ADMINS, "Wipes everyone\u2019s chat levels. **Cannot be undone.**"],
        ],
        widths=[4.5, 3.5, 9.5],
    )

    doc.h2("4.8 Member figures")
    doc.bullets([
        "**/unique_users**: how many different people were in the server between two dates.",
        "**/backfill_mee6_logs**: imports older join and leave history from the MEE6 bot\u2019s log channel.",
    ])

    doc.h2("4.9 High Risk roster")
    doc.para(f"Who: **{ADMINS}**. Contains sensitive welfare information. Handle it according to [[sensitive data policy / SOP-10]].")
    doc.table(
        ["Command", "What it does"],
        [
            ["/highriskroster", "Copies the roster spreadsheet into the bot. \u26a0\ufe0f **This erases the journal notes** on the entries it copies."],
            ["/highriskroster_view", "Look at an entry."],
            ["/highriskroster_add / _edit", "Add or change an entry using a form."],
            ["\u26a0\ufe0f /highriskroster_remove", "Delete an entry and its notes permanently."],
            ["/highriskroster_note", "Read, add, edit or delete journal notes on an entry."],
        ],
        widths=[5, 12.5],
    )
    doc.callout("important", "The menus only show the **first 25** entries. Keep the spreadsheet as the main record.")

    doc.h2("4.10 Looking after the bot")
    doc.table(
        ["Command", "Who", "What it does"],
        [
            ["/restart_bot", "Roles named Admin, S6 Professional or Staff", "Restarts the bot. It is unavailable for a minute or two."],
            ["/sync", ADMINS, "Refreshes the command list. Normally not needed. Restarting does this."],
            ["/cookies", SENIOR, "Uploads a file the music player needs to keep working with YouTube."],
            ["/gpg_link  /gpg_unlink", ADMINS, "Connect or disconnect a member\u2019s encryption key for /encode."],
        ],
        widths=[4, 4.5, 9],
    )
    doc.h3("Restricted tools")
    doc.para("These exist but are not for day-to-day use and are being reviewed. Do not use them without "
             "agreement from [[bot owner]].")
    doc.bullets([
        "**/shellstart  /shellclose**: remote control of the bot\u2019s computer. Switched off.",
        "**/blackbird**: an online account-lookup tool.",
    ])

    # ================================================================ PART 5
    doc.page_break()
    doc.h1("Part 5: Every command, A to Z")
    doc.para("\u26a0\ufe0f = deletes or bans permanently.", italic=True)
    rows = [
        ["/app_gaps", "Find people who joined but never finished applying", SENIOR],
        ["/app_repost", "Post the Apply button", SENIOR],
        ["/app_reset", "Clear an application so the person can apply again", SENIOR],
        ["/attach_search", "Find files posted in a channel", "Staff"],
        ["/backfill_mee6_logs", "Import old join and leave history", ADMINS],
        ["/blackbird", "Online account lookup (restricted)", "Roles named Staff or S6 Professional"],
        ["/botstats", "Bot uptime and member counts", EVERYONE],
        ["/calendar", "Community events for a month", EVERYONE],
        ["/cleanup_exit_buttons", "One-off tidy-up of old leave-log messages", ADMINS],
        ["/clearleaderboard \u26a0\ufe0f", "Wipe all chat levels", ADMINS],
        ["/content_prune_forcerun \u26a0\ufe0f", "Delete all old messages in the clean-up channel now", ADMINS],
        ["/content_prune_next", "When the next message clean-up runs", ADMINS],
        ["/cookies", "Upload the music player\u2019s YouTube file", SENIOR],
        ["/deadweight report / scan / sunset", "Find and retire little-used features", MODS],
        ["/decode  /encode", "Turn text into a code and back", EVERYONE],
        ["/drill action / end / inject / report / start", "Practice emergencies", MODS],
        ["/exportkey  /rotatekey  /gpg_import", "Encryption key tools for /encode", EVERYONE],
        ["/feedback_panel close / create / list", "Manage anonymous feedback boxes", SENIOR],
        ["/forcerun \u26a0\ufe0f", "Run the file clean-up now", ADMINS],
        ["/gitissue", "Report a bot bug or idea", EVERYONE],
        ["/gpg_link  /gpg_unlink", "Connect a member\u2019s encryption key", ADMINS],
        ["/help", "List all commands", EVERYONE],
        ["/highriskroster (and _add, _edit, _note, _remove, _view)", "High Risk roster", ADMINS],
        ["/importemoji", "Copy emoji from a message", "Staff who can manage emoji"],
        ["/keyword alert add / list / remove", "Word alerts", MODS],
        ["/leaderboard", "Top 20 chat levels", EVERYONE],
        ["/list_pending", "Applications waiting for review", SENIOR],
        ["/massmove", "Move everyone between voice channels", "Staff who can move members"],
        ["/massshadowgenerator \u26a0\ufe0f", "Ban everyone on a list", "Staff who can ban"],
        ["/next_prune", "When the next file clean-up runs", ADMINS],
        ["/note add / edit / export / list / remove / search", "Private staff notes", MODS],
        ["/outofoffice", "Away message when you are mentioned", EVERYONE],
        ["/parse_zip", "Build a ban list from a zip file", "Staff who can ban"],
        ["/privacy", "The bot\u2019s privacy policy", EVERYONE],
        ["/prune \u26a0\ufe0f", "Run the scheduled file clean-up", ADMINS],
        ["/prune_attachments \u26a0\ufe0f", "One-off file clean-up", ADMINS],
        ["/purgechannel \u26a0\ufe0f", "Delete all messages in a channel", ADMINS],
        ["/reactrole  /rolemenu", "Older role menus", ROLEMGR],
        ["/refreshview", "Fix buttons on an application card", SENIOR],
        ["/regexscan", "Search all history for patterns", ADMINS],
        ["/remove_pending", "Remove an application card\u2019s record (use /app_reset instead)", SENIOR],
        ["/resetcolor  /rolecolor", "Personal name colour", EVERYONE],
        ["/resource panel / tables", "Resource suggestion setup", SENIOR],
        ["/restart_bot", "Restart the bot", "Roles named Admin, S6 Professional or Staff"],
        ["/restore  /snapshot", "Server backup and rebuild", ADMINS],
        ["/roles add / migrate / panels / post / remove / setup", "Role picker panels", ROLEMGR],
        ["/say", "Post as the bot", f"{MODS} or Staff role"],
        ["/schedulemsg  !remind", "Scheduled messages and role reminders", EVERYONE],
        ["/set_prune_config \u26a0\ufe0f", "Set up the file clean-up (runs immediately)", ADMINS],
        ["/setup_ticket_panel", "Post the help ticket panel", SENIOR],
        ["/shellstart  /shellclose", "Remote control of the bot\u2019s computer (switched off)", "One named person only"],
        ["/sync", "Refresh the command list", ADMINS],
        ["/tts  /tts_voices", "Read text aloud in voice", EVERYONE],
        ["/verify_user", "Skip the maths check for a member", SENIOR],
        ["/viewtickets", "Take a waiting help ticket", "Staff, Ember or Medic roles"],
        ["/vsp", "Army separation pay calculator", EVERYONE],
        ["/whitelist", "Join the Minecraft server", EVERYONE],
        ["/xp_optin  /xp_optout", "Turn chat levels on or off for yourself", EVERYONE],
    ]
    doc.table(["Command", "What it does", "Who"], rows, widths=[6.2, 7.3, 4])

    doc.h2("Music commands")
    doc.para(f"Who: **{EVERYONE}**. Join a voice channel first. Using /tts while music is playing stops the current song.")
    doc.table(
        ["Command", "What it does"],
        [
            ["/join", "Bring the bot into your voice channel"],
            ["/play", "Play or queue a song (link or search words)"],
            ["/pause  /resume  /skip", "Control the current song"],
            ["/nowplaying  /queue", "See what is playing and what is next"],
            ["/remove  /move  /shuffle  /clear", "Change the queue"],
            ["/volume", "Set volume (0\u2013150)"],
            ["/seek", "Jump to a point in the song"],
            ["/leave", "Stop and disconnect"],
        ],
        widths=[6, 11.5],
    )

    doc.h2("Roles the bot looks for by name")
    doc.para("Renaming these roles breaks the features listed. Tell the bot maintainer before renaming any of them.")
    doc.table(
        ["Role name", "Used for"],
        [
            ["Staff", "Taking and closing help tickets, word-alert pings, /say, /restart_bot, /blackbird, no chat levels for staff"],
            ["Ember, Medic", "Taking Ember and Medic tickets"],
            ["Admin, Moderator", "Closing help tickets"],
            ["S6 Professional", "/restart_bot, /blackbird"],
            ["Name colour roles", "The Name Colour panel"],
        ],
        widths=[4.5, 13],
    )

    # ---- reviewer page
    doc.page_break()
    doc.h1("For reviewers: items to confirm before publishing")
    doc.para("Remove this page once everything is settled.", italic=True)
    doc.checklist([
        "Channel names: apply, roles, tickets, staff review, modmail, resource review, exit log, bug report",
        "What Ember and Medic tickets are for",
        "Who can access the anonymous feedback record",
        "Bot owner / maintainer contact",
        "Whether member-facing extras (music, /encode, /vsp, /gitissue) should stay in the member section, "
        "or be dropped from the manual",
        "Whether restricted tools should be listed at all in a manual shared with all staff",
    ])
    doc.save("Rentron User Manual.docx")


if __name__ == "__main__":
    build_manual()
