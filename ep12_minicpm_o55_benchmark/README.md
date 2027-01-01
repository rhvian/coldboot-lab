# EP12 · MiniCPM-o 5.5（35B-A3B MoE 全双工）RTX 2080 Ti 22GB 实测归档

本目录包含「冷启动实验室」EP12 实测所使用的全部 WSL2 CUDA 编译脚本、ModelScope 全栈权重下载脚本、5 组同文件真机压测脚本、原始 JSON 统计与事实核验文档（已脱敏）。

## 1. 模型定位与适用边界

- **模型**：OpenBMB `MiniCPM-o 5.5`（2026-12-29 开源，Apache-2.0，35B-A3B MoE，40 层 / 256 专家激活 8 个）
- **定位**：全双工语音前端 + 实时视觉感知 + 派活给外部 Agent 的调度口（非代码/深度推理主力，不能独立完成端到端电脑操作）
- **全栈实下体积**：LCO `Q4_K_M` 语言模型 `21.17 GB` + 9 个多模态子模块 `3.49 GB` = **`24.66 GB` (`22.97 GiB`)**（未含 KV 缓存）
- **同文件对照依据**：核验 `OpenBMB/llama.cpp-omni` 源码 `src/llama-model.cpp:1372-1388`——同一个 `LCO-MiniCPM-o-5_5-Q4_K_M.gguf`，不传 `--moe-slot-bank` 即走常规映射（Group A），传入 `--moe-slot-bank 256 --moe-decode-window 48` 即激活 LES 2.0 专家流式（Group B/C），省去 `21.2 GB` 重复下载。

## 2. 5 组真机实测结果（RTX 2080 Ti 22GB + 64GB RAM，`-c 16384`）

测试环境：2018 魔改 22GB RTX 2080 Ti (`sm_75`) + 64GB RAM + WSL2 Ubuntu CUDA 12（源码编译 `llama.cpp-omni`），每组连续跑 10 个 1 秒全双工单元，对照官方 M5 Mac 32GB 的 `1.25 秒 / 1 秒` 实时红线：

| 组别 / 模式 | 存储介质 | 初始化耗时 | 显存峰值 | 1 秒输入中位耗时 | 结论 |
|---|---|---:|---:|---:|---|
| **Group A · 默认映射（关 LES）** | USB 盘 | 141.22s | **16.3 GiB** | **1.61s**（热态 **1.14–1.34s**） | 22G 不 OOM，预热后最接近实时线 |
| **Group B1 · LES 2.0（关 FC）** | USB 盘 (9P) | 59.18s | 12.4 GiB | 23.72s | USB 随机读 I/O 成为绝对瓶颈 |
| **Group B2 · LES 2.0（关 FC）** | **WSL2 原生 NVMe** | **9.90s** | **12.4 GiB** | **1.92s**（快 **12.3 倍**） | 救回 12.3 倍，仍略高于默认映射 |
| **Group C1 · LES 2.0（开 FC）** | USB 盘 (9P) | 48.30s | 12.8 GiB | 28.94s | 严重爆速 |
| **Group C2 · LES 2.0（开 FC）** | **WSL2 原生 NVMe** | **5.99s** | 12.8 GiB | **4.08s**（慢 **2.1 倍**） | 开工具调用算力翻倍；成功产出 6 段 24kHz TTS |

- 底层打断接口 `POST /v1/stream/break` 实测响应：`2.6 – 2.9 ms`（控制层无阻塞，瓶颈全在推理算力与磁盘 I/O）。

## 3. 硬件选购与部署结论

1. **12–16GB 显存 + 高速 NVMe 固态**：开 LES 2.0（`--moe-slot-bank 256 --moe-decode-window 48`），可将 35B 全栈压进 `12.4 GiB` 显存；**严禁将 LES 权重放 USB 外接盘或机械盘**。
2. **22GB 显存 + 64GB 内存**：**建议关掉 LES 走默认映射**（利用 Linux 页缓存常驻热门专家），显存峰值 `16.3 GiB` 不爆显存，热态 `1.14–1.34s/1s` 反而比 LES 更快。
3. **需要开启工具调用（FC）边看边聊**：老卡 `4.08s/1s` 扛不住实时流，现阶段直接用官方云端接口或更高算力显卡。

## 4. 目录结构

- `scripts/step0_build_wsl_cuda.sh`：WSL2 Ubuntu CUDA `sm_75` 编译 `llama.cpp-omni`
- `scripts/step1_download_minicpm_o55.py`：ModelScope 8 线程拉齐 24.66 GB 全栈权重
- `scripts/step2_bench_22gb_ab.py`：USB 盘 Group A / B1 / C1 压测与 `/v1/stream/break` 延迟测量
- `scripts/step2b_nvme_les.py`：WSL2 原生 NVMe ext4 Group B2 / C2 压测
- `results/`：5 组完整 JSON 指标与实时日志
- `docs/FACT_CHECK.md`：全量数据来源与事实核验清单
