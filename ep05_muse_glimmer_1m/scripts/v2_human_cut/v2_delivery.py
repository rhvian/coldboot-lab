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

一张 32G 显卡，怎样被 30B 权重、100 万上下文缓存和运行时缓冲一点一点塞满？本期用动态账本把这张“显存账单”画出来，再往长文约 10% 深处埋一根校验码针，看它到底能不能找回——也为等那 26 分 32 秒，算一算代价。

开场两段自述——先说自己叫 Meta AI、被追问又改口成 Muse Spark——来自模型 API 的实际输出。反转在下一句：它刚说完“32G 显存装不下”，实测里，它已经住进一张 32G vGPU，n_ctx = 1,048,576。

▍本期实测
· 单张 32GB vGPU（识别为 RTX 4080 SUPER，显存 32,760 MiB），Muse Glimmer 1.5 30B，Q6_K 权重 + q8_0 KV 缓存，llama.cpp，单槽位。
· 显存占用 30,281 / 32,760 MiB ≈ 92.4%，余约 2.4 GiB。为什么没爆？52 层里，13 层全局注意力负责看全本，39 层滑动窗口只看最近 2048 token；KV 缓存再压到 8 位，显存账单直接减半。作为对照，Q8_0 权重 27.6 GiB + 约 6.5 GiB KV ≈ 34.1 GiB，已大于 32.0 GiB 整卡，还没算视觉投影。
· 三档针测试都找回同一枚校验码 GLIMMER-7741-DELTA：
  128K｜148,941 tokens｜Prefill 91.3 秒｜decode 21.8 token/s｜端到端 94.3 秒
  512K｜523,341 tokens｜Prefill 529.1 秒｜decode 14.1 token/s｜端到端 534.4 秒
  1M｜1,029,453 tokens｜Prefill 首字等待 26:32（1,591.6 秒）｜decode 9.4 token/s｜端到端 26:39（1,598.6 秒）
· 输入从 512K 到 1M 只多了约 1.97 倍，首字前等待却涨到约 3.01 倍。省下的显存，最后都换成了墙上的分钟。

▍边界
· 只测了同一枚针、约 10% 深度、单次单问题；其他位置、多针、多跳、跨文档推理没有测试。找回一枚校验码是检索/召回，不等于读懂或总结整份百万 token 材料。
· 视觉投影已下载，但本次 1M 服务全程未加载视觉，带图能力未测；跨轮前缀缓存、功耗、温度、长稳也未测。
· Q6_K/Q8_0 的 top-1 一致率 96.85% / 96.90% 来自部署记录的参考数据，非本期独立复测；模型自称“Meta AI / Muse Spark”仅为实际输出实录，不作身份证明。

▍声明
本片口播为 AI 合成声线，配乐为原创程序化合成；画面由真实日志、API 回执、显存实测与动态图形组成，非官方宣传，也不构成对第三方模型或服务稳定性、输出效果、价格政策的保证。

▍章节
00:00 模型说 32G 装不下
00:52 硬塞进场：单卡 30B + 100 万上下文
01:33 为什么没爆：13 层背全本，39 层只看窗口
02:18 笨办法验货：10% 深处埋一根针
03:15 代价曲线：不到 2 倍的输入，3 倍的等待
03:50 适合干什么：慢读档案员，不是秒回搭子
04:24 没测的边界：单针 10%，视觉未加载
05:01 收尾：装得下只是入场券，跑得完才算数

冷启动实验室｜AI 实测 · 人物观察

#冷启动实验室 #MuseGlimmer #本地大模型 #长上下文 #AI实测"""

pinned="""开场那两句“我是 Meta AI / 不是，我是 Muse Spark”只是模型的实际输出实录，不是身份证明；但“32G 装不下”和“KV 缓存才是大头”这一错一对，刚好把本期账单串起来了。

留两个问题：如果只能二选一，你愿意等 26 分半读 100 万 token 再拿一个答案，还是 128K 档 91 秒先解决眼前问题？另外，这期只测了约 10% 深处的一根针，中段、多针、跨文档、带图能力都没测——你最想让下一期先补哪一个？"""
meta={
 "status":"published_youtube_and_bilibili_2026-12-20",
 "version":"v2_human_cut (voice corrected: established channel reference)",
 "voice_revision":"Replaced premature Edge-TTS draft audio with established channel reference voice via local CosyVoice2-0.5B; video frames unchanged; master remuxed.",
 "production_date":"2026-12-20",
 "published_at":"2026-12-20T21:17:20+08:00",
 "public_links":{"youtube":"https://youtu.be/a-ap738Q4lY","bilibili":"https://www.bilibili.com/video/BV1U8UxztEqF"},
 "public_description_revision":"2026-12-20T21:30+08:00: replaced internal production/QA notes mistakenly exposed in first YouTube description with audience-facing copy (1517 chars).",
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
