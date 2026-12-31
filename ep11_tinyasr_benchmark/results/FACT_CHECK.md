# EP11《Telegram 开源 36MB 离线语音转写 TinyASR 实测》事实核查清单（FACT_CHECK）

## 一、官方一手源数据（来源：`TelegramMessenger/TinyASR` README.md 与 `dkaraush/tinyasr` 源码）
- **项目与协议**：`TinyASR`（Telegram 端侧离线语音识别开源库，Apache-2.0 协议；Rust 核心 + C API + WebAssembly，**零外部 crate 依赖**）。
- **模型体量**：38 个 INT4 量化 Zipformer 语言包覆盖 75 种语言，单包约 `30–38 MiB`；中文包 `models/zh.tzf.gz` 官方标 `35.5 MiB`（实际 `37.25 MB`，解压 `49.85 MB`），`silero_vad.onnx.gz` `1.94 MB`（解压 `2.20 MB`）。
- **官方实标速度与内存**：内存占用约 `~100 MiB`；Galaxy Z Fold7 `~39x` 实时、Apple M5 Pro（4 线程）`~120x` 实时、Chrome WASM `~60x` 实时。
- **官方中文基准（CER）**：
  - 简体中文 `FLEURS`：`tinyasr 10.0` vs `MLKit 20.2` vs `Apple Speech 9.2` vs `Apple Dict 11.7`。
  - 简体中文 `Common Voice 17`：`tinyasr 13.1` vs `MLKit 26.0` vs `Apple Speech 12.2` vs `Apple Dict 17.1`。
  - 繁体中文 `FLEURS`：`tinyasr 9.0`。
- **源码 VAD 机制（`src/file.rs:154-164`、`src/model.rs:298/2707`）**：内置 Silero VAD v5/v6，默认双阈值 `vad_on = 0.50` / `vad_off = 0.35`（仅阿拉伯语等少数包在 TZF7 中放宽到 `0.10 / 0.06`）。

## 二、本机真机实测数据（2026-12-31，Intel Xeon E5-2680 v3 @ 2.50GHz，WSL Ubuntu，`rustc 1.95.0`）
- **编译体量**：零 crate 依赖，`cargo build --release --features c-api` 耗时 `29.49s`，产物 `libtinyasr.a` `26 MB`，静态链接可执行程序仅 `6.1 MB`。
- **Stage 2 原版默认 VAD 单线程对照**：
  - `real6.raw`（6.05s 真人中文）：加载 `1.06s`，转写 `0.83s`（`7.3x` 实时），峰值 RSS `86.4 MiB`，输出 48 字带标点与逐字时间戳。
  - `host_ref.raw`（6.05s 频道主声线真人）：加载 `1.10s`，转写 `0.80s`（`7.6x` 实时），峰值 RSS `86.9 MiB`，输出 48 字。
  - `tts60.raw`（60.00s 原测试包样本）：加载 `1.10s`，耗时 `0.14s`（`419.6x`），输出 **0 字**（`pieces=0`）。
  - `ep10_indextts60.raw`（60.00s 本机 `IndexTTS-2` 合成旁白）：加载 `1.10s`，转写 `10.32s`（`5.8x` 实时），峰值 RSS `121.8 MiB`，正常输出 `346` 字（`CER = 14.24%`）。
- **Stage 3 破案实测（Silero VAD 探针 + 强制绕过 VAD + FFT 频谱分析）**：
  - 探针统计：`ep10_indextts60.raw` 命中 `p > 0.5` 高达 `1,135 / 1,500` 帧（`max_p = 1.0000`）；`tts60.raw` 命中 `p > 0.5` 为 **`0 / 1,500` 帧**（`max_p = 0.2332`）。
  - 强行修改 `src/file.rs` 为 `self.vad_in = true` 绕过 VAD 后：`tts60.raw` 硬跑 Zipformer `5.22s`，依然吐 **0 字**。
  - FFT 频谱分析：真人 `real6.raw` 中频（`800–4000 Hz`）能量 `30.8%`、正常 TTS `ep10_indextts60.raw` 中频 `32.6%`；而 `tts60.raw` 全程 **`96.1%–99.2%` 能量集中在 800 Hz 以下**（中频仅 `0.8%`，高频 `0.0%`），证明原测试包音频本身频谱异常，并非 TinyASR/VAD 拒识 AI 合成音。
- **Stage 4 长音频多核扩展（EP10 完整 6 分 03 秒 = `363.40s`）**：
  - `1 线程`：`68.83s`（`5.3x` 实时），峰值 RSS `141.7 MiB`，输出 `2,075` 字，`CER = 16.93%`。
  - `2 线程`：`41.42s`（`8.8x` 实时），峰值 RSS `153.3 MiB`，输出 `2,075` 字（逐字一致）。
  - `4 线程`：`28.94s`（`12.6x` 实时），峰值 RSS `186.1 MiB`，输出 `2,075` 字（逐字一致）。
  - `8 线程`：`27.59s`（`13.2x` 实时），峰值 RSS `209.8 MiB`，输出 `2,075` 字（4 核后收益见顶）。
- **典型科技专名翻车原样本（来自 `bench_tinyasr_text.json`）**：
  - `Agent` -> `A镇的`；`管邮箱、理文件` -> `管油箱、锂文件`；`vLLM` -> `VRM`；`MOBIUS-1 Flash` -> `Mobile'sEFlash`；`2080 Ti` -> `二零八零钛`；`INT4` -> `印特四 / Intel / 英特斯`；`Qwen4` -> `1000问四`；`DeepSeek API` -> `DeepCKPI`；`张量核` -> `张亮和`。

## 三、绝对禁用表述
1. 禁止说「TinyASR / Silero VAD 拒识所有 AI 合成音」（已用本机 `IndexTTS-2` 证伪）。
2. 禁止说「36MB 小模型能在中英混杂科技稿上替代 Whisper 大模型」（实测 CER 16.93%，英文专名错词明显）。
3. 禁止在片尾口播或片尾卡出现任何未确认的「下期……」预告。
