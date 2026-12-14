# 可选音频参考设计 · TLV320AIC3104

本目录保留 ZERO 3W 的独立音频实验，默认镜像和 Wi-Fi 镜像均不启用。定制 IMU 扩展板尚未定版，音频选型和引脚须根据最终原理图复核。不要按此处的设备树推断实物端子。

设备树假设 I²C3、I²S3、12 MHz 外部时钟和右声道输出。软件将 24 kHz 单声道转换到 48 kHz 双声道，以 XXBAIC3X 作为声卡名。此配置用于新镜像，不兼容旧版声卡名称和启动标记。

[Linux v6.1 驱动来源](https://github.com/torvalds/linux/tree/v6.1/sound/soc/codecs) · [GPL-2.0-only](COPYING)。当前模块面向 6.1.84-10-rk2410-nocsf，重建见 [rebuild.sh](rebuild.sh)。在 robot 目录使用 make update-zero3w-aic3x 打包，make image-zero3w-aic3x 构建实验镜像。仅在硬件匹配后使用。[离线音频测试](check_audio.py)使用 ALSA null，无法验证真实输出。
