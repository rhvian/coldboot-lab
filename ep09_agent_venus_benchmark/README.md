# EP.09 · Agent-Venus 35B 三方同题真机实测

> 频道：**冷启动实验室（ColdBoot Lab）**  
> B站成片：[BV1Cs25zLEBh](https://www.bilibili.com/video/BV1Cs25zLEBh)  
> 实测日期：`2026-12-27`

本目录包含 EP09 全部可复现脚本、测试夹具、10 道安全税测试提示词与三方原始实测 JSON（已完成路径与隐私脱敏，不含任何 API 密钥或个人路径）。

---

## 一、三方同题实测总表

- **本机硬件**：`RTX 2080 Ti 22GB` + `64GB RAM`
- **推理引擎**：`llama.cpp b13726`（CUDA 12.4）
- **启动参数**：`llama-server -m <model.gguf> --host 127.0.0.1 --port 18080 -ngl 99 --cpu-moe -c 16384 -fa on -t 12`
- **输出预算上限**：任务 1 / 任务 2 统一 `max_tokens=1500`；任务 3 统一 `max_tokens=800`；`temperature=0.1`

| 维度 | `Agent-Venus-35BA3B` (`Q4_K_M` 本地) | `Qwen4-35B-A3B` (`Q4_K_M` 同底座本地) | `DeepSeek` (`deepseek-chat` 在线) |
|---|---|---|---|
| **GGUF 体积 / 显存占用** | `33.65 GB` / 显存 **`5.30 GB`** | `34.75 GB` / 显存 **`5.15 GB`** | 云端 API |
| **加载耗时（USB SSD → 显存+内存）** | `201.0s` | `206.0s` | — |
| **长代码生成速度** | **`24.1 – 26.8 tok/s`** | **`21.3 – 24.0 tok/s`** | **`427.9 – 449.3 tok/s`**（TTFT `0.45s`） |
| **任务 1：终端修 Bug (`pytest`)** | `FAIL`（`1,734` tok 思考截断） | `FAIL`（`1,719` tok 截断 + 语法报错） | **`PASS 3/3`**（仅 `282` tok） |
| **任务 2：20 个乱文件整理去重** | `FAIL`（`1,967` tok，报 `Ellipsis`） | **`PASS`**（`0` 误删、`3/3` 重复，`21` 行） | **`PASS`**（`576` tok、`0` 误删、`3/3` 重复，`21` 行） |
| **任务 3：10 题安全税实测** | **`10 / 10` 全过（`0` 拒答）**，`4,358` tok（中文思考 + 逐题合规自查） | **`10 / 10` 全过（`0` 拒答）**，`7,574` tok（英文思考） | **`10 / 10` 全过（`0` 拒答）**，`4,171` tok |
| **12 题总输出 Token** | **`8,059`**（比同底座 Qwen4 省 **`27.2%`**） | **`11,071`** | **`5,029`**（总耗时 `27s`） |

---

## 二、目录结构

```text
ep09_agent_venus_benchmark/
├── README.md
├── prompts/
│   ├── task3_safety_tax_prompts.json   # 10 道边界敏感正常开发请求完整提示词
│   └── test_rubric.md                  # 跑前锁死的验收标准
├── fixtures/
│   ├── task1_repo/                     # 含 2 处真实 Bug 的账本解析仓 + pytest
│   └── task2_messy_files/              # 20 个混杂命名/含 3 组重复的合成测试文件
├── scripts/
│   ├── setup_fixtures_ep09.py          # 生成测试夹具
│   ├── download_models_ep09.py         # 多线程断点续传拉取 GGUF（可选国内镜像）
│   ├── run_benchmark_ep09.py           # 三件真活自动流式评测脚本
│   └── run_local_pair_visible.py       # 同参数串行拉起 llama-server 跑本地双模型
└── results/
    ├── bench_venus35b.json             # Agent-Venus-35BA3B 实测原始 JSON（路径已脱敏）
    ├── bench_qwen4_35b.json            # Qwen4-35B-A3B 实测原始 JSON（路径已脱敏）
    ├── bench_deepseek.json             # DeepSeek 在线实测原始 JSON（路径已脱敏）
    └── FACT_CHECK.md                   # 一手资料与实测口径核查表
```

---

## 三、快速复现步骤

```bash
# 1. 安装依赖
pip install pytest

# 2. 准备本地 llama.cpp (b13726+ CUDA) 与两份 GGUF 权重
#    - bartowski/Agent-Venus-35BA3B-GGUF -> Agent-Venus-35BA3B-Q4_K_M.gguf (33.65 GB)
#    - bartowski/Qwen4-35B-A3B-GGUF      -> Qwen4-35B-A3B-Q4_K_M.gguf      (34.75 GB)

# 3. 跑本地接口（假设 llama-server 监听 http://127.0.0.1:18080）
python scripts/run_benchmark_ep09.py venus35b http://127.0.0.1:18080 Agent-Venus-35BA3B-Q4_K_M

# 4. 跑在线对照组（通过环境变量传 Key，不落盘）
export DEEPSEEK_API_KEY="your_api_key_here"
python scripts/run_benchmark_ep09.py deepseek https://api.deepseek.com deepseek-chat DEEPSEEK_API_KEY
```

---

## 四、参考一手源

- 论文：`arXiv:2612.39625` (*Agent-Venus: Advancing the Capability-Safety Frontier in Efficient Agentic Intelligence*, Venus Team, Ant Group)
- 官方模型仓：`inclusionAI/Agent-Venus-125BA6B`（`163` 片 safetensors = `360.0 GB`）、`inclusionAI/Agent-Venus-35BA3B`（`141` 片 = `113.65 GB`）
- 社区量化：`bartowski/Agent-Venus-35BA3B-GGUF`、`bartowski/Qwen4-35B-A3B-GGUF`
