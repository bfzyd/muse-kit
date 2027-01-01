---
name: "muse-video-prompt-skill"
description: "Built-in Muse video generation workflow: six-part prompt templates, generation, multi-segment stitching and frame verification. Use when the user asks for 内置视频生成, 内置视频提示词, 用内置生成视频, 内置拼长片 or 生成后抽帧自查. Third-party model prompts (Seedance/Kling/Veo) belong to muse-video compilation, standalone review to cueshot-review-room-starter. Not for video 策划, 脚本 or 分镜 planning, which is muse-video."
---

# Muse Video Studio — 内置视频实战工作流

## Purpose
Muse 内置视频（Muse Video）从提示词到成片的完整闭环：写提示词、生成、长片分段拼接、抽帧验证。不做锁脸承诺；需要锁脸的线走 Seedance 第三方。

## Workflow
1. **镜头设计**（可选上游）：复杂镜头先用 `cueshot-shot-designer-starter`（本地已装，cinematic-shot-design 的公开入门版）做镜头规划，其输出作为本流程的提示词素材。简单需求跳过。
2. **写提示词**：按 `references/prompt-template.md` 六段式模板写；cinematic-shot-design 的输出按模板字段归位。用户定稿后原样传入 `media.generate_video`，不擅自改写、扩写。对白规范见 `references/dialogue.md`（本地适配：未指定时自然普通话，不预设口音）。
3. **生成**：纯文本优先；要用参考图时，先确认文件存在且文件名为 ASCII（中文文件名上传会被上游 400 拒绝）。能力边界见 `references/model-notes.md`。
4. **长片（>10 秒）**：按节拍拆成多段，每段一个独立提示词；后一段用前一段的 `resume_from_snapshot_id` 接续，保证人物场景连贯；最后 ffmpeg 拼接。见 `references/stitch-workflow.md`。
5. **验证**：每段用 `bin/extract_frames.py` 抽帧自查（脚本只调本地 ffprobe/ffmpeg，不联网、不读凭据；不想跑脚本时照模板手工抽帧即可）；正式审片用 `cueshot-review-room-starter`（本地已装，ai-director-video-review 的公开入门版）按抽帧证据逐项核对。音频、口型、动态连贯性我看不见听不见，必须明说、交用户终验。
6. **沉淀**：每个实验写一张案例卡进 `references/cases/`（提示词要点、结果、偏差、教训）。

## 相关 Skills
- 上游（生成前）：本地已装 `cueshot-shot-designer-starter`（`cinematic-shot-design` 的公开入门版） —— 电影镜头设计与导演风格匹配，输出可执行 prompt。
- 下游（生成后）：本地已装 `cueshot-review-room-starter`（`ai-director-video-review` 的公开入门版） —— AI 导演审片：技术完整性、连续性、生成痕迹检查，输出发布结论与返修方案。
- 链路见 `references/integration.md`。

## Output Contract
- 成片视频文件（`workspace/prompt-experiments/<日期>/`）；长片额外交付拼接版，保留分段文件。
- 抽帧自查结论：哪些吃进了提示词、哪些偏了、偏差原因推测。
- 明确列出需用户终验的项（音频、口型、动态细节），不含糊。

## Operating Rules
1. 所有回复用简体中文。
2. 提示词以用户定稿为准；我写的版本先给用户看，确认后再跑。
3. 不承诺人物锁脸、不保证参考图一定像——这是模型能力边界（见 `references/consistency.md`），动手前先说。
4. 单条 10 秒是硬上限；用户要更长，主动给分段拼接方案，不只丢一条 10 秒。
5. 参考图只传 ASCII 文件名；`/tmp` 是临时的，传图前先确认文件存在。
6. 每次生成后必须抽帧看过再交付；没看过的片子不说"没问题"。
7. 任何情况下不编造画面/声音细节——没验过的就说没验过。

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
