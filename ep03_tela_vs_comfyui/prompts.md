# EP.03 测试提示词与参数对照表

## 锁定通用参数
- **硬件**：RTX 5090 (32GB)
- **分辨率**：`1280×704`
- **tela 配置**：`minimax-h3-fl2va-int4.safetensors` · `6 steps` · `cfg=1.0` · 不挂 LoRA
- **ComfyUI 配置**：`minimax_h3_fl2va_pruned_fp8_scaled.safetensors` + `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` + `minimax_h3_fl2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors` · `8 steps` · `cfg=1.0` · `euler / simple` · `shift_video=12.0 / shift_audio=3.0`

---

## 第一组：科幻实验室推镜（`90 帧 / 3.75s` · `seed=42`）
- **首帧**：`keyframes/ep03_first_1280x704.png`
- **尾帧**：`keyframes/ep03_last_1280x704.png`
- **Prompt**：
```text
smooth cinematic camera push-in toward humanoid robotics engineer in dark cryo lab, dormant crystal core awakening and levitating with glowing electric cyan holographic rings, ambient lab lights shifting from warm amber to cool cyan, subtle cryo mist motion
```

---

## 第二组：低机位海岸悬崖超跑环绕（`124 帧 / 5.17s` · `seed=88`）
- **首帧**：`keyframes/ep03_s2_first_1280x704.png`
- **尾帧**：`keyframes/ep03_s2_last_1280x704.png`
- **Prompt**：
```text
dynamic low-angle drone tracking shot sweeping past a sleek matte-black electric hypercar accelerating along a wet coastal cliff highway at sunset into twilight mist, glowing taillight trails, ocean waves crashing below and water spray kicking up from wet asphalt
```
