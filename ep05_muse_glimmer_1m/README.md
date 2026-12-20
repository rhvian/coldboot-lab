# EP.05 · 32G 显存硬开 100 万上下文（Muse Glimmer 1.5 实测 · v2 Human Cut）

> 对应频道「冷启动实验室」EP.05。公开标题、封面、片内 header 均**不含期号前缀**；本目录沿用期数索引与文件名作归档。
> **当前归档为 v2 Human Cut（重做版）。** 早先 commit 589c2a7 的 v1 静态卡版本已被用户否决，不再代表本期内容；v1 母版/封面/说明不再作为交付归档。v2 的母版、审核记录、脚本与报告均在当前 HEAD。
> **音色更正（晚于 v2 初版）：** 初版 v2 曾误用 Edge-TTS YunjianNeural，已被用户否决；当前 HEAD 已用频道既定参考 `channel_assets/host_voice_ref.wav`（6.05 s）经本机既有 CosyVoice2-0.5B zero-shot 重配 35 beats 并重混母版（commit f92ca15 是错误声线草稿，仅留 git 历史）；画面、字幕、审稿字句未改。

一句话结论：**装得下，只是入场券；跑得完，才算数。** 一张 32G 的 vGPU 硬开 100 万上下文，30B 模型回嘴说“装不下”，下一秒它自己已经住进去了；但让它把长文从头读到尾再吐出答案，要干等 **26 分 32 秒（Prefill）**，端到端 **26 分 39 秒**。

## 这一版是什么

- **v2 Human Cut（既定声线版）**：Gemini 网页端 MCP 润色 + 审核 PASS 后的 8 场 / 35 beats 动态剪辑，全长 **5:24.77**（1920×1080 / 30 fps / H.264+AAC 48 kHz stereo，29,998,446 B，母版 SHA-256 73c074bec9f2f28b60e89e59d1fe298a2b6cc7e876605bd8675bf161e2276a9b）。
- **口播声线**：`channel_assets/host_voice_ref.wav`（6.05 s；sha256 78547901…3051be）→ 本机 `D:\AI\CosyVoice2-0.5B` zero-shot（既定本地声线路线；speed 1.10）→ 35 beats 逐条保音高对回审核稿原拍点（atempo 0.743–1.250，均值 0.956）；非 Edge-TTS，也非真人新录音。
- **口播不报账，画面做展示**：S2 以用户提供的真实部署命令重演录屏 demo.mp4（31.32 s）作全幅主体，底部只留来源条，下载/编译回执用动效在留白处出现；S3–S6 是动态账本/长卷/秒表/配乐；不是静态信息卡 PPT。
- **审核先 FAIL 后 PASS**：润色 → 第 1 轮 FAIL → 10 项修复 → 长请求超时无结论 → 精简复审 PASS → 才配音制作。所有原始请求/回复/回执在 review/gemini_web_mcp/（含 README 索引与 PASS 红线落实）。

## 媒体文件（media/）

| 文件 | 说明 |
|---|---|
| EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4 | 最终母版 Clean（既定频道声线），无烧录字幕；9743 帧（画面未改）；视频 324.766667 s，音频 324.762 s；AAC 48k stereo ~193.6k；mean −17.8 dB / max −0.5 dB；全片 ffmpeg 解码 exit 0 |
| EP05_MuseGlimmer_1M_HumanCut_v2_Cover.jpg | 1920×1080 新封面：32G 显卡/硬开 100 万上下文；主指标仅 VRAM 92.4% 与 Prefill 26:32；无期号 |
| EP05_MuseGlimmer_1M_HumanCut_v2_Thumbnail_1280x720.jpg | 同源缩略图 |
| EP05_MuseGlimmer_1M_HumanCut_v2_zh.srt | 98 条审核稿中文字幕（beat 内按标点/字数分配，不是 ASR 词级） |
| EP05_MuseGlimmer_1M_HumanCut_v2_QA.jpg | 4×6 共 24 个关键状态 QA 联系表 |
| EP05_MuseGlimmer_1M_HumanCut_v2_manifest.json | 规格、分场时间线、SHA-256、来源与审核索引 |

新标题：**32G显存硬开100万上下文：30B模型说装不下，结果自己装进去了**
备选：单卡32G跑30B开满100万上下文：真捞回了针，代价是干等26分钟 / 32G显卡硬塞100万上下文什么体验？没爆显存，但全拿时间还了债。
发布文案、章节点（8 场）、标签、置顶评论、AI 声明在 release/。

## 核心实测（同证据包，片内只展示）

| 项目 | 数值 | 口径 |
|---|---|---|
| 真 1M 启动/显存 | n_ctx=1,048,576；占用 30,281 / 32,760 MiB ≈ 92.4%；余≈2.4 GiB | 实测 |
| 预算 | Q6_K 21.3 GiB + q8_0 KV ≈6.5 GiB + 缓冲 ≈1.8 GiB ≈29.6 GiB ≤32.0 GiB | 部署预算+实测差额估算 |
| Q8 对照 | 27.6+≈6.5≈34.1 GiB >32.0 GiB（未计视觉 3.85 GB） | 容量账 |
| 结构/KV | 52层=13全局+39 SWA(2048)，KV Heads=2；1M FP16 KV≈13.3 GB→q8_0≈6.7 GB | 部署记录/素材十进制约数 |
| 一致率 | Q6_K 96.85% vs Q8_0 96.90% | 部署记录参考口径，非本期独立评测；仅 S3 脚注 |
| 下载/编译（画面回执） | Q6_K 22.87 GB/52:00；mmproj 3.85 GB/08:44；af0cdb0、sm_89、BUILD_OK；自写 16 连接≈7.4 MB/s | 部署日志 |
| 128K 档 | 148,941 tokens；Prefill 91.3 s；decode 21.8；端到端 94.3 s；找回 | needle-128k.log |
| 512K 档 | 523,341 tokens；Prefill 529.1 s (8:49.1)；decode 14.1；端到端 534.4 s；找回 | needle-512k.log |
| 真 1M 档 | 1,029,453 tokens；**Prefill 26:32 =1,591.6 s**；decode 9.4 tok/s；**端到端 26:39 =1,598.6 s**；找回 GLIMMER-7741-DELTA | needle-1m.log |
| 缩放 | 512K→1M：tokens×1.97，Prefill×3.01，decode 21.8→14.1→9.4 | 回执计算 |

## 诚实边界

- 只测了同一枚针、约 10% 单一深度、单次单问题；任意其他深度/位置、多针多跳、跨文档综合推理未测。找回一枚校验码是局部召回，不等于读懂/总结/推理百万字。
- 视觉投影 mmproj 已下载在盘，但本次 1M 服务全程未加载视觉；/props 实测 modalities.vision=false。带图能力/画质/速度未测。
- 跨轮前缀缓存复用、功耗、温度、长稳未测；不要把冷启动 prefill 当热缓存承诺。
- 模型自称 Meta AI / Muse Spark 只作真实输出实录，不能证明权重来源或可靠性；片中仅以它“KV 缓存才是大头”说对了作反讽对照。
- 默认 xhigh 早期冒烟与低温复测（410 vs 151 tokens）、low 短输入速度等在 evidence/ 与简介保留；正片未展开，不简化为 xhigh 必失败。
- 结论仅限本次单槽位 32GB vGPU + Q6_K + q8_0 KV + llama.cpp；GB/GiB 来源口径已分开标注。

## 归档结构

```
ep05_muse_glimmer_1m/
├── README.md                       本文件
├── production_report.md            新版制作/审核/QA 完整报告
├── narration_segments.json         审核稿 8 场 35 beats
├── media/                          v2 母版、封面、缩略图、SRT、QA、manifest
├── release/                        新标题/备选/简介/8章节/标签/置顶/元数据
├── review/gemini_web_mcp/          润色原始往返、FAIL、10项修复、超时存档、PASS原文与回执
├── scripts/v2_human_cut/           TTS/时间轴/动效/渲染/混音/SRT/封面/复现说明 + audio_beats + timeline
├── evidence/                       原始实测 results/verification/remote 日志（保留）
└── materials/                      final 素材包（demo.mp4/cast/DEPLOY-LOG 等；旧 pre-run 清单仅作版本对照）
```

## 复现（在 scripts/v2_human_cut/ 内；Windows + Python3 + Pillow/numpy + ffmpeg + 本机 D:\AI\CosyVoice2-0.5B py312）

- 既定声线：v2_tts_cosy.py 读取 reference/host_voice_ref.wav（即 channel_assets 的同一参考音）+ v2_segments.json 的 35 beats，用既有 CosyVoice2-0.5B zero-shot（speed=1.10，6 进程 CPU，约 18 分钟）→ work/cosy_raw；v2_retime_cosy.py 逐条保音高 atempo 到原时间窗 → audio_beats/*.mp3（35 个全替换）。远程 TTS 机已关机/不可达，本次没重连。
- v2_audio.py 拼接时间线并合成 96 BPM 原创程序化氛围底乐、ducking 混音 → work/mix_full_48k_stereo.wav；v2_finalize.py 用已渲染 clips/s1..s8 重 concat+mux（画面不动）。
- 如需重建画面：v2_render.py all 会自动从 materials/final/demo.mp4 抽取 work/demo_frames（若缺），8 场并行 1920×1080 30fps libx264；v2_srt.py / v2_cover.py 生成字幕与封面。
- 内容复核：work/asr_cosy.json（faster-whisper-small 对本机既定声线口播全片，195 段）与 work/cosy_retime_report.json（raw/目标/tempo 逐条）。
- 若修改任何实质口播或事实口径：先改 v2_segments.json 再重送 Gemini 审核 PASS，然后才重做 TTS/渲染；声线只能用频道既定参考（不要再擅自换 Edge 等声线）。

## 状态

- 本地归档与制作完成，**未上传 YouTube / B站，未改频道线上内容**；上传由用户审阅后执行。
- 不含 SSH 口令或密钥；review/scripts 为文本/音频/图形代码。原始素材中的主机地址仅保留在既有 evidence/materials 日志上下文。
