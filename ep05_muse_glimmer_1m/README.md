# EP.05 · 32GB 显卡硬塞 30B + 100 万上下文（Muse Glimmer 1.5 实测）

> 对应频道 **「冷启动实验室」EP.05**。公开标题、封面与片内 header **不写期号前缀**；本仓库目录沿用期数索引用作归档。
> 一台 vGPU-32GB（识别为 RTX 4080 SUPER，显存 32,760 MiB）运行 AtomicChat **Muse Glimmer 1.5 30B Uncensored**：Q6_K 权重 + q8_0 K/V 缓存、单槽位、n_ctx=1,048,576。本包是成片、原始回执、可复现脚本、边界说明与发布文案的完整归档。

## 一句话结论

**装得下只是入场券，跑得完才算数。** 32GB 里真的装进了 30B 与 1M 上下文（实测占用 30,281 / 32,760 MiB），但真 1M 针测试读一遍要 **26 分 32 秒** 的 prefill；decode 也从 128K 档的 21.8 掉到 9.4 tok/s。

## 核心实测（本机/远程原始日志可核）

| 项目 | 结果 | 口径 |
|---|---|---|
| 1M 启动 | n_ctx=1,048,576，health ok；显存 30,281 / 32,760 MiB（≈92.4%） | `/props`、health、nvidia-smi、server log |
| 预算 | Q6_K 权重 21.3 GiB + q8_0 KV ≈6.5 GiB + 缓冲 ≈1.8 GiB → 合计 ≈29.6 GiB ≤ 32.0 GiB；余约 2.4 GiB | 权重/KV 为部署账，占用为实测 |
| 为什么不选 Q8_0 | Q8_0 权重 27.6 GiB + 1M q8 KV ≈6.5 GiB ≈ 34.1 GiB，已经超 32.0 GiB 整卡 | 部署记录口径 |
| 一致率 | Q6_K 96.85% vs Q8_0 96.90%，差 0.05 个百分点 | 部署记录/素材口径，非本期独立评测 |
| 结构 | 52 层 = 13 全局 + 39 SWA(2048)，KV 头 2 个；1M KV 全量 FP16 ≈13.3 GB → q8_0 ≈6.7 GB | 素材/部署记录口径 |
| 下载 | hf-mirror 自写 16 连接分片；Q6_K 22,867,239,904 B 用 3,120 s（52:00）；mmproj 3,852,786,720 B 用 524 s（8:44）；size match | 下载日志 |
| 编译 | llama.cpp `af0cdb0a1e502a5610e4d44cb2047d27208f8c60`，CUDA sm_89，BUILD_OK | build log |
| 冒烟/推理档 | 短输入生成 ≈29 tok/s；默认 xhigh 首次记录 512 tokens 烧满无正文；低温复测 xhigh 410 tokens / 14.3 s 能答完，low 151 tokens / 5.27 s | final DEPLOY-LOG + live_effort_probe |
| 针测试 128K | 实际 prompt 148,941；prefill 91.3 s（1,629.5 tok/s）；decode 21.8 tok/s（63 tok）；端到端 94.3 s；找回 GLIMMER-7741-DELTA | needle-128k.log |
| 针测试 512K | 实际 prompt 523,341；prefill 529.1 s / 8:49.1（988.8 tok/s）；decode 14.1 tok/s（63 tok）；端到端 534.4 s / 8:54.4；找回 | needle-512k.log |
| 针测试真 1M | 实际 prompt 1,029,453；prefill 1,591.6 s / 26:31.6（646.7 tok/s）；decode 9.4 tok/s（53 tok）；端到端 1,598.6 s / 26:38.6；找回 | needle-1m.log |
| 缩放 | 512K→1M：prompt tokens ×1.97，prefill 时间 ×3.01；读得越久，写得越慢 | 实测回执计算 |

公开成片：`media/EP05_MuseGlimmer_1M_1080p30_Clean.mp4`（1920×1080 / 30 fps / H.264 AAC / **6:28.45** / 20,449,360 B，SHA-256 `6b2dc6451d9fa568cafb9431fca4435645267c5c48ec02e6ba79052d7e53a67d`）。同目录含封面 1920×1080、1280×720 缩略图、106 条中文 SRT 与全 14 段 QA 联系表。

## 目录结构

```
ep05_muse_glimmer_1m/
├── README.md
├── production_report.md            制作/QA/声明完整记录（项目 EP05_PRODUCTION_REPORT.md 副本）
├── narration_segments.json         14 段口播 + 屏幕 sub_text
├── scripts/
│   ├── ep05_cards.py               14 张信息卡、透明 HUD、封面/缩略图
│   └── step2_assemble_ep05.py      片段、终端重录合成、concat、SRT、QA 联系表
├── evidence/
│   ├── measured_results.json       结构化实测数据与来源/边界
│   ├── verification.md             冲突处理、证据链与未验证项
│   └── remote/                     远程原始日志、live 探测 JSON、helper 脚本（不含口令）
├── materials/
│   ├── final/                      原始 final 素材：DEPLOY-LOG.md、demo.mp4/cast/gif/sh、prepared-package、scripts
│   └── VIDEO-MATERIALS_pre_run_outdated.md   上机前清单（保留作版本对照，勿当最终实测）
└── media/                          成片、封面、缩略图、SRT、QA 表
```

## 口径与冲突（重要）

1. **最终以 final `DEPLOY-LOG.md` + 远程原始日志为准。** clean 包的 `VIDEO-MATERIALS.md`（归档中重命名为 `VIDEO-MATERIALS_pre_run_outdated.md`）与 `prepared-package/README.md` 是上机前预估，写了“真 1M 未测”。final `DEPLOY-LOG.md` 末尾、远程 `logs/needle-1m.log` 与 `server-1m.log` 记录 15:47–16:14 真 1M 已完成并通过。成片采用最终实测，不沿用旧口径。
2. **xhigh 两件事都保留。** ①部署记录首次默认档冒烟 512 token 预算烧满仍无正文；②本次较低温度复测 xhigh 也能答完，但 410 completion tokens / 14.3 s，是 low 151 tokens / 5.27 s 的约 2.7 倍。准确说法是“默认档更贵且不稳定”，不是“必然失败”。
3. **来源区分。** 96.85/96.90、13 全局/39 滑动窗口、13.3→6.7 GB 为部署记录/素材口径；30,281/32,760 MiB、三档 timings、校验码找回、410 vs 151 为本次远程实测/回执。

## 诚实边界（没有验证的，不说过头）

- 只测了**同一枚校验码针、约 10% 单一深度**；未测任意位置、多针、多跳、跨文档综合推理。
- 找回 `GLIMMER-7741-DELTA` 证明局部检索/召回，不等于读懂、总结或推理整份百万 token。
- mmproj（视觉投影，3.85 GB）已下载且在盘上，但本次 1M 服务**没有加载视觉**（`/props` 显示 `modalities.vision=false`）；带图能力、速度和画质未测。
- 模型自称“Meta AI / Muse Spark”只是实际输出记录，**不能**当作权重来源、血缘或可靠性证明。
- 未测功耗/温度/长稳、跨轮前缀缓存复用、并发吞吐或其他硬件/量化/槽位配置；结论仅限本次单槽位 32GB vGPU + Q6_K + q8_0 KV + llama.cpp。
- 演示素材 `demo.cast/demo.mp4` 是部署后的终端**重录**而非原部署全程录屏；成片 02:26–02:54 使用该重录并微加速 1.110×。片内与简介均明确标注。

## 制作与声明

- 口播：频道参考声线经本地 IndexTTS-2 合成（AI 旁白）；信息图与封面为本期脚本制作（PIL），终端演示段为真实部署命令重录。
- 未上传 YouTube / B站；本仓库为本地归档，公开文案见主工程 `delivery/` 与项目 README。
- 归档不包含 SSH 口令或任何密钥；主机地址仅保留在素材日志的原始上下文里。
