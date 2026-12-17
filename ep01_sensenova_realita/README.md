# EP.01 · SenseNova-Realita 四卡 RTX 5090 部署实测

- 对应模型：`SenseNova-Realita`（FP8 量化版）
- 实测结论：
  - 单卡单 chunk ~8s，四卡序列并行 `2.1–2.5s / chunk`（距 24fps `0.71s` 实时差约 3 倍）
  - `576p` 相比 `768×1344` 仅快 ~4%
  - 32GB 显存卡必须保留 `cpu_offload`，建议系统内存 `128GB+`
