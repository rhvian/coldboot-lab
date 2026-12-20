# EP.05 实测证据链与核验边界

采集日期：2026-12-20（CST）。原始部署与针测试在远程 vGPU-32GB 完成；成片在本机离线合成。

## 1. 素材版本冲突的处理

- `materials/clean/.../VIDEO-MATERIALS.md`（以及 `prepared-package/README.md`）是**上机前**清单，包含“1M 未测 / 默认 xhigh 失败”等早期口径。
- `materials/final/` 的 `DEPLOY-LOG.md` 末尾已追加实测结果：128K、512K、真 1M 均通过。最终日志第 36–43 行与远程原始日志交叉印证。
- 远程 `/root/autodl-tmp/glimmer/logs/needle-1m.log` 给出 `target_tokens~907000 prompt_tokens=1029453`、`needle_found=True`、`prompt_ms=1591624.678`、`predicted_n=53`、`wall_seconds=1598.6`。
- **成片采用 final `DEPLOY-LOG.md` + 远程原始日志/回执。** 不把旧“未测”口径带进视频。

## 2. 主要数据来源

| 事实 | 采用值 | 来源 |
|---|---|---|
| 机器/显存 | RTX 4080 SUPER vGPU-32GB；32,760 MiB；驱动 580.95.05 | final DEPLOY-LOG + 现场回读 |
| 模型与文件 | Q6_K 22,867,239,904 B；mmproj 3,852,786,720 B | 远程文件/下载日志 |
| 选型一致率 | Q6_K 96.85% vs Q8_0 96.90% | **部署记录/素材口径，非本期独立评测** |
| 混合注意力 | 52 层 = 13 全局 + 39 SWA(2048)，KV 头 2 个 | 部署记录/素材口径 |
| KV 估算 | FP16 ≈13.3 GB；q8_0 ≈6.7 GB（素材约数） | 部署记录/素材口径 |
| 下载 | Q6_K 3,120 s；mmproj 524 s；16 连接，平均约 7.4 MB/s，最终大小一致 | 下载日志 |
| 编译 | llama.cpp `af0cdb0a1e502a5610e4d44cb2047d27208f8c60`，sm_89，BUILD_OK | build 日志 |
| 1M 启动 | `n_ctx=1,048,576`，单槽位，q8_0 K/V，health ok，显存 30,281 / 32,760 MiB | live `/props`、health、nvidia-smi、server 日志 |
| 短输入速度 | ≈29 tok/s（29.05–29.26） | 部署日志 + live 复测 |
| 推理档复测 | xhigh 410 tokens / 14.3 s；low 151 tokens / 5.27 s | `live_effort_probe_2026-12-20.json` |
| 默认档首次冒烟 | 512 token 预算烧满、无正文 | final DEPLOY-LOG 第 38 行 |
| 针测试 | 148,941 / 523,341 / 1,029,453 prompt_tokens；均找回 | `logs/needle-128k.log`、`needle-512k.log`、`needle-1m.log` |
| 模型自述 | “我是 Meta AI…”、“不是，我是 Muse Spark…” | `live_probe_2026-12-20.json`，仅作输出记录 |

## 3. 成片中的处理

- `seg07` 同时呈现两件不同测试：①部署记录里默认 xhigh 首次冒烟烧满 512 token 无正文；②本次较低温度复测 xhigh 能答完但花 410 tokens/14.3 s，low 151 tokens/5.27 s。不把“默认档失败”写成绝对结论。
- `seg06` 画面是真实部署命令的终端重录 `demo.mp4`（原部署未录屏）；素材 31.32 s 在成片中 1.110× 微加速到 28.21 s 以对齐口播。旁白与卡片明确标注“终端演示重录 / 指标交叉核对”。
- 口播声线使用频道参考音 `channel_assets/host_voice_ref.wav`，本地 IndexTTS-2 合成；非真人新录音。
- 三档针测试均使用同一校验码 `GLIMMER-7741-DELTA`，位于填充文本约 10% 深度；未测任意位置、多针、跨文档等泛化能力。

## 4. 未验证 / 不外推

1. 单针检索成功不等于读懂、总结或推理整份百万 token；
2. 仅测约 10% 单一深度，未测任意位置、多针、多跳、跨文档；
3. mmproj 已下载且在盘上，但本次 1M 服务未加载视觉，`/props` 显示 `modalities.vision=false`，带图能力和速度未测；
4. 模型自述（Meta AI / Muse Spark）不可作为权重来源或可靠性证明；
5. 未采集功耗、温度、长时间稳定性；
6. 未测跨轮前缀缓存复用、并发吞吐或其他显存/量化配置；所有结论仅限本次单槽位 32GB vGPU。

## 5. 远程服务状态

- 采集与 TTS 期间曾暂停原 llama-server 让出显存；TTS 完成后已恢复运行并确认 `health ok`、显存回到 30,281 MiB。
- 用户随后要求闲置关机；已明确告知可立即关机，之后未再连接该机器。成片与 QA 全部在本机离线完成。
