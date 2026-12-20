# Gemini 网页端 MCP 润色与审核记录（保留原始请求/回复/回执）

> 要求：稿件必须经 Gemini 网页端 MCP 润色并审核。此目录是全部原始往返，不是摘要替代。
> 成功任务站点：gemini.google.com（bridge web_subagent，Chrome 扩展桥接）。时间：2026-12-20 CST。

## 结论

**第 2 轮审核 PASS，10 项修复全部闭合，无硬伤，允许进入配音与动画制作。** 新版 v2_human_cut 严格按 PASS 稿逐字生产（仅把数字/英文规范成 TTS 友好读法；屏幕 sub_text 保留审核稿字面）。

四维简分：**观看欲 9.0｜口播数据分工 9.2｜事实准确 9.2｜结构节奏 9.0**。
PASS 原文见 10_audit_round2_PASS.md，回执见 10_audit_round2_receipt.json（task_id 78174dd0-537c-4e8a-b865-ff7f3a12ae80）。

## 流程时间线（先润色 → 自查/修硬伤 → 复审 → PASS 后才配音制作）

| 步骤 | task_id | 结果 | 文件 |
|---|---|---|---|
| 1. 送 Gemini 网页端润色 | 001b65f8-c674-46a3-8cdc-408588ff13a7 | done，返回润色稿 | 01_polish_prompt.txt / 01_polish_response.md / 01_polish_receipt.json |
| 2. 整理润色后的候选稿 v3 | — | — | 02_script_candidate_v3.md |
| 3. 第 1 轮审核 | d8ae0943-087a-467c-a55f-4ddafd6a6de4 | **FAIL**（不得直接制作） | 03_audit_prompt.txt / 04_audit_response_FAIL.md / 04_audit_receipt.json |
| 4. 逐项修复 10 个阻塞/硬伤，改出 v4 | — | 全部闭合计划 | 05_script_v4_after_audit.md / 06_fail_actions.md |
| 5. 复审尝试（长请求） | 6b51593a-…、1c5dfcd5-… | 客户端等待约 420 s 超时，**没有拿到审核结果**（非 PASS、非 FAIL） | 请求存档 07_audit_round2_prompt.txt；未产生可用结论 |
| 6. 精简复审重试 | 78174dd0-537c-4e8a-b865-ff7f3a12ae80 | **PASS**（约 90.8 s） | 09_audit_round2_short_prompt.txt / 10_audit_round2_PASS.md / 10_audit_round2_receipt.json |
| 7. 才进入 TTS、配乐、动效渲染 | — | 本机既有 CosyVoice2 + PIL/ffmpeg；初混误用 Edge-TTS 被用户否决后，已按 channel_assets/host_voice_ref.wav 重配并重混 | 见 v2_human_cut/ 与主 README |

## 第 1 轮 FAIL 根因与修复（实际执行记录）

1. 一致率 96.85/96.90 被错放真实部署回执 → 只留 S3 对照动画脚注，并标明“部署记录参考口径，非本期独立评测”。
2. “很快找回”不准确 → S4 改为 128K 也要等一分半出头；1M 等待明确写出“五分钟、十分钟、二十分钟，一路熬过二十六分半”。
3. S5“字数”和 tokens 图表口径错位 → 改为“输入长度连两倍都不到”，图表标 prompt_tokens ×1.97。
4. 26:32 没标 Prefill → 全片/封面统一“Prefill 首字等待 26:32”；端到端另写 26:39。
5. GB 与 GiB 混用 → 预算用 GiB，13.3/6.7 GB 标为素材十进制约数，并说明约 6.5 GiB KV 是实测总占用差额估算。
6. S7 无依据推断 → 改为 /props 实测 modalities.vision=false，本次 1M 服务全程未加载视觉、只跑纯文本。
7. 日志/命令字面未核验 → 逐条对照 demo.cast、needle-1m.log；只使用字面出现过的 hello、health、needle_found=True、answer: GLIMMER-7741-DELTA 等。
8. 章节名过火 → S1 平实“模型说 32G 装不下”。
9. 封面过载 → 仅保留显存占用 92.4% / Prefill 首字等待 26:32 两组主指标；去掉 1,029,453 tokens/找回校验码小字；去掉“魔改”，统一 vGPU-32GB（识别 RTX 4080 SUPER）。
10. 标题 → 采用主标题“32G显存硬开100万上下文：30B模型说装不下，结果自己装进去了”，另留两条备选。

## 第 2 轮 PASS 红线及成片落实

- **严防回退静态 PPT**：S2 终端素材 demo.mp4 全幅作主体并配真实部署回执动效；S3–S6 全部真动态（52 格矩阵→13/39 分区/滑窗流→预算条→超支条；长卷滚动/埋针/秒表；比例条/速度阶梯/时间账单；对话堆积→档案员投喂/咖啡/答案落桌）。已对照母版 QA 联系表逐场检查。
- **守住角标与原貌**：S1 底部“真实 API 输出·界面为回执排版”；S2 底栏“实机命令重演·原始素材 demo.mp4（部署后复录，原部署未录屏）”；S3 脚注“来源：部署记录参考口径，非本期独立评测”；未修改 demo.cast / needle-1m.log 原文件。
- **S4 留足气口**：录音为频道既定参考声线（channel_assets/host_voice_ref.wav，本机 CosyVoice2 零样本），按审核稿保留 beat 起停；“五分钟，十分钟，二十分钟，一路熬过二十六分半”所在 beat 有 1.05 s 尾部停顿，并配 26:32 大表/环形进度与 5/10/15/20/26:32 刻度。（v2 初混曾误用 Edge-TTS +22%，已作废重配；稿子未改。）
- **S3 补标 KV Heads = 2**：在 13 全局/39 SWA 图解区与 SWA 窗口标签同时出现。
- **封面**：只保留两组主指标 92.4% / 26:32，无期号，无旧版信息卡风；缩略图由同源 1920×1080 缩到 1280×720。
- **标题**：主标题按审核稿采用，无 EP 前缀。

## 原始文件

- 01_polish_prompt.txt, 01_polish_response.md — 润色请求与 Gemini 原文回复
- 02_script_candidate_v3.md — 润色稿候选
- 03_audit_prompt.txt, 04_audit_response_FAIL.md, 04_audit_receipt.json — 第 1 轮原始审核与 FAIL 回执
- 05_script_v4_after_audit.md — 修复后的 V4 审核稿（最终生产母稿）
- 06_fail_actions.md — 修复记录
- 07_audit_round2_prompt.txt, 08_audit_round2_retry_prompt.txt — 长请求超时版本存档（未得结果）
- 09_audit_round2_short_prompt.txt, 10_audit_round2_PASS.md, 10_audit_round2_receipt.json — 最终 PASS 请求/回复/回执
- 结构化生产母本：v2_human_cut/v2_segments.json（8 场 35 beats，sub_text 与审核稿一致；TTS 输入仅数字/英文读法规范化）
