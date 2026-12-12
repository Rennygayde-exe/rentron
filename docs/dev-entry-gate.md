# tmh_dev newcomer gate

After the production snapshot was mirrored, a zero-role test member could see Discord's original dev `#general` and `General` voice channels. The bot's join handler only sends a captcha DM; it does not assign `Pending Application` or otherwise change channel access. The copied `@everyone` role has View Channel and Send Messages, so those original channels were exposed. Discord's computed permission API also showed `#check-in` and three TTRPG voice rooms visible to the zero-role member. `#start-here` had no Apply button.

The dev-only gate now denies `@everyone` View Channel in those six channels. `#general` and `General` allow the `Verified` role after approval. The TTRPG rooms allow Verified to see them while retaining the source Connect deny; `#check-in` retains its source Verified deny. `#start-here` remains visible but read-only to `@everyone`, and contains Rennybot_Dev's Apply button. The source snapshot mirror gates every source-public channel on future runs, preserving source visibility for Verified unless the source explicitly denies it. The original dev-only channel restrictions are managed by `deploy/secure_dev_entry.py`.

Run the gate after the snapshot mirror; it requires `#check-in` and the TTRPG rooms to exist. Dry-run is the default; `--apply` saves a private backup and verifies the result. The tool refuses any target other than tmh_dev and Rentron Dev.

```bash
sudo docker cp /srv/rentron-dev/tools/secure_dev_entry.py rentron-dev-rentron-1:/tmp/secure_dev_entry.py
sudo docker exec -u 0 -e PYTHONPATH=/app rentron-dev-rentron-1 python /tmp/secure_dev_entry.py --output-dir /state/entry
sudo docker exec -u 0 -e PYTHONPATH=/app rentron-dev-rentron-1 python /tmp/secure_dev_entry.py --output-dir /state/entry --apply
```

The private backup and reports are under `/srv/rentron-dev/state/entry`; keep them out of GitHub. On 2026-12-09, the apply postcheck was clean. Discord's computed permissions for the zero-role test member showed only `#start-here` visible across all 122 non-category channels. A human test should refresh the dev client, complete the captcha DM, click Apply in `#start-here`, and confirm the form opens. Approval should then grant `Verified` and open the intended channels.

`Pending Application` is **not** automatically assigned on join by the current bot code. The gate relies on channel permissions and `Verified`, not that role.

When `ASSIGN_PENDING_ROLE_ON_SUBMISSION=1` is set in a host's private `.env`, a completed application submission grants `Pending Application` after the staff review card and database record are saved. The sample configuration defaults to `0`; both live hosts had the flag set to `1` on December 10, 2026. It applies to future submissions, not joins or earlier submissions. In dev, the role reveals `#pending-applications` and `#check-in` under the mirrored channel permissions. Staff can mention the role; approval or denial removes it. If Discord rejects the grant, the application remains submitted and the staff review channel receives a warning. A prior denial blocks another application until staff run `/app_reset` for that member.
