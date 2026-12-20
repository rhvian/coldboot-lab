# v2 Human Cut · 生成源与复现说明（归档副本）

> **归档路径说明**：本目录是 coldboot-lab 仓库 `ep05_muse_glimmer_1m/scripts/v2_human_cut/`。归档母版/封面/QA 实际在 `../../media/`，发布文案在 `../../release/`，完整润色审核往返在 `../../review/gemini_web_mcp/`。本项目报告在 `../../production_report.md`。`v2_render.py` 会自动从 `../../materials/final/demo.mp4` 抽取 `work/demo_frames`；`v2_audio.py` 直接读取同目录的 `audio_beats/` 与 `work/timeline_raw.json`；重渲输出会写到本目录 `clips/` 与 `export/`。`v2_manifest.py` 与 `v2_delivery.py` 的路径按原制作工作区（上一级 `05_export` / `delivery`）写，归档内仅作代码参考，请勿在归档目录直接运行这两个脚本。

本目录是第 5 期重做版（Human Cut）的全部本机生成代码与中间件；交付母版在上一级 05_export/。旧 v1 已被否决，不在此目录。

## 文件

- v2_segments.json：审核通过后的 8 场 / 35 beats 母本，含 TTS 文本、sub_text、pause_after、场景 lead/tail。
- v2_tts.py：本机 edge-tts 合成（zh-CN-YunjianNeural，rate +22%），逐 beat 输出 audio_beats/bXX.mp3。远程 TTS 机器已不可达，本版从未重连远程。
- v2_audio_durations.json：每个 beat 实测时长。
- work/timeline_raw.json：由实测时长排出的绝对时间线（全片 324.762 s）。
- v2_audio.py：把 35 个 beat 拼到绝对时间轴，生成 work/narration_only.wav；合成原创 96 BPM 程序化配乐并与 voice ducking 混音，输出 work/mix_full_48k_stereo.wav。
- v2_motion.py：8 场 PIL 动效渲染器（scene1..scene8）。输入 demo_frames 来自 materials/final/demo.mp4 的 30 fps PNG 抽帧。S2 使用全幅素材 + 真实部署回执 + 深色收束读数。
- v2_render.py：多进程逐场渲染 1920×1080 rgb24 → libx264 fast crf17 yuv420p，输出 clips/s1..s8.mp4；支持 python -u v2_render.py all。
- v2_finalize.py：concat copy 并 mux 48k stereo 192k AAC → export/EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4。
- v2_srt.py：由 beat sub_text 按标点与字符比例生成 98 条 UTF-8 SRT。
- v2_cover.py：新封面与 1280×720 缩略图；只保留显存 92.4% / Prefill 26:32 两组主指标，无期号、无旧版信息卡风。
- v2_qa_extract.py、v2_manifest.py：从母版抽关键帧建 QA 联系表、manifest 与哈希；v2_preview.py 用于单场联系表预览。
- v2_delivery.py：写 delivery/ 的新版文案与 upload_metadata_ep05.json。

## 审核门禁

生产前必须存在 delivery/gemini_review/10_audit_round2_PASS.md（task 78174dd0-537c-4e8a-b865-ff7f3a12ae80）。该 PASS 是在第 1 轮 FAIL 后逐项修复 10 个硬伤后取得；配音、配乐、渲染均在 PASS 之后执行。脚本与审核稿的逐字对应关系：v2_segments.json 的 sub_text 为审核稿字面；tts 仅为 TTS 读法规范化数字/英文，不改叙述词句。

## 复现依赖

Windows + Python 3.x，Pillow、numpy、edge-tts（仅重生成口播时需要网络），PATH 上的 ffmpeg/ffprobe。素材 demo_frames 可由：

    ffmpeg -y -i ..\materials\final\demo.mp4 -vf fps=30 work\demo_frames\f_%05d.png

重新生成（实际 965 张；源片 31.32 s，抽取到约 32.17 s 末端重复帧；v2_motion.raw_canvas 会把源时间钳制在 31.32 s）。音频 beats 为 24 kHz mono MP3，混音时统一重采样到 48 kHz。

## 验证摘要

- 视频：H.264 yuv420p 1920×1080，avg_frame_rate=30/1，9743 帧，324.766667 s。
- 音频：AAC 48 kHz 2ch 192k，324.762 s；母版 mean_volume −21.9 dB，max −0.8 dB；voice normalized peak 0.93；音乐 bed RMS ≈0.0089（约 −19 dB relative to voice RMS before duck; duck≈0.5 under speech）。
- 全片 ffmpeg -v error -f null 解码 exit 0。
- QA 联系表在 export/EP05_MuseGlimmer_1M_HumanCut_v2_QA.jpg；24 个状态覆盖 8 场。
