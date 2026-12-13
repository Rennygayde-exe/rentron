## Summary

<!-- What changed and why. -->

## Checklist

- [ ] `CHANGELOG.md` has an entry for user-visible or operational changes (dated release heading or `## [Unreleased]`)
- [ ] Docs updated where behavior, commands, configuration or operations changed (`README.md`, `docs/deployment.md`, staff guides)
- [ ] New or changed environment variables added to `.env_sample` and `deploy/dev.env.sample`, and host `.env` changes noted below
- [ ] Tests added or updated; `python -m unittest discover -s tests -v` passes
- [ ] Promotion path respected: `local` → `dev` → `main`

## Deployment notes

<!-- Host configuration, role/permission changes, or manual steps needed before or after deploy. Write "None" if none. -->

## Verification

<!-- How this was tested, and what to check in tmh_dev after it deploys. -->
