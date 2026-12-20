# Muse Glimmer 1.5 30B Uncensored 部署记录

目标：Q6_K 精度档 + q8_0 KV 上 1M 上下文；留全流程与素材做视频。

## 选型结论（2026-12-20）
- 模型：AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF，拒绝方向消融烘焙版
- Q6_K 与 Q8_0 差距可忽略（top-1 96.85% vs 96.90%），选 Q6_K
- 架构：52 层，13 全局 + 39 滑动窗口(2048)，KV 头 2 个 → 1M KV FP16 约 13.3GB，q8_0 量化约 6.7GB
- 32GB 卡：Q6_K(22.87GB) + q8_0 KV(6.7GB) ≈ 29.6GB 上 1M；带视觉(3.85GB)时上下文降到 64K
- 文件大小（十进制 GB）：Q6_K 22.87，mmproj-BF16 3.85

## 机器预检（11:25）
- RTX 4080 SUPER 魔改 32GB（vGPU-32GB），驱动 580.95.05
- CPU：Xeon Platinum 8470Q；数据盘 /root/autodl-tmp 50GB 空盘；系统盘 30GB 余 17GB
- python 在 /root/miniconda3/bin（不在 PATH）；CUDA 12.4；ffmpeg/cmake/git 有；aria2 无
- 公钥登录被拒（平台 sshd 设置），用密码登录

## 下载（11:26 起）
- huggingface.co 直连不通；ModelScope 无此仓库；hf-mirror 单流 4.75MB/s
- 自写 16 连接分片下载器 scripts/download.py，聚合约 7.4MB/s（机器带宽上限）
- 沙箱中转测速：scp 上传 <0.5MB/s，不可用
- Q6_K 预计约 50 分钟下完；mmproj 随后

## 编译
- llama.cpp 作者实测 commit af0cdb0a1e502a5610e4d44cb2047d27208f8c60
- 备好的部署包在 prepared-package/（deploy.sh 四档 serve + sha256 校验）

## 待办
- [ ] Q6_K + mmproj 下载完成，sha256 校验
- [ ] llama.cpp CUDA 编译（sm_89）
- [ ] 冒烟：64K+视觉 / 1M 纯文本两档启动，测生成速度与显存
- [ ] 阶梯测上下文 32K→128K→256K→1M（prefill 耗时、检索准确）
- [ ] 素材打包：日志、速度表、显存截图数据、启动命令

## 实测结果（12:32–12:42）
- Q6_K sha256 OK；mmproj-BF16 下载完成（524s）sha256 OK
- 1M 档启动：-c 1048576 q8_0 KV，显存 30281/32760 MiB，health ok
- 冒烟（reasoning low）：生成 29.07 tok/s，短 prefill 890 tok/s；默认 xhigh 会烧满 512 token 无正文
- 128K 针测试：实际 prompt 148,941 token，10% 深度校验码准确找回；prefill 1629 tok/s（91s），该深度生成 21.8 tok/s
- 512K 针测试进行中
- 512K 针测试通过：实际 prompt 523,341 token，校验码找回；prefill 989 tok/s（529s），生成 14.1 tok/s
- 使用：本地 ssh -L 8080 隧道 → http://127.0.0.1:8080 网页聊天 / OpenAI 兼容接口 /v1；推理档显式 low
- 真 1M 针测试通过（15:47–16:14）：实际 prompt 1,029,453 token，10% 深度校验码找回；prefill 647 tok/s（1592s），生成 9.4 tok/s
