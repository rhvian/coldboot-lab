# -*- coding: utf-8 -*-
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent  # ep05_muse_glimmer
DEL=ROOT/"delivery"; DEL.mkdir(exist_ok=True)
title="32G显存硬开100万上下文：30B模型说装不下，结果自己装进去了"
alts=["单卡32G跑30B开满100万上下文：真捞回了针，代价是干等26分钟","32G显卡硬塞100万上下文什么体验？没爆显存，但全拿时间还了债"]
chapters=[
"00:00 模型说 32G 装不下",
"00:52 硬塞进场：单卡 30B + 100 万上下文",
"01:33 为什么没爆：13 层背全本，39 层只看窗口",
"02:18 笨办法验货：10% 深处埋一根针",
"03:15 代价曲线：不到 2 倍的输入，3 倍的等待",
"03:50 适合干什么：慢读档案员，不是秒回搭子",
"04:24 没测的边界：单针 10%，视觉未加载",
"05:01 收尾：装得下只是入场券，跑得完才算数",
]
tags=["冷启动实验室","Muse Glimmer","Muse Glimmer 1.5","MuseGlimmer","30B","本地大模型","本地部署","长上下文","100万上下文","1M context","RTX 4080 SUPER","32GB显存","vGPU","GPU实测","llama.cpp","GGUF","Q6_K","KV缓存","q8_0","针测试","Needle测试","大模型实测","AI实测","AI视频","真机实测"]
desc="""32G 显存硬开 100 万上下文：模型说装不下，结果自己住进去了。

不是把数字念给你听。这期把整张 32G 卡怎样被 30B 权重、100 万上下文缓存和运行时缓冲一点一点塞满，用动态账本画出来；再用一根埋在长文约 10% 深处的校验码，真的去敲那张“只能靠内存换显存、速度会暴跌”的预言。

开场那两段自述——先说自己叫 Meta AI、被追问又改口成 Muse Spark——都是模型 API 的真实输出，界面只是把回执排成了对话。真正反转的是下一句：它刚说完“32G 显存装不下”，实测里它已经住进一张 32G vGPU，n_ctx = 1,048,576。

▍这期你能看到什么
· 02 硬塞进场：用户提供的真实部署命令重演终端片段做主体；下载 22.87 GB Q6_K、3.85 GB mmproj、llama.cpp 编译这些回执用画面给，不用口播报账。
· 03 为什么没爆：52 层不是每层都背完整历史。13 层全局注意力看全书，39 层滑动窗口只看最近 2048 token；KV 缓存压成 8 位，账单对半切。Q8_0 权重 27.6 GiB + 约 6.5 GiB KV 就会顶穿 32.0 GiB 整卡（还没算视觉投影）。
· 04 笨办法验货：给健康检查亮绿灯不够。往长文开头约十分之一处埋一句“紫色灯塔的校验码是 GLIMMER-7741-DELTA”，结尾只问校验码。128K、512K、真 1M 三档，真的一枚一枚找回。
· 05 账单在后面：输入从 512K 到 1M 只多 1.97 倍，首字前等待却从 529.1 秒涨到 1,591.6 秒（约 3.01 倍）；生成速度也从 21.8 掉到 14.1、再到 9.4 token/s。省下的显存，最后都换成了墙上的分钟。
· 06 它适合干什么：别当秒回聊天搭子，也别拿它连改十版稿；更像一个读得极慢、胃口惊人的档案员——一整柜日志、手册、访谈丢进去，留张纸条只问一个明确问题，然后去泡杯茶。

▍成片与规格
· 画面：1920×1080 / 30 fps / H.264 + AAC 48 kHz 立体声 / 约 5 分 25 秒（324.77 秒）· 约 30 MB。
· 片内无期号前缀，片名与封面不含 EP.05；EP05 仅用于工程归档与文件名。
· 开场模型对话为实际 API 输出排版重演；S2 为素材 demo.mp4——真实部署命令的部署后重演（原部署未录屏）；其余为真实日志/回执驱动的动态图形；数据读数来自原始日志、API 回执与显存实测。

▍三档针测试（实际回执，均找回 GLIMMER-7741-DELTA）
· 128K 档：prompt_tokens 148,941 → Prefill 91.3 秒，decode 21.8 tok/s，端到端 94.3 秒。
· 512K 档：prompt_tokens 523,341 → Prefill 529.1 秒（8:49.1），decode 14.1 tok/s，端到端 534.4 秒（8:54.4）。
· 真 1M 档：prompt_tokens 1,029,453 → Prefill 首字等待 26:32（1,591.6 秒），decode 9.4 tok/s，端到端 26:39（1,598.6 秒）。
· 512K→1M：实际 prompt_tokens ×1.97；Prefill ×3.01；生成速度 21.8 → 14.1 → 9.4 tok/s。

▍硬件与显存账（采集口径）
· 机器：vGPU-32GB（识别 NVIDIA GeForce RTX 4080 SUPER，显存 32,760 MiB）；AtomicChat Muse Glimmer 1.5 30B Uncensored；Q6_K 权重 + q8_0 K/V 缓存；llama.cpp 单槽位；n_ctx=1,048,576。
· 实测占用 30,281 / 32,760 MiB ≈ 92.4%，余约 2.4 GiB。
· 预算：Q6_K 权重 21.3 GiB + q8_0 KV 约 6.5 GiB + 运行时缓冲约 1.8 GiB ≈ 29.6 GiB ≤ 32.0 GiB。
· 架构口径：52 层 = 13 全局 + 39 滑动窗口（2048 token），KV 头 2 个；1M 全量 FP16 KV 约 13.3 GB，q8_0 约 6.7 GB（十进制约数，来自部署记录/素材口径，与 GiB 预算及实测差额估算不是同一精度测量）。
· 对照：Q8_0 权重 27.6 GiB + q8 KV 约 6.5 GiB ≈ 34.1 GiB 大于 32.0 GiB，且未计视觉模块。Q6_K/Q8_0 top-1 一致率 96.85% / 96.90% 为部署记录参考口径，非本期独立评测。
· 部署参考（画面回执）：Q6_K 22.87 GB 下载 3,120 s（52:00）；mmproj-BF16 3.85 GB 下载 524 s（08:44）；自写 16 连接分片经 hf-mirror 平均约 7.4 MB/s；llama.cpp 提交 af0cdb0、CUDA sm_89、BUILD_OK。

▍诚实边界：没有验证的，不说过头
· 只测了同一枚针、一个约 10% 深度、单次单问题。换到中段/结尾、多针、多跳、跨文档综合推理，本期没有结论。
· 找回一枚校验码是长文检索/召回，不等于读懂、总结或推理整份百万 token 材料。
· mmproj（视觉投影，3.85 GB）已下载在盘，但本次 1M 服务全程没有加载视觉；/props 显示 modalities.vision=false。带图能开多长、画质和速度如何，未测。
· 未测跨轮前缀缓存复用、功耗、温度与长稳；不要把冷启动预填充数据当作热缓存或持续吞吐承诺。
· 模型自称“Meta AI / Muse Spark”仅作真实输出实录，不能证明权重来源、血缘或可靠性；片尾承认它说对了“KV 缓存才是大头”，但身份与“32G 装不下”的预判都不作准。
· 结论只对应本次单槽位 32GB vGPU、Q6_K 权重 + q8_0 KV、llama.cpp 环境。默认 xhigh 冒烟/复测与 low 的对照仍在证据包中保留，本片没有把它简化成“必失败”。

▍制作与声明
· 人类向重做版（v2 Human Cut）：口播为 Gemini 网页端 MCP 润色后、经同端审核 PASS 的最终逐字稿；声线使用频道既定参考 channel_assets/host_voice_ref.wav（6.05 s），由本机 CosyVoice2-0.5B zero-shot 合成（AI 旁白，不是真人录音；远程 TTS 机已关机，全程未重连）。35 beats 生成后逐条做保持音高的轻微节奏适配，对齐回审核稿原定时间窗，不改字句。
· 原创低音量程序化合成氛围底乐（脚本合成、非采样），随配音做 ducking；动效由 PIL/ffmpeg 脚本生成；无生成式实拍视频。
· 章节：
"""+"\n".join(chapters)+"""

#冷启动实验室 #MuseGlimmer #本地大模型 #长上下文 #AI实测"""

pinned="""开场那两句“我是 Meta AI / 不是，我是 Muse Spark”只是模型的实际输出实录，不是身份证明；但“32G 装不下”和“KV 缓存才是大头”这一错一对，刚好把本期账单串起来了。

留两个问题：如果只能二选一，你愿意等 26 分半读 100 万 token 再拿一个答案，还是 128K 档 91 秒先解决眼前问题？另外，这期只测了约 10% 深处的一根针，中段、多针、跨文档、带图能力都没测——你最想让下一期先补哪一个？"""
meta={
 "status":"v2_human_cut_ready_for_review_local_only_not_uploaded",
 "version":"v2_human_cut (voice corrected: established channel reference)",
 "voice_revision":"Replaced premature Edge-TTS draft audio with established channel reference voice via local CosyVoice2-0.5B; video frames unchanged; master remuxed.",
 "production_date":"2026-12-20",
 "episode_key":"ep05_muse_glimmer",
 "supersedes":"v1 flat data-card cut (rejected after user review; not a deliverable; preserved only under archive_rejected_v1_ppt/)",
 "title":title,
 "alt_titles":alts,
 "runtime_seconds":324.766667,
 "spec":"1920x1080 / 30fps / H.264 High yuv420p / AAC 48kHz stereo 192k / 9743 video frames",
 "description":desc,
 "chapters":chapters,
 "tags":tags,
 "hashtags":["#冷启动实验室","#MuseGlimmer","#本地大模型","#长上下文","#AI实测"],
 "pinned_comment":pinned,
 "assets":{
   "master":"05_export/EP05_MuseGlimmer_1M_HumanCut_v2_1080p30_Clean.mp4",
   "subtitles_zh":"05_export/EP05_MuseGlimmer_1M_HumanCut_v2_zh.srt",
   "cover_1920x1080":"05_export/EP05_MuseGlimmer_1M_HumanCut_v2_Cover.jpg",
   "thumbnail_1280x720":"05_export/EP05_MuseGlimmer_1M_HumanCut_v2_Thumbnail_1280x720.jpg",
   "qa_sheet":"05_export/EP05_MuseGlimmer_1M_HumanCut_v2_QA.jpg",
   "build_manifest":"05_export/EP05_MuseGlimmer_1M_HumanCut_v2_manifest.json"
 },
 "youtube_suggested":{
   "category":"Science & Technology",
   "audience":"not made for kids",
   "language":"zh-Hans",
   "visibility_recommendation":"review then public",
   "ai_disclosure":"是：AI合成口播（频道既定参考声线 channel_assets/host_voice_ref.wav，经本机 CosyVoice2-0.5B zero-shot 合成）+ 原创程序化合成低音量氛围底乐；动态图形由脚本生成（PIL/ffmpeg）。开场为真实 API 输出·界面为回执排版重演；S2为真实部署命令的部署后重演素材 demo.mp4（原部署未录屏）；其余为真实日志/回执驱动动效。"
 },
 "human_cut_changes":[
   "Final narration is Gemini web MCP polished V2/V4 script, not the rejected first draft; 35 beats / 8 scenes; no on-screen episode prefix.",
   "User-supplied demo.mp4 (31.32s real command re-enactment) is the full-bleed centrepiece of S2, with source footage label and separate animated deployment receipts; not a background card.",
   "Download/build durations, token counts, VRAM ledger and decode speeds are shown in motion graphics/receipts instead of being read out as a work report.",
   "New cover only headline metrics: VRAM 92.4% and Prefill first-token wait 26:32; removed 1,029,453-token/verification-code small print from cover.",
   "S3 keeps KV Heads=2 label; S4 keeps 1M Prefill 26:32 vs end-to-end 26:39; S7 keeps vision unloaded, single-needle 10% and self-report caveats."
 ],
 "review_evidence":{
   "required_by_user":"稿件必须经过 Gemini 网页端 MCP 润色并审核",
   "polish":{"task_id":"001b65f8-c674-46a3-8cdc-408588ff13a7","files":"delivery/gemini_review/01_*"},
   "audit_round1":{"task_id":"d8ae0943-087a-467c-a55f-4ddafd6a6de4","verdict":"FAIL","files":"delivery/gemini_review/03_*,04_*,06_*"},
   "audit_round2":{"task_id":"78174dd0-537c-4e8a-b865-ff7f3a12ae80","verdict":"PASS","files":"delivery/gemini_review/09_*,10_*","scores":"观看欲9.0 / 口播数据分工9.2 / 事实准确9.2 / 结构节奏9.0","note":"Earlier long retry requests timed out client-side without a verdict; concise final retry returned PASS. FAIL was not sent to production; ten items were repaired before PASS."},
   "gate":"Only after round2 PASS was the narration TTS/audio/graphics production finished."
 },
 "facts_source":{
   "measured_logs":"evidence/remote/logs/, evidence/measured_results.json, evidence/verification.md",
   "deployment_receipts":"materials/final/demo.cast, materials/final/DEPLOY-LOG.md",
   "user_footage":"materials/final/demo.mp4",
   "gemini_transcript":"delivery/gemini_review/"
 },
 "production_pipeline":{
   "narration":"established channel voice via local CosyVoice2-0.5B zero-shot with channel_assets/host_voice_ref.wav; speed=1.10; 35 beats fitted pitch-preserving to audited beat windows; speech windows 294.91s, in-beat pauses 20.10s, scene lead/tail 9.75s -> 324.762s",
   "music":"original procedural numpy synthesis at 96 BPM (pads, sub/kick pulse, pluck arpeggio, ticks), ~-19 dB under normalized voice with ~0.5 ducking during speech; no samples/licensed tracks",
   "video":"v2_motion.py PIL rendered 9743 frames at 1920x1080, per-scene libx264 CRF17 preset fast, concat copy + AAC192k mux",
   "subtitle":"98 beat-proportional Chinese cues from audited narration; not ASR word-level alignment",
   "reproduce":"v2_human_cut/README.md"
 },
 "notes":[
   "v1 in 05_export was rejected by the user and moved to archive_rejected_v1_ppt/; not to be uploaded.","A preliminary v2 render used an unauthorized Edge-TTS voice and was rejected by the user; it is preserved only under archive_rejected_edge_voice/ and superseded by the established-voice master now in 05_export/.",
   "No upload to YouTube or Bilibili has been performed.",
   "Rejected v1 title/description/cover are retained only in archive_rejected_v1_ppt/delivery_v1 for forensic comparison.",
   "An earlier verification draft called 26:32 'first-token wait' and separately 26:39 end-to-end; this is preserved in v2 and numeric units mark GB/GiB as sourced.",
   "Upload remains user's action after review."
 ]
}
(DEL/"title.txt").write_text(title+"\n",encoding="utf-8")
(DEL/"alt_titles.txt").write_text("\n".join(alts)+"\n",encoding="utf-8")
(DEL/"description.txt").write_text(desc+"\n",encoding="utf-8")
(DEL/"chapters.txt").write_text("\n".join(chapters)+"\n",encoding="utf-8")
(DEL/"tags.txt").write_text(" ".join(tags)+"\n",encoding="utf-8")
(DEL/"pinned_comment.txt").write_text(pinned+"\n",encoding="utf-8")
(DEL/"upload_metadata_ep05.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("wrote delivery metadata",len(desc),"chars description; title",len(title))
