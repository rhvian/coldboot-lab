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
| **EP.05** | 32GB 显卡硬塞 Muse Glimmer 1.5 30B + 100 万上下文 | Q6_K 显存账、三档针测试（实际 1,029,453 tokens / prefill 26:32）、xhigh 推理档代价与完整边界 | [ep05_muse_glimmer_1m/](ep05_muse_glimmer_1m/) |
