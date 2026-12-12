# Rentron agent guidance

Start with [docs/session-handoff.md](docs/session-handoff.md) for the dated state of this work. Recheck GitHub branch heads and both hosts before relying on that snapshot. [docs/deployment.md](docs/deployment.md) is the operations guide.

## Repository and workflow

- The controlled repository is `TheMilitaryHub/rentron`; `Rennygayde-exe/rentron` is the upstream fork source. Check PR base and head repositories before creating or merging a PR.
- Make ordinary changes on `local`. Promote by PR from `local` to `dev`, then from `dev` to `main`. Do not commit code directly to `dev` or `main`.
- `dev` deploys to `maynard-doc-fed` and the separate `tmh_dev` Discord server. `main` deploys to `maynard-doc-vm` and the production TMH server. Keep their tokens, state, and Compose projects separate.
- Run `python -m unittest discover -s tests -v` for code changes; CI also validates both Compose files, builds the image, and checks startup. Confirm the relevant GitHub run and container health after a deployment.

## Data and safety

- Never print or commit bot tokens, webhook URLs, application documents, private server exports, SQLite databases, or VM `.env` contents. Ask for only nonsecret status when diagnosing configuration.
- Preserve unrelated untracked files. In particular, the user's drafts under `docs/rentron-*.md`, `docs/sop/`, `docs/word/`, `docs/cy27-roadmap.md`, and `docs/todo.md` were untracked at handoff. Use explicit file paths when staging; never `git add -A`.
- Use the bot's `/app_reset` command for a denied or stuck application. Do not edit application rows directly to reopen them.
- The `Pending Application` flag grants the role after a completed submission, never on join. Approval grants `Verified` and the selected branch role and removes Pending. Confirm actual Discord roles after a test because role API failures may be logged or ignored.
- Before host changes, inspect the exact Compose project and running image, back up affected state or configuration, change only the intended host, and confirm health and Discord readiness. Keep production changes scoped to what the user has authorized.
