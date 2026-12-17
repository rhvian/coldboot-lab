# EP.03 · tela (INT4) vs ComfyUI (FP8+NVFP4) 同卡 RTX 5090 实测

> **口径说明**：两边量化精度与采样步数不同（`tela` 为 INT4 + 6 步，`ComfyUI` 为官方推荐 `FP8_scaled` + `NVFP4_AWQ` + Turbo 8 步），本目录提供**两条路线各自推荐配置**在单张 **RTX 5090 (32GB)** 上的真实冷热对比数据、完整提示词、工作流与输出原片。

---

## 1. 目录结构

- `prompts.md`：两组测试的完整英文 Prompt 与锁定参数
- `workflows/comfyui_minimax_h3_fl2va_fp8.json`：ComfyUI 原生 `MiniMaxH3ImageToVideo` API 工作流
- `keyframes/`：两组测试共用的 `1280×704` 首尾帧原图
- `videos/`：实测输出对比原片（可直接下载逐帧对照）
- `bench_results.json`：原始耗时与显存峰值记录

---

## 2. 实测数据汇总（RTX 5090 32GB · `1280×704`）

| 测试组别 | 路线配置 | 冷启动 | 热缓存 | 峰值显存 | 输出文件 |
|---|---|---|---|---|---|
| **第一组：实验室推镜** (`90帧 / 3.75s`) | **ComfyUI** (`FP8+NVFP4+Turbo 8步`) | `81.65s` | `72.61s` | `31.20–31.35 GiB` | [comfy_warm.mp4](videos/comfy_warm.mp4) |
| | **tela** (`INT4 · 6步不挂 LoRA`) | `31.21s` | `25.32s` | `15.68–15.72 GiB` | [tela_warm.mp4](videos/tela_warm.mp4) |
| **第二组：海岸超跑环绕** (`124帧 / 5.17s`) | **ComfyUI** (`FP8+NVFP4+Turbo 8步`) | `124.53s` | — | `31.09 GiB` | [comfy_s2_5s.mp4](videos/comfy_s2_5s.mp4) |
| | **tela** (`INT4 · 6步不挂 LoRA`) | `44.68s` | — | `15.69 GiB` | [tela_s2_5s.mp4](videos/tela_s2_5s.mp4) |

---

## 3. 复现命令（tela 侧）

```bash
# 第一组 (90 帧对齐)
tela render --checkpoint minimax-h3-fl2va-int4.safetensors \
  --first-frame keyframes/ep03_first_1280x704.png \
  --last-frame keyframes/ep03_last_1280x704.png \
  --size 1280x704 --frames 81 --steps 6 --seed 42 \
  --prompt "smooth cinematic camera push-in toward humanoid robotics engineer in dark cryo lab, dormant crystal core awakening and levitating with glowing electric cyan holographic rings, ambient lab lights shifting from warm amber to cool cyan, subtle cryo mist motion" \
  -o tela_s1.mp4

# 第二组 (124 帧 / 5.17 秒)
tela render --checkpoint minimax-h3-fl2va-int4.safetensors \
  --first-frame keyframes/ep03_s2_first_1280x704.png \
  --last-frame keyframes/ep03_s2_last_1280x704.png \
  --size 1280x704 --frames 124 --steps 6 --seed 88 \
  --prompt "dynamic low-angle drone tracking shot sweeping past a sleek matte-black electric hypercar accelerating along a wet coastal cliff highway at sunset into twilight mist, glowing taillight trails, ocean waves crashing below and water spray kicking up from wet asphalt" \
  -o tela_s2_5s.mp4
```

## 4. ComfyUI 侧模型清单（`Comfy-Org/MiniMax-H3`）
- `diffusion_models/minimax_h3_fl2va_pruned_fp8_scaled.safetensors` (`19.52 GB`)
- `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` (`14.61 GB`)
- `vae/minimax_h3_video_vae_int8_convrot.safetensors` (`2.7 GB`)
- `loras/minimax_h3_fl2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors` (`1.9 GB`)
