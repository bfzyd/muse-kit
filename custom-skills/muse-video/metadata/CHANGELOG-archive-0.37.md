# Changelog 存档 — 0.37.0–0.37.3（2026-12-08–2026-12-09）多模型编译器与 Google Flow 实测

> 逐版全文（动机、改动、影响范围、验证、迁移），供追溯。现行结论以同目录 `CHANGELOG.md` 正文为准；本文件中的旧口径（如 registry.yaml、Seedance 单模型、SKILL 字符上限）多已被后续版本取代，勿直接照用。

---

## [0.37.3] — 2026-12-09

### Google Flow S01 1080p 实拍出片反哺：零反问对话指令一键复制 + 3 点/秒精准计费

**背景**：S01 在 Google Flow（`Omni 1.2 Flash`）通过「分镜图 + Flow 角色卡 `乌龙茶主角`」走参考图生视频一次过出片（`1920×1080, 24fps, 9.96 Mbps, AAC 48kHz` 立体声，4s 实扣 12 点数且内置 `1080p 已高清重塑`），但裸贴纯英文 Prompt 会触发 Flow 助手反复询问模式与参数。

**改动**：
- `scripts/export_handoff.py` & `scripts/export_html.py`（v0.6.1）& `assets/templates/export/script-compilation.html`：新增 `build_flow_chat_prompt()`，在交付控制台 Tab 3 与 Markdown 操作卡中默认提供 **「📋 复制 Flow 对话指令」**（自动拼接模式、Omni 1.2 Flash、首图构图锁定、时长、比例、720p、生成数量 1 个 + 英文 Prompt，贴入 Flow 对话框直接回车不触发反问），并保留 **「📋 仅复制纯英文 Prompt」** 按钮；同步修正 Flow 3 项总附图上限校验（分镜图 + 最多 2 项角色/产品参考）。
- `references/compilers/google-flow-veo.md` & `references/channels/studio-runbook.md`：写入 S01 实拍成片验证结论（`3 Credits/s` 精确计费、Reference-to-Video 近 1:1 构图保真 + 角色卡绑定、下载内置 `1080p 已高清重塑`、首笔确认可点「在项目中一律批准」）。
- `README.md` / `README.en.md` / `docs/preview/peach-oolong-wonderland/`：同步版本与在线预览控制台。

---
---

## [0.37.2] — 2026-12-09

### Google Flow Web 实测规则回写（`google-flow-veo` 升至 `measured`）

**背景**：在《一口坠入桃韵奇境》真实项目浏览器联调 Google Flow 时，实测确认了 3 条与纸面假设不同的硬约束（纯 Web 沙盒无法直读本地磁盘路径、默认模型已升级为 `Omni 1.2 Flash` 仅原生支持 720p/360p 需界面 1080p 升频、「首帧图生视频」与「参考图生视频」互斥）。

**改动**：
- `references/compilers/google-flow-veo.md` & `references/compilers/INDEX.md`：`adapter_status` 升至 `measured`（标注 Flow Web 轨已实测 / Veo API 轨为文档核实）；补充 `google-flow-omni1.2-flash` / `gemini-omni-1.2-flash` 模型标识与 `360p` 分辨率项；固化「Step 0 批量拖库 → 优先纯单张首帧图生视频（720p 出片 + 1080p 升频）→ 漂移镜头切参考图生视频兜底」三步实测工作流。
- `references/channels/studio-runbook.md`、`assets/templates/export/script-compilation.html`、`scripts/export_html.py`、`scripts/export_handoff.py`：在 Web 操作卡 Step 0 提示批量全选 `frames/` 拖入 Flow 画布/库，并在同时存在 Start Frame 与 Ingredients 的卡片上自动展示 Flow 互斥通道与升频提示。
- `README.md` & `README.en.md` & `docs/preview/peach-oolong-wonderland/`：同步更新能力矩阵状态与在线交互预览包。

---
---

## [0.37.1] — 2026-12-09

### 实测反哺升级：生图模型适配器（Seedream 5.5 + Google Nano Banana）& 交付控制台 × 分镜板双向实时联动

**背景**：在 Google Flow（Veo 3.1）真实项目实测中，验证了最新主力生图模型（火山引擎 Seedream 5.5 与 Google Nano Banana），同时发现了 Phase 7.5 交互式交付控制台与分镜板的 4 项实战 UX 痛点（缺少素材引用计数、缺少完整本地输出路径与复制、缺少控制台与分镜板双向联动且分镜板 `{{else}}` 存在重复占位框 Bug、缺少包含全部参考图/分镜图/输出路径/Prompt 的全套一键复制）。

**改动**：
- **生图模型适配更新（实测驱动）**：
  - `references/image-gen-routing.md`、`references/media/image-gen-guide.md`、`references/volcano-engine-integration.md`：更新火山引擎默认主力生图模型为 **Seedream 5.5**（`doubao-seedream-5-5-261028`，实测支持 `--size 2560x1440`、无损 PNG `ark-gen.png` 输出与多参考图路径直传，保留 5.0-lite/4.5 降级）；新增 **Google Nano Banana**（Antigravity 内置 `image-generator` / Gemini API `gemini-nano-banana-2.1`）实测档，支持高保真中文包装排版与无水印资产输出，并沉淀「Nano Banana 锚点资产 + Seedream 5.5 批量多参考首帧」混合实测工作流。
- **交付控制台 × 3×3 分镜板双向联动与一键复制升级（`export_html.py v0.6.0`）**：
  - `scripts/export_html.py`：修复 `_fill_item()` 与顶层模板引擎 `{{#if}}...{{else}}...{{/if}}` 切分 Bug（消除分镜板已有图片时仍重复渲染 `🎬 待生成` / `⏳ 待审核` 占位块的问题）；新增同目录兄弟 HTML 自动发现与双向锚点链接（`storyboard.html#panel-N` ↔ `compilation-console-*.html#shot-S0N` / `#studio-S0N`）；新增素材引用计数徽标、完整本地输出路径/目录计算，以及全片级（`master-bundle-md` / `all-paths-txt`）与单镜级（`shot-pack-*` / `studio-pack-*`）一键复制载荷生成。
  - `scripts/export_handoff.py`：新增 `infer_output_root()` / `resolve_output_dir()`，修复 `model_compilation.output_root` 已含 `renders` 时二次嵌套拼接 `renders/renders` 的隐患；`build_studio_runbook_markdown()` 同步补充全局素材引用统计、视频输出根目录与逐镜完整输出路径。
  - `assets/templates/export/script-compilation.html` & `assets/templates/export/script-storyboard.html`：新增顶部互跳导航、全局素材统计徽标、输出根目录一键复制、全片完整执行包与全部路径清单一键复制按钮、单镜全套复制按钮、Google Flow 卡片 Start Frame / Ingredients 缩略图与独立路径复制按钮、分镜预览条，以及基于 `localStorage`（`muse_video_done::<title>`）的出片状态跨页实时同步。

**验证**：`python -m compileall -q scripts`、`python scripts/build_index.py --check --deps --quiet`、`python scripts/validate_compilation.py` 全部通过；重新导出 9 镜项目 HTML 核验 0 未替换占位符、0 重复占位框、0 嵌套路径异常。

---
---

## [0.37.0] — 2026-12-08

### 下游编译器升级：三层正交架构（多模型方言 × 三大交付载体 + 交互式一键复制控制台）

**背景**：原 Phase 7.5 编译器与 Schema、HTML 模板深度绑定 Seedance 2.0（单值 enum、硬编码 `arkcli_command` / 5 槽 / 6 段式 / CNY），既难以扩展至 Seedance 2.5、Sand.ai MAGI-2、可灵 Kling、阿里通义万相 Wan、MiniMax 海螺、Google Flow/Veo 3.1 等多元视频生态，也无法自动化输出 Google Flow 网页工作台操作卡与 WorkBuddy 等通用执行 Agent 的一键复制分场任务书。

**改动**：
- **Schema & 字段元数据解耦（100% 向后兼容）**：
  - `assets/schemas/project-state.json` & `metadata/fields.yaml`：`model_compilation.target_model` 改为自由字符串；新增 `provider`、`delivery_channel`（`api_bundle` / `studio_runbook` / `agent_handoff`）、`adapter_status`、`project_root`、`batch_groups`、`compilations` 多目标存储；`shots[]` 放宽 `duration` / `resolution` 约束并新增 `panel_ids`、`shot_intent`、`prompt_mode`（`motion_first` / `full_visual`）、`sub_model`、`negative_prompt`、`camera_control`、`ordered_assets`、`execution`、`cost_estimate`；`file_registry` 新增 `remote_refs` 多平台远程凭证映射。旧字段 `arkcli_command` / `estimated_tokens` / `estimated_cost_cny` 全保留双轨读取兼容。
- **编译器按需拆分（薄中枢 + 7 适配器 + 3 载体）**：
  - `references/model-compiler.md` 重构为薄中枢（通用语义 IR + 选模/选载体路由 + 确定性校验入口）；
  - `references/compilers/`（新增 9 文件）：`_TEMPLATE.md`、`INDEX.md`（自动生成）、`seedance.md`（2.0 & 2.5）、`sand-magi2.md`（原生 `/v2/generations` + `/v1/assets` + Ark 兼容端点）、`kling.md`（2.5/3.0/Omni/4.0 + `camera_control` JSON）、`alibaba-wan.md`（Wan 2.6/2.7+ I2V/R2V 自动子路由 + `characterN` 标签 + Multi-Shot）、`minimax-hailuo.md`（15 官方方括号运镜表 + 1080P=6s 硬校验 + S2V 分流）、`google-flow-veo.md`（Flow Web 操作卡 + Veo 3.1 SDK 双轨）、`generic-agent.md`（固化 WorkBuddy 实测运动优先 + 优先级通道规则）；
  - `references/channels/`（新增 3 文件）：`api-bundle.md`、`studio-runbook.md`、`agent-handoff.md`。
- **确定性工具链 & 交互式交付控制台**：
  - `scripts/validate_compilation.py`（新增）：读取适配器 YAML Frontmatter 能力边界，执行本地磁盘路径存在性、时长/分辨率/比例/槽位硬约束、原生音频冲突、JSON 语法与字幕挂载干跑校验；
  - `scripts/export_handoff.py`（新增）：确定性生成带完整本机绝对路径的 WorkBuddy 分场/全片 Markdown 任务包、Google Flow Web 操作卡与 API 工程清单；
  - `scripts/export_html.py`（v0.5.0）+ `assets/templates/export/script-compilation.html`：升级为单文件零依赖交互式交付控制台（三视图 Tab 切换、全局本机根路径实时重写、Prompt/路径/API/整场任务书一键复制按钮、XML 标签正确转义、`localStorage` 进度勾选）；
  - `scripts/build_index.py`（v0.2.0）+ `scripts/inventory.py`：自动校验并生成 `references/compilers/INDEX.md`，新增 `compiler` / `channel` 分类。
- **管线与文档同步**：更新 `references/pipelines/default.md`、`references/downstream-integration.md`、`references/media/tool-matrix.md`、`CONSTITUTION.md`、`SKILL.md`。

**验证**：CI 三查（`compileall` / `build_index.py --check --deps` / JSON Schema meta-schema + 全部示例校验）+ `SKILL.md` ≤3000 字符检查 + `guangdong-slipper` 真实项目端到端校验与三载体导出 + 多目标（MAGI-2 / MiniMax / Wan / Kling / Google Flow）合成校验用例全通。

**迁移**：既有 Seedance 2.0 项目零破坏，可直接运行新 `validate_compilation.py`、`export_html.py --compilation` 与 `export_handoff.py`。

---
