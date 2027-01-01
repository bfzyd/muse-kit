---
name: cueshot-review-room-starter
description: "Review an AI video or keyframes with a lightweight director-style checklist and decide usable, repair or regenerate. Use when the user asks to 审片, 看这个视频行不行, 检查关键帧, 这条要不要重做 or review a generated clip. Not for planning shots, which is cueshot-shot-designer-starter, and not for writing initial generation/shot prompts (only a repair prompt after review)."
version: 0.1.0
license: MIT
---

# CueShot Review Room Starter

Review an AI video result using visible evidence. This free Starter helps decide whether a clip is usable, needs simple repair, or should be regenerated.

## Use when

- The user has one AI video, keyframes, or screenshots.
- The user asks “can this publish?”, “why does it feel fake?”, or “how do I fix it?”.
- The user needs a basic Ship / Post-fix / Regenerate / Reject decision.

## Workflow

1. Identify the goal if provided; otherwise assume general pre-publish QC.
2. Check visible evidence only. Do not invent hidden metadata or exact camera settings.
3. Review five modules:
   - character / identity
   - motion / physics
   - scene / continuity
   - cinematography / readability
   - AI artifacts / text / logos / deformation
4. Decide:
   - `Ship` — usable as-is.
   - `Post-fix` — minor edit or masking can solve it.
   - `Regenerate segment` — a local section needs redo.
   - `Reject` — core idea or identity fails.
   - `Insufficient evidence` — not enough readable material.
5. Write a concise repair prompt when a repair is possible.

## Output format

```markdown
## Decision
Ship | Post-fix | Regenerate segment | Reject | Insufficient evidence

## Visible evidence
- ...

## Issues
| Severity | Observation | Impact | Fix |
| --- | --- | --- | --- |

## Repair prompt
...

## Re-check after repair
- ...
```

## Compliance

This skill does not provide copyright clearance, platform approval, or legal advice. It reviews visible AI video quality and gives creative repair guidance.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
