# v2 Human Cut · 生成源与复现说明（归档副本）

> **归档路径说明**：本目录是 coldboot-lab 仓库 `ep05_muse_glimmer_1m/scripts/v2_human_cut/`。母版/封面/QA 在 `../../media/`，发布文案在 `../../release/`，完整润色审核往返在 `../../review/gemini_web_mcp/`，制作报告在 `../../production_report.md`。归档已带 `reference/host_voice_ref.wav`（原 channel_assets 参考音，同 sha256），`v2_tts_cosy.py` 会自动走本目录 reference fallback；`v2_render.py` 自动从 `../../materials/final/demo.mp4` 抽帧（若缺）。本目录带最终 `audio_beats/`（35 个既定声线 MP3）、`work/timeline_raw.json`、`work/cosy_retime_report.json`、`work/asr_cosy.json`；未带 200+MB 的 demo_frames 与 6GB 模型缓存。`v2_manifest.py`/`v2_delivery.py` 的路径按原制作工作区写，归档内只作参考；重跑新合成会写本目录 `clips/`、`export/`、`work/`。

本目录是第 5 期重做版（Human Cut）的全部本机生成代码与中间件；交付母版在上一级 05_export/。旧 v1 已被否决，不在此目录。

> **音色更正（2026-12-20 晚）**：v2 初次渲染曾错误改用 Edge-TTS（YunjianNeural），被用户否决。现已恢复频道既定声线：`G:\mycode\ai_video_studio\channel_assets\host_voice_ref.wav`（6.05 s），使用本机既有的 `D:\AI\CosyVoice2-0.5B`（py312 CPU）做 zero-shot；reference prompt_text 沿用 `hearing_commentary/production/audio_plan_v31.json` 的既定转写，speed=1.10。35 beats 原始输出逐条以保音高 atempo 对齐回审核稿原定时间窗（不动字句、不动画面/字幕时间）。错误 Edge 声轨与脚本已移出生产目录，仅存 `../archive_rejected_edge_voice/` 作对照，不得交付。

## 文件

- v2_segments.json：审核通过后的 8 场 / 35 beats 母本，含 TTS 文本、sub_text、pause_after、场景 lead/tail。voice 字段已记录恢复后的既定声线。
- v2_tts_cosy.py：本机 CosyVoice2-0.5B zero-shot 合成（6 进程并行，CPU 4 threads/进程），逐 beat 输出 work/cosy_raw/bXX.wav（24 kHz float）。使用既有模型与既定参考音；远程 TTS 机器已关机，未重连。
- v2_retime_cosy.py：对 work/cosy_raw 逐 beat 用 ffmpeg atempo（保持音高）拟合到 timeline_raw 的目标时长（精确 48 kHz 样本数，头尾 4/18 ms 淡入淡出），写 work/cosy_retimed/bXX.wav 与 audio_beats/bXX.mp3；报告 work/cosy_retime_report.json。
- v2_audio_durations.json：语音段、raw 与对齐后实测时长、字符/秒、tempo 系数。
- work/timeline_raw.json：按原审核配音节奏排出的绝对时间线（全片 324.762 s；本次音色恢复不改时间线）。
- v2_audio.py：把 35 个 beat 拼到绝对时间轴生成 work/narration_only.wav；合成原创 96 BPM 程序化配乐并与 voice ducking 混音，输出 work/mix_full_48k_stereo.wav。
- v2_motion.py：8 场 PIL 动效渲染器（scene1..scene8）。S2 使用全幅用户素材 demo.mp4 + 真实部署回执 + 深色收束读数。画面与字幕时间不因音色修复而改。
- v2_render.py：逐场渲染 1920×1080 rgb24 → libx264 fast crf17 yuv420p，输出 clips/s1..s8.mp4；支持 python -u v2_render.py all；若 work/demo_frames 缺失，会从 materials/final/demo.mp4 自动抽帧。
- v2_finalize.py：concat copy 并 mux 48k stereo 192k AAC → export/EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4。
- v2_srt.py：由 beat sub_text 按标点与字符比例生成 98 条 UTF-8 SRT（与审核稿字面一致）。
- v2_cover.py：新封面与 1280×720 缩略图；仅以显存 92.4% / Prefill 26:32 为两组主指标，无期号、无旧版信息卡风。
- v2_qa_extract.py、v2_manifest.py：从母版抽关键帧建 QA 联系表、manifest 与哈希；v2_preview.py 为单场联系表预览；v2_delivery.py 写 delivery/ 新版文案与 upload_metadata_ep05.json；v2_asr_check.py 用本机 faster-whisper-small 对新口播做内容复核。

## 审核门禁

生产前必须存在 delivery/gemini_review/10_audit_round2_PASS.md（task 78174dd0-537c-4e8a-b865-ff7f3a12ae80）。该 PASS 是在第 1 轮 FAIL 后逐项修复 10 个硬伤后取得；配音、配乐、渲染均在 PASS 之后执行。脚本与审核稿的逐字对应关系：v2_segments.json 的 sub_text 为审核稿字面；tts 仅为读法规范化数字/英文，不改叙述词句；本次音色恢复只重做音频，不修改已 PASS 的稿子。

## 既定声线来源（不是新造声线）

- 参考：channel_assets/host_voice_ref.wav（6.05 s / 48 kHz / mono，sha256 78547901…3051be；用户再次指明）。
- 引擎：D:\AI\CosyVoice2-0.5B 本机运行时（py312，torch CPU）；模型 pretrained_models/CosyVoice2-0.5B；load_jit=False/load_onnx=False。
- 零样本 prompt_text：打这个游文，我不是特别想跟着对线，去打这个游文，我不是特别想跟着对线的，我想玩点闲味东西（与 hearing_commentary 既定本地声线制作一致）。
- 本次 speed=1.10；对每个 beat 的 atempo 系数见 work/cosy_retime_report.json；仅做保持音高的轻微节奏适配，让 35 beats 精确落回原审核稿/动画的拍点。

## 复现依赖

Windows + Python 3.x，Pillow、numpy、ffmpeg/ffprobe；既定声线合成使用 D:\AI\CosyVoice2-0.5B\py312\python.exe（torch/CosyVoice2 已装）；ASR 检查使用系统 python 的 faster-whisper + hearing_commentary/vendor/whisper_models 的 small 模型。素材 demo_frames 可由：

    ffmpeg -y -i ..\materials\final\demo.mp4 -vf fps=30 work\demo_frames\f_%05d.png

重新生成（实际 965 张；源片 31.32 s；raw_canvas 将源时间钳制到 31.32 s）。

## 复现顺序

    python v2_tts_cosy.py            # 35 beats, 本机 CosyVoice2 既定声线（6 进程，约 18 分钟 CPU）
    python v2_retime_cosy.py         # 逐 beat 对回审核时间窗 → audio_beats/*.mp3 + work/cosy_retimed
    python v2_audio.py               # 口播+原创低音量配乐，ducking 混音
    python v2_finalize.py            # 画面未改：用既有 clips/s1..s8 重新 concat+mux
    python v2_asr_check.py           # 可选：ASR 内容复核
    python v2_manifest.py && python v2_delivery.py

重新渲染画面时才需要 v2_render.py all（约 2 分钟）与 v2_cover.py。

## 验证摘要（既定声线重混后）

- 视频：H.264 yuv420p 1920×1080，avg_frame_rate=30/1，9743 帧，324.766667 s（**画面帧未改**）。
- 音频：AAC 48 kHz 2ch 192k，324.762 s；master 29,998,446 B；sha256 73c074bec9f2f28b60e89e59d1fe298a2b6cc7e876605bd8675bf161e2276a9b。
- 35/35 beats 由本机 CosyVoice2+host_voice_ref.wav 生成；raw 总 283.50 s → 保音高 atempo 0.7432–1.2500（均值 0.956）→ 精确落在原 294.912 s 语音窗；停顿/场景 lead-tail 合计 29.85 s，全片 324.762 s。
- voice raw peak 1.0 / RMS 0.1385；归一化 peak 0.93 / RMS 0.1288；bed RMS 0.01377（混后）；mix peak 0.9350 / RMS 0.1296；母版 volumedetect mean −17.8 dB / max −0.5 dB；全片 ffmpeg 解码 exit 0。
- 本机 faster-whisper-small 全片 ASR：195 段、141.1 s，覆盖全片；内容复核通过（小模型英文/数字有同音误写）；输出 work/asr_cosy.json。
- 已从母版抽帧复核：视频 QA 联系表/关键状态与旧画面完全对应（音轨替换不影响画面）。交付封面的 92.4% / Prefill 26:32 两组主指标不变。
