# 看门狗状态页 — 现有实现说明（请在此基础上重新设计得更好看）

## 这是什么
三个 Muse 账号（大号 dahao / 副手 fushou / 执行号 zhixing）各有一个自动审批守护进程，
每台机器每小时跑一次 `push-status.py`，把状态 JSON 推到 Cloudflare Worker 中转
（`status-relay-worker.js`，存 R2），状态页每小时拉取中转 JSON 显示。
全程零 AI 额度：纯脚本推送 + 页面拉取。页面本身是 Muse 空间应用（双页版），
源码不在本包内；本包给的是推送脚本、中转代码和完整数据结构，
请按这个数据结构设计一个新的静态前端页面（HTML/CSS/JS 单文件即可），
数据用示例 JSON 填充演示即可，真实拉取地址涉及密钥不提供。

## 页面现有结构（双页）
- 顶部：总览「3/3 健康」+ 最后更新时间
- 页签一「驻守与轨迹」：每账号一张卡，含
  - 运行状态（healthy 徽标）、守护/mihomo 服务状态、守护启动时间
  - 连接/登录状态（connection.connected / subscribed / last_connected_at）
  - 网络：当前出口节点 proxy_now、节点列表 nodes[]（name/alive/delay_ms）、
    muse.ai 探针 muse_probe（ok/ms/status）
  - 脚本版本 script_version、心跳（推送时冻结的 daemon_last_proof_age_sec）、推送时间 checked_at
  - 待审批 pending_count、最近决策耗时 last_decision_ms、今日决策数 today_decisions、
    今日平均决策耗时 today_avg_decision_ms
  - 异常/恢复时间线 anomalies[]、最近日志 recent_logs[]（20 条）
- 页签二「检测与历史」：
  - 「拉取最新推送」按钮（只是拉中转已有数据，不是现场检测，需如实标注）
  - 延迟趋势折线图（历史快照的节点延迟/muse 探针耗时，缺数据断线不补）
  - 最近 24 条历史检测记录列表

## 数据结构（每账号一份，GET 中转返回 {accounts:{dahao:{...}, fushou:{...}, zhixing:{...}}}）
```json
{
  "checked_at": "2026-12-22T19:16:25+08:00",
  "healthy": true,
  "daemon_active": true,
  "mihomo_active": true,
  "daemon_started_at": "Tue 2026-12-22 19:16:19 CST",
  "script_version": "238110b",
  "connection": { "connected": true, "subscribed": true, "last_connected_at": "19:16:24" },
  "global_now": "PROXY",
  "proxy_now": "🇭🇰 香港家宽-muse专用",
  "nodes": [
    { "name": "🇭🇰 香港家宽-muse专用", "alive": true, "delay_ms": 1502 },
    { "name": "香港家宽", "alive": true, "delay_ms": 1460 },
    { "name": "KR韩国家庭-双倍计量", "alive": true, "delay_ms": 1675 },
    { "name": "台湾家宽", "alive": true, "delay_ms": 3540 }
  ],
  "muse_probe": { "ok": true, "ms": 1133, "status": 200 },
  "daemon_last_proof_age_sec": 42,
  "pending_count": 0,
  "last_decision_ms": 1889,
  "today_decisions": 96,
  "today_avg_decision_ms": 1821,
  "schema_version": 2,
  "login_blocked": false,
  "manual_stop": false,
  "stale_pending_count": 0,
  "received_at": "2026-12-22T11:16:26.000Z",
  "push": { "previous_consecutive_failures": 0, "last_push_error": null, "last_push_ok_at": "2026-12-22T18:16:25+08:00" },
  "anomalies": [ { "time": "18:58:43", "kind": "stream_reconnect", "text": "stream_reconnect fetch failed" } ],
  "recent_logs": [ { "time": "19:16:25", "source": "守护", "text": "subscribed_push" } ]
}
```
字段可能为 null（取不到就不编造），前端要能优雅显示「—」。
账号没推送过时整段为空，要有诚实空状态。超过 65 分钟没推送标黄提醒：
优先用 Worker 写入的服务器时间 `received_at` 判断（不受推送机器时钟/时区影响），
没有时才解析 `checked_at`（ISO8601 带 +08:00）。每小时一推 + 65 分钟阈值意味着
单次推送失败就会标黄，这是预期口径；推送脚本已做 3 次重试降低误黄。
时间按北京时间显示。节点名单每次现读推送数据，不要写死。
`healthy` 定义：守护+mihomo active、GLOBAL=PROXY、当前节点 alive、连接证据
在 12 分钟内、且无 LOGIN_BLOCKED/人工停止；muse_probe 单列展示、不进 healthy。
`script_version`/`daemon_repo_version` 是 muse-team-kit 仓库 HEAD，不是推送脚本版本。
`login_blocked`/`manual_stop` 为 true 时页面应显示阻断/人工停状态，不要只显示故障。
GET 中转返回 `{accounts:{...}, history:{dahao:[...], fushou:[...], zhixing:[...]}}`，
history 为每账号最近 48 次推送摘要（checked_at/received_at/healthy/proxy_now/
delay_ms/probe_ms/pending_count），趋势图与最近 24 条记录用它，不要靠 localStorage。
旧 legacy 数据（status.json）超过 2 小时视为无数据，与页面 65 分钟标黄是两层口径。

## 设计诉求
- 手机优先（主要在手机上看），窄屏不溢出；同时适配桌面宽屏
- 深色/浅色都好看
- 一眼看清：谁健康谁异常、当前走哪个节点、延迟多少
- 延迟趋势图、健康状态带（最近 N 次推送的健康格子）可以做得更精致
- 不要假装有「一键现场检测」——没有回命令通道，刷新只是拉最新推送
