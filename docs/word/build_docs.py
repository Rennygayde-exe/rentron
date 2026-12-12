"""Build the staff-facing Word versions of the Rentron docs.

Run:  uv run --with python-docx python docs/word/build_docs.py
Source of truth for facts: docs/rentron-overview.md, docs/rentron-responsibilities.md,
docs/sop/SOP-01-onboarding.md. These Word files are the plain-language rendering.

Markup inside text strings:
  **bold**          bold run
  [[placeholder]]   yellow-highlighted item still to be filled in / confirmed
"""

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_COLOR_INDEX, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Mm, Cm

OUT = Path(__file__).resolve().parent
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x59, 0x59, 0x59)

CALLOUTS = {
    "tip": ("TIP", "E8F1FB", "2E75B6"),
    "important": ("IMPORTANT", "FFF4E5", "C55A11"),
    "stop": ("STOP", "FDECEC", "C00000"),
    "copy": ("COPY AND SEND", "F2F2F2", "595959"),
    "note": ("NOTE", "F2F2F2", "595959"),
}


# ---------------------------------------------------------------- helpers
def shade(cell, hex_fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tc_pr.append(shd)


def cell_borders(cell, color, left_only=False):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        if left_only and edge != "left":
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "24" if left_only else "6")
            el.set(qn("w:color"), color)
        borders.append(el)
    tc_pr.append(borders)


def set_widths(table, widths_cm):
    """Fixed layout + explicit grid so Word and LibreOffice both honour column widths."""
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        old = tbl_pr.find(qn(tag))
        if old is not None:
            tbl_pr.remove(old)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths_cm) * 567)))
    tw.set(qn("w:type"), "dxa")
    tbl_pr.append(tw)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tbl_pr.append(lay)
    grid = tbl.tblGrid
    for gc in list(grid):
        grid.remove(gc)
    for w in widths_cm:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(w * 567)))
        grid.append(gc)
    for row in table.rows:
        for i, w in enumerate(widths_cm):
            row.cells[i].width = Cm(w)


def keep_together(table, whole=True):
    """Rows never split; for short tables, keep the whole table on one page."""
    rows = table.rows
    for ri, row in enumerate(rows):
        tr_pr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        tr_pr.append(cs)
        if whole and ri < len(rows) - 1:
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.paragraph_format.keep_with_next = True


def add_runs(par, text, size=None, color=None, bold_all=False, italic=False):
    for piece in re.split(r"(\*\*.+?\*\*|\[\[.+?\]\])", text):
        if not piece:
            continue
        if piece.startswith("**"):
            run = par.add_run(piece[2:-2])
            run.bold = True
        elif piece.startswith("[["):
            run = par.add_run("\u2039" + piece[2:-2] + "\u203a")
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
            run.bold = True
        else:
            run = par.add_run(piece)
        if bold_all:
            run.bold = True
        if italic:
            run.italic = True
        if size:
            run.font.size = Pt(size)
        if color:
            run.font.color.rgb = color
    return par


def spacing(par, before=0, after=4, line=1.1):
    pf = par.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line


class Doc:
    def __init__(self, title, subtitle, footer):
        self.d = Document()
        sec = self.d.sections[0]
        sec.page_height, sec.page_width = Mm(279.4), Mm(215.9)  # US Letter
        for side in ("left_margin", "right_margin"):
            setattr(sec, side, Mm(20))
        sec.top_margin = sec.bottom_margin = Mm(18)

        st = self.d.styles
        st["Normal"].font.name = "Calibri"
        st["Normal"].font.size = Pt(11)
        st["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        for name, size, before in (("Heading 1", 16, 14), ("Heading 2", 13, 10), ("Heading 3", 11.5, 8)):
            h = st[name]
            h.font.name = "Calibri"
            h.font.size = Pt(size)
            h.font.bold = True
            h.font.color.rgb = NAVY
            h.paragraph_format.space_before = Pt(before)
            h.paragraph_format.space_after = Pt(4)
            h.paragraph_format.keep_with_next = True
            rpr = h._element.get_or_add_rPr()
            fonts = rpr.find(qn("w:rFonts"))
            if fonts is None:
                fonts = OxmlElement("w:rFonts")
                rpr.append(fonts)
            for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                fonts.set(qn(attr), "Calibri")
            for t in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
                fonts.attrib.pop(qn(t), None)

        # footer: text + page number
        fp = sec.footer.paragraphs[0]
        add_runs(fp, footer + "    |    Page ", size=8.5, color=GREY)
        self._page_field(fp)

        # title block
        p = self.d.add_paragraph()
        add_runs(p, title, size=22, color=NAVY, bold_all=True)
        spacing(p, after=2)
        p = self.d.add_paragraph()
        add_runs(p, subtitle, size=12, color=GREY)
        spacing(p, after=10)

    @staticmethod
    def _page_field(par):
        run = par.add_run()
        run.font.size = Pt(8.5)
        run.font.color.rgb = GREY
        for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
            if kind:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), kind)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = text
            run._r.append(el)

    # ---- blocks
    def _heading(self, t, level):
        h = self.d.add_heading("", level)
        add_runs(h, t)

    def h1(self, t):
        self._heading(t, 1)

    def h2(self, t):
        self._heading(t, 2)

    def h3(self, t):
        self._heading(t, 3)

    def para(self, t, after=6, italic=False, size=None, color=None):
        p = self.d.add_paragraph()
        add_runs(p, t, italic=italic, size=size, color=color)
        spacing(p, after=after)
        return p

    def bullets(self, items, level=0):
        for it in items:
            p = self.d.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
            add_runs(p, it)
            spacing(p, after=2)

    def checklist(self, items):
        for it in items:
            p = self.d.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.8)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            add_runs(p, "\u2610  " + it)
            spacing(p, after=3)

    def steps(self, items):
        """items: list of (instruction, [detail lines]) or plain strings. Numbering restarts per call."""
        for n, item in enumerate(items, 1):
            text, details = (item, []) if isinstance(item, str) else item
            t = self.d.add_table(rows=1, cols=2)
            t.alignment = WD_TABLE_ALIGNMENT.LEFT
            t.autofit = False
            set_widths(t, [1.1, 16.4])
            num, body = t.rows[0].cells
            shade(num, "1F3A5F")
            np_ = num.paragraphs[0]
            r = np_.add_run(str(n))
            r.bold = True
            r.font.size = Pt(12)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            np_.alignment = 1
            bp = body.paragraphs[0]
            add_runs(bp, text, bold_all=True)
            spacing(bp, after=2)
            for d_ in details:
                dp = body.add_paragraph()
                dp.paragraph_format.left_indent = Cm(0.5)
                dp.paragraph_format.first_line_indent = Cm(-0.4)
                add_runs(dp, "\u2022  " + d_)
                spacing(dp, after=1)
            keep_together(t, whole=False)
            gap = self.d.add_paragraph()
            spacing(gap, after=0, line=0.6)

    def callout(self, kind, text_or_lines):
        label, fill, edge = CALLOUTS[kind]
        t = self.d.add_table(rows=1, cols=1)
        set_widths(t, [17.5])
        c = t.rows[0].cells[0]
        shade(c, fill)
        cell_borders(c, edge, left_only=True)
        p = c.paragraphs[0]
        add_runs(p, label, size=9, color=RGBColor.from_string(edge), bold_all=True)
        spacing(p, after=2)
        lines = [text_or_lines] if isinstance(text_or_lines, str) else text_or_lines
        for ln in lines:
            q = c.add_paragraph()
            add_runs(q, ln)
            spacing(q, after=2)
        keep_together(t, whole=False)
        gap = self.d.add_paragraph()
        spacing(gap, after=2, line=0.8)

    def table(self, header, rows, widths=None, head_fill="1F3A5F"):
        if self.d.paragraphs:  # keep the lead-in line/heading on the same page as the table
            self.d.paragraphs[-1].paragraph_format.keep_with_next = True
        t = self.d.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        t.autofit = False
        for i, h in enumerate(header):
            c = t.rows[0].cells[i]
            shade(c, head_fill)
            add_runs(c.paragraphs[0], h, bold_all=True, color=RGBColor(0xFF, 0xFF, 0xFF), size=10)
        # repeat header row across pages
        tr_pr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader")
        th.set(qn("w:val"), "true")
        tr_pr.append(th)
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            for i, val in enumerate(row):
                lines = val if isinstance(val, list) else [val]
                p = cells[i].paragraphs[0]
                for j, ln in enumerate(lines):
                    if j:
                        p = cells[i].add_paragraph()
                    add_runs(p, ln, size=10)
                    spacing(p, after=1)
                if ri % 2:
                    shade(cells[i], "F5F7FA")
        set_widths(t, widths or [17.5 / len(header)] * len(header))
        keep_together(t, whole=len(rows) <= 14)
        gap = self.d.add_paragraph()
        spacing(gap, after=4, line=0.8)

    def page_break(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def save(self, name):
        path = OUT / name
        self.d.save(path)
        print("wrote", path)


# ================================================================ DOC 1
def build_overview():
    doc = Doc(
        "Rentron: What the Bot Does",
        "A plain-language guide for TMH staff",
        "Rentron: What the Bot Does  |  Draft v0.1  |  December 2026",
    )
    doc.table(
        ["Who this is for", "What it covers"],
        [["All TMH staff and moderators.",
          "Every job Rentron does in our Discord server, which jobs matter most, and what happens if the bot stops working."]],
        widths=[5.5, 12],
    )

    doc.h1("1. What is Rentron?")
    doc.para("Rentron is the bot that runs most of our day-to-day member work in Discord. "
             "It lets new members in, handles help tickets and staff messages, hands out roles, "
             "and keeps several channels tidy.")
    doc.para("Some of its jobs are **automatic**: they happen without anyone asking. "
             "Others happen **on request**, when someone presses a button or types a command "
             "that starts with a forward slash, such as **/help**.")
    doc.callout("important", [
        "If Rentron stops working, some of these jobs stop with it. Staff must then do them by hand.",
        "Each important job has its own step-by-step guide (an **SOP**). See section 4 for the list.",
    ])

    doc.h1("2. The jobs that matter most")
    doc.para("These are the jobs that cause real problems for members if the bot stops.")
    doc.table(
        ["Job", "What Rentron does", "If Rentron is down"],
        [
            ["**Letting new members in**",
             ["Sends every new member a quick \u201care you human?\u201d check.",
              "Gives them the application form and sends it to staff for review.",
              "When staff approve, it gives the right roles, sets their nickname and posts a welcome."],
             "New members cannot apply or get in. **Use SOP-01.**"],
            ["**ID-check tickets**",
             ["Opens a private channel so an applicant can show proof of service.",
              "Saves a written record when staff close it."],
             "Staff must create and close these channels by hand. **SOP-01.**"],
            ["**Help tickets**",
             ["Lets members open a Staff, Ember or Medic ticket.",
              "Lets the right team claim it, and keeps a record when it is closed."],
             "Members cannot open tickets. **SOP-02.**"],
            ["**Modmail**",
             ["Passes private messages sent to the bot on to staff.",
              "Sends staff replies back to the member."],
             "Messages sent to the bot are **lost**. **SOP-02.**"],
        ],
        widths=[3.6, 8.4, 5.5],
    )

    doc.h1("3. Everything else Rentron does")
    doc.h2("Useful, but not urgent")
    doc.table(
        ["Job", "What Rentron does", "If Rentron is down"],
        [
            ["Role picker", "Lets members choose their own interest, branch and name-colour roles.",
             "Staff add or remove roles for members by hand. (SOP-03)"],
            ["Minecraft whitelist", "Adds a member\u2019s game account to the Minecraft server.",
             "A staff member adds them from the game server. (SOP-06)"],
            ["Resource directory", "Takes resource suggestions and adds approved ones to the public resource map.",
             "Staff add resources directly in Airtable. (SOP-07)"],
            ["Scheduled posts and reminders", "Posts messages and role pings at a set time.",
             "Staff post them by hand at the right time. (SOP-08)"],
            ["Keyword alerts", "Tells staff when certain words are used.",
             "Discord\u2019s built-in AutoMod can do this instead. (SOP-09)"],
            ["Anonymous feedback", "Lets members send feedback without their name attached.",
             "Use an anonymous online form instead."],
            ["Channel clean-up", "Deletes old files and messages in certain channels on a schedule.",
             "Nothing to do. It catches up when the bot returns."],
            ["Leave log", "Posts a note whenever someone leaves, is kicked or is banned.",
             "Kicks and bans still show in Discord\u2019s Audit Log. Normal leaves are not recorded."],
            ["Weekly server backup", "Saves a copy of the server\u2019s roles and channel settings.",
             "Not urgent for a short outage."],
            ["Staff notes", "Keeps private staff notes about members.",
             "Notes cannot be read until the bot returns."],
        ],
        widths=[3.6, 7.4, 6.5],
    )
    doc.h2("Extras (fine to go without)")
    doc.bullets([
        "Chat levels (XP) and the leaderboard",
        "Personal name colours",
        "The calendar and out-of-office replies",
        "Automatic joke replies",
        "Music and text-to-speech in voice channels",
        "The separation-pay calculator and other novelty commands",
    ])
    doc.para("Nothing needs to be done by hand for these. They simply pause while the bot is down.",
             italic=True, color=GREY)

    doc.h1("4. If Rentron stops working")
    doc.h2("How to tell")
    doc.steps([
        ("Type /help in any channel and press Enter.",
         ["If a list of commands appears, the bot is working."]),
        ("Look for Rentron in the member list on the right-hand side.",
         ["If it shows as offline (grey), or /help gets no answer within about 10 seconds, treat the bot as **down**.",
          "If buttons show the message \u201cThis interaction failed\u201d, treat the bot as **down**."]),
        ("Tell the person who looks after the bot.",
         ["Contact: [[bot maintainer name and contact]]",
          "Then start the guide for whichever job is affected (see below)."]),
    ])
    doc.h2("Step-by-step guides (SOPs)")
    doc.table(
        ["Guide", "Use it for", "Status"],
        [
            ["SOP-01", "Letting new members in (applications, ID checks, approvals)", "Draft ready"],
            ["SOP-02", "Help tickets and modmail", "Planned"],
            ["SOP-03", "Giving and removing roles by hand", "Planned"],
            ["SOP-04", "What to do when the bot goes down", "Planned"],
            ["SOP-05", "What to check when the bot comes back", "Planned"],
            ["SOP-06", "Minecraft whitelist", "Planned"],
            ["SOP-07", "Resource directory (Airtable)", "Planned"],
            ["SOP-08", "Announcements and reminders", "Planned"],
            ["SOP-09", "Safety tools without the bot (AutoMod, bans, Audit Log)", "Planned"],
            ["SOP-10", "Handling private and sensitive information", "Planned"],
        ],
        widths=[2.2, 11.3, 4],
    )
    doc.callout("tip", "When the bot comes back, some things happen all at once, such as late scheduled posts "
                       "and channel clean-ups. This is normal. SOP-05 explains what to check.")
    doc.save("Rentron - What the Bot Does.docx")


# ================================================================ DOC 2
def build_sop01():
    doc = Doc(
        "SOP-01: Letting New Members In",
        "How to handle applications by hand when Rentron is not working",
        "SOP-01 Letting New Members In  |  Draft v0.1  |  December 2026",
    )
    doc.table(
        ["Who this is for", "When to use it", "Time per applicant"],
        [["Staff who review membership applications.",
          "When Rentron is down, or a part of the application process is not working.",
          "About 10\u201320 minutes, plus waiting for the applicant to reply."]],
        widths=[5.5, 6.5, 5.5],
    )
    doc.callout("note", "Words in yellow, like [[this]], are still to be filled in or confirmed. "
                        "They will be removed before this guide is final.")

    # ---- section 1
    doc.h1("1. Before you start")
    doc.h2("What you need")
    doc.bullets([
        "Permission to **manage roles**, **change nicknames** and **create channels** in our server. "
        "If you are not sure, ask [[senior staff contact]].",
        "Access to the **Application Log** spreadsheet: [[link to spreadsheet]].",
        "Discord on a computer is easiest. Most steps also work on the phone app, but menus are in different places.",
    ])
    doc.h2("Turn on Developer Mode (one time only)")
    doc.para("This lets you copy a member\u2019s ID number, which you will need for the log.")
    doc.steps([
        ("Click the gear icon (User Settings) next to your name at the bottom left.", []),
        ("Scroll down and click Advanced.", []),
        ("Turn on Developer Mode.", []),
    ])
    doc.h2("Which part of this guide do I need?")
    doc.table(
        ["What is happening", "Go to"],
        [
            ["The bot is working, but one thing is going wrong (for example, a member did not get a message, or a button does nothing)",
             "**Part A: Quick fixes**"],
            ["The bot is offline, /help gets no answer, or every button says \u201cThis interaction failed\u201d",
             "**Part B: Doing it by hand**"],
            ["The bot has just come back after an outage", "**Part C: When the bot comes back**"],
        ],
        widths=[12.5, 5],
    )

    # ---- Part A
    doc.page_break()
    doc.h1("Part A: Quick fixes (bot is working)")
    doc.callout("important", "Most of these fixes use bot commands that only work for staff with the "
                             "**Manage Server** permission. If a command does not appear for you, "
                             "ask a senior staff member to run it.")
    doc.table(
        ["Problem", "What to do"],
        [
            ["A new member says they never got the \u201cWelcome to TMH\u201d verification message.",
             ["1. Ask them to allow messages from server members: right-click the server icon \u2192 **Privacy Settings** \u2192 turn on **Direct Messages**.",
              "2. Ask them to press **Apply** again. The bot will send the message again."]],
            ["The member cannot or will not turn on direct messages.",
             ["The application form is also sent by direct message, so the bot cannot help them.",
              "Take their application by hand using **Part B**."]],
            ["The Apply button is missing or does nothing.",
             ["Type **/app_repost** in the channel where the button should be, then delete the old button message."]],
            ["The Approve / Deny buttons on an application do nothing.",
             ["1. Right-click the application message \u2192 **Copy Message ID**.",
              "2. Type **/refreshview** and paste the ID into the box."]],
            ["A member is told they \u201calready have an application waiting\u201d but staff cannot find it.",
             ["1. Type **/list_pending** and look for their name.",
              "2. If it is not there, type **/app_reset**, choose the member, and give a short reason. They can now apply again."]],
            ["A member who was turned down asks to be reconsidered.",
             ["1. Get agreement from [[who can approve a reconsideration]].",
              "2. Type **/app_reset**, choose the member, and write the reason, for example \u201cReconsideration agreed by Sam\u201d."]],
            ["Approving fails with \u201cno longer in the server\u201d.",
             ["The person left. Type **/list_pending** and press **Close \u2026 who left**."]],
            ["Approving worked, but the member did not get their roles.",
             ["Give them the roles by hand (Part B, Step 5) and tell the bot maintainer."]],
            ["You want to find people who joined but never finished applying.",
             ["Type **/app_gaps**. It lists who never verified, never applied, or gave up halfway.",
              "Send them the follow-up message in Appendix 2."]],
        ],
        widths=[6.5, 11],
    )
    doc.callout("stop", "Do not use **/remove_pending** to fix a stuck applicant. It looks like the right "
                        "command but leaves the member blocked. Use **/app_reset** instead.")

    doc.h2("Letting someone apply again (/app_reset)")
    doc.para("Use this when a turned-down member is being reconsidered, when a member is stuck as "
             "\u201calready waiting\u201d, or to clear a test account. You need the **Manage Server** permission.")
    doc.steps([
        ("Make sure the reset has been agreed.",
         ["For a reconsideration, get agreement from [[who can approve a reconsideration]]."]),
        ("Find the original decision in #ticket-logs and copy its link.",
         ["Right-click the post \u2192 **Copy Message Link**.",
          "The reset replaces the bot\u2019s record of why they were turned down, so this post is the only record left."]),
        ("Type /app_reset, choose the member, and fill in the reason.",
         ["Always give a reason. Say who agreed and why, and paste the link.",
          "Example: **/app_reset user:@TestUser reason:Retesting after declined application**"]),
        ("Check the reply.",
         ["**\u201cCleared \u2026 They can apply again.\u201d** means it worked.",
          "**\u201c\u2026 has nothing blocking them\u201d** means there was nothing to reset. Look for another cause, "
          "such as closed direct messages or Discord\u2019s 10-minute wait."]),
        ("If they had been approved before, remove their Verified and branch roles by hand.",
         ["The reset does not change roles. Without this they keep full access while they re-apply."]),
        ("Tell the member they can apply again.",
         ["The bot does **not** tell them. Send the message below."]),
        ("Write the reset in the application log sheet.",
         ["Date, member, who agreed, and the reason."]),
    ])
    doc.callout("copy", "Hi [[name]], your application to TMH has been reopened. Go to #check-in and press "
                        "**Apply** to start a new one. The form will arrive in your direct messages.")
    doc.callout("tip", "They do not need to do the maths check again. One press of **Apply** sends the form, "
                       "and their new application appears as a new card for staff to decide as normal.")

    # ---- Part B
    doc.page_break()
    doc.h1("Part B: Doing it by hand (bot is down)")
    doc.para("Follow these steps in order for each new applicant.")

    doc.h2("Step 1: Switch to manual mode (once per outage)")
    doc.steps([
        ("Post the outage notice in [[the channel new members land in]] and pin it.",
         ["Use the text in Appendix 1, message A.",
          "To pin: hover over your message \u2192 click the three dots \u2192 **Pin Message**."]),
        ("Post the staff notice in [[staff channel]].", ["Use Appendix 1, message B."]),
        ("Write the date and time the outage started in the Application Log.", []),
        ("Agree who is watching for new applicants on each shift.", ["[[How shifts are arranged]]"]),
    ])

    doc.h2("Step 2: Greet the applicant")
    doc.steps([
        ("Reply to them as soon as you can.", ["Use Appendix 2, message A."]),
        ("Move the conversation somewhere private.",
         ["Use a direct message, or the private ticket channel from Step 4.",
          "**Never** ask someone to post their application answers in a public channel."]),
    ])

    doc.h2("Step 3: Check their account")
    doc.para("Click the member\u2019s name to open their profile. Write the following in the Application Log.")
    doc.table(
        ["Check", "Where to look", "Write it down if\u2026"],
        [
            ["How old is their Discord account?", "Profile \u2192 **Member Since** (next to the Discord logo)", "Less than 30 days old"],
            ["When did they join our server?", "Profile \u2192 **Member Since** (next to our server icon)", "Always write it down"],
            ["Do they have a profile picture?", "Their profile picture", "They have the plain default picture"],
            ["Have they applied before?", "Search the Application Log for their name or ID", "They were turned down before"],
        ],
        widths=[5, 7, 5.5],
    )
    doc.callout("stop", "If they were **turned down before**, stop here. Do not take a new application. "
                        "Pass it to [[who decides reconsiderations]].")
    doc.callout("tip", "A new account or a missing picture is not a reason to say no on its own. "
                       "It just means look a little more carefully.")
    doc.para("To copy their ID for the log: right-click their name \u2192 **Copy User ID**.")

    doc.h2("Step 4: Ask the application questions")
    doc.steps([
        ("Send them the questions in Appendix 2, message B. Copy them exactly.",
         ["Using the same questions as the bot keeps every application the same."]),
        ("Check their answers for branch and status.",
         ["**Branch** must be one of: Army, Navy, Marines, Air Force, Coast Guard, Space Force, or Family.",
          "**Status** must be one of: Current, Former, or DEP/Future Warrior.",
          "If either is unclear, ask them to choose one."]),
        ("Check the person who invited them.",
         ["Search the member list for the name they gave.",
          "In the log, write \u201cfound\u201d, \u201cnot found\u201d or \u201cnone\u201d."]),
        ("Copy all their answers into the Application Log.", []),
    ])

    doc.h2("Step 5: Check their proof of service (ID check)")
    doc.para("Do this step [[for every applicant / only when staff ask for it]].", italic=True)

    doc.h3("5a. Create a private channel for them")
    doc.steps([
        ("In the channel list, find the [[ticket category]] heading and click the + next to it.", []),
        ("Choose Text, and name the channel ticket- followed by their username.",
         ["Use their **username**, not their nickname. Example: **ticket-alexsmith**"]),
        ("Turn on Private Channel, then click Next.", []),
        ("Add the applicant and the Staff role, then click Create Channel.", []),
        ("Make sure the applicant can post pictures.",
         ["Right-click the new channel \u2192 **Edit Channel** \u2192 **Permissions**.",
          "Click the applicant\u2019s name and make sure **Attach Files** has a green tick.",
          "Click **Save Changes**."]),
    ])

    doc.h3("5b. Ask for their proof")
    doc.steps([
        ("Paste one of the greeting messages from Appendix 3 into the channel.",
         ["Replace {user} with an @mention of the applicant (type @ then start typing their name)."]),
        ("Attach the example picture so they know what to send.",
         ["Example picture: [[where the example picture is saved]]"]),
        ("When their photo arrives, check that the note on top shows all three of:",
         ["their Discord username",
          "today\u2019s date",
          "their service branch, which should match their application"]),
    ])
    doc.callout("important", [
        "Do **not** download, screenshot or forward their photo.",
        "We promise applicants that the photo will be deleted. Deleting the channel in Step 8 does this.",
    ])

    doc.h2("Step 6: Approve")
    doc.para("Only approve once Steps 3 to 5 are done.")
    doc.steps([
        ("Right-click the member\u2019s name \u2192 Roles, then tick their branch role.",
         ["Army, Navy, Marines, Air Force, Coast Guard, Space Force, or Family.",
          "Their status (Current / Former / DEP) does **not** get a role."]),
        ("In the same menu, tick Verified.", []),
        ("In the same menu, untick Pending Application, if they have it.", []),
        ("Right-click the member\u2019s name \u2192 Change Nickname.",
         ["Type their name and pronouns like this: **Alex (she/her)**",
          "Nicknames can be at most 32 characters. If it is too long, shorten the pronouns, or use just the name."]),
        ("Send them the approval message.", ["Appendix 4, message A."]),
        ("Post the welcome message in [[welcome channel]].", ["Appendix 4, message C."]),
        ("Go to Step 7 to record it.", []),
    ])

    doc.h2("Step 6 (instead): Deny")
    doc.steps([
        ("Right-click the member\u2019s name \u2192 Roles, and untick Pending Application, if they have it.",
         ["Do not give them any other roles."]),
        ("Send them the denial message.",
         ["Appendix 4, message B.",
          "**The reason you write is sent to the applicant.** Write it so they can read it."]),
        ("[[What happens next to members who are turned down]]", []),
        ("Go to Step 7 to record it.",
         ["Fill in **every** column. The log is our only record that they were turned down."]),
    ])

    doc.h2("Step 7: Record the decision")
    doc.steps([
        ("Post a line in [[ticket log channel]]:",
         ["\u201cApplication **approved** for @member by YOUR NAME. Reason: \u2026\u201d",
          "or \u201cApplication **denied** for @member by YOUR NAME. Reason: \u2026\u201d"]),
        ("Finish their row in the Application Log.",
         ["Write **yes** in the \u201chandled by hand\u201d column."]),
    ])

    doc.h2("Step 8: Close the ID-check channel")
    doc.steps([
        ("Copy the written conversation, not the photo, into [[ticket log channel]].",
         ["Start it with: \u201cTicket closed by @you. Reason: \u2026\u201d"]),
        ("Right-click the ticket channel \u2192 Delete Channel \u2192 confirm.",
         ["This also deletes their ID photo, as we promised."]),
    ])

    doc.h2("Unusual situations")
    doc.table(
        ["If\u2026", "Then\u2026"],
        [
            ["The applicant leaves the server partway through", "Delete their ticket channel. In the log, write \u201cclosed: left server\u201d."],
            ["They were turned down before", "Stop. Pass it to [[who decides reconsiderations]]."],
            ["They are a family member", "Their branch is **Family**. Proof needed: [[what proof family members give]]."],
            ["They will not use direct messages or a ticket channel", "Politely explain that applications are only taken privately, and offer the ticket channel again."],
            ["You know the applicant personally", "[[Hand it to another staff member? Confirm policy]]"],
        ],
        widths=[7, 10.5],
    )

    # ---- Part C
    doc.page_break()
    doc.h1("Part C: When the bot comes back")
    doc.steps([
        ("Check the bot is really working.",
         ["Type **/help**. A list should appear.",
          "Ask someone without an application to press **Apply**. A form should arrive in their direct messages."]),
        ("If the bot was moved or rebuilt, put the Apply button back.",
         ["Type **/app_repost** in the apply channel, then delete the old button message."]),
        ("Finish anyone you already started by hand.",
         ["Do **not** ask them to start again with the bot.",
          "Everyone new from now on uses the bot."]),
        ("Find people who joined while the bot was down.",
         ["Type **/app_gaps** and set **since** to the date the outage started.",
          "Send each person Appendix 2, message C."]),
        ("Take down the outage notice and post the \u201cwe\u2019re back\u201d message.",
         ["Unpin the old notice. Post Appendix 1, message C."]),
        ("Write the date and time the outage ended in the Application Log.", []),
    ])
    doc.callout("important", [
        "The bot does not know about anyone you handled by hand.",
        "Someone you **turned down** by hand could press Apply and send a new application, and the bot will accept it.",
        "**Before approving anyone, always check the Application Log.**",
    ])

    # ---- Appendices
    doc.page_break()
    doc.h1("Appendix 1: Announcements")
    doc.h3("A. Outage notice (pin in [[landing channel]])")
    doc.callout("copy", "Our onboarding bot is temporarily offline. If you\u2019re here to join, please post in "
                        "[[intake channel]] (or message a member of Staff) and someone will walk you through "
                        "the application by hand. Sorry for the delay!")
    doc.h3("B. Staff notice")
    doc.callout("copy", "Rentron is down. Onboarding is in MANUAL MODE as of [[time]]. Follow SOP-01 Part B. "
                        "Person watching for applicants this shift: [[name]]. Record everything in the Application Log.")
    doc.h3("C. Bot is back")
    doc.callout("copy", "Our onboarding bot is back! New members: press Apply in [[apply channel]]. If you "
                        "started applying with staff during the outage, we\u2019ll finish your application with you directly.")

    doc.h1("Appendix 2: Messages to applicants")
    doc.h3("A. First reply")
    doc.callout("copy", "Hi! Thanks for wanting to join TMH. Our bot is offline right now, so I\u2019ll take your "
                        "application by hand. I\u2019ll send you a few questions. It only takes a couple of minutes.")
    doc.h3("B. Application questions (send exactly as written)")
    doc.callout("copy", [
        "Let\u2019s begin your application. Your answers are reviewed by staff.",
        "1. What is your preferred first name?",
        "2. What are your pronouns?",
        "3. Where did you hear about us?",
        "4. Please provide the Discord username of the user who invited you. (Type NONE if nobody invited you.)",
        "5. TMH is a community by and for transgender service members, veterans, and their families. "
        "What is your connection to that community?",
        "6. What is your branch? (Army, Navy, Marines, Air Force, Coast Guard, Space Force, or Family)",
        "7. What is your status? (Current, Former, or DEP/Future Warrior)",
    ])
    doc.h3("C. Follow-up for people who joined during the outage")
    doc.callout("copy", "Hi! Looks like you joined while our onboarding bot was down. It\u2019s back now. "
                        "To apply, press Apply in [[apply channel]] and follow the steps in your direct messages. "
                        "Let us know if you get stuck!")

    doc.h1("Appendix 3: ID-check greetings")
    doc.para("Pick any one. Replace {user} with an @mention of the applicant.")
    for g in [
        "{user}, thanks for applying! Just to get your application rolling, may I please have you post a photo of your "
        "military ID or Veterans Card/DD-214 with a note over it showing your Discord username, today\u2019s date, and your "
        "service branch like the example below. Cover everything else please and a staff member will assist you shortly! "
        "Hope to see you around",
        "Welcome {user}! Before we can approve you we just need to verify you to keep our community safe. Please may I ask "
        "you to post a photo of your military ID or Veterans Card/DD-214 with a note on top showing your Discord username, "
        "today\u2019s date, and your service branch, like the example below. You can cover PII and this image will be deleted "
        "after your application is done. A staff member will be with you shortly.",
        "Thanks for applying, {user}! One step left: Please may I ask you to post a photo of your military ID or Veterans "
        "Card/DD-214 with a note on top showing your Discord username, today\u2019s date, and your service branch, like the "
        "example below. You can cover PII and this image will be deleted after your application is done.",
    ]:
        doc.callout("copy", g)

    doc.h1("Appendix 4: Decision messages")
    doc.h3("A. Approved (direct message)")
    doc.callout("copy", ["Your application has been approved.", "Reason: [[your reason]]"])
    doc.h3("B. Denied (direct message)")
    doc.callout("copy", ["Your application has been denied.", "Reason: [[your reason]]"])
    doc.h3("C. Welcome post (in [[welcome channel]])")
    doc.callout("copy", "Please welcome @member!   [[Replace with the agreed welcome message]]")

    doc.h1("Appendix 5: Application Log columns")
    doc.para("Keep the log private to staff. Never write down ID numbers or anything from the ID photo.")
    doc.table(
        ["Column", "What to write"],
        [
            ["User ID", "Right-click their name \u2192 Copy User ID"],
            ["Username", "Their Discord username"],
            ["Joined server", "Date from their profile"],
            ["Account created", "Date from their profile"],
            ["Warning signs", "New account, default picture, inviter not found"],
            ["Answers", "Name, pronouns, where they heard about us, who invited them, connection, branch, status"],
            ["ID checked", "Yes / No / Not needed"],
            ["Decision", "Approved / Denied / Closed: left server"],
            ["Reason", "Exactly what was sent to the applicant"],
            ["Decided by", "Your name"],
            ["Date and time", "When the decision was made"],
            ["Handled by hand", "Yes, if done during an outage"],
            ["Notes", "Anything else useful"],
        ],
        widths=[4.5, 13],
    )

    # ---- Quick card
    doc.page_break()
    doc.h1("Quick checklist (print this page)")
    doc.h3("Once per outage")
    doc.checklist([
        "Outage notice posted and pinned",
        "Staff told, and outage start time written in the log",
    ])
    doc.h3("For each applicant")
    doc.checklist([
        "Replied and moved the conversation somewhere private",
        "Checked: account age, profile picture, applied before? (Stop if turned down before)",
        "Sent the 7 questions, and copied the answers into the log",
        "Checked who invited them",
        "ID check: private ticket channel made, greeting and example sent, note shows username + today\u2019s date + branch",
    ])
    doc.h3("Approve")
    doc.checklist([
        "Added branch role and Verified",
        "Removed Pending Application",
        "Nickname set to Name (pronouns)",
        "Approval message sent, and welcome posted",
    ])
    doc.h3("Deny")
    doc.checklist([
        "Removed Pending Application",
        "Denial message sent (remember: they see the reason)",
    ])
    doc.h3("Finish")
    doc.checklist([
        "Decision line posted in the ticket log channel",
        "Application Log row completed",
        "Conversation text (not the photo) copied to the ticket log, and channel deleted",
    ])

    # ---- reviewer page
    doc.page_break()
    doc.h1("For reviewers: items to confirm before publishing")
    doc.para("Remove this page once everything is settled.", italic=True, color=GREY)
    doc.h3("Decisions for staff")
    doc.checklist([
        "Where applicants go when the bot is down: a public intake channel (recommended), or messaging Staff directly",
        "Is the ID check needed for every applicant, or only when staff ask?",
        "What proof do family members give?",
        "What happens to members who are turned down? (The bot does not remove them from the server.)",
        "Who can agree to reconsider someone who was turned down?",
        "Should staff hand off applicants they know personally?",
        "New welcome message text. The old one was lost with the previous bot host.",
        "How shifts for watching new applicants are arranged",
        "Should \u201ccheck the Application Log before approving\u201d be a permanent rule? (Recommended)",
    ])
    doc.h3("Facts to check in the server")
    doc.checklist([
        "Exact names of: Verified, Pending Application, and the seven branch roles",
        "What gives new members the Pending Application role (the bot only removes it)",
        "Names of the landing, intake, apply, welcome, staff and ticket log channels, and the ticket category",
        "Staff can type, and applicants can attach files, in the ticket category",
        "Where the example ID picture is stored for staff",
        "Application Log spreadsheet created and shared with staff only",
        "Bot maintainer and senior staff contacts",
    ])
    doc.save("SOP-01 - Letting New Members In.docx")


if __name__ == "__main__":
    build_overview()
    build_sop01()
