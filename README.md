# 冷启动实验室 · ColdBoot Lab

> B站 / YouTube 硬核 AI 与本地算力实测频道 **「冷启动实验室」** 官方开源总仓。  
> 每期独立归档于对应子目录，包含可复现部署命令、工作流 JSON、完整提示词与实测对比原片。

## 期数索引

| 期数 | 主题 | 核心内容 | 目录 / 仓库 |
|---|---|---|---|
| **EP.01** | SenseNova-Realita 20 分钟长视频数字人 | 四卡 RTX 5090 部署实测、三大暗坑与实时性边界 | `ep01_sensenova_realita/` |
| **EP.02** | 扔掉 PyTorch 与连线：tela 裸机引擎 | `tela` + MiniMax-H3 INT4 部署脚本与自搭 Web 面板 | [rhvian/coldboot-lab-tela](https://github.com/rhvian/coldboot-lab-tela) |
| **EP.03** | tela vs ComfyUI 同卡 5090 硬碰 H3 | INT4 vs FP8+NVFP4 冷热耗时、5 秒悬崖超跑与原片/工作流 | [ep03_tela_vs_comfyui/](ep03_tela_vs_comfyui/) |
| **EP.04** | 52 分钟 AI Agent 无人值守做片全实录 | DSH + FlowCanvas + Google Flow 一镜到底《雨夜灯渡》、提示词、积分账本与缓停脚本 | [ep04_flowcanvas_lantern_across_time/](ep04_flowcanvas_lantern_across_time/) |
| **EP.05** | 32G 显存硬开 100 万上下文：模型说装不下，结果自己住进去了 | **v2 Human Cut（5:25，Gemini 网页端审核 PASS，既定频道声线重混）**：真实部署重演素材作主体、动态注意力账本、三档针测试（实际 1,029,453 tokens / Prefill 26:32 / 端到端 26:39）、显存↔时间账单与诚实边界 | [ep05_muse_glimmer_1m/](ep05_muse_glimmer_1m/) |
| **EP.09** | 蚂蚁新模型三笔账对不上！Agent-Venus 35B 真机三方同题实测 | 原论文（arXiv:2612.39625）与 HF 分片三笔账核查、RTX 2080 Ti 22GB + 64GB RAM（`--cpu-moe` 仅占 `5.3 GB` 显存）同底座 `Qwen4-35B-A3B` 与 `DeepSeek` 三方实测脚本、10 道安全税提示词、测试夹具与原始 JSON | [ep09_agent_venus_benchmark/](ep09_agent_venus_benchmark/) |
