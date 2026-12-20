# Muse Glimmer 1.5 视频素材清单（2026-12-20 实测）

## 已实测，可直接讲
- 机器：westd vGPU-32GB（RTX 4080 SUPER 魔改 32GB，32760 MiB），Xeon Platinum 8470Q，数据盘 50GB
- 选型：AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF，Q6_K（22.87GB）+ mmproj-BF16（3.85GB），sha256 均校验通过
- 为什么 Q6_K：与 Q8_0 top-1 一致率 96.85% vs 96.90%，差距可忽略；32GB 卡上 Q6_K + q8_0 KV 才能上 1M
- 架构卖点：52 层中 13 层全局注意力 + 39 层 2048 滑动窗口，KV 头 2 个，1M KV（q8_0）约 6.7GB
- 1M 档启动：-c 1048576，显存 30281/32760 MiB，health ok
- 冒烟（reasoning low）：生成 29.07 tok/s，短 prefill 890 tok/s
- 坑：默认 xhigh 推理档会烧满 512 token 无正文，日常必须显式设 low
- 128K 针测试：实际 prompt 148,941 token，10% 深度校验码准确找回；prefill 1629 tok/s（91s），生成 21.8 tok/s
- 512K 针测试：实际 prompt 523,341 token，校验码准确找回；prefill 989 tok/s（529s），生成 14.1 tok/s
- 下载实况：HF 直连不通，hf-mirror 16 连接分片聚合约 7.4MB/s，Q6_K 约 52 分钟下完

## 还没测，视频里不能讲成已完成
- 真 1M 针测试：只证明了 1M 能分配启动、512K 能检索；1M 深度检索未跑。按 512K 速度推算 prefill 约 20 分钟出头
- 视觉档：mmproj 已下完校验，但 Q6+视觉+64K 未做冒烟
- 多深度针测试：只测了 10% 深度一个点

## 包内文件
- DEPLOY-LOG.md：全流程记录
- scripts/download.py：16 连接分片下载器
- scripts/needle_test.py：针测试脚本
- prepared-package/deploy.sh + README.md：四档 serve 部署包

注：原 materials.zip 里的 scripts/rssh.py 含机器登录密码，本清理版已剔除该文件，不要把原包外发。
