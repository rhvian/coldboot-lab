# EP.04 · 52 分钟 AI Agent 无人值守做片全实录（DSH + FlowCanvas + Google Flow）

> 对应频道 **「冷启动实验室」EP.04**，完整归档 DSH 智能体无人值守操控本地 `FlowCanvas` 与 `gflow-cli` 制作 30 秒时空一镜到底短片《雨夜灯渡（LANTERN ACROSS TIME）》的提示词、逐笔积分账本、末尾缓停脚本与成品素材。

## 目录结构

```
ep04_flowcanvas_lantern_across_time/
├── README.md                        # 本期复盘与工程说明
├── prompts.md                       # 6 镜完整英文 Prompt 与中文分镜解析
├── storyboard.json                  # 6 镜结构化分镜与核心意象锚点
├── budget_ledger.json               # 起始 962 → 结束 872 逐笔积分账本（实花 90 / 上限 300）
├── tail_deceleration_blend.py       # 末尾 1.5s 线性缓停重映射脚本
├── ep04_narration_segments.json     # EP.04 解说口播稿全文
└── media/
    ├── lantern_across_time_30s_720p.mp4   # 30.000s 最终成片（1280×720, 24fps, 无音轨）
    ├── 雨夜灯渡_六镜总览.jpg               # 6 镜总览联系表
    ├── 首尾同灯_对照.jpg                   # 00:00.0 vs 00:30.0 同灯意象对照
    └── flowcanvas_final_ui.png            # 最终 30 节点 / 11 连线 FlowCanvas 画布全景
```

## 实测路线与核心数据

1. **绕过阻断（0 扣费）**：
   - 本地参考图 `i2i` 触发 `UploadConsentRequiredError (exit 46)`（不代点同意条款）
   - 同项目 UUID `i2i` 触发代理直连阻断（`exit 11`）
   - UUID 首尾帧 `i2v` 触发 `FlowHostMigratedError (exit 36)`
   - 5 次探测均在预检拦截，实扣 **0 积分**
2. **最终实跑链（实花 90 / 封顶 300 积分）**：
   - **S1（00–05s）**：`omni-1.2-flash` 文生视频 T2V（1280×720, 24fps, 120 帧）→ 扣 **15**
   - **S2–S6（05–30s）**：在同一 Flow media ID 上连续 5 次原生 `video extend`（`macaron_cookie_extend_5s`，每次 +5s / 120 帧）→ 每次扣 **15**，共 **75**
   - **总花费**：`962 → 872`（实花 **90** 积分，余 **210**）
3. **本地后处理（0 积分）**：
   - **末尾 1.5s 线性缓停**：将 `28.500–30.000s` 重映射至源 `28.5–29.25s`（`684 + k - k^2/72` 线性混合），使末尾逐帧运动读数由 `1.32` 单调降至 `0.03/255`，稳停于茶馆门口朱红金鱼灯。
   - **FlowCanvas 30 节点 / 11 连线回写**：保存旧画布操作前快照，发生旧标签覆盖事故后自动从快照逐字段恢复并重建新画布。
