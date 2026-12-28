# Secret Config Edit Cleanup

## Keep scratch copies out of the workspace

- Treat every copy of a config that carries subscription links or node credentials as a secret copy, including fetched current versions, edited drafts, final versions, worker scripts with the config embedded, and timestamped `.bak` files.

- Put transient working copies under `/tmp` instead of the workspace. The workspace backup packs the workspace tree and scans it for plaintext secrets, so a scratch copy left there blocks the next scheduled backup, as three leftover work copies did on 2026-12-21.

- Ask before the edit whether a rollback copy is worth keeping when the config is hard to reconstruct. Keep at most one, with 600 permissions, name its path in the report, and decide its backup handling in the same turn instead of letting the backup discover it later.

- Check the backup state lists before creating any lasting copy. Read `secret_allow_paths` and `secret_exclude_paths` in `~/workspace/backup/state.json` by path name only, and do not print file contents to inspect them.

## Edit and verify without spreading the secret

- Compare versions by byte count, hash and redacted diff lines. Report which lines changed by key or group name, never by credential value or full subscription link.

- Verify the deployed result by fetching it back and comparing bytes or hash against the final local copy, plus the expected status codes on the serving paths. A successful deploy response alone does not prove the served config is the new one.

- Change only the items the user confirmed for that edit. Removing a node means removing its definition and every group reference to it, and leaving the same node in a different config untouched when the user scoped the change to one config.

## Clean up in the same turn

- Delete your own scratch copies once the deployed config is verified, including the fetched current copy, drafts, final copy and any generated worker script that embeds the config. List the removed paths in the report.

- Sweep the working directory you used before finishing, since each leftover copy also widens where the secret sits.

- Do not run the backup packager as a cleanliness check. It refreshes mail and writes a zip, so check your own scratch paths and the state lists instead.

## Resolve a backup secret gate hit

- Stop at the gate and report paths only, with no secret values. Do not auto allow a new hit, and do not skip ahead to upload or retention cleanup.

- Classify each flagged path before offering choices. A scratch duplicate of a config that lives elsewhere needs deletion, a canonical in-use file needs the user to choose packing it into the private backup or excluding it and accepting the restore gap, and a stale backup copy needs the user to approve trashing it.

- Offer deleting scratch copies as the first option when that is what the hits are. On 2026-12-21 the failure report offered only allow or exclude for three scratch copies, which would have kept duplicates and added list entries that rot on the next edit.

- Keep the allow and exclude lists for lasting files only. Adding a scratch path to either list hides the copy instead of removing it.

- Retry the backup only after the user picks how each lasting hit is handled, then verify the uploaded size and sharing state before reporting success.

## Handle a secret the scanner missed

- Treat a plaintext secret found in a verbatim transcript, log or exported chat as a scanner false negative, not as a clean file. On 2026-12-28 a push secret sat in a connection transcript under a Chinese label the scan patterns did not match, so the weekly backup packed and uploaded it before anyone noticed.

- Check where that backup already went and whether it is shared, and report paths and sharing state only. Deleting the local copy does not undo an uploaded one, so the remedy is rotating the secret, not just removing the file.

- Extend the scan pattern to the label language and format that slipped through, then dry scan the whole tree and confirm it hits the known file without a flood of false positives before trusting it. Report hit paths and counts only.

- Coordinate rotation across every holder before switching any of them, and verify each holder still works after the switch. Ask each holder only whether it has rotated and whether its function still verifies, never for the old or new value.

- Add the transcript to the allow list only after rotation is confirmed and the old value is dead, if that is what the user chose. Until then a gate hit on that file blocking the next backup is the scanner working, so do not allow list early just to unblock the schedule, and tell the user the block is expected.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Use the Muse auto approve mihomo skill when the config being edited belongs to the auto approve proxy rather than a config the user serves to their own devices.
