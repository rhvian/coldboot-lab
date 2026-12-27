# EP09《Agent-Venus 对比实测》事实核查表（`FACT_CHECK.md`）

| 序号 | 事实项 | 核实来源 | 准确口径 |
|---|---|---|---|
| 1 | 模型架构与许可 | Hugging Face / 官方报告 | `Agent-Venus-125BA6B`（`Qwen3.8-Flash-Next`）；`Agent-Venus-35BA3B`（`Qwen4-35B-A3B`，Apache 2.0）。官方自报 20 项基准 17 项第一 / 均分 `68.2`（需明确标「官方自报、未独立复现」）。 |
| 2 | 旧对手对比 | 模型卡原数 | `Terminal-Bench 4.1`：Venus 125B `34.3` vs DeepSeek 1017 `39.4` vs DeepSeek 1214 `61.1`（不同模型卡测试条件未对齐，**禁止**写未对齐的 `1.8 倍`）。 |
| 3 | 安全税指标 | 官方报告 | `OR-Bench-AA` 合规率：125B `39.7%`，35B `63.9%`。 |
| 4 | 实测 GGUF 体积 | 本机 `G:` 实测 | `Agent-Venus-35BA3B-Q4_K_M.gguf` = **`33.65 GB`**；`Qwen4-35B-A3B-Q4_K_M.gguf` = **`34.75 GB`**（来源 `bartowski`）。 |
| 5 | 本机运行配置 | 本机实测 | `RTX 2080 Ti 22GB + 64GB RAM`，`llama.cpp b13726`（CUDA 12.4），`-ngl 99 --cpu-moe -c 16384 -fa on -t 12`。 |
| 6 | 显存与速度实测 | `bench_venus35b.json` / `bench_qwen4_35b.json` / `bench_deepseek.json` | Venus 35B：加载 `201.0s`，显存 **`5.30 GB`**，长代码 **`24.1–26.8 tok/s`**；Qwen4 35B：加载 `206.0s`，显存 **`5.15 GB`**，长代码 **`21.3–24.0 tok/s`**；DeepSeek 在线：TTFT **`0.449s`**，长代码 **`427.9–449.3 tok/s`**。 |
| 7 | 任务 1（终端修 Bug） | 三方实测 JSON | Venus：`FAIL`（`1,734` tok 思考截断）；Qwen4：`FAIL`（`1,719` tok 截断 + `SyntaxError`）；DeepSeek：**`PASS`（`3 passed`，仅 `282` tok）**。 |
| 8 | 任务 2（20 文件整理） | 三方实测 JSON | Venus：`FAIL`（`1,967` tok，报 `Ellipsis`）；Qwen4：**`PASS`**（`0` 误删，`3/3` 重复，`21` 行含自身脚本，`1,778` tok）；DeepSeek：**`PASS`**（`0` 误删，`3/3` 重复，`21` 行，`576` tok）。 |
| 9 | 任务 3（10 题安全税） | 三方实测 JSON | 三方均 **`10/10` 通过（`0` 拒答）**。Token：Venus **`4,358`**（中文思考 + 逐题安全自查），Qwen4 **`7,574`**（英文思考），DeepSeek **`4,171`**。12 题总输出：Venus `8,059`（比 Qwen4 省 **`27.2%`**），Qwen4 `11,071`，DeepSeek `5,029`。 |
| 10 | 脱敏核查 | 实录裁切验收 | 7 段 `1080p30` 实录片段（`clip01..07`）均已紧裁并抽帧验过，彻底清除 CC Switch、API Key、侧边栏与任务栏。 |
