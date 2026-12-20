# EP.05 制作报告与 QA 记录（v2 Human Cut · 重做版）

- 项目：G:\mycode\ai_video_studio\ep05_muse_glimmer
- 日期：2026-12-20（CST）
- 状态：**v2 Human Cut 为本期唯一交付版；Gemini 网页端 MCP 润色并审核 PASS；音色已按用户指正恢复频道既定参考声线并重混；本地全片解码/画面/音频 QA 通过；已发布 YouTube 与 B站并核验公开。**
- 主标题（无期号）：**32G显存硬开100万上下文：30B模型说装不下，结果自己装进去了**

## 0. 为什么重做：v1 被否决，流程被纠正

- 初版 v1（14 段静态信息卡 + 口播逐项报下载/编译时长、显存/速度数据）经用户审查明确否决：“全程 PPT？全程汇报工作？这是给人类观看的视频？” **v1 不再交付**；旧母版、封面和旧文案移入 archive_rejected_v1_ppt/（含旧 05_export、04_cards、04_clips、旧脚本/旧交付元数据），只作对照，不能上传。
- 用户同时要求稿件必须经 Gemini 网页端 MCP 润色和审核。实际流程：先送润色 → 候选稿送审 → **第 1 轮 FAIL** → 逐项修复 10 个阻塞/硬伤 → 长请求复审超时无结果 → **精简复审 PASS** → 才进入配音/动画制作。原始请求、回复、回执全部保留在 delivery/gemini_review/；索引见该目录 README.md。
- 重做原则：素材与画面负责展示数据，口播只负责故事、反差、悬念与落点。用户给的 materials/final/demo.mp4（31.32 s 真实部署命令重演；原部署未录屏）成为 S2 全幅主体；S1 端出真实 API 输出的身份矛盾与“32G 装不下”的赌注；S4 把等待与找回校验码做成高潮；S6 给出慢读档案员的真实使用画风。
- 远程 TTS 机器已不可达（用户此前关机；探测 REMOTE_SSH_PORT_UNREACHABLE）。重做版没有重连远程，也没有向用户索要开机。
- **音色事故与更正（2026-12-20 晚）**：v2 初次成片为图省事擅用本机 Edge-TTS 的 YunjianNeural 声线，用户审查指出“本频道既定的音色呢？错误”——该音轨立即作废，移入 archive_rejected_edge_voice/。随后按用户指明的 channel_assets/host_voice_ref.wav（6.05 s；sha256 78547901…3051be），用本机既有的 D:\AI\CosyVoice2-0.5B zero-shot 重配合部 35 beats（与 hearing_commentary 已交付声线同一参考音/本地既定路线），逐条保音高对回审核稿原拍点；画面帧、字幕、章节、脚本文字全部不动，仅替换音轨并重混母版。

## 1. 交付物（05_export/，与 v2_human_cut/export 同哈希）

| 文件 | 大小 B | SHA-256 |
|---|---:|---|
| EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4 | 29,998,446 | 73c074bec9f2f28b60e89e59d1fe298a2b6cc7e876605bd8675bf161e2276a9b |
| EP05_MuseGlimmer_1M_HumanCut_v2_Cover.jpg | 406,620 | 0f033179c46b8c3df67c6d9e84bd5a5754f42f5a3d3e5d479e85f68658effbda |
| EP05_MuseGlimmer_1M_HumanCut_v2_Thumbnail_1280x720.jpg | 203,587 | 9f1570d28859196bfde2aa7efc032d53d2d3427f1cd7ce87a673bb4bb246417f |
| EP05_MuseGlimmer_1M_HumanCut_v2_zh.srt | 8,370 | bb0e161aafcc27aa6dfa682327c5d48d8a6246716c3ace1d6fab9ad6b04caf96 |
| EP05_MuseGlimmer_1M_HumanCut_v2_QA.jpg | 581,953 | 81cba43cc1eed9526345b5958a67f4cc396ae7be7331cf33b7c0d55730a34fd5 |
| EP05_MuseGlimmer_1M_HumanCut_v2_manifest.json | 4,798 | 由 v2_manifest.py 生成（含上面哈希、声线更正记录与场景时间线） |

发布元数据在 delivery/：title.txt、alt_titles.txt、description.txt、chapters.txt、tags.txt、pinned_comment.txt、upload_metadata_ep05.json；状态 v2_human_cut_ready_for_review_local_only_not_uploaded。

## 2. 审核证据与 PASS 红线落实

- 润色 task 001b65f8-c674-46a3-8cdc-408588ff13a7（Gemini 网页端 MCP 返回润色稿）。
- 第 1 轮审核 task d8ae0943-087a-467c-a55f-4ddafd6a6de4 → **FAIL**。阻塞项与修复记录 06_fail_actions.md：
  1) 96.85/96.90 一致率错放真实部署回执 → 仅 S3 脚注并标“部署记录参考口径，非本期独立评测”。
  2) S4 “很快找回”不准确 → 改“一分半出头”；1M 等待明确写“五分钟，十分钟，二十分钟，一路熬过二十六分半”。
  3) S5 “字数”与 tokens 口径错位 → “输入长度连两倍都不到”，图表标 prompt_tokens ×1.97。
  4) 26:32 没标 Prefill → 全片/封面统一“Prefill 首字等待 26:32”；端到端统一 26:39。
  5) GB/GiB 混用 → 预算用 GiB；13.3/6.7 GB 标明素材十进制约数；≈6.5 GiB 标明实测差额估算。
  6) S7 无依据推断 → /props 的 modalities.vision=false 实测口径。
  7) 日志/命令字面核验 → 仅用 demo.cast / needle-1m.log 实际出现过的字面。
  8) 章节名过火 → S1 “模型说 32G 装不下”。
  9) 封面过载 → 两组主要指标 92.4% / Prefill 26:32；去掉 1,029,453 tokens 与找回校验码小字，去掉“魔改”，统一 vGPU-32GB（识别 RTX 4080 SUPER）。封面中 30,281/32,760 MiB 仅作为 92.4% 的注释读数，不另立指标。
  10) 标题采用审核认可主标题，备选留两条。
- 第 2 轮长请求超时无结果（不得当 PASS）；最终精简复审 task 78174dd0-537c-4e8a-b865-ff7f3a12ae80 → **PASS**（约 90.8 s；观看欲 9.0 / 口播数据分工 9.2 / 事实准确 9.2 / 结构节奏 9.0；10 项闭合，无硬伤）。
- PASS 红线落实核对：
  · 动态：S2 终端素材全幅主体+回执动效；S3 52格→13/39→预算条/超支条；S4 真长卷/埋针/秒表/答案；S5 比例条/速度柱/账单；S6 聊天堆积/档案员/咖啡；S8 记忆↔时钟交换。非静态信息卡。
  · 角标：S1 “真实 API 输出·界面为回执排版·文字未改”；S2 底栏长期“实机命令重演 / 原始素材 demo.mp4（部署后复录，原部署未录屏）”；S3 一致率脚注来源；原 demo.cast 与 needle-1m.log 未改。
  · S3 补标 KV Heads=2；S4 26:32 仅作 Prefill/首字等待，端到端 26:39；口播保留 beat 起停与等待句气口（音色更正不改一字）；封面与主标题符合审核建议；无期号。

## 3. 声音制作

- 口播（既定频道声线）：参考 channel_assets/host_voice_ref.wav（6.05 s、48 kHz mono；与用户再次发来参考文件同 sha256 78547901…3051be）；本机 D:\AI\CosyVoice2-0.5B（py312 CPU，pretrained_models/CosyVoice2-0.5B，load_jit=False/load_onnx=False）zero-shot；reference prompt_text 沿用 hearing_commentary/production/audio_plan_v31.json 的既定转写；speed=1.10。35 beats 用 6 个本地 worker 并发生成 work/cosy_raw/bXX.wav（pcm_f32le 24 kHz mono），原始语音合计 283.50 s。
- 对回原审核时间窗：v2_retime_cosy.py 对每个 beat 用 ffmpeg atempo 保音高做轻微节奏适配（系数 = raw/目标；最小 0.7432、最大 1.2500、均值 0.956；其中 b01/b33 约放慢 1.34×，b18/b21 约加快 1.24×；其余大多在 0.83–1.16）并精确裁/补到目标 48 kHz 样本数，写 work/cosy_retimed + audio_beats/bXX.mp3；逐 beat 时长、raw 时长、tempo 系数见 v2_audio_durations.json 与 work/cosy_retime_report.json。纯语音窗合计仍为 294.912 s。
- 绝对时间轴（不改）：各场 lead/tail（S1 .55/.55；S2 .45/.55；S3 .45/.55；S4 .45/.65；S5 .45/.65；S6 .45/.65；S7 .45/.65；S8 .55/1.7）+ beat pause_after（合计 20.10 s）→ 总长 324.762 s；v2_audio.py 将 35 段解码到 48 kHz mono 并按 timeline_raw 精确置入。视频画面/字幕/章节时间因此零改动。
- 口播电平：CosyVoice 原始拼接峰值 1.0、RMS 0.1385；归一化峰值 0.93 后 voice RMS 0.1288（较 Edge 草稿更饱满）。
- 原创配乐（无外部采样）：numpy 程序化合成 96 BPM 的低音量氛围电子 bed，Dm–Bb–F–C 和弦 pad、低频 sub/heartbeat pulse、八分音符拨弦 arp、bar 起点微小高频 noise tick；首尾淡入/淡出。原始 bed peak 0.3005、RMS 0.0493；按 voice RMS 的约 0.17 倍（−15 dB）混合（新 voice RMS 较高，故 gain 0.4443，bed peak 0.1299），并依 260 ms 平滑语音包络做最高 50% ducking（说话时约再低 6 dB）；混后 bed RMS ≈0.01377。
- 混音：voice + bed 峰值 0.9350、mix RMS 0.1296，未触顶；导出 48 kHz stereo 16-bit work/mix_full_48k_stereo.wav。母版 AAC 48 kHz 2ch 约 193.6 kb/s；volumedetect mean −17.8 dB、max −0.5 dB（单 speech+music；即 voice 为主、bed 有意压低，较 Edge 草稿整体更响但无削波）。
- 配乐仍为同一原创程序化 bed（非采样）；未使用任何受版权保护采样或远程 TTS。音色更正时只换了 voice 轨并重算 duck/gain，画面与配乐谱不动。

## 4. 画面制作与时间线（总长 324.766667 s，9743 帧）

| 场 | 起始 s | 时长 s | beats | 画面要点 |
|---|---:|---:|---:|---|
| S1 冷开场｜模型说 32G 装不下 | 0.000 | 52.25 | b01–b06 | 引言→API 回执式对话逐字输出（Q1/A1、追问、Q2/A2 矛盾）→ 身份对照→Q3 大标题→警告回答逐字/描红→反转：“它已经住进去了”与实时 n_ctx/占用/92.4% 状态板 |
| S2 硬塞进场｜用户素材主体 | 52.250 | 41.302 | b07–b10 | 全幅 1920×1010 素材窗+底部信息条；source_t 0.45 后播放，按内容 y_max 纵移（px 0→约45→约200）；顶部留白阶段显示部署回执 3 行（Q6_K 22.87 GB 52:00、mmproj 3.85 GB 08:44、sm_89/BUILD_OK）并 13.3 s 前淡出，不遮终端；素材结束→深色“问题来了”读数收束 |
| S3 为什么没爆 | 93.552 | 45.108 | b11–b15 | 52 格燃红假设+显存“装不下”槽→13 全局（G 琥珀）/39 SWA（S 蓝）+2048 滑窗流动+KV Heads=2 与统计→KV FP16 13.3 GB vs q8_0 6.7 GB→预算堆叠条 Q6 21.3+KV 6.5+缓冲1.8 GiB vs 32.0上限与实测 30,281 MiB→Q8 27.6+6.5=34.1 GiB 红条越界→Q6 门票对照 |
| S4 笨办法验货 | 138.660 | 57.124 | b16–b21 | health ok ≠ 真能干活→字符海+落针“大海捞针”→占位填充文长卷滚动，约 10% 深度高亮紫色灯塔校验码句，结尾问题；灌到结尾的流点→128K/512K 两档实时计数/计时卡→真 1M 大数字 1,029,453、回车、环形 26:32 秒表（5/10/15/20/26:32刻度，Prefill vs 端到端分开）→扫描线→GLIMMER-7741-DELTA / needle_found=True 大字+原始日志终端 |
| S5 账单在后面 | 195.784 | 35.078 | b22–b25 | 耗时反转 26:32→token ×1.97 vs prefill ×3.01→decode 21.8/14.1/9.4 柱状与 10 tok/s 参考线→显存“省下来了”/时间“还回去了”最终账本与“26:32 ≈1,591.6 s；端到端 26:39≈1,598.6 s” |
| S6 适合干什么 | 230.862 | 33.184 | b26–b29 | 开场“账明白了就知道怎么用”→聊天搭子反例（多轮修改现场示意，1–10 版，首字26:32与×10计数器，明确示意不冒充实测）→档案员：4 类资料飞入 LONG-CONTEXT READER、扫描线、通读进度、问题纸条、热茶蒸汽、答案纸落桌→离线/单次/重查不重聊三词收束 |
| S7 没测的边界 | 264.046 | 37.336 | b30–b32 | “先别只鼓掌”引子→长文深度图：唯一已测针约10%，其他深度/多针/跨文档未测；找回校验码≠读懂百万字；→视觉：mmproj 已下载 3.85 GB 与未加载斜线眼、GET /props modalities.vision=false；跨轮缓存/功耗温度未测；模型自述 Meta AI/Muse Spark 仅实录 |
| S8 收尾 | 301.382 | 23.380 | b33–b35 | 回放开头身份矛盾与 32G 赌注→“但有一句话它没说错：KV 缓存才是大头”绿勾→显存块→时间 26:32 交换→终卡“装得下，只是入场券。跑得完，才算数。”+品牌/配置/来源脚注 |

- 渲染：v2_motion.py（PIL 1920×1080，逐帧 numpy/PIL），8 场并行 v2_render.py（libx264 fast CRF17、yuv420p、4 threads/进程）；原始每场耗时 39–120 s，总墙钟约 2 分钟。v2_finalize.py concat copy+音频 mux。
- 期间修复：S1 状态条宽度溢出、S1 身份引文盒溢出；S3 装不下槽垂直文字越界及 ✓ 字体缺字（改 icon）；S4 1M 完成帧四舍五入使显示停在 26:31（改为 round → 26:32）；S4 结尾日志漏 return；S4 卡片高度/脚注溢出；S6 咖啡杯 alpha 参错、右栏短句碰撞；封面底部字溢出；**S2 初次渲染原始素材行 crop 为 1920×1010 导致 rawvideo 帧大小不匹配，仅 1175/1239 帧入编码**——已修为统一 1920×1080 画布并单独重渲 S2，随后重 concat/mux 并 ffprobe 确认 9743 帧全片。
- 最终母版规格（ffprobe）：video h264 yuv420p 1920×1080，r/avg_frame_rate=30/1，nb_frames=9743，duration=324.766667 s，v bitrate≈536.6 kb/s；audio aac 48,000 Hz 2ch，192.99 kb/s，duration=324.762 s；aac 音频码率≈193.6 kb/s；容器 324.766667 s / 29,998,446 B / 总码率≈739 kb/s；全片 ffmpeg -v error -f null 解码 exit 0。
- 之所以文件仅 ~30 MB：大部分是深色动态图形，仅 S2 约 31.8 秒真实终端素材及少量信息密集卡；画面清晰度经抽帧核验，非低质压缩。
- 封面：v2_cover.py 新设计；主视觉 32G 显卡/硬开100万上下文 + 芯片 RTX 4080 SUPER 32GB vGPU + 模型原话红框与反转；两组主指标实测显存占用 92.4% / Prefill 首字等待 26:32；无期号、无旧版数据卡、无 1,029,453 tokens/找回校验码小字；1920×1080 与同源 1280×720 缩略图均目检。
- 字幕：v2_srt.py 生成 98 条，UTF-8；按 beat 内中文标点（括号外）分段、短片段适当合并；每条时长按字数比例分配；校验编号连续、start<end、无重叠；最长 26 字符；最后 cue 321.662 s 落在视频结束前；属于脚本口径非 ASR 词级对齐。

## 5. QA 记录

- 逐场预览：v2_preview.py 对 S1–S8 共 100+ 时间点作联系表（work/previews/s1..s8_preview.jpg）；全分辨率抽检 S4 文档滚动多帧、S1 完成帧、S4 26:32/1,029,453 完成态、S6 档案员落答案态、S7/S8 全态；exposed issues 全部修复并重渲染/重抽检（见 §4）。
- 最终母版抽帧：work/qa_final/ 下 36 帧（sheet_1..3）与 8 个关键完成态 check_sheet；导出 24 状态 EP05_MuseGlimmer_1M_HumanCut_v2_QA.jpg 并目检。确认：S1 完整警告句与状态读数可见；S2 真素材为全幅、receipts 不遮正文、底部来源条常驻；S3 KV Heads=2 与 GB/GiB 注记可读；S4 26:32/26:39与日志一致；S6 档案员答案“只给那一个结论”；S7 /props 行和未测块完整；S8 终卡/品牌无冲突、无字形缺字（移除 ✓ 改用绘制勾/叉图标）。
- 音色更正 QA：35/35 beats 均由本机 CosyVoice2 使用 channel_assets/host_voice_ref.wav 生成（work/cosy_logs 6 个 worker 全 exit 0）；v2_update_voice_meta.py 记录 raw/拟合时长；v2_retime_cosy.py 写 35 个精确目标窗 WAV/MP3；母版重新 mux 后 ffprobe 视频 9743 帧/324.766667 s 未变，音频 AAC 324.762 s，全片解码 exit 0。
- ASR 复核：本机 faster-whisper-small 对 work/narration_only.wav 全片转写，195 段、耗时 141.1 s、覆盖完整 324.762 s；逐段文本覆盖 S1–S8 所有叙事节点（含 Meta AI、Muse Spark、Q6K、GLIMMER、26分半、离线/单次/重查不重聊等；小模型对英文/数字有同音误差，例如 GLIMMER 写成 GLM、token 写成凹塌坎），确认无整句缺失/截断。结果 work/asr_cosy.json。主观听感/音色以用户验收为准。
- 文案口径 QA：delivery/title/description 无旧 v1 的“魔改/静态汇报”定位；关键词数据与 evidence 一致；明确说明 AI 声线（频道既定参考经 CosyVoice2）、原创合成配乐、终端重演和真实 API/日志来源。
- 声画：音频按 timeline_raw 与视频各场起点对齐，最大累计舍入偏差 ≤16 ms（<0.5 帧）；SRT 以同一 timeline_raw 生成。

## 6. 事实口径与来源（保留）

- 实测：vGPU-32GB 识别 RTX 4080 SUPER / 32,760 MiB；n_ctx=1,048,576；占用 30,281 MiB≈92.4%；三档 needle prompt_tokens/耗时/找回；mem 预算 KB 与读数；原始文件见 evidence/remote/ 与 measured_results.json / verification.md。
- 来源区分：96.85/96.90、13 全局/39 SWA、KV heads=2、13.3→6.7 GB 来自部署记录/素材；30,281/32,760、三档 timings、状态码来自实际日志/API。GB/GiB 分开标注。
- 诚实边界：只测一枚针约10%深度；其他位置/多针/多跳/跨文档未测；找回≠读懂；视觉未加载（ modalities.vision=false）；跨轮缓存/功耗/温度未测；模型自述仅供花絮，不作来源/可靠性证明。默认 xhigh 早期冒烟与低温复测 410 vs 151 tokens 保留在证据/简介，不在本片主线，不简化为“必失败”。
- 旧素材冲突：早期 prep “1M未测”已被 final DEPLOY-LOG + 远程 needle-1m.log 证据覆盖；采用最终日志；旧清洁包保留 materials/ 并标注 outdated。

## 7. 发布状态

- **已发布（2026-12-20）**：YouTube [https://youtu.be/a-ap738Q4lY](https://youtu.be/a-ap738Q4lY)（公开；video_id `a-ap738Q4lY`；RSS/oEmbed/watch 页核验公开；自定义 1280×720 缩略图已生效并目检；中文简体 SRT 已上传，Studio 视频元素列为“你提供的中文（简体）字幕”；标题/简介/章节/标签/AI 声明已填）。B站 [https://www.bilibili.com/video/BV1U8UxztEqF](https://www.bilibili.com/video/BV1U8UxztEqF)（`BV1U8UxztEqF`，aid 117818536238839；API state=0 开放浏览、时长325秒核验）。
- **平台格式差异**：YouTube Studio 不允许简介出现尖括号，批准简介中 Q8_0 对照的 `> 32.0 GiB` 在发布时写成“大于 32.0 GiB”；语义和数据未变，description.txt/upload_metadata 已同步。B站用200字精简简介并保留 AI 声明、封面/标签/标题完整。
- **简介更正（2026-12-20 晚，用户反馈后）**：首次发布误将内部交付说明（含“成片与规格”、期号/工程归档说明、素材文件名 demo.mp4/S2、重做版/审核/声线实现与 TTS 路径等制作元数据）整段作为 YouTube 公开简介。用户指出后已从公开 YouTube 简介移除，替换为 1517 字纯观众向文案（开场钩子、本期实测数据、边界、AI 声明、8 章章节、频道署名与标签），并同步 delivery/description.txt、upload_metadata_ep05.json 与 v2_delivery.py。内部制作/验收记录只保留在内部报告和归档文档中，不进公开简介；B站公开简介为 200 字公开版，不含上述内部规格。已从公网 watch 页复核新简介生效（1517 字符）。
- 发布证据：[delivery/publication_record_2026-12-20.json](delivery/publication_record_2026-12-20.json)。审核原始证据与 v2 脚本在 coldboot-lab 仓库 ep05_muse_glimmer_1m/ 本地 commit 更新；不 push。
- 审核原始证据与 v2 脚本将随 coldboot-lab 仓库 ep05_muse_glimmer_1m/ 本地 commit 更新；不 push。
- v1 的任何旧标题、旧封面、旧描述、旧母版均不代表当前交付内容；v2 的 Edge-TTS 初混音轨/脚本已移入 archive_rejected_edge_voice/，也不得交付。

## 8. 下一步（若用户要继续）

1. 已发布版如需改实质口播/数据口径：先改 v2_segments.json 后重新送 Gemini 审核，再重做 TTS/渲染并更新平台文案；不可绕过。
2. 如仅改节奏/音乐/字幕/封面排版，可在保持审核稿文字和数据口径不变的前提下本地重渲；若改声线/语速，应继续使用 channel_assets/host_voice_ref.wav + 既定本地 CosyVoice2 路线，不得再自选其他声线。
3. 后续发布/更新属人工动作；AI 声明与来源脚注沿用 delivery/upload_metadata_ep05.json（YouTube 描述的 `>` 已按平台校验改为“大于”）。
