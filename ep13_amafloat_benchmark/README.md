# EP13 · AmaFloat v0.4.0 无损压缩与 114GB 流式真机实测（冷启动实验室）

本目录归档了「冷启动实验室」EP13 视频《不量化，114GB 塞进 4GB 显卡？2080 Ti 实测 AmaFloat v0.4.0》的全部脱敏实测脚本、环境基线、探针工具、结构化 JSON 结果以及官方项目/模型权重链接。

---

## 一、AmaFloat 是什么？适合谁用？

- **核心定位**：`AmaFloat` 是一个针对 **BF16 大语言模型与扩散模型** 的**无损权重压缩格式（`.amaf`）与多后端推理引擎**（Rust + CUDA / Vulkan / Metal + PyTorch `amafloat-torch`）。
- **核心原理**：不量化、不校准、不掉精度；利用 BF16 高位指数分布高度集中的特点，通过霍夫曼编码把权重压到原体积约 **67%** 存入显存，推理时在 GPU 寄存器内现解压。
- **适用范围**：
  1. **消费级显存紧缺、但不想忍受量化掉智商**：7B–9B 原版 BF16 模型显存降约 1/3，老卡（带宽受限）反而提速 15% 左右，同后端 100% 逐字一致。
  2. **极小显存硬啃大模型（CUDA 专属）**：`--bit-split` 可再砍一半显存（44% BF16）；`Qwen4-35B-A3B`（114GB BF16）可通过 `--expert-cache` 或 NVMe SSD 流式压进 4GB 显存预算（以速度换显存）。
  3. **视频/图像生成省显存**：`amafloat-torch` 接入 `diffusers` 或 ComfyUI，Wan2.1 1.3B 峰值显存省近 800 MiB，单步开销仅 +0.5%，latent 逐位一致。
- **不适用 / 边界**：
  - Windows `pip install amafloat` 默认是 **Vulkan 版**，不支持 `--bit-split` 与 Qwen4 SSD 流式；
  - **WSL2** 因 WDDM 驱动把 `cuMemHostAlloc` 锁页内存硬上限卡死在 `1024 MiB`，无法运行 8B `--bit-split` 或 Qwen4 流式；
  - 想用完整 CUDA 功能，必须 **原生 Linux** 或 **Windows 原生 MSVC + CUDA 源码编译**。

---

## 二、官方资料与模型权重链接

| 类别 | 名称 | 链接 |
| :--- | :--- | :--- |
| 项目源码与 Release | AmaFloat v0.4.0（commit `c584943`） | https://github.com/AmaLS367/AmaFloat/releases/tag/v0.4.0 |
| PyTorch / ComfyUI 扩展 | amafloat-torch v0.4.0+ | https://github.com/AmaLS367/AmaFloat/releases/tag/torch-v0.4.0 |
| 8B 原版 BF16 权重 | Qwen/Qwen3-8B（16.382 GB） | https://huggingface.co/Qwen/Qwen3-8B |
| 8B 官方预压 `.amaf` | AmaLS367/Qwen3-8B-AmaFloat（11.088 GB） | https://huggingface.co/AmaLS367/Qwen3-8B-AmaFloat |
| 114GB MoE 预压 `.amaf` | AmaLS367/Qwen4-35B-A3B-AmaFloat（76.33 GB） | https://huggingface.co/AmaLS367/Qwen4-35B-A3B-AmaFloat |
| 视频生成 Denoiser | Wan-AI/Wan2.1-T2V-1.3B-Diffusers | https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B-Diffusers |

---

## 三、本机测试环境（`results/env_baseline.json`）

- **GPU**：NVIDIA GeForce RTX 2080 Ti 22GB（魔改显存，`sm_75`），驱动 `591.74`
- **CPU / 内存**：Intel Xeon E5-2680 v3 @ 2.50GHz，63.84 GB DDR4（WSL2 分配 31.26 GB）
- **编译工具链**：Windows 原生 `rustc 1.101.0 + MSVC 14.50 + CUDA 12.4`；WSL2 `rustc 1.95.0 + CUDA 13.0`
- **版本锁定**：`AmaFloat v0.4.0`（`c5849438223a7bcd66d585a941e62c3b544de543`），`amafloat-torch 0.4.1`，`PyTorch 2.11.0+cu128`

---

## 四、核心实测结果汇总

### 1. 无损压缩与 SHA-256 往返（`results/bench_sha256_and_8b.json`）
- `Qwen3-8B` 全 5 分片本地实压：`16.382 GB -> 11.087 GB`（**67.68%**，耗时 `333.18s`）
- 分片 1（3.996 GB）往返解压 SHA-256：`31d6a825ae35f11fb85b195b4c42c146c051e446433125a215336abdf95cbf5f`（**100% 逐位一致**）

### 2. Qwen3-8B 同卡五档对照（`--ctx 2048 --chat --max-tokens 400 --ignore-eos`，贪心解码）

| 档位 | 生成速度 | 权重显存 | 系统峰值显存 | 400 tokens 一致性 |
| :--- | ---: | ---: | ---: | :--- |
| Win 原生 CUDA BF16 | `34.96 tok/s` | `15622.0 MiB` | `17761 MiB` | 基准（SHA `fce769b7e62c5836`） |
| Win 原生 CUDA `--hz` | **`40.52 tok/s` (+15.9%)** | `10747.8 MiB` | `13214 MiB` (-4547 MiB) | **100% 逐字一致**（`max |diff| = 0.0000`） |
| Win 原生 CUDA `--bit-split` | `14.95 tok/s` | `6842.3 MiB` | `9249 MiB` (-8512 MiB) | **100% 逐字一致**（`max |diff| = 0.0000`，草稿接受率 `91.7%`，Host RAM `3905.5 MiB`） |
| Win Vulkan BF16 | `35.28 tok/s` | — | `17483 MiB` | Vulkan 基准（SHA `5f09603e163c5841`） |
| Win Vulkan `--hz` | **`40.63 tok/s` (+15.2%)** | — | `13001 MiB` (-4482 MiB) | **同后端 100% 逐字一致**（跨后端因浮点归约顺序与 CUDA 有差异） |

### 3. Qwen4-35B-A3B（114 GB BF16 / 71.09 GiB `.amaf`）Windows 原生 CUDA 两档（`results/bench_win_cuda_final.json`）

| 档位 | 生成速度 | 引擎显存 / 峰值显存 | 引擎 Host RAM | 128 tokens 一致性 |
| :--- | ---: | ---: | ---: | :--- |
| 22GB 实用档（`--hz --expert-cache`, ctx=4096） | **`15.57 tok/s`** | `18590 MiB` / `20251 MiB` | `29216 MiB` | 基准（SHA `8ad62b26058af45e`） |
| ~4GB 预算档（NVMe SSD 流式, RAM=8000, VRAM=400, ctx=1024） | `3.36 tok/s` | **`3638 MiB`** / `5058 MiB` | `7997 MiB` | **100% 逐字一致**（SHA `8ad62b26058af45e`） |

### 4. Wan2.1 1.3B Denoiser 旁证（`results/bench_wan21.json`，`480x320x17f`）
- 权重显存：`2719.9 -> 1948.5 MiB`（`-771.4 MiB`）；峰值显存：`3778.0 -> 2996.8 MiB`（**`-781.2 MiB`**）
- 单步耗时：`1454.34 -> 1461.87 ms`（**`+0.52%`**）；latent `bit_exact_latent = true`，`max_abs_diff = 0.0`

### 5. 实测定位的两道系统硬墙（`scripts/probe_wsl_pinned.py`）
- **WSL2 WDDM 锁页内存墙**：`cuMemHostAlloc(CU_MEMHOSTALLOC_DEVICEMAP)` 在 `1024 MiB` 返回 `0`，`1200 MiB` 及以上直接返回 `CUDA_ERROR_OUT_OF_MEMORY`。
- **Windows Vulkan WDDM 共享显存墙**：64 GB 内存主机在装入 `31.12 GB` 专家时触及 50% 物理内存上限报 `A device memory allocation has failed`。

---

## 五、快速上手命令

```bash
# 1. Windows / Linux 最省事体验（Vulkan 版，适合 7B-9B 无损省显存）
pip install -U amafloat
amafloat run qwen3:8b --hz

# 2. 原生 CUDA 源码编译（解锁 --bit-split 与 Qwen4 SSD 流式）
git clone --branch v0.4.0 https://github.com/AmaLS367/AmaFloat.git
cd AmaFloat
cargo build --release -p amafloat-cli -p amafloat-engine

# 3. diffusers / ComfyUI 视频生成无损省显存
pip install amafloat-torch
# Python 中在加载模型后加一行：amafloat.compress(pipe.transformer)
```
