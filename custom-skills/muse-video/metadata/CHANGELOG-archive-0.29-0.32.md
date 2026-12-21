# Changelog 存档 — 0.29.0–0.32.1（2026-06-29–2026-09-29）编译层、参考图链与生图路由

> 逐版全文（动机、改动、影响范围、验证、迁移），供追溯。现行结论以同目录 `CHANGELOG.md` 正文为准；本文件中的旧口径（如 registry.yaml、Seedance 单模型、SKILL 字符上限）多已被后续版本取代，勿直接照用。

---

## [0.32.1] — 2026-09-29

### 债务清偿批次 E：Schema script 段缺口群 + 文档一致性（扫描驱动）

**背景**：v0.32.0 基线债务扫描（账本 §11.14）——8 项独立复核 + handoff 六项开放项逐项核查 + v0.31.0..v0.32.0 提交审计（12 项复核全过）后，两批获准实施（E1/E2）；README 刷新、视频侧本地通道实测、build_index G5 升级未获批准（维持现状）。

**E1 — Schema 补缺（T1 类残余缺口群）**：
- `assets/schemas/project-state.json`：
  - `script.character_bible[]` 补完整定义（character_id / name / identity{archetype, personality, background, motivation, flaw, role_arc} / voice{speech_style, pace, catchphrase, vocal_quality}）——writer.md §角色身份定义模板 + 双项目实测结构
  - `script.synopsis`、`script.scenes[].summary / emotional_curve / narrative_function` 补定义（按实测）
  - `vfx.transitions[].to_scene` → `["integer", "null"]`（收官转场无目标场景；guangzhou 旧数据 1→0 闭环）
- `metadata/fields.yaml`：新注册 4 条（synopsis / summary / emotional_curve / narrative_function；version_added=0.2.0 实证值）+ vfx.transitions 注记

**E2 — 文档一致性（7 文件 17 处）**：
- 阶段数口径统一「8 阶段 + 1 预留」6 处（default.md 标题 / CONSTITUTION 目录注释 / fast-track 2 处 / 两个 examples README）
- `narrative_structure` → `structure`（与 schema/fields.yaml/实测数据三方一致）4 处：CONSTITUTION 数据流框线 / default.md 2 处 / writer.md
- 措辞对齐 2 处：`slug/setting/summary` → `scene_title/location/summary`（default.md + CONSTITUTION 框线，框线等长保持）
- `volcano-engine-integration.md` 与 D0 实测对齐 7 处：@ 示例 → `first:URL` 形式 / flag 表 @ 标注 bug / Workaround 段补 2026-09-29 实测更新（图侧 `ref:file://D:/` 钉定、视频侧未实测）/ 裸模型名 3 处补全版本号

**未处置（未批准/维持）**：README 刷新（v0.8.1 冻结 N1）；视频侧本地通道实测；build_index G5 升级；SKILL.md 字符豁免维持（≈3,754 字符）；180 条技法相似警告维持。

**影响范围**：9 个文件（E1 2 文件 +75/−2；E2 7 文件 +19/−17；不含本条目）。

**验证（全部实测）**：meta-schema (Draft 2020-12) ✓ · 双项目 jsonschema 校验 wes-cat 0/0、guangzhou 1→0 ✓ · fields.yaml 68 路径解析（余 1 设计性 `_meta_per_section`）✓ · EOL 各文件按既有约定保持（0 MIXED）✓ · build_index --check --deps 0/0 ✓ · 残留扫描归零（README/CHANGELOG 保留项除外）✓

**迁移**：无破坏性变更（全 additive；to_scene null 为类型放宽）。

---
---

## [0.32.0] — 2026-09-29

### 批次 D：生图模型路由（解耦）+ 参考图直连生图 + 生图产物入编译链

**背景**：批次 C 后仍有两条断链——①参考图无法注入生图模型（分镜生图）；②生图产物（moodboard / 分镜图）无法进入编译链喂视频模型。用户裁定：**解耦**（不锁 Seedream；镜像视频侧 §模型选择 路由；先让用户选生图模型；skill 无参数的查模型文档）。

**新增**：
- `references/image-gen-routing.md`：生图模型路由与适配中枢——选择流程（镜像 model-compiler §模型选择）+ 适配章节（「适配：Seedream」✅ 2026-09-29 实测钉定；「适配：ComfyUI」📄 归纳）+ 参考图注入规则 + 未适配模型处理（读官方文档）+ 扩展指南
- Project State 顶层 `image_gen`（optional）：生图模型选择落点（`target_model` 自由字符串、不设 enum）
- `storyboard[].refs_used`（optional）：panel 生成输入的溯源
- `model_compilation.shots[].panel_id`（optional）：first_frame_ref 解析键

**修改**：
- `references/pipelines/default.md`：Phase 3.5 新增步骤 0（生图模型选择）+ 生成注入参考图 + 步骤 3.5 产物登记；Phase 3 步骤 4 改造；Phase 6 步骤 5 注入 + 新增 5b 登记（原子动作）；Phase 7 选项 C 覆盖规则；Phase 7.5 步骤 4f 解析指针；跨阶段依赖补行
- `references/model-compiler.md`：§多模态引用映射（first_frame_ref 解析规则 + first_frame / reference_image 分工澄清）+ 输入表 / 标签表 / 5 槽表更新 + 干跑清单 +2
- `scripts/validate_state.py`：Phase 7 软检查——已生成未登记的 panel → WARNING（非阻塞）
- `scripts/export_html.py`（v0.4.1）+ `assets/templates/export/script-compilation.html`：编译预览多模态引用映射扩展（首帧 / 尾帧行 + 未注册标记）
- `SKILL.md` / `CONSTITUTION.md` / `metadata/fields.yaml` / `references/media/image-gen-guide.md` / `references/downstream-integration.md`：路由入树 + 字段注册 + 交叉链接 + 版本矩阵

**D0 实测钉定（2026-09-29，Windows / arkcli v1.0.1）**：
- **通道**：`--input 'ref:file://D:/<正斜杠路径>'`（两斜杠 + 盘符）✅ 实测通过（单 / 双参考）；`@路径` 全系 ✗（invalid port，v1.0.1 未修复）；三斜杠 `file:///` ✗；`data:` ✗
- **参数**：Seedream 4.5 `--modality image` / `--size 2048x2048`（下限 ≈3.69M px）/ 多参考 ✓ / 输出固定名 `ark-gen.jpeg`（须改名）/「AI生成」水印不可去（`--watermark=false` 无效）
- **陷阱**：dry-run `validated: true` 不检验真实可跑性（以真实运行为准）；`arkcli docs *` 需 ARK_DOCS_MCP_URL（未配置）
- **成本**：2 张测试图（批准预算内）

**影响范围**：12 个文件（+325/−32，不含本条目）。

**迁移**：无破坏性变更（新字段全 optional；旧项目零迁移；first_frame 缺失仅软警告）。

---
---

## [0.31.0] — 2026-09-28

### 批次 C：参考图引用链 + 免版权图源 + 编译确认 + 模型选择前置

**背景**：猫游广州实测反馈（2026-06-30）与四轮审计（§七-§十一）的三大优化——参考图全链路显式引用、免版权实景图源、Phase 7.5 编译确认 + 模型选择前置。批次 A/B 债务清偿后在干净基线上实施（决策 1-11 全数落地）。

**新增**：
- `assets/schemas/project-state.json`：顶层 `file_registry`（optional）——全管线参考图注册表（file_id / local_path / role / weight / source / credit / origin_url）；`model_compilation.file_registry` 保留为旧路径（双轨读取兼容）
- `assets/templates/export/script-compilation.html`：编译预览确认页模板（独立 HTML，方案 A）
- `references/free-image-sources.md`：免版权图源指南——搜索降级链（Wikimedia Commons 免 key → Unsplash/Pexels/Pixabay 会话级 key → 兜底提示用户补充）+ 来源标注 + 下载本地化纪律
- `references/reference-image-over-text.md`：参考图引用链权威源（registry 迁入 + 新增「全管线执行纪律」节：逐 Phase 规则 + 编译器检测规则）

**修改**：
- `references/pipelines/default.md`：Phase 7.5 步骤 7-8 改造（导出编译预览 HTML → 用户二次确认）；Phase 7 子步骤 6.5（模型选择前置）；Phase 6 步骤 4.5（实景参考图获取，可选）；Phase 1 步骤 4c（参考照片登记）；`--mode` 旗标修正（→ `--storyboard` / `--literary`）；双 "3." 编号修正
- `references/model-compiler.md`：§模型选择（编译前置）章节 + file_registry 双轨解析 + 输入表补行
- `references/roles/{art-director,director,dp}.md`：参考图引用纪律（步骤 0 / Vision「参考照片」字段 / DP 不重述参考图内容）
- `scripts/export_html.py`：`--compilation` 编译预览导出（v0.4.0）+ 模板引擎条件块修复（each 内嵌套 `{{#if}}` 与顶层 if/else——storyboard / literary 导出同受益：标记泄漏与失效条件块消除）
- `scripts/validate_state.py`：Phase 3 WARNING——file_registry 含角色参考图（weight≥0.8）但 characters 未引用（非 BLOCKING，决策 4/B）
- `SKILL.md`：管线描述四点更新（file_registry / 实景图源 / 模型选择 / 编译预览导出）。注：按用户 2026-09-28 指示不再强制 ≤3,000 字符（效果优先），本版净 +174（G4 处置更新）
- `metadata/fields.yaml`：顶层 file_registry 注册 + 旧行双轨标注
- `CONSTITUTION.md`：目录布局补录 3 项（script-compilation / free-image-sources / reference-image-over-text）

**影响范围**：14 个文件（+685/−38，不含本条目）。全部为 additive / 缺陷修复类变更。

**迁移**：无破坏性变更。file_registry 双轨读取兼容（旧项目 `model_compilation.file_registry` 零迁移；P0#9 迁移脚本不纳入）；旧命名 deprecated 双轨声明维持。

---
---

## [0.30.4] — 2026-09-28

### Schema 还债收尾 + 治理残余清理 — 补记批次 A · 小修 N2-N5 · N6 对齐 · 布局补录

**背景**：四轮审计确认 schema 与代码/模板/门禁三层失配、目录布局与磁盘现状漂移、旧命名残留于 7 个角色/管线文档。批次 A（`9cdc96c`）已补 5 处定义但未入本日志；本版完成全部剩余还债并统一补记。

**补记（批次 A，9cdc96c）**：
- `assets/schemas/project-state.json`：补 5 处定义——`director_notes.has_characters`（三态 bool/null）、`visual_dev.style_direction`、`palette[].visual_cause` + `visual_dev.visual_cause`（双写兼容）、`scene_composition`（完整子树）、`world_building`（宽容定义）
- `CONSTITUTION.md`：数据流图命名对齐 + 旧命名 deprecated 声明
- `metadata/fields.yaml`：注册 3 条（has_characters / style_direction / palette[].visual_cause）

**修改（本版）**：
- `assets/schemas/project-state.json`：`characters[]` 补 rich 结构（character_id / visual_profile / wardrobe / props / silhouette / generation_notes；visual_profile 支持单角色 object 与群体 array 双形态）；`palette[]` 补场景级结构（scene_id / scene_title / color_temp / mood / 嵌套 palette / rationale / reference）——swatch 与场景级双风格并存
- 旧命名全仓统一（31 处 / 25 行 / 7 文件）：`color_palette→palette`、`mood_references→style_refs`、`character_design→characters`（4 处 `wardrobe.color_palette` 子字段保留）
- `scripts/prompt_assembler.py`：`core_props` 死读修复——读数、输出键名、fallback 模板全统一为 `key_props`（两实测项目冒烟验证通过）
- `CONSTITUTION.md`：目录布局补录 10 项（scripts/validate_state.py、metadata/phase_gates.yaml、README.md、references/meta/、cover-design-guide、downstream-integration、model-compiler、volcano-engine-integration、media/case-study-workflow、cases/assets）；car-commercial 悬空引用占位符化
- `references/downstream-integration.md`：补 volcano-engine-integration 入链（补上缺失入链）
- `metadata/fields.yaml`：palette/characters 描述更新（双风格标注）+ 删除未维护统计块

**影响范围**：13 个文件（+118/−48，不含本条目）。schema 为 additive 双形态定义，其余为文档/注释级改动。

**迁移**：无破坏性变更。旧命名保留双轨读取兼容（deprecated）；`key_props` 输出契约经全仓扫描确认无消费者破坏。

---
---

## [0.30.3] — 2026-06-30

### 封面生成下游集成 — 补齐交叉引用与触发时机声明

**背景**：封面生成（cover-design-guide）缺少触发时机、数据来源与费用属性的显式声明，下游集成文档未标注零费用。

**修改**：
- `references/cover-design-guide.md`：文件头更新——调用时机（Phase 7 确认门禁通过后步骤 7，用户显式选择生成）、数据来源（`project.*` / `visual_dev.*` / `storyboard[]`，Phase 7 确认时就绪）、不依赖 `model_compilation`（Phase 7.5）
- `references/downstream-integration.md`：封面设计节增加触发时机说明 + 零费用标注
- `references/pipelines/default.md`：Phase 7 步骤 7 封面选项增加「建议发布前生成」上下文提示
- `SKILL.md`：版本 0.30.2→0.30.3

**影响范围**：4 个文件（+10/−4），纯文档声明补充，无行为变化。

**迁移**：无破坏性变更。

---
---

## [0.30.2] — 2026-06-30

### Phase 7 导出顺序修复 — 导出移到确认门禁之后

**背景**：导出步骤（分镜技术表 Excel / 文学剧本 HTML）原先位于 Phase 7 确认门禁之前（步骤 4），且未显式询问导出格式。

**修改**：
- `references/pipelines/default.md`：导出步骤从确认门禁前移到确认通过后（步骤 4→步骤 7）；显式询问用户选择导出格式（分镜技术表 Excel / 文学剧本 HTML / 视频封面）；HTML storyboard 已在门禁中生成，不重复导出；步骤编号全链更新（门禁 4→5→6→7 导出→8 Phase 7.5）
- `SKILL.md`：版本 0.30.1→0.30.2
- `CONSTITUTION.md`：版本号同步

**影响范围**：3 个文件（+30/−12），导出时机与询问流程变更（随管线执行生效）。

**迁移**：无破坏性变更。

---
---

## [0.30.1] — 2026-06-29

### Phase 6/7 确认门禁 + Phase 8 预留

**背景**：Phase 6 image_gen 调用为被动「可选」，用户可能错过；Phase 7 缺少确认关卡直接编译；编译后缺乏下游工具引导。

**宪法审计**：三项全票通过（5/5 原则）。Phase 8 未建设仅预留。

**修改**：
- `references/pipelines/default.md`：
  - Phase 6 步骤 5：从「可选调用 image_gen」→ 显式交互询问用户，含跳过后的回退提示
  - Phase 7 步骤 5-7：新增 HTML storyboard 确认门禁——唯一最终确认关卡。四选项（确认/就地修改/定向重生成/完整回退）+ 30s 默认通过
  - 新增 Phase 8 预留（下游工具引导，仅引导不执行，4 条建设约束）
  - 阶段总览图 / 角色矩阵 / Loop 规则 / 跨阶段依赖同步更新
- `SKILL.md`：管线描述「8 阶段 + 1 预留」，版本 0.30.0→0.30.1
- `CONSTITUTION.md`：版本号同步

**信任链**：用户确认的 HTML storyboard 中的参考图 → model_compilation 中的 file_id → Seedance 使用的图。

**影响范围**：0 个角色文件、0 个脚本文件。Phase 8 未建设。

**迁移**：无破坏性变更。

---
---

## [0.30.0] — 2026-06-29

### Phase 7.5 模型编译层 — 新增 Model Compiler

**背景**：Seedance 2.0 4K 实测验证——Creative Package（给人读的）和模型调用指令（给模型消费的）之间存在格式鸿沟。六段式 prompt 编译、5 槽分配、Files API file_id 管理、arkcli --extra-body 构造等操作每次都要手动完成，缺乏系统化机制。

**宪法审计**：五原则全票通过（见 `references/model-compiler.md` §边界声明）。编译器为只读消费者，不修改上游数据，不执行网络请求。

**新增**：
- `references/model-compiler.md`（新建，~500 行）：编译器角色文件。含通用编译流程、六段式 prompt 模板、双层术语翻译表、三套 5 槽分配策略（character/product/graphic）、稀疏输入处理、Narrative Anchor 保留规则、质量标记（GOOD/DEGRADED/INSUFFICIENT）、干跑验证清单、Seedance 2.0 适配章节、扩展指南
- `assets/schemas/project-state.json`：新增 `model_compilation` 字段（含 `file_registry` / `shots[]` / `shot_chain`）+ `$defs.trace_entry`
- `references/pipelines/default.md`：新增完整 Phase 7.5 阶段定义（触发条件、操作序列、审核规则）；角色激活矩阵新增 Model Compiler 列；跨阶段依赖新增一行

**修改**：
- `SKILL.md`：管线描述 7→8 阶段，版本号 0.29.0→0.30.0
- `CONSTITUTION.md`：数据流图新增 Phase 7.5 框，版本号同步
- `metadata/fields.yaml`：注册 `model_compilation` 及其 4 个子字段
- `references/volcano-engine-integration.md`：Muse Video 工作流图新增 Phase 7.5 编译层

**删除**：
- `references/seedance-model-compiler.md`：内容已完全吸收到 `model-compiler.md`

**决策记录**（5/5 全票通过）：
1. Fast-Track 不纳入 Phase 7.5（编译层仅 default pipeline）
2. prompt_trace 存主 JSON（MVP 阶段可追溯性优先）
3. Phase 7 确认后自动进入编译
4. INSUFFICIENT 质量级别暂停等用户确认
5. seedance-model-compiler.md 直接删除

**影响范围**：0 个现有角色文件受影响。Fast-Track 管线不受影响。已有项目向后兼容（`model_compilation` 字段 optional）。

**迁移**：无破坏性变更。现有项目跳过 Phase 7.5 即可。

---
---

## [0.29.0] — 2026-06-29

### AD 角色文件 — CHAI 反主观化规则 (commit 048812d)

**背景**：OpenMontage 架构分析发现其 Anti-Subjective Rule（CMU/Harvard CHAI 研究）——情绪形容词不约束像素，应替换为视觉原因参数。

**修改**：
- `references/roles/art-director.md`：
  - 色调方案模板新增 `visual_cause` 字段，将情绪标签翻译为具体视觉参数（光的方向/色温/强度/大气效果），供 DP 和下游模型编译器直接消费
  - 色调生成算法增加 Step 3b：情绪标签→视觉原因翻译→写入 visual_cause
  - Agent Prompt「你不得」列表新增：禁止只用情绪形容词而不给视觉原因参数

**设计边界**：AD 保留「情绪→颜色」的抽象层级，visual_cause 为附加字段不替代 mood。完整词汇表（visual-vocabulary.md）留给 Phase 7.5 编译器开发时统一建立。

### Phase 3.5 风格定样 — 条件性子阶段 (commit 45e7546)

**背景**：OpenMontage Sample-First 协议——phase 3 产出文字，用户 phase 6 才看到画面。如果风格跑偏，phase 4-5 白做。

**修改**：
- `references/pipelines/default.md`：Phase 3 和 Phase 4 之间新增 Phase 3.5 条件性子阶段——2-3 张场景 moodboard + 每角色 1-2 张概念图，用户看图确认后锁定风格
- `SKILL.md`：管线描述拆为「Phase 3 文字 + Phase 3.5 定样」

### CONSTITUTION 数据流图修正 — 实际管线同步 (commit 99ec965)

**背景**：CON 数据流图自 v0.28.0 未更新，与实际 default.md 不一致（Phase 2-3 标注为并行但实际串行；Phase 4-5 合并但实际分开；缺少 Phase 3.5 和 Phase 5）。

**修改**：
- `CONSTITUTION.md`：数据流图全量重写为 8 阶段独立展开；规则 4「并行阶段」→「串行阶段+Phase 4 内链」；新增规则 5 Phase 3.5 条件性
- `SKILL.md`：版本号 0.28.0 → 0.29.0

### SKILL.md 瘦身 — 回归 ≤3,000 字符路由器 (commits f0e029d + d5e4172)

**背景**：SKILL.md body 4,010 chars，超出宪法限额 34%。案例引用/下游对接/INDEX自动化/禁止事项/产出验证段是参考资料寄居在路由文件中。

**修改**：
- `SKILL.md`：4,010 → 2,664 chars（-34%）——5 个段缩为 1 行指针；禁止事项搬入 CON
- `references/downstream-integration.md`（新建）：合成/视频/图片/音频/封面 5 类下游工具 + 选择指南
- `references/meta/verification-checklist.md`（新建）：CRITICAL/SUGGESTION/NITPICK 三级交付验证清单
- `CONSTITUTION.md`：Forbidden Patterns 7→12 条（含从 SKILL.md 迁入的 5 条 + 新增 2 轮上限）
- `references/pipelines/default.md`：Phase 7 操作序列显式引用 verification-checklist.md（对抗式审查修复）

### 审核严重度分类 — Director REVISE 三级标注 (commit 5923576)

**背景**：OpenMontage Reviewer Protocol — 当前 Director REVISE 不分轻重，逗号问题和色调全错消耗同等的 loop 配额。

**修改**：
- `references/roles/director.md`：
  - 新增 §审核严重度级别：CRITICAL（阻塞性）/ SUGGESTION（质量性）/ NITPICK（打磨性）
  - CRITICAL 2 轮后未修复 → REJECT；SUGGESTION 2 轮后未修复 → APPROVE with conditions
  - NITPICK 不消耗 loop 配额——仅有 NITPICK 时直接 APPROVE
  - REVISE 话术模板 + Agent Prompt 同步更新（finding 前加 `[严重度]` 标签）
- `references/pipelines/default.md`：Loop 规则速查表新增「NITPICK 不消耗 loop」
