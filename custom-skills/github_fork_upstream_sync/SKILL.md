# GitHub Fork Upstream Sync

## Classify the fork before syncing

- Read memory first for each fork. Note whether it carries local commits or local config, whether an upstream sync workflow already runs on a schedule, and what deploys from its default branch.

- Compare the fork default branch with upstream before acting. Record how far ahead and behind it is and which upstream commits it has not taken yet, since ahead alone does not mean upstream has nothing new.

- Treat a scheduled sync workflow as the primary route and your own check as the backstop. Look for what automation cannot finish, such as a merge conflict, a blocked sync, a breaking upstream announcement waiting for confirmation, or a failed build or deploy.

- Stay silent when nothing is new and the deployed site is healthy, unless the user asked for a report either way. One blocked project does not block checking the others.

## Sync a fork with no local commits fast forward only

- Use GitHub Sync fork or the repository upstream sync workflow for a fork that should mirror upstream. The result is a fast forward with ahead and behind both at zero.

- Never sync upstream into such a fork by opening and merging a pull request. Each pull request merge adds a merge commit, and on 2026-12-24 five of them had piled up on one fork and needed a user-approved reset to clear, after that morning's check had used a pull request merge again.

- Verify the branch position after syncing instead of trusting the sync action alone. Ahead or behind above zero means the sync is not finished or the fork has local work you missed.

## Merge a fork that carries local commits

- Merge upstream into the fork default branch when the fork holds local commits, and preserve every local change through the merge. Never reset, force push or discard those commits to make the sync easy, and only with the user's explicit approval for that repository at that time.

- Check the local config files the project depends on after merging and before pushing, and confirm their key settings still hold the local values. A clean merge can still carry an upstream default over a local setting.

- Keep existing secret bindings as they are. A sync never regenerates or rotates a secret, and secret values stay out of chat, commits and reports.

- Stop on a conflict and report the exact files in conflict with a workable alternative. Do not resolve a conflict by dropping the local side, and do not push a half merged branch.

- Let the sync workflow validate before it pushes when one exists, such as checking key config and passing a build first. A workflow that stops on conflict without pushing is working as designed, not a failure to override.

## Recover when the usual route cannot finish

- Fall back to the GitHub website through `browser.browse` when the GitHub connector refuses a merge or sync operation. A connector merge returned 403 on 2026-12-23 and the same operation succeeded in the browser.

- Carry the exact repository, branch and operation into the browser task, and keep the same method the fork class calls for. The browser fallback changes the route, never the choice between fast forward and merge.

- Do not claim a sync from a created pull request, an accepted action or a started workflow. Claim it from the branch position and the deploy result you read back.

- Read the failed run log when a scheduled sync workflow stops while pushing upstream changes under `.github/workflows/`. Its token may lack the workflows permission, as inferred on 2026-12-28 when such a run failed at that step and left the fork unchanged and behind, so rerunning the same workflow will fail the same way while those commits are pending.

- Clear that specific block with a manual Sync fork in the browser for a fork with no local commits, keeping the fast forward method, then verify ahead and behind are both zero and the deploy succeeded. A fork with local commits keeps the merge method instead. If the log shows a different cause, follow that cause instead of assuming the permission one.

## Verify the deploy and report

- Wait for the automatic deploy that follows the push, then check the live site or health endpoint the project actually serves. A merged branch with a failed deploy is not an update delivered.

- Confirm the deployment settings, bindings and domains are unchanged when the task was only to sync. Syncing a fork is not permission to reconfigure its hosting.

- Report briefly in the user's language and to the destination memory names. Say which project updated, how many upstream commits came in, the sync and deploy result, and the live verification.

- After an approved reset or force push cleanup, verify ahead and behind, delete any temporary branch the cleanup created, and check the live site again.

## Available connectors

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) for reading repositories, branches and pull requests and for merge operations the connector supports.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [GitHub](https://github.com/) for the Sync fork control and branch position when the connector lacks the operation or refuses it. Carry the exact repository and branch into `browser.browse`.

## Alternatives for better results

- Add a scheduled upstream sync workflow in the repository when the user wants updates without an agent run, with conflict stopping the push and key config plus build checks before any push on a fork that carries local commits.
