# SOP-01: Member onboarding when Rentron is degraded or offline

| | |
|---|---|
| Version | 0.1 (draft) |
| Owner | TBD |
| Applies to | Staff who review membership applications |
| Related | `docs/rentron-overview.md` §5.1, `docs/rentron-responsibilities.md` §1 |
| Last reviewed | 2026-12-06 |

Items marked **[DECIDE]** need a staff policy decision. Items marked **[VERIFY]** need to be checked against the live server. Resolve both before this SOP is final.

---

## 1. Purpose

This SOP keeps the server's front door working when the bot cannot do it. It covers getting new members from "just joined" to "approved member with the right roles", or to a recorded denial, without losing the screening standard or the paper trail.

When the bot is working, it does the following for each applicant:

1. Sends a human-verification check.
2. Collects the application.
3. Posts the application for staff review.
4. Opens an ID-verification ticket if staff ask for one.
5. On a decision: assigns roles, sets the nickname, DMs the applicant, posts the welcome, and logs the decision.

This SOP covers doing each of those steps by hand.

## 2. Which procedure to use

| Situation | Use |
|---|---|
| Bot is online and most things work, but one step fails (a member's DMs are closed, buttons are dead, a member is stuck) | **Part A: degraded bot fixes** |
| Bot is offline, slash commands do not respond, or every button says "This interaction failed" | **Part B: full manual onboarding** |
| Bot comes back after a Part B period | **Part C: return to normal** |

How to tell the bot is fully down: run any harmless command, such as `/help`. If there is no response within about 10 seconds, or the bot shows as offline in the member list, treat it as down. Then tell whoever maintains the bot. Restarting it is covered by a separate SOP.

## 3. Who can do this, and what they need

| Task | Discord permission needed |
|---|---|
| Review and decide applications (by hand) | Manage Roles, Manage Nicknames |
| Create and delete ticket channels | Manage Channels (at least in the ticket category) |
| Rentron staff commands in Part A (`/list_pending`, `/app_reset`, …) | **Manage Server**. The Staff role alone is not enough |
| Rentron review buttons (Approve, Deny, Open Ticket, View) | Staff role, Manage Server, or Administrator |

Role order matters for manual role assignment. You can only give out roles that sit **below your own highest role**. The bot can only give out roles that sit below the bot's role.

## 4. Preparation (do this now, before an outage)

Complete each of these once. Part B assumes they are done.

- [ ] **Intake point.** Choose where people apply when the bot is down **[DECIDE]**:
  - a public `#manual-intake` channel that is visible to unverified members, or
  - "DM any member with the Staff role".

  The channel is recommended: it is visible to every staff member and nothing gets lost in one person's DMs.
- [ ] **Application log sheet.** Create a restricted spreadsheet using the columns in Appendix E. It is the record of manual decisions. Because the bot's history is lost if its host is lost, it is also the **long-term record of denials**. Location: `<TBD>`. Share it with staff only. It contains personal data.
- [ ] **Welcome message.** The original welcome text was lost with the old instance. Write a new one (Appendix D) and use it both here and for the bot's `MOTD_FILE` setting.
- [ ] **Role names.** Record the exact names of the roles involved **[VERIFY]**:
  - Verified
  - Pending Application
  - Army
  - Navy
  - Marines
  - Air Force
  - Coast Guard
  - Space Force
  - Family
- [ ] **Pending Application role.** Find out what gives members this role on join (Discord Onboarding, another bot, or staff) **[VERIFY]**. Rentron only removes it.
- [ ] **Ticket category permissions.** Check that the Staff role can **send messages** in the ticket category **[VERIFY]**. The bot only grants Staff "view" on ticket channels. Typing permission comes from the category.
- [ ] **ID example image.** The ticket greetings say "like the example below". Save that example image (`web_assets/ticket_verify_example.png` in the repo) somewhere staff can attach it.
- [ ] **[DECIDE] Is ID verification required for every applicant, or only when staff ask for it?** The bot makes the ticket optional (staff press "Open Ticket"). The greetings read as if it is required.
- [ ] **[DECIDE] What happens to denied members?** The bot does not kick them; they stay in the server unverified. Confirm whether staff should do anything further.

---

## Part A: degraded bot fixes

Use these when the bot is running. Each row is a known problem and its fix.

| Problem | Fix |
|---|---|
| Member says they never got the verification DM, or their DMs are closed | 1. Ask them to allow DMs: Server name → Privacy Settings → allow Direct Messages. Then press **Apply** again; the bot re-sends the check.<br>2. If they cannot or will not enable DMs, run `/verify_user member:@them` to skip the math check. **Note:** the application form itself is also sent by DM. A member who refuses DMs must apply through Part B. |
| Apply button missing or not responding | Run `/app_repost channel:#<apply channel>` and delete the old button message. |
| Buttons on an application card in the staff review channel do nothing | Copy the card's message ID (Developer Mode → right-click → Copy Message ID). Run `/refreshview message_id:<id>`. |
| Member is told "You already have an application waiting on staff review" but staff can't find it | Run `/list_pending` and find them in the list. If the card is gone, run `/app_reset user:@them reason:<why>` and ask them to apply again. |
| Previously denied member asks to be reconsidered | Staff agree to reconsider **[DECIDE: who can approve this?]**. Run `/app_reset user:@them reason:Reconsideration approved by <name>`. They can then apply again. |
| Approve fails with "no longer in the server" | The applicant left. Run `/list_pending` and use **Close N who left**. |
| Approve succeeds but roles are missing | Assign them by hand (B6.1, steps 1–3) and tell whoever maintains the bot. The bot's role probably sits below the branch or Verified role. |
| Find people who joined but never got through | `/app_gaps days:14`, or `/app_gaps since:<date>`. It lists members who never verified, never applied, or started the form but did not finish. Contact them using Appendix B. |

Do **not** use `/remove_pending` to clear a stuck applicant. It deletes the card's record but leaves the member blocked. Use `/app_reset`.

### A1. Letting someone apply again (`/app_reset`)

Source: `commands/application.py` `app_reset` (commit `fa22d63`). Permission: **Manage Server**.

**When to use it**

- A denied member's reconsideration has been agreed **[DECIDE: who signs off]**.
- A member is stuck on "You already have an application waiting on staff review" and the card is gone.
- Testing: clearing a test account between runs.

**What it does**

| Does | Does not |
|---|---|
| Works when the member's application is `pending`, `approved` or `denied` | Message the member. Staff must tell them (Appendix B) |
| Sets their application record to `closed`, so Apply works for them again | Add or remove any roles. An approved member keeps Verified and their branch role |
| Removes their waiting-for-review entry and any half-filled form | Ask them to redo the maths check. Their next Apply press sends the form straight away |
| Disables the buttons on their old review card | Keep the original decision reason in the bot's records (see warning below) |

**Steps**

1. Get agreement for the reset, if this is a reconsideration.
2. Find the original decision post in `#ticket-logs` **[VERIFY: decision log channel = `TICKET_LOG_CHANNEL_ID`]** and copy its link into the reason or the manual log sheet. The reset **replaces** the stored decision reason and decider with yours, so this post is the only remaining record of why they were denied.
3. Run the command. Always fill in the reason, saying who agreed and why:

   ```
   /app_reset user:@TestUser reason:Retesting after declined application
   /app_reset user:@Member reason:Reconsideration agreed by <name> - <link to decision post>
   ```

4. Read the reply (only you can see it):
   - `Cleared @Member's **denied** application. They can apply again.` The reset worked. The word in bold is what their status was.
   - `@Member has nothing blocking them from applying.` Nothing to reset. Their problem is elsewhere (DMs closed, Discord's 10-minute wait, the Apply button).
5. If they were previously **approved** and are being made to re-apply, remove their Verified and branch roles by hand. Otherwise they keep full access while re-applying.
6. Tell the member they can apply again (Appendix B, "Application reopened").
7. Record the reset in the application log sheet (Appendix E): date, member, who agreed, reason.

The next time they press **Apply**, the form arrives in their DMs. Their new application gets a new review card, decided in the normal way.

---

## Part B: full manual onboarding

### B1. Declare manual mode

1. Post the outage notice (Appendix A1) in the channel new members land in, and pin it.
2. Post the staff notice (Appendix A2) in the staff channel. Record the outage start time in the application log sheet.
3. One staff member owns the intake point for each shift **[DECIDE: rota]**.

### B2. Intake

When someone asks to join, through the intake channel or a DM:

1. Reply within the shift using Appendix B1.
2. If they asked in the public intake channel, move the conversation to DMs or to a ticket channel (B5). Application answers must not be posted publicly.

### B3. Screening

Before collecting answers, open the member's profile and note these in the log sheet:

| Check | Where to look | Flag if |
|---|---|---|
| Account age | Profile → "Member Since" (Discord) | Under 30 days old |
| Joined server | Profile → "Member Since" (server) | — (record it) |
| Avatar | Profile picture | Default avatar |
| Already applied? | Application log sheet. Also the staff review channel history if available | Previously **denied**: stop and escalate. Do not reprocess without staff agreement |

Flags are advisory. They do not decide the application on their own. The bot never auto-rejected anyone on them.

### B4. Collect the application

Send the questions in Appendix B2, word for word, so manual applications match bot applications.

Required answers:

1. Preferred first name
2. Pronouns
3. Where they heard about us
4. Who invited them (Discord username, or `NONE`)
5. Their connection to the trans service member / veteran / family community
6. **Branch**, exactly one of: Army, Navy, Marines, Air Force, Coast Guard, Space Force, Family
7. **Status**, exactly one of: Current, Former, DEP/Future Warrior

Then:

- Check the inviter they named against the member list. Note one of "matches @member", "no such member", or "none reported".
- Record every answer in the log sheet.

### B5. ID-verification ticket

Do this for every applicant, or only when staff require it, according to the decision in §4.

1. **Create the channel.** In the ticket category, create a text channel named `ticket-<username>`. Use their Discord **username**, not their nickname. Set the topic to `Application of <display name>`.
2. **Set permissions** (Edit Channel → Permissions):

   | Who | View Channel | Send Messages | Read Message History | Attach Files |
   |---|---|---|---|---|
   | @everyone | ❌ | | | |
   | The applicant | ✅ | ✅ | ✅ | ✅ |
   | Staff role | ✅ | ✅ | ✅ | |

   Attach Files is needed so the applicant can post the photo. Check that it is allowed for them, either directly or through the category **[VERIFY]**.
3. **Post a greeting.** Use one from Appendix C, replacing `{user}` with an @mention of the applicant. Attach the example image.
4. **Check the photo** when it arrives. The note on top must show all three of:
   - their Discord username
   - today's date
   - their service branch

   The branch should match their application. Personal details other than these should be covered.
5. Do **not** download, screenshot, or forward the ID photo. The greeting promises it will be deleted.

### B6. Decide

A decision needs: screening done (B3), answers recorded (B4), and the ID check passed (B5) if required.

#### B6.1 Approve

Server Settings → Members → find the member (or right-click the member):

1. **Add the branch role** that matches their answer (Army, Navy, Marines, Air Force, Coast Guard, Space Force, or Family). Their status (Current / Former / DEP) **does not** get a role.
2. **Add** `Verified`.
3. **Remove** `Pending Application`, if they have it.
4. **Set their server nickname** to `Name (pronouns)`, for example `Alex (she/her)`.
   - Maximum 32 characters.
   - If it is too long, shorten the pronouns first, e.g. `Christopher (they/th)`.
   - If it still does not fit, use the name only.
5. **DM them** Appendix D1.
6. **Post the welcome message** (Appendix D3) in the welcome channel.
7. **Log it** (B7).
8. **Close the ticket**, if there is one (B8).

#### B6.2 Deny

1. **Remove** `Pending Application`, if they have it. Do not add any other roles.
2. **DM them** Appendix D2. The reason you write is sent to the applicant, so write it for them to read.
3. **Log it** (B7). The log sheet is now the only record of this denial, so fill in every column.
4. **Close the ticket**, if there is one (B8).
5. Follow the §4 decision on what happens to denied members.

### B7. Record the decision

1. Post in the **ticket log channel** (same wording as the bot):
   `Application approved for @member by <your name>. Reason: <reason>`
   or
   `Application denied for @member by <your name>. Reason: <reason>`
2. Complete their row in the **application log sheet**, including `handled_manually = yes`.

### B8. Close the ticket

1. Copy the **text** of the conversation, not the photo, into the ticket log channel:
   `Ticket closed by @you` / `Reason: <reason>`
   Attach or paste the text. The bot's transcripts never included photos either.
2. **Delete the channel.** This also deletes the ID photo, which is what the applicant was promised.

### B9. Special cases

| Case | Action |
|---|---|
| Applicant leaves mid-process | Delete their ticket channel. Log status `closed – left server`. |
| Applicant was previously denied (in the sheet or bot history) | Do not process. Escalate to staff for a reconsideration decision. |
| Family member applicant | Branch `Family`. Follow the same ID policy unless staff decide a different proof for family **[DECIDE]**. |
| Applicant won't use DMs or a ticket | Applications are never taken in public channels. Decline politely and offer the ticket route again. |
| You personally know the applicant | Hand it to another staff member. **[DECIDE: is this policy?]** |

---

## Part C: return to normal (bot back online)

1. **Check the bot works.**
   - `/help` responds.
   - The Apply button opens a form for a staff test account, or someone with no application.
2. **If the bot was rebuilt or moved to a new host,** re-post the Apply button with `/app_repost` and delete the old message.
3. **Finish anyone already in progress by hand.** Do not make them start over with the bot. New arrivals from this point go through the bot.
4. **Find people who joined during the outage** with `/app_gaps since:<outage start date>`. DM them Appendix B3.
5. **Remove the outage notice.** Post Appendix A3 in the landing channel.
6. **Know the gaps.**
   - The bot has **no record** of anyone handled manually.
   - People approved by hand already hold their roles and never need to press Apply.
   - People **denied by hand** are not blocked by the bot. If one presses Apply, the bot will accept a new application. Reviewers must check the log sheet before approving anyone. **[DECIDE]** whether to make this a standing rule. It is recommended while the log sheet is the only denial record.
7. Record the outage end time in the log sheet.

---

## Appendix A: announcements

**A1. Outage notice** (landing channel, pinned)
> Our onboarding bot is temporarily offline. If you're here to join, please post in #manual-intake (or DM a member of Staff) and someone will walk you through the application by hand. Sorry for the delay!

**A2. Staff notice** (staff channel)
> Rentron is down. Onboarding is in MANUAL MODE as of <time>. Follow SOP-01 Part B. Intake owner this shift: @<name>. Log everything in the application log sheet.

**A3. Restored notice**
> Our onboarding bot is back! New members: press **Apply** in #<apply channel>. If you started applying with staff during the outage, we'll finish your application with you directly.

## Appendix B: messages to applicants

**B1. Intake reply**
> Hi! Thanks for wanting to join TMH. Our bot is offline right now, so I'll take your application by hand. I'll send you a few questions; it only takes a couple of minutes.

**B2. Application questions** (send exactly)
> **Let's begin your application.** Your answers are reviewed by staff.
> **1.** What is your preferred first name?
> **2.** What are your pronouns?
> **3.** Where did you hear about us?
> **4.** Please provide the Discord username of the user who invited you. (Type `NONE` if nobody invited you.)
> **5.** TMH is a community by and for transgender service members, veterans, and their families. What is your connection to that community?
> **6.** What is your branch? (Army, Navy, Marines, Air Force, Coast Guard, Space Force, or Family)
> **7.** What is your status? (Current, Former, or DEP/Future Warrior)

**B3. Follow-up for people who joined during the outage**
> Hi! Looks like you joined while our onboarding bot was down. It's back now. To apply, press **Apply** in #<apply channel> and follow the steps in your DMs. Let us know if you get stuck!

**Application reopened** (after `/app_reset`):

> Hi {name}, your application to TMH has been reopened. Go to #check-in and press **Apply** to start a new one. The form will arrive in your direct messages.

## Appendix C: ID-verification greetings

Pick any one and replace `{user}` with an @mention. These are copied from `data/ticket_greetings.json`; keep the two in sync.

1. {user}, thanks for applying! Just to get your application rolling, may I please have you post a photo of your military ID or Veterans Card/DD-214 with a note over it showing your Discord username, today's date, and your service branch like the example below. Cover everything else please and a staff member will assist you shortly! Hope to see you around
2. Welcome {user}! Before we can approve you we just need to verify you to keep our community safe. Please may I ask you to post a photo of your military ID or Veterans Card/DD-214 with a note on top showing your Discord username, today's date, and your service branch, like the example below. You can cover PII and this image will be deleted after your application is done. A staff member will be with you shortly.
3. Howdy partner! Thanks for your application {user}! Verification is quick: may I ask you to please take a photo of your military ID or Veterans Card/DD-214 with a note over it listing your Discord username, today's date, and your service branch, matching the example below. Everything else should stay hidden. A staff member will assist you shortly.
4. Thanks for applying, {user}! One step left: Please may I ask you to post a photo of your military ID or Veterans Card/DD-214 with a note on top showing your Discord username, today's date, and your service branch, like the example below. You can cover PII and this image will be deleted after your application is done.

## Appendix D: decision messages

**D1. Approval DM** (bot wording)
> Your application has been approved.
> Reason: <reason>

**D2. Denial DM** (bot wording)
> Your application has been denied.
> Reason: <reason>

**D3. Welcome post** **[DECIDE: write the new welcome text]**
Until a new text is agreed, use the bot's fallback:
> Please welcome @member!

When writing the new text, the bot's welcome file supports these placeholders:
- `{member}`: an @mention of the new member
- `{name}`: their display name
- `#channel-name`: becomes a clickable channel link

Use the same text here and in the bot's `MOTD_FILE` so both say the same thing.

## Appendix E: application log sheet columns

| Column | Notes |
|---|---|
| user_id | Developer Mode → right-click the user → Copy User ID |
| username | |
| joined_server | |
| account_created | Flag if under 30 days old |
| flags | New account / default avatar / inviter not found |
| name, pronouns, referral, invited_by, connection, branch, status | Applicant's answers |
| id_verified | yes / no / not required |
| decision | approved / denied / closed – left server |
| reason | As sent to the applicant |
| decided_by | |
| decided_at | Date and time |
| handled_manually | yes during outages |
| notes | |

Restricted to staff. Do not record ID numbers or any details from the photo.

## Appendix F: quick card

```
MANUAL ONBOARDING (bot down)
 1. Notice pinned + staff told + outage start logged
 2. Applicant -> DM or ticket (never public answers)
 3. Screen: account age <30d? default avatar? previously denied? -> log
 4. Ask the 7 questions (Appendix B2) -> log answers, check inviter
 5. ID ticket (if required): ticket-<username>, private, greeting + example
    check note shows username + today's date + branch
 6. APPROVE: +branch role, +Verified, -Pending, nick "Name (pronouns)" <=32,
             DM D1, welcome post, log line, close ticket
    DENY:    -Pending, DM D2 (reason is seen by applicant), log line, close ticket
 7. Close ticket: copy text (not photo) to ticket log, delete channel
```
