# 发给小号 Muse 的安装提示词

把下面整段复制发给目标 Muse 即可：

```text
帮我把 muse-kit 一次性装好，仓库是公开仓 https://github.com/bfzyd/muse-kit

1. 先核查现状：~/workspace/custom-skills、~/workspace/custom-connectors 里已有什么，~/AGENTS.md、~/SOUL.md 是否已有内容，有冲突先列给我看，不要直接覆盖我没确认的东西（install.sh 本身会备份被覆盖文件）。
2. git clone https://github.com/bfzyd/muse-kit.git ~/workspace/muse-kit（已存在就 git pull），然后 bash ~/workspace/muse-kit/install.sh。
3. 装完验收并汇报：custom-skills 里 16 个技能齐不齐、custom-connectors 里 10 个连接器齐不齐、prompts 是否已就位、scripts 是否可执行。逐项报实际结果，不要只说装好了。
4. 仓库里没有密钥，这是故意的：Moark、Fish Audio、Tavily、dl.new、wanai8、Telegram、Cloudflare 的 API Key（QQ 邮箱授权码、2.5channel 凭据按各自 CONNECTOR.md 补） 等我逐个通过安全存储给你，不要让我把 Key 发在聊天里，也不要自己编。
5. Cloudflare 两个连接器是模板，占位符 <your-email@example.com>、<ACCOUNT_OR_ZONE_ID> 等我给你自己账号的值再替换，不要套用别人的账号信息。
6. 自动审批本体不在这个仓里，需要时按 he1pu/muse-team-kit 的 start.md 装；本仓的 heal/看门狗脚本先就位即可，不要擅自启用守护进程，等我确认。
```
