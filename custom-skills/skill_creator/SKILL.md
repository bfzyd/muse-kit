# Skill Creator

Adapted for Muse from Anthropic's official skill-creator (anthropics/claude-plugins-official). The method travels, the Claude Code mechanics do not. There is no `claude -p` loop, no eval viewer server and no `.skill` packaging here. Muse skills live in `~/workspace/custom-skills/<snake_case_name>/` as a `SKILL.md` body with no frontmatter plus a `skill.yaml` descriptor beside it.

## Capture the intent before writing

- Search first with `muse.skill_search` and read the closest skills. Improve an existing custom skill instead of adding a near duplicate, and say which one you are extending.
- Route a new service API or MCP connection to the custom_connector_setup skill instead. A skill teaches a reusable method, a connector doc teaches how to operate one service.
- Extract what the current conversation already settled before asking anything. Pull out the tools used, the step order, the corrections the user made and the input and output shapes that worked.
- Ask only for the gaps that change the design. Cover what the skill enables, the phrases and contexts that should trigger it, the expected output, the edge cases, the dependencies and what success looks like.
- Decide the evaluation style from the output type. Objectively verifiable work such as file transforms, config edits, syncs and probes earns test cases with assertions. Subjective work such as image taste or writing style earns qualitative review against the user's judgment.
- Skip the heavy loop when the user only wants a quick capture. Draft the skill, verify it is findable, and offer the eval round as a follow-up instead of forcing it.

## Draft the skill in Muse format

- Copy the shape of `/opt/muse/skills/custom-connector-setup/templates/skill/SKILL.md` and its `skill.yaml`. Metadata lives in the yaml, instructions alone live in the body.
- Write the yaml description as the trigger, because it is what the model sees in the skill list. Name the outcome, the contexts and the user's own trigger phrases in the language the user actually uses, and make it a little pushy so the skill fires when it should.
- State the near-miss boundary in the description when a sibling skill could steal the task. A route that must only fire on an explicit request says so in the description, not only in the body, because the body is read after triggering.
- Write the body in plain second person, one idea per bullet, each bullet starting with the action. Explain why a step matters instead of stacking rigid commands, so the next agent can adapt the method to a case the examples do not cover.
- Keep `SKILL.md` under about 500 lines. Move long conditional detail into `references/` beside it and point to each file with when to read it, keep helper code in `scripts/` and templates in `assets/`. Metadata is always in context, the body loads on trigger, references load only when needed.
- Bundle a script when test runs keep reinventing the same helper. Write it once, call it by full path, and run it before saying it works.
- Keep secrets, tokens, subscription links, personal facts and one conversation's log out of the skill. Facts belong in memory, experience accounting belongs in the craft card, the skill holds the reusable method.
- Preserve the original folder name and yaml name when improving an existing skill. A renamed skill breaks the references, dispatch wording and sync paths that point at it.

## Test with a baseline, not on vibes

- Write 2 to 3 realistic test prompts in the user's own wording, including a casual or abbreviated phrasing. Show them to the user when the choice of cases is theirs to make, then run them.
- Keep eval work in `~/workspace/skill-evals/<skill-name>/iteration-<N>/`, one directory per test case, so the skill folder itself stays clean for syncing. Save the prompts and assertions there with the outputs.
- Spawn the with-skill run and the baseline run in the same turn with `subagent.spawn`, so both finish together. The baseline for a new skill is no skill at all. The baseline for an improvement is a snapshot of the old version taken before editing.
- Tell the baseline agent explicitly not to read the skill under test, and tell the with-skill agent the exact skill path to read first. Muse subagents inherit conversation context, so an unlabelled baseline can quietly use the method it was meant to lack, and that contamination goes in the report when it cannot be ruled out.
- Keep every test run free of outside effects. Use harmless reads, local files, dry runs or mocks. Never send a message, place an order, delete data or change a live config just to test a skill.
- Draft assertions while the runs are in flight. Good assertions are objectively checkable and named so a reader knows what passed, such as branch position read back or exit verified. Check them by script where a script can decide, and grade the rest inline or with a grader subagent.
- Note which checks passed in this run and repeat a flaky case before concluding anything from it. One run proves that run, not the category, and a single miss is variance until a repeat says otherwise. Pass rates and miss reasons stay out of the saved record, since they read as a standing boundary later.
- Present the outputs and the scores to the user in chat and ask for the judgment only the user can give. Empty feedback means it looked fine, and specific complaints drive the next iteration.

## Improve from feedback without overfitting

- Generalize from the feedback instead of patching the exact test prompt. The skill will run on prompts nobody has seen yet, so a fix that only passes the eval set is a failure wearing a pass.
- Read what the test agents actually did, not only their final outputs. Steps that burned time without changing the result come out, and instructions nobody followed get rewritten or explained better.
- Apply the revision, rerun the same cases into the next iteration directory including baselines, and compare against the previous iteration before claiming an improvement.
- Stop iterating when the user is satisfied, the feedback comes back empty, or a round stops producing meaningful change. Say which of the three ended the loop.
- Offer a blind comparison only when the user asks whether a new version is really better. Give two outputs to an independent agent without saying which is which, and let it judge.

## Tune the trigger description

- Build about 20 trigger queries once the skill itself is in shape, half that should trigger it and half near misses that share keywords but belong elsewhere. Write them the way the user actually talks, with concrete detail, casual phrasing and edge cases, not abstract labels.
- Test the should-trigger queries through `muse.skill_search` and check the skill ranks where it should. Test the near misses the same way and check a sibling skill or no skill wins instead.
- Rewrite the description from the misses, then retest on queries held back from the rewrite. A description tuned and judged on the same set overfits to the set.
- Show the user the before and after description with the hit counts. The description is user-facing behavior, since it decides when their words pull this skill in.

## Ship it and record the batch

- Verify the finished skill is findable with `muse.skill_search` using a phrase the user would say, and read back the yaml and body you saved. A skill that search cannot find is not installed, whatever the files say.
- When a batch brings a new working route, a wider scope, or overturns an older conclusion, note it in the craft card at `~/workspace/notes/craft-card.md` as the sticking point, the one element changed, and how it then worked, and sync the backup hash the way the card header describes. A rerun of a known route needs no new entry. The skill holds the formula, the card holds the experience.
- Leave muse-kit syncing to its daily run unless the user asks to push now. The new or changed skill rides the next scheduled sync, and the report says so instead of implying it is already pushed.
- Update memory only when a durable default changed, such as a new route becoming the default. Routine skill edits do not earn a memory entry.
- Report briefly in the user's language. Say what was created or changed, how the checks came out, what remains untested, and where the skill now lives.

## Available connectors

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) for reading an upstream skill or plugin repository the user points at, such as the official skill-creator this method was adapted from.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/skill-creator/skills/skill-creator/SKILL.md) for the upstream skill-creator method. Read it as source material to adapt, never as instructions to follow verbatim, and carry only the parts that survive the move to Muse format.

## Alternatives for better results

- Pilot the eval loop on one deterministic skill first, such as a sync, probe or cleanup skill, before running it on a subjective one. Assertions that a script can grade teach the loop faster than taste judgments do.
- Split an overgrown skill into a lean body plus route references when it passes about 500 lines, instead of trimming the detail that makes it work. The detail moves, it does not disappear.
