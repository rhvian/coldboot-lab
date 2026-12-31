# EP11 · Telegram TinyASR（36MB 离线语音转文字）老至强实测与 VAD 破案（冷启动实验室）

本目录收录「冷启动实验室」EP11《36MB 纯 CPU 跑出 12.6 倍实时！Telegram 开源 TinyASR 实测与 60 秒白卷悬案破案》的全部脱敏脚本、C 测试外壳、源码 VAD 探针补丁、CER 评分脚本与真实终端日志。

## 这个模型是干什么的？
- **定位**：**TinyASR** 是 Telegram 工程师开源的**端侧纯离线语音转文字（ASR）引擎**（Apache-2.0 协议，源码 [`dkaraush/tinyasr`](https://github.com/dkaraush/tinyasr)，权重 [`TelegramMessenger/TinyASR`](https://huggingface.co/TelegramMessenger/TinyASR)）。
- **核心特点**：中文包 `zh.tzf.gz` 仅 **36 MB**（INT4 量化 Zipformer），**零第三方 Rust 依赖**，不靠显卡、纯 CPU 离线运行，内置标点、逐字时间戳与 Silero VAD，并支持编译为 C 静态库和浏览器 WebAssembly。
- **适合场景**：手机端侧语音转文字、老旧/无独显电脑离线速记、浏览器本地语音输入、日常中文会议记录与聊天语音条转写。
- **不适合场景**：高密度中英混杂的硬核科技稿、专有名词/英文缩写密集的视频字幕（36MB 小词表扛不住生僻缩写，需换大型离线 ASR 或加定制热词，且仍需人工终校）。

## 本机实测环境与核心结果
- CPU：`Intel Xeon E5-2680 v3 @ 2.50GHz`（2014 年老至强，WSL Ubuntu，`rustc 1.95.0`）
- 编译：`cargo build --release --features c-api` 耗时 **`29.49s`**（零 crate 依赖）；自写 C 壳链接后单文件可执行程序仅 **`6.1 MB`**。
- **60 秒交白卷悬案破案**：
  - 本机 `IndexTTS-2` 60 秒中文旁白：Silero VAD 命中 `1,135/1,500` 帧（`max_p = 1.000`），10.3s 正常吐出 `346` 字（CER `14.24%`）。
  - 原实测包 `tts60.raw`：Silero VAD `p > 0.5` 为 `0/1,500` 帧（`max_p = 0.233`），强制修改 `src/file.rs` 绕过 VAD 硬灌 Zipformer 跑 5.22s 依然吐 0 字；FFT 频谱分析显示 `96.1%–99.2%` 能量死在 `800 Hz` 以下（中频仅 `0.8%`），证明原测试音频本身频谱残缺，并非模型拒识 AI 合成音。
- **6 分 03 秒（`363.4s`）长音频多核扩展（输出均为 2,075 字，逐字一致，CER `16.93%`）**：
  | 线程数 | 耗时 | 实时倍率 | 峰值内存 (RSS) |
  |---:|---:|---:|---:|
  | 1 线程 | 68.83s | 5.3x | 141.7 MiB |
  | 2 线程 | 41.42s | 8.8x | 153.3 MiB |
  | **4 线程（甜点）** | **28.94s** | **12.6x** | **186.1 MiB** |
  | 8 线程（触顶） | 27.59s | 13.2x | 209.8 MiB |

## 目录结构
- `scripts/`：模型拉取（`step0_fetch_tinyasr_assets.py`）、PCM 样本准备（`prepare_fixtures_ep11.py`）、C 基准外壳（`tinyasr_bench.c`）、五阶段全自动实测与 VAD 源码探针脚本（`run_ep11_bench.sh`）、CER 评分脚本（`score_ep11_cer.py`）
- `results/`：完整终端日志（`run_ep11_log.txt`）、识别原文与 CER 结果（`bench_tinyasr_text.json`）、事实核查清单（`FACT_CHECK.md`）、V2 口播定稿（`script_final.md`）
