# Changelog — 版本变更日志

> 记录每次修改的动机、内容、影响范围、迁移指南；每次 git commit 涉及实质改动时同步更新。
> 本文正文只留现行结论与版本索引；逐版全文在文末 Detail Files 的存档里，存档中的旧口径多已被后续版本取代，冲突时以本文与较新版本为准。
> 新版本：条目按 `## [version] — YYYY-MM-DD` 格式加到最新一份存档的顶部（存档过大时另开一份），同时更新本文的最新版本、「现行状态」与版本索引。

**最新版本：0.37.3 — 2026-12-09。** 注意一处漂移未修：`SKILL.md` 版本号仍是 0.37.0，本文与 `README.md` 为 0.37.3；升版本时三处（`SKILL.md` / `CONSTITUTION.md` / 本文件）须同步，最新条目应与 git tag 一致。本机这份副本里也没有 0.36.x 记录的 `README.en.md`、`docs/` 预览包与 `.github/workflows/quality-gate.yml`，引用它们前先核对实际仓库。

---

## 现行状态（截至 0.37.3）

### 管线与角色

- Default 管线 **8 阶段 + 1 预留**：1 需求沟通 → 2 内容梳理 → 3 视觉开发 → 3.5 风格定样（条件性，看图确认后锁风格）→ 4 脚本 → 5 声音方向 → 6 分镜 → 7 组装+调优 → 7.5 模型编译 → 8 下游工具引导（**仅预留、未建设，只引导不执行**）。Fast-Track 合并 2+3+4 一稿过、跳过多轮审核，且**不含 Phase 7.5 编译层**（0.30.0 定案）。
- 六角色：Director / Writer / Art Director / DP / VFX / Sound Designer，另有 Phase 7.5 的 Model Compiler（只读消费者，不改上游、不发网络请求）。每阶段 Director 审核，修改 ≤2 轮；审核分 CRITICAL / SUGGESTION / NITPICK，NITPICK 不消耗 loop 配额，CRITICAL 两轮未修 REJECT、SUGGESTION 两轮未修 APPROVE with conditions（0.29.0）。
- Phase 2–7 进入前先跑门禁：`metadata/phase_gates.yaml` 声明规则，`python scripts/validate_state.py --input <project-state.json> --phase <2-7>` 输出 BLOCKERS / WARNINGS / INFO，退出码 0 通过、1 阻塞（0.9.0）。Phase 7 的软检查还含资产登记（0.33.0）、已生成未登记分镜图（0.32.0）、字幕绑定悬挂/未绑定（0.36.1），均非阻塞。
- Phase 7 的 HTML storyboard 是**唯一最终确认关卡**（确认 / 就地修改 / 定向重生成 / 完整回退 + 30s 默认通过，0.30.1）；导出（分镜技术表 Excel / 文学剧本 HTML / 视频封面）在确认**之后**并显式问格式，storyboard HTML 不重复导出（0.30.2）。封面（`references/cover-design-guide.md`）在确认后由用户显式选择生成，数据取 `project.*` / `visual_dev.*` / `storyboard[]`，不依赖 `model_compilation`，零费用（0.30.3）。交付前按 `references/meta/verification-checklist.md` 三级清单（CRITICAL / SUGGESTION / NITPICK）核对，下游工具选择见 `references/downstream-integration.md`。Phase 6 须显式询问是否调用 image_gen 生成分镜图，不再被动「可选」（0.30.1）。
- 信任链：用户确认的 storyboard 参考图 → `model_compilation` 的 file_id → 视频模型实际用图。参考图全链显式引用、不转述（`references/reference-image-over-text.md` 为权威源，0.31.0）。

### 角色身份、场景与视觉

- 角色身份权威源是 Phase 2 Writer 产出的 `script.character_bible[]`（identity：archetype / personality / background / motivation / flaw / role_arc；voice：speech_style / pace / catchphrase / vocal_quality）。Art Director 把它翻译成视觉（`visual_dev.characters[]`），Writer 对白与 Sound 声音签名读 bible，不再从视觉逆推身份；Director 在 Phase 2/3/4/5 各有一条角色专项审核，identity 泛化时不得 approve Phase 2（0.27.0–0.27.1）。
- Director Vision 含「核心场景/地点」；`director_notes.has_characters`（bool/null 三态）由管线 Phase 1 提取，不进 Director prompt（0.26.2–0.26.3）。角色消费的 HOW 细节下沉在各角色技法子节（§角色驱动对白 / §角色材质与灯光 / §角色体型与构图角度 / §角色声音签名设计），Agent Prompt 只声明读什么、参考哪节。
- `visual_dev.scene_composition[]` 是 Phase 3 通用场景搭建（前/中/远景、核心道具、视觉重心、深度策略），不限场景类型；`world_building` 是 sci-fi 在其上的叠加层（0.26.1）。场景专属参数（灯光策略 / 情绪曲线 / 音效密度 / 视觉策略 7 维）住在 scene doc 里，不住 role doc；场景类型以 `SKILL.md` 路由树为唯一权威源，新增场景 = 建 `references/scenes/<type>.md` + 路由树加一行（0.26.0）。
- 反主观化：色调方案除 mood 外必须给 `visual_cause`（光的方向/色温/强度/大气效果），禁止只用情绪形容词（0.29.0，CHAI 研究）。

### 参考图、资产与生图

- 顶层 `file_registry` 是全管线参考图注册表（file_id / local_path / role / weight / source / credit / origin_url，另有 `remote_refs` 多平台凭证映射）；旧 `model_compilation.file_registry` 双轨读取兼容（0.31.0、0.37.0）。免版权实景图走降级链 Wikimedia Commons（免 key）→ Unsplash/Pexels/Pixabay（会话级 key）→ 请用户补充，必须标注来源并下载本地化（`references/free-image-sources.md`）。
- 资产化登记：`file_registry[].asset` 三键——`asset_type`（character / product / key_shot / prop 预留）、`asset_id`（`char_` / `prod_` / `shot_` / `prop_` 前缀）、`is_canonical`（每资产至多 1 张代表图，优先级用户原照 > 生成图）。Phase 3.5 有资产生成门禁（先给候选清单，用户决定是否生成与范围）；无 `asset` 键的旧条目按命名约定解析，零破坏（0.33.0）。
- 生图模型**解耦、先问用户选**，镜像视频侧路由（`references/image-gen-routing.md`）；选择落顶层 `image_gen.target_model`（自由字符串、无 enum），分镜生成输入溯源记 `storyboard[].refs_used`（0.32.0）。
- 现行生图主力（0.37.1 实测）：**Seedream 5.5**（`doubao-seedream-5-5-261028`，支持 `--size 2560x1440`、无损 PNG `ark-gen.png`、多参考图路径直传；5.0-lite / 4.5 为降级）与 **Google Nano Banana**（Antigravity 内置 `image-generator` / Gemini API `gemini-nano-banana-2.1`，中文包装排版保真、无水印）。实测混编：Nano Banana 做锚点资产 + Seedream 5.5 批量多参考首帧。
- arkcli 实测陷阱（2026-09-29，Windows / v1.0.1，图侧；视频侧本地通道未实测）：参考图只认 `--input 'ref:file://D:/<正斜杠路径>'`（两斜杠+盘符），`@路径`、`file:///`、`data:` 全失败；Seedream 4.5 `--size` 下限约 3.69M px、输出固定名 `ark-gen.jpeg` 须改名、「AI生成」水印去不掉（`--watermark=false` 无效）；dry-run `validated: true` 不代表真能跑；`arkcli docs *` 需配置 `ARK_DOCS_MCP_URL`。

### 字幕与音频

- 字幕解耦为顶层 `subtitles[]`：`panel_id` 为主挂载、`scene_id` 兼容；属性最小集（serif/sans、bottom/top/center、zh/en/bilingual）；文案默认由 dialogue 派生，也可 design/narration 来源，纳入审核。编译产物是 `model_compilation.subtitles[]` 烧录 spec（名义时间轴+样式）；**字幕永不进 video prompt**；SRT 导出是后续可选、尚未做（0.34.0）。
- 音频路线在 Phase 5 末尾询问（`references/audio-gen-routing.md`）：R1 native / R2 external / R3 none / R4 mixed，落顶层 `audio_gen`（music / voice / sfx）；`sound.narration` 为 8 参数对象，`asset_type` 含 `audio`。执行边界：只编译指令，编译后询问引导，不代执行；须带商用授权提示。旧名 `sfx_map` / `silence_strategy` / `reference_tracks` 已废止（0.35.0）。
- 音频适配参数为**官方文档核实、未经实测**（0.35.1）：MiniMax Music 3.0（`POST https://api.minimax.cn/v1/music_generation`）——但 2026-08-20 起付费接口不对新用户开放、免费接口停止，替代为 MiniMax Audio 产品或开源 `MiniMax-Music3`（HF / ModelScope）；火山 DoubaoVoice TTS（`POST https://openspeech.bytedance.com/api/v3/tts/create`，`X-Api-Key`，`seed-audio-1.0`，`text_prompt` 三模式，单次 ≤120s，可开词级时间戳字幕）。

### Phase 7.5 编译器（0.37.0 三层正交架构）

- 结构：通用语义 IR → 模型方言 → 交付载体，三层互不绑定。`references/model-compiler.md` 是薄中枢（IR + 选模/选载体路由 + 校验入口）；方言适配器在 `references/compilers/`：`seedance.md`（2.0 & 2.5）、`sand-magi2.md`、`kling.md`、`alibaba-wan.md`、`minimax-hailuo.md`、`google-flow-veo.md`、`generic-agent.md`（WorkBuddy 实测：运动优先 + 优先级通道），加 `_TEMPLATE.md` 与自动生成的 `INDEX.md`；载体在 `references/channels/`：`api-bundle.md` / `studio-runbook.md` / `agent-handoff.md`。模型与载体在 Phase 7 子步骤 6.5 前置选择，Phase 7.5 先导出编译预览 HTML 供用户二次确认（0.31.0）。
- Schema 相应放宽：`model_compilation.target_model` 自由字符串，新增 `provider`、`delivery_channel`（`api_bundle` / `studio_runbook` / `agent_handoff`）、`adapter_status`、`project_root`、`batch_groups`、`compilations` 多目标；`shots[]` 新增 `panel_ids`、`shot_intent`、`prompt_mode`（`motion_first` / `full_visual`）、`sub_model`、`negative_prompt`、`camera_control`、`ordered_assets`、`execution`、`cost_estimate`。旧字段 `arkcli_command` / `estimated_tokens` / `estimated_cost_cny` 保留双轨读取，既有 Seedance 2.0 项目零破坏迁移。原 Seedance 专属的六段式 prompt、5 槽分配现在只是 Seedance 方言，不是通用规则；`prompt_trace` 存主 JSON，质量 INSUFFICIENT 时暂停等用户确认（0.30.0 定案仍有效）。
- 工具链：`scripts/validate_compilation.py` 读适配器 YAML frontmatter 做干跑校验（本地路径存在性、时长/分辨率/比例/槽位硬约束、原生音频冲突、JSON 语法、字幕挂载）；`scripts/export_handoff.py` 生成带本机绝对路径的一键复制交接包（WorkBuddy 任务书 / Flow 操作卡 / API 工程清单）；`scripts/export_html.py`（v0.6.1）+ `script-compilation.html` 是单文件零依赖交互交付控制台（三视图 Tab、根路径实时重写、一键复制、localStorage 进度），与 3×3 分镜板双向锚点联动、素材引用计数、完整输出路径与全片/单镜复制包，状态经 `localStorage` 键 `muse_video_done::<title>` 跨页同步（0.37.1）。

### Google Flow 实测结论（0.37.2–0.37.3，`adapter_status: measured`）

- Flow Web 轨已实测，Veo API 轨仅文档核实。默认模型 `Omni 1.2 Flash`（标识 `google-flow-omni1.2-flash` / `gemini-omni-1.2-flash`）原生只支持 720p/360p，1080p 靠界面升频，下载自带「1080p 已高清重塑」；计费精确 **3 Credits/s**（S01 实拍 4s 扣 12 点，成片 1920×1080、24fps、9.96 Mbps、AAC 48kHz 立体声）。
- 「首帧图生视频」与「参考图生视频」互斥；附图总上限 3 项（分镜图 + 最多 2 项角色/产品参考）。Web 沙盒读不了本地磁盘路径，素材必须先上传。
- 实测工作流：Step 0 把 `frames/` 全选批量拖入 Flow 画布/库 → 优先纯单张首帧图生视频（720p 出片 + 1080p 升频）→ 漂移镜头切参考图生视频兜底（分镜图 + Flow 角色卡绑定，构图近 1:1 保真）。裸贴纯英文 Prompt 会触发 Flow 助手反问模式与参数，交付包默认给「📋 复制 Flow 对话指令」（模式/模型/构图锁定/时长/比例/720p/数量 1 + 英文 Prompt，贴入回车即跑），并保留「仅复制纯英文 Prompt」；首笔确认可点「在项目中一律批准」。

### Schema、命名与兼容

- `assets/schemas/project-state.json` 是六角色唯一共享接口，`metadata/fields.yaml` 注册字段。历次扩展全是 additive/放宽：旧项目零迁移是通则，双轨读取保留旧路径与旧命名。现行命名：`palette`（非 color_palette）、`style_refs`（非 mood_references）、`characters`（非 character_design，但 `wardrobe.color_palette` 子字段保留）、`key_props`（非 core_props）、`structure`（非 narrative_structure）、场景字段 `scene_title/location/summary`；`storyboard[].layout` 枚举含 extreme-wide / extreme-close-up / medium-close-up；`vfx.transitions[].to_scene` 可为 null（收官转场）。`characters[]` 与 `palette[]` 均支持双形态（单角色 object / 群体 array；swatch / 场景级）。
- `SKILL.md` 不再强制 ≤3,000 字符（用户 2026-09-28 定案：效果优先），0.29.0 的瘦身口径作废。

### 案例库与拉片

- 38 个案例（0.24.0 达此数），类型覆盖 film / commercial / short-film / music-video / animation / documentary / logo-animation / experimental；含奢侈品、纯 CGI 快消、LOGO 三极（NIO 叙事载体 ↔ Apple 事件品牌 ↔ Pixar 角色 IP）、AI 全流程短片、实验影像等。逐案技法在各自 `references/cases/<id>.md`，不在本文复述。
- 索引自动生成：案例 YAML frontmatter 是数据源，`scripts/build_index.py` 生成 `references/cases/INDEX.md` 全部交叉表（`--check` / `--write` / `--diff`，含 `--deps` 死链检测与场景类型硬校验）；**禁止手编 INDEX.md**。新增案例 = 按 `_TEMPLATE.md` 建文件填 frontmatter → `build_index.py --check && --write`。约 180 条技法相似警告多为跨角色通用词误报，维持不处理（0.25.0）。
- 元数据工具化：`scripts/inventory.py` 动态清单 + `build_index.py --check --deps` 取代手维护的 `metadata/registry.yaml` 与 `metadata/dependencies.yaml`（0.26.0 已删除，勿恢复）。
- 参考视频拆解（Phase 1 步骤 2.5）：逐镜头拉片表 → **用户校准确认** → 批量抽帧 → 逐张 vision 验证 → 聚合 6 个条件维度（narrative / cinematography / color+scene / character / sound / vfx）写入 Project State；下载失败告警问替代，不降级不猜测。校准不可省：实测 video_analyze 误识率很高（LJZ-COFFEE 6 处纠正、PUDONG-CAT 9/28），地标与运镜最易错。高质量案例可加拉片附录（LJZ-COFFEE、PUDONG-CAT 已有，帧图在 `references/cases/assets/`）；稀疏镜头索引 `shot_index[]` 已删除，角色直接按拉片表时间码抽帧（0.28.0）。
- 案例制作教训：video_analyze 对 H.264 可用，av1 编码导致 400/413；YouTube 用 `--extractor-args "youtube:player_client=android"` 绕 bot 检测；大文件先 ffmpeg 压缩；<1 分钟的成对短片合并成一个案例提取共性公式。

### 仓库与质量门

- 仓库口径（0.36.2 记录，本机副本缺英文版与预览包，见文首）：README 中英双语（38 案例 / 6 角色 / 8+1 阶段 / 4 导出格式，通用 Agent Skills 定位，Hermes 仅示例），MIT LICENSE（© 2026 Jiang Yong Luo），GitHub About 为「中文｜English」格式。实测展示以 guangdong-slipper《把广东省拖拍成奢侈品大片》90s 全链路为准：README 画廊单列 6 图、Pages 在线预览（分镜/编译预览/文学剧本/拉片表）、3 段实测成片 GIF 内联 + MP4 原片，且「实测成片」排在「项目实测」之前——成片优先、先看结果（0.36.4–0.36.7）。
- 质量门三查（0.36.3 起由 CI 在 push/PR 自动跑，本地改动后同样跑）：Python 3.11 `compileall` 语法、`build_index.py --check --deps` 死链、示例项目 × schema 契约（Draft 2020-12 含 meta-schema 自检）。示例项目 `assets/examples/studio-ad-full` 与 `sci-fi-short` 是契约校验对象。`export_xlsx.py` 需 `pip install openpyxl`（仅 Excel 导出时）。

---

## 版本索引（一行一版，细节见存档）

| 版本 | 日期 | 一句话 |
|---|---|---|
| 0.37.3 | 2026-12-09 | Flow S01 1080p 实拍反哺：零反问对话指令一键复制、3 点/秒计费 |
| 0.37.2 | 2026-12-09 | Flow Web 实测规则回写，google-flow-veo 升 measured |
| 0.37.1 | 2026-12-09 | 生图适配 Seedream 5.5 + Nano Banana；控制台×分镜板双向联动 |
| 0.37.0 | 2026-12-08 | 编译器三层正交：7 方言适配器 × 3 交付载体 + 交互控制台 |
| 0.36.7 | 2026-09-30 | README「实测成片」前置于「项目实测」 |
| 0.36.6 | 2026-09-30 | 3 段实测成片上架（GIF 内联 + MP4 在线播放） |
| 0.36.5 | 2026-09-30 | 拉片表在线预览上架，画廊 06 可点击 |
| 0.36.4 | 2026-09-30 | README 实拍画廊 + GitHub Pages 在线预览 |
| 0.36.3 | 2026-09-29 | GitHub Actions CI 质量门（语法/索引/契约） |
| 0.36.2 | 2026-09-29 | README 中英双语重写 + MIT LICENSE + 仓库描述 |
| 0.36.1 | 2026-09-29 | validate_state 字幕绑定软检查 |
| 0.36.0 | 2026-09-29 | storyboard layout 枚举 additive 扩展 3 值 |
| 0.35.1 | 2026-09-29 | 音频适配参数按官方文档回填（MiniMax/火山，未实测） |
| 0.35.0 | 2026-09-29 | 配乐与配音可选路线 + audio_gen 解耦 |
| 0.34.0 | 2026-09-29 | 字幕文案解耦层 subtitles[] + 故事板联动 |
| 0.33.0 | 2026-09-29 | 参考图/生图产物资产化（asset 三键 + 生成门禁） |
| 0.32.1 | 2026-09-29 | Schema script 段缺口补齐 + 文档命名一致性 |
| 0.32.0 | 2026-09-29 | 生图模型路由解耦 + 参考图直连生图 + arkcli 实测钉定 |
| 0.31.0 | 2026-09-28 | 参考图引用链 + 免版权图源 + 编译确认 + 模型选择前置 |
| 0.30.4 | 2026-09-28 | Schema 还债收尾 + 旧命名全仓统一 |
| 0.30.3 | 2026-06-30 | 封面生成触发时机/数据来源/零费用声明 |
| 0.30.2 | 2026-06-30 | Phase 7 导出移到确认门禁之后 |
| 0.30.1 | 2026-06-29 | Phase 6/7 确认门禁 + Phase 8 预留 |
| 0.30.0 | 2026-06-29 | Phase 7.5 模型编译层（Model Compiler）诞生 |
| 0.29.0 | 2026-06-29 | visual_cause 反主观化、Phase 3.5 定样、审核三级、SKILL 瘦身 |
| 0.28.0 | 2026-06-18 | 参考视频拆解管线 + 案例拉片层（LJZ-COFFEE/PUDONG-CAT） |
| 0.27.1 | 2026-06-18 | Director 门控角色专项审核覆盖 |
| 0.27.0 | 2026-06-18 | character_bible 角色身份层跨角色闭环；聚合 5→6 维 |
| 0.26.3 | 2026-06-18 | 角色消费全链路闭合（HOW 下沉技法段） |
| 0.26.2 | 2026-06-18 | Writer/DP 场景地点+角色消费；Vision 加核心场景 |
| 0.26.1 | 2026-06-18 | scene_composition 通用场景搭建 + 场景视觉策略参数 |
| 0.26.0 | 2026-06-18 | 场景参数下沉、SCENE_TYPES 动态化、元数据工具化 |
| 0.25.1 | 2026-06-17 | build_index 场景类型硬校验 |
| 0.25.0 | 2026-06-16 | INDEX.md 自动化（frontmatter + build_index.py） |
| 0.24.0 | 2026-06-16 | +4 案例（CHANEL/COCA-COLA/APPLE-EVENT-LOGO/PIXAR-LOGO），共 38 |
| 0.23.0 | 2026-06-16 | +NIO-10TH-LOGO，首个纯 LOGO 动画案例 |
| 0.22.0 | 2026-06-16 | +ACHROMA，首个 AI 全流程叙事短片 |
| 0.21.0 | 2026-06-16 | +MACHINE-HALLUCINATION，首个实验影像 |
| 0.20.0 | 2026-06-16 | +APPLE-EDUCATION / APPLE-EVENT-HIGHLIGHTS |
| 0.19.0 | 2026-06-16 | +APPLE-FLASH 双片对比；video_analyze 编码教训 |
| 0.18.0 | 2026-06-15 | +IPAD-AIR-M4 / IPHONE-AIR |
| 0.16.0 | 2026-06-15 | +MACBOOK-NEO（无 0.17.0 条目） |
| 0.15.0 | 2026-06-15 | +IPHONE17PRO |
| 0.14.0 | 2026-06-15 | +PUDONG-CAT |
| 0.13.0 | 2026-06-15 | +BJIFF-SWIFT |
| 0.12.0 | 2026-06-15 | +VOLCENGINE-FL |
| 0.11.0 | 2026-06-15 | +LJZ-COFFEE |
| 0.10.1 | 2026-06-15 | +LOUVRE-MAP |
| 0.10.0 | 2026-06-15 | +OKGO-TOM / PIPER / KOYAANISQATSI，类型 8/8 全覆盖 |
| 0.9.0 | 2026-06-15 | 阶段门禁验证系统（phase_gates + validate_state） |
| 0.8.1 | 2026-06-12 | README 场景表、生图指南与工具矩阵扩充 |
| 0.8.0 | 2026-06-12 | +HONDA-COG / GUINNESS-SURFER / APPLE-1984 / IKEA-LAMP |
| 0.7.0 | 2026-06-12 | +OLDSPICE-MAN / JOHNLEWIS-PENGUIN / SONY-BALLS / VOLVO-SPLIT |
| 0.6.0 | 2026-06-12 | +WKW-ML / WANDERING-E / PACIFIC-RIM |
| 0.5.0 | 2026-06-12 | +APPLE-WH / NIKE-YCS / APPLE-DB / COSMOS-L |
| 0.4.0 | 2026-06-12 | 两个示例项目（studio-ad-full / sci-fi-short） |
| 0.3.0 | 2026-06-12 | 脚本+模板+导出（format/storyboard/prompt_assembler/html/xlsx） |
| 0.2.0 | 2026-06-12 | 角色+场景+管线+媒体文档（6 角色 / 4 场景 / 双管线） |
| 0.1.0 | 2026-06-12 | 奠基：CONSTITUTION、SKILL 路由、schema、BR2049 首案 |

## 未来条目模板

```markdown
## [X.Y.Z] — YYYY-MM-DD

### 新增
-

### 修改
-

### 删除
-

### 影响分析
- 受影响的文件：...
- 受影响的字段：...
- 需要迁移的内容：...

### 迁移指南
1. ...
2. ...
```

## Detail Files

逐版全文存档（动机、改动文件清单、验证记录、迁移细节），需要追溯某次改动为什么做、改了哪些文件时用 `muse.read` 打开对应一份；日常工作看本文「现行状态」即可。

- `metadata/CHANGELOG-archive-0.37.md` — 0.37.0–0.37.3 全文：三层编译器拆分、Seedream 5.5 / Nano Banana 适配、控制台联动、Google Flow 两轮实测的原始记录。
- `metadata/CHANGELOG-archive-0.33-0.36.md` — 0.33.0–0.36.7 全文：资产/字幕/音频三批、音频参数回填、README/CI/Pages 上架细节。
- `metadata/CHANGELOG-archive-0.29-0.32.md` — 0.29.0–0.32.1 全文：Phase 7.5 诞生与定案、参考图链、生图路由与 arkcli 实测、schema 还债。
- `metadata/CHANGELOG-archive-0.24-0.28.md` — 0.24.0–0.28.0 全文：INDEX 自动化、元数据工具化、角色身份层、拉片层与 vision 纠正清单。
- `metadata/CHANGELOG-archive-0.18-0.23.md` — 0.18.0–0.23.0 全文：案例扩充逐案记录与 video_analyze 编码教训。
- `metadata/CHANGELOG-archive-0.10-0.16.md` — 0.10.0–0.16.0 全文：类型全覆盖、阶段门禁、案例扩充。
- `metadata/CHANGELOG-archive-0.1-0.9.md` — 0.1.0–0.9.0 全文：奠基与设计决策、角色/场景/管线、脚本模板导出、示例项目、首批案例。
