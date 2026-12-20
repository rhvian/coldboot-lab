# ep05_muse_glimmer · 32G 显存硬开 100 万上下文（v2 Human Cut）

> 冷启动实验室 · 真机实测档案。**当前唯一交付版是 v2 Human Cut。**  
> 状态：Gemini 网页端 MCP 润色 + 审核 PASS；成片已通过本机全片解码、音画与联系表 QA；**已公开发布**：YouTube [https://youtu.be/a-ap738Q4lY]（video_id `a-ap738Q4lY`）与 B站 [https://www.bilibili.com/video/BV1U8UxztEqF]（`BV1U8UxztEqF`）均已核验公开。
> **音色已恢复频道既定声线**：`channel_assets/host_voice_ref.wav`（6.05 s）经本机既有 CosyVoice2-0.5B zero-shot 重配合成；此前误用 Edge-TTS 的 v2 初混已作废并移入 `archive_rejected_edge_voice/`。

## 先看交付物：05_export/

| 文件 | 规格 | 用途 |
|---|---|---|
| [EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4](05_export/EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4) | 1920×1080 / 30 fps / H.264+AAC 48 kHz 立体声 / **5:24.77**（9743 帧，音轨 324.762 s） / 29,998,446 B | 成片母版（Clean，无烧录字幕；内含 98 条外挂字幕） |
| [EP05_MuseGlimmer_1M_HumanCut_v2_Cover.jpg](05_export/EP05_MuseGlimmer_1M_HumanCut_v2_Cover.jpg) | 1920×1080 JPEG | 新封面 |
| [EP05_MuseGlimmer_1M_HumanCut_v2_Thumbnail_1280x720.jpg](05_export/EP05_MuseGlimmer_1M_HumanCut_v2_Thumbnail_1280x720.jpg) | 1280×720 JPEG | 平台缩略图 |
| [EP05_MuseGlimmer_1M_HumanCut_v2_zh.srt](05_export/EP05_MuseGlimmer_1M_HumanCut_v2_zh.srt) | UTF-8，98 条 | 新审核稿中文字幕 |
| [EP05_MuseGlimmer_1M_HumanCut_v2_QA.jpg](05_export/EP05_MuseGlimmer_1M_HumanCut_v2_QA.jpg) | 1920×1620，4×6 | 全片 24 个关键状态联系表 |
| [EP05_MuseGlimmer_1M_HumanCut_v2_manifest.json](05_export/EP05_MuseGlimmer_1M_HumanCut_v2_manifest.json) | JSON | 规格、8 场时间线、SHA-256 与来源清单 |

母版 SHA-256：`73c074bec9f2f28b60e89e59d1fe298a2b6cc7e876605bd8675bf161e2276a9b`；其余文件哈希见 manifest。

发布文案在 [delivery/](delivery/)：主标题/两条备选、简介、8 个章节点、标签、置顶评论、AI 声明与审核证据索引；[upload_metadata_ep05.json](delivery/upload_metadata_ep05.json) 当前状态为 `v2_human_cut_ready_for_review_local_only_not_uploaded`。

## 为什么是 v2：旧版被否决，没有拿半成品交付

- 第 5 期初版（v1）是 14 段静态信息卡 + 口播逐项念下载时长/显存/速度，用户审查后明确否决：“全程 PPT？全程汇报工作？这是给人类观看的视频？？？”  
  **v1 已从交付目录撤下**，仅在 [archive_rejected_v1_ppt/](archive_rejected_v1_ppt/) 留档供追责/对照，**不得上传、不得对外当交付版**。
- 重做前先送 Gemini 网页端 MCP 润色，再送审核。第 1 轮审核 **FAIL**；逐项修复 10 个硬伤后第 2 轮 **PASS**，之后才进入 TTS、配乐、动效渲染。完整原始请求/回复/回执见 [delivery/gemini_review/](delivery/gemini_review/README.md)。
- v2 的原则：**数字、部署时长、显存账交给画面；口播负责故事、悬念、反差和情绪落点。** 用户给的 `materials/final/demo.mp4` 真实部署命令重演素材，成为 S2 的全幅主体，而不是背景装饰。
- **音色事故与修复**：v2 初混错误改用 Edge-TTS 的 YunjianNeural 声线，被用户指出后作废；现已用频道 `channel_assets/host_voice_ref.wav`（用户再次指明）经本机既有 CosyVoice2-0.5B（`D:\AI\CosyVoice2-0.5B`）zero-shot 重配全部 35 beats，逐条保持音高对齐回原拍点；画面、字幕、章节、审核稿一字未改，母版重混并重新 QA。旧错误音轨只留在 `archive_rejected_edge_voice/`，不得交付。

## 新版讲什么（8 场 / 35 beats / 5:25）

| 起点 | 场 | 口播与画面分工（不是逐字稿） |
|---|---|---|
| 00:00 | S1 冷开场｜模型说 32G 装不下 | 先听模型自己说：答对 84×3/2，自称 Meta AI，被追问改口 Muse Spark；它断言 32G 装不下、KV 缓存才是大头。反转：说这话时它已住在一张 32G 卡里。真实 API 输出，界面为回执排版。 |
| 00:52 | S2 硬塞进场｜用户素材做主体 | 全幅播放 `demo.mp4`（部署后命令重演，底栏长期标注原部署未录屏）；底部部署回执动效显示 Q6_K 22.87 GB/52:00、mmproj 3.85 GB/08:44、llama.cpp sm_89 BUILD_OK。素材结束后转“凭什么没当场炸掉？”与真实 n_ctx/显存读数。 |
| 01:33 | S3 为什么没爆｜注意力账本 | 52 格矩阵先演示“若每层全记”会撑爆的假设；再亮 13 全局层（背全本）+ 39 滑动窗口层（只看最近 2048 token），标 KV Heads=2；KV 13.3→6.7 GB 对半切；预算条 Q6_K 21.3 + KV≈6.5 + 缓冲≈1.8 ≈29.6 GiB≤32.0 GiB；Q8_0 27.6+6.5≈34.1 GiB 冲出红线（未计视觉）。 |
| 02:18 | S4 笨办法验货｜大海捞针 | 亮绿灯不等于能干活；构造极长填充文示意，在约 10% 深度高亮唯一的“紫色灯塔的校验码是 GLIMMER-7741-DELTA”，结尾只问校验码；128K/512K 两档真实回执；真 1M 用秒表、环形进度与 5/10/15/20/26:32 刻度扛过等待；最后大字跳出 GLIMMER-7741-DELTA 与 needle_found=True，附原始日志摘录。 |
| 03:15 | S5 账单在后面｜省下的是显存，还回去的是分钟 | 输入 523,341→1,029,453 tokens（×1.97）vs Prefill 529.1→1,591.6 s（×3.01）；decode 21.8→14.1→9.4 tok/s 掉到 10 以下；“显存省下来了 / 时间还回去了”最终账单。 |
| 03:50 | S6 适合干什么｜慢读档案员 | 秒回聊天搭子/连改十版会陷入巨大等待（夸张示意，明确标“多轮修改现场（示意）”）；档案员场景：一整柜日志/手册/访谈投喂，留一个问题纸条，去泡茶，回来答案正好在桌上；收束为 离线 / 单次 / 重查不重聊。 |
| 04:24 | S7 没测的边界｜先把底交清 | 长文位置图：只测了约 10% 的一枚针；其他深度、多针多跳、跨文档综合推理灰显未测；找回≠读懂；“/props → modalities.vision=false” 的视觉未加载实测；跨轮缓存复用/功耗/温度未测；模型自述仅实录不可证明来源。 |
| 05:01 | S8 收尾｜装得下只是入场券 | 回放开头两套自述与“32G 装不下”的赌注（都错）；它说对“KV 缓存才是大头”；显存→时间交换动画接回省下的显存如何换成墙上的分钟；终卡“装得下，只是入场券。跑得完，才算数。”品牌落版。 |

章节名与精确起点见 [delivery/chapters.txt](delivery/chapters.txt)。完整审核稿见 [delivery/gemini_review/05_script_v4_after_audit.md](delivery/gemini_review/05_script_v4_after_audit.md) 与 [v2_human_cut/v2_segments.json](v2_human_cut/v2_segments.json)。

## 审核流程：先润色 → 修 FAIL → PASS → 才制作

| 环节 | 任务/结果 |
|---|---|
| Gemini 网页端 MCP 润色 | task 001b65f8-c674-46a3-8cdc-408588ff13a7；回复与请求在 delivery/gemini_review/01_* |
| 第 1 轮审核 | task d8ae0943-087a-467c-a55f-4ddafd6a6de4：**FAIL**；10 个阻塞/硬伤见 04_audit_response_FAIL.md 与 06_fail_actions.md |
| 长请求复审重试 | 两次客户端等待约 420 s 超时，没有结果；不能当 PASS |
| 精简复审 | task 78174dd0-537c-4e8a-b865-ff7f3a12ae80：**PASS**（约 90.8 s） |
| PASS 红线落实 | S2 真素材主体/S3-S6 真动态；保留 S1/S2/S3 来源角标并补 KV Heads=2；26:32 只标 Prefill 首字前等待，端到端全片统一 26:39；S4 等待台词不被压速；封面只留 92.4% 与 26:32 两组主指标；新标题无期号。详见 delivery/gemini_review/README.md。 |

## 实测数据（口播与画面共同口径）

| 项目 | 数值 | 口径 |
|---|---|---|
| 环境 | vGPU-32GB（识别 RTX 4080 SUPER，32,760 MiB）；AtomicChat Muse Glimmer 1.5 30B Uncensored；Q6_K 权重 + q8_0 K/V；llama.cpp 单槽位；n_ctx=1,048,576 | 机器与 /props |
| 真 1M 启动/显存 | health ok；占用 30,281 / 32,760 MiB ≈ **92.4%**；余约 2.4 GiB | 实测 |
| 预算 | Q6_K 21.3 GiB + q8_0 KV ≈6.5 GiB + 运行时缓冲 ≈1.8 GiB ≈ 29.6 GiB ≤ 32.0 GiB | 权重/KV 为部署预算，6.5 为实测差额估算 |
| Q8 对照 | 27.6 + ≈6.5 ≈ 34.1 GiB > 32.0 GiB（未计视觉投影 3.85 GB） | 部署记录/容量账 |
| 一致率 | Q6_K 96.85% vs Q8_0 96.90%（差 0.05pt） | 部署记录参考口径，**非本期独立评测**；仅 S3 脚注 |
| 架构/KV | 52 层=13 全局+39 SWA(2048)；KV Heads=2；1M 全量 FP16 KV≈13.3 GB→q8_0≈6.7 GB | 素材/部署记录十进制约数；G/S 色块为数量示意非真实层序 |
| 部署回执 | Q6_K 22.87 GB / 3,120 s（52:00）；mmproj 3.85 GB / 524 s（08:44）；hf-mirror 16 连接分片均速≈7.4 MB/s；af0cdb0/sm_89/BUILD_OK | 真实部署日志（S2 仅画面展示，不口播报账） |
| 针测试 128K | prompt_tokens 148,941；Prefill 91.3 s；decode 21.8 tok/s（63 tok/2.84s）；端到端 94.3 s；找回 | needle-128k.log |
| 针测试 512K | prompt_tokens 523,341；Prefill 529.1 s（8:49.1）；decode 14.1 tok/s；端到端 534.4 s（8:54.4）；找回 | needle-512k.log |
| 针测试真 1M | prompt_tokens 1,029,453；**Prefill 首字等待 1,591.6 s = 26:31.6（显示 26:32）**；decode 9.4 tok/s（53 tok/5.52s）；**端到端 1,598.6 s = 26:38.6（显示 26:39）**；找回 | needle-1m.log |
| 缩放 | 512K→1M：prompt_tokens ×1.97；Prefill ×3.01；decode 21.8→9.4 | 实测回执计算 |

**模型自述**：“我是 Meta AI / 不是，我是 Muse Spark”是实际 API 输出花絮，不能证明权重来源、血缘或可靠性。默认 xhigh 早期冒烟与低温复测（410 vs 151 tokens）等细节保留在 [evidence/measured_results.json](evidence/measured_results.json) 与简介，不是本片主线。

### 诚实边界

- 只测同一枚针、约 10% 单一深度、单次单问题；任意深度/中段/结尾、多针多跳、跨文档综合推理未测。
- 找回校验码是长文局部检索，不等于读懂/总结/推理百万字。
- 视觉投影 mmproj 已下载在盘，但本次 1M 服务全程未加载视觉，/props 显示 modalities.vision=false；带图能力/画质/速度未测。
- 跨轮缓存复用、功耗、温度、长稳未测；冷启动 prefill 不是热缓存或持续吞吐承诺。
- 结论只对应本次单槽位 32GB vGPU、Q6_K+q8_0 KV、llama.cpp 环境。

## 制作与 QA（v2 Human Cut）

- **声线/口播（既定频道声线，已恢复）**：参考 `channel_assets/host_voice_ref.wav`（6.05 s，sha256 `78547901…3051be`；与用户再次发来的参考文件同哈希）；使用本机既有 `D:\AI\CosyVoice2-0.5B`（py312 CPU，torch CPU）zero-shot 合成，prompt_text 沿用 `hearing_commentary` 既定本地声线制作；speed=1.10。35 beats 原始 CosyVoice 语音共 283.50 s，逐条用保音高 atempo（0.743–1.250，平均 0.956）精确对回审核稿原时间窗后共 294.91 s；拍摄内停顿 20.10 s；场景 lead/tail 9.75 s；总 324.762 s。**没有重连已关机的远程 TTS 机器，也没有再自选声线。** 脚本 [v2_human_cut/v2_tts_cosy.py](v2_human_cut/v2_tts_cosy.py)、[v2_retime_cosy.py](v2_human_cut/v2_retime_cosy.py) 与 [v2_audio_durations.json](v2_human_cut/v2_audio_durations.json)。
- **配乐**：原创程序化合成（numpy，96 BPM 暗色 pad + 低频 pulse + 轻拨弦 arp + bar 起点微噪点），非采样/无版权素材；混音随人声 ducking。本次既定声线重混后：母版 mean_volume −17.8 dB、max −0.5 dB；voice raw peak 1.0 → normalized peak 0.93、RMS 0.1288；bed RMS≈0.01377（相对 voice RMS −19 dB 量级，说话时 duck≈0.5）；mix peak 0.9350、RMS 0.1296。脚本 [v2_human_cut/v2_audio.py](v2_human_cut/v2_audio.py)；中间件 [work/mix_full_48k_stereo.wav](v2_human_cut/work/mix_full_48k_stereo.wav)。
- **画面**：全脚本动效 + 素材，无生成式实拍视频；[v2_motion.py](v2_human_cut/v2_motion.py) 共 8 场，PIL 逐帧 1920×1080、libx264 preset fast CRF17、yuv420p；9743 帧（324.7667 s），8 场并行渲染 [v2_render.py](v2_human_cut/v2_render.py)，concat copy + AAC 192k 48k stereo [v2_finalize.py](v2_human_cut/v2_finalize.py)。
- **素材**：S2 全幅取自用户 `materials/final/demo.mp4`（31.32 s；抽取 965 帧，按源时间映射并随内容 y_max 做轻微纵移以防底行裁切；底部留 70 px 信息条标注“实机命令重演 / 原始素材 demo.mp4（部署后复录，原部署未录屏）”）；receipts 只在真实素材顶部留白阶段出现并淡出，不遮终端正文。原 demo.cast 与原始日志未改。
- **字幕**：98 条，按审核稿 beat sub_text 在中文标点切分并条内按字数比例分配；最长 26 字符；无重叠、时间单调，首条 0.55，末条结束 321.662 s（结尾品牌卡无字幕）。并非 ASR 逐词对齐。
- **最终 QA**：ffprobe 视频 h264 yuv420p 1920×1080 avg/r 30/1，9743 帧，324.766667 s（画面帧未改）；音频 AAC 48 kHz stereo 192k，324.762 s；容器 324.766667 s（5:24.77），文件 29,998,446 B。全片 ffmpeg 解码 exit 0；[QA 联系表](05_export/EP05_MuseGlimmer_1M_HumanCut_v2_QA.jpg) 共 24 个关键状态逐场目检；本机 faster-whisper-small 全口播 ASR 复核 195 段、覆盖全片且听到全部叙事节点（含 GLIMMER/Muse/Meta AI 等，机器转写有同音字误差），见 [work/asr_cosy.json](v2_human_cut/work/asr_cosy.json)。完整记录见 [EP05_PRODUCTION_REPORT.md](EP05_PRODUCTION_REPORT.md) 与 [v2_human_cut/work/qa_final/](v2_human_cut/work/qa_final/)。
- **旧版 v1**：已移入 [archive_rejected_v1_ppt/](archive_rejected_v1_ppt/)；其旧标题/描述/封面/母版不再作为交付物。**v2 的 Edge-TTS 初混音轨**仅留 [archive_rejected_edge_voice/](archive_rejected_edge_voice/) 作对照，不交付。

## 目录

```
ep05_muse_glimmer/
├── 05_export/                         唯一交付物（v2 Human Cut 母版/封面/缩略图/SRT/QA/manifest）
├── delivery/                          新版发布文案 + gemini_review/ 原始润色审核记录
├── v2_human_cut/                      v2 生成源：脚本、分 beat 音频、timeline、预览、母版中间件、export
│   ├── README.md                      复现与脚本说明
│   ├── v2_motion.py / v2_render.py / v2_finalize.py / v2_audio.py / v2_srt.py / v2_cover.py / v2_tts_cosy.py / v2_retime_cosy.py / v2_manifest.py
│   ├── v2_segments.json               审核稿 8 场/35 beats + sub_text + TTS 文本
│   ├── audio_beats/b01..b35.mp3       既定频道声线（CosyVoice2+host_voice_ref）分 beat 音频
│   ├── work/                          timeline_raw、demo_frames、mix_wav、previews/qa_final 等中间件
│   └── export/                        渲染直接输出（与 05_export 对应文件同哈希）
├── evidence/                          measured_results.json、verification.md、remote/ 原始日志（只读证据）
├── materials/                         final 素材包（demo.mp4/cast 等）
├── production/                        早期远程工具（密码只用环境变量，不落盘）
├── archive_rejected_v1_ppt/           被否决的 v1（不得交付）
├── archive_rejected_edge_voice/       v2 初混误用的 Edge-TTS 音轨/脚本（被否决，不得交付）
├── EP05_PRODUCTION_REPORT.md          新版制作/审核/QA 报告
└── README.md
```

## 复现（本机，全部离线）

```powershell
cd G:\mycode\ai_video_studio\ep05_muse_glimmer\v2_human_cut
# 1) 已有审核稿 v2_segments.json；用本机既有 CosyVoice2-0.5B + channel_assets/host_voice_ref.wav 合既定声线（约 18 分钟 CPU，无网络）
python v2_tts_cosy.py
# 2) 逐 beat 保音高对回审核稿时间窗（仅换音轨；画面/字幕时间不动）
python v2_retime_cosy.py
# 3) 重新拼口播 + 程序化配乐混音（画面沿用已渲染 clips；如需重渲再执行 v2_render.py all，约 2 分钟）
python v2_audio.py
python v2_finalize.py
# 4) 字幕、封面、QA/清单
python v2_srt.py
python v2_cover.py
python v2_manifest.py
```

> 远程机器已不可达（TCP 探测 REMOTE_SSH_PORT_UNREACHABLE）；以上全部在本机完成，切勿向用户索要或重连远程。旧 v1 的 IndexTTS 远程脚本仅存 archive，不再运行。
