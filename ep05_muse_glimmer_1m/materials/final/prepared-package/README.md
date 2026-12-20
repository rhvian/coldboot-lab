# Muse Glimmer 1.5 30B Uncensored 部署包（2026-12-20 备好，未上机）

刚才聊的选型落成可直接跑的包。**没租机、没花钱**，等你定机器。

## 先纠正一个口径
刚才报的 21.3GB 是 GiB。磁盘实际占用按十进制：**Q6_K 22.87GB + mmproj BF16 3.85GB = 26.7GB**，数据盘 50GB 放得下；Q8+mmproj = 33.5GB。显存账按 GiB 算没变。

## 推荐档（精度不要太低）
| 机器 | 档位 | 显存账 (GiB) | 说明 |
|---|---|---|---|
| vGPU-32GB / 5090 32GB | `vgpu32-q6-vision` | Q6 21.3 + mmproj 3.6 + 64K KV ~0.8 ≈ 25.7 | 日常首选，top-1 96.85% 与 Q8 基本无差 |
| vGPU-32GB / 5090 32GB | `vgpu32-q6-1m` | Q6 21.3 + q8 KV 6.5 ≈ 27.8 | 1M 上下文，不带视觉；prefill 是大头，见下 |
| 4090 24GB | `4090-24-q5-vision` | Q5 18.5 + mmproj 3.6 + 64K KV ≈ 22.9 | 24GB 唯一带视觉的舒服档 |
| 4090 48GB | `4090-48-q8-vision-1m` | Q8 27.6 + mmproj 3.6 + FP16 KV 13 ≈ 44.2 | 最高精度+1M+视觉全都要 |

KV 账的依据：52 层里 13 层全局、39 层 SWA-2048，2 个 KV 头 ×128 维 → FP16 约 13KiB/token，1M ≈ 13GiB，q8 量化减半。计算缓冲另占 1–2GiB，48GB 档若 OOM 把 KV 改 q8_0。

## CPU 怎么挑（补刚才的问题）
全 GPU 推理 CPU 只干分词/采样/调度，**看内存和核心数，不看型号**：
- 内存 ≥32GB 够，测 1M 建议 ≥60GB（AutoDL vGPU-32GB 常见配 60GB，如 Xeon 8260/6459C 方案）
- 核心 ≥12 核，多了没收益；老 Skylake（8163/6148）单核弱，prefill 拖一点但不致命
- 同卡同价选内存大的那台；候选配置发我直接帮你挑

## 1M 的真实代价
装得下 ≠ 好用。模型卡 H100 上 Q6 prompt 速度 1961 tok/s，vGPU-32GB 算力约六成，1M prefill 粗估 **15–25 分钟**（推导，未实测）。真测 1M 建议阶梯来：32K → 128K → 256K 针尖检索都过，再上 1M，别一上来烧半小时机时。

## 上机顺序（按老规矩）
1. 无卡/低价机：`./deploy.sh preflight` → `./deploy.sh download q6`（先测速选源，<10MB/s 警告；aria2 八连接；sha256 逐个校验，哈希已按 HF 仓库 rev `8ef2a4b` 钉死）
2. 加卡后：`./deploy.sh build`（llama.cpp 钉模型卡实测 commit `af0cdb0`，带 q8 KV 的 FA 编译开关；镜像须带 nvcc）
3. `./deploy.sh serve vgpu32-q6-vision`，另开终端 `./deploy.sh smoke`
4. 冒烟注意：模板默认 reasoning_effort=xhigh 很烧 token，脚本已显式 low + max_tokens 512

## 未验证项（明说）
脚本本机只过了语法检查，没上 GPU 真跑；llama.cpp 该 commit 的 q8 KV + SWA 组合、mmproj 视觉、1M 实际 prefill 速度都要上机才算数。下载源 hf-mirror 是否有此仓库副本未验证，脚本测速会自动选能通的那个。
