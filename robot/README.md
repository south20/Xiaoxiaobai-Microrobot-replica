# ZERO 3W · HD1910 构建指南

以下命令均在本目录运行。请使用干净的源码副本。制镜脚本会将源目录、校准和固件等文件复制进镜像，Git 忽略规则不会阻止复制。不要在已存入实机数据的工作目录制镜。

## 1. 先在电脑做离线检查

安装 uv 后执行以下命令。这组测试使用模拟串口、模拟 IMU 及 ONNX 推理，不接真机。这里的测试依赖由 uv 解析，制镜使用[单独的版本清单](image/zero3w/requirements.txt)。

```sh
XIAOXIAOBAI_BOARD=zero3w PYTHONPATH=src uv run --no-project --python 3.12 --with numpy,pyserial,smbus3,ahrs,onnxruntime,pyyaml,pillow,websockets python -B image/zero3w/check.py
```

本次 6 项测试通过。未确认协议时，仅对 ID 1–20 保留卸力例外。测试覆盖允许卸力、越界拒绝和目标位置写入拒绝。Wi-Fi 配网另有 [3 项测试](image/zero3w/wifi/test_portal.py)，在装有 python3-dbus 的 Linux 上进入该目录运行 `python3 -m unittest test_portal`。

## 2. 编译 XIAO ESP32S3 Sense

使用 Arduino CLI 和 esp32:esp32 3.3.7，执行 `make firmware-zero3w`。此目标开启 OPI PSRAM 和 USB 头部模式，产物在 `build/xiao_face/zero3w/`。单独的应用二进制和完整 Flash 合并固件用途不同，请核对文件类型。此处已验证编译，未核对实机烧录结果。

## 3. 构建 Radxa 镜像

在支持 loop 挂载的 ARM64 Debian 或 Ubuntu 主机使用全新副本。准备 bash、make、curl、xz-utils、e2fsprogs、util-linux、udev、uv，确保 sudo 环境也能找到 uv。先阅读[构建脚本](image/zero3w/build.sh)和[系统配置](image/zero3w/provision.sh)，命令将以 root 权限挂载下载的系统镜像。

```sh
make image-zero3w
cd build/image/zero3w
sha256sum -c xiaoxiaobai-zero3w-hd1910.img.xz.sha256
```

[可选 AIC3X 音频实验](image/zero3w/aic3x/)默认关闭，针对内核 6.1.84-10-rk2410-nocsf，附[驱动源码](image/zero3w/aic3x/driver/)和[重建脚本](image/zero3w/aic3x/rebuild.sh)。需要热点配网时可改用 `make image-zero3w-wifi`，此目标与可选音频独立。它在制镜时创建热点密钥并写入镜像和旁边的 .key 文件。仅供个人构建使用，删除旁边的文件仍会保留镜像内的密钥。批量发布前需改为首次启动时按设备生成。

当前完整系统镜像尚未在此版本上重新构建和冷启动验证。Makefile 中通用的 `make image` 面向树莓派。上游其他目标可能依赖本版没有收录的应用。

## 4. 首次验证范围

先断开舵机动力支路，隔离网络，处理默认系统账户和密码。确认主板、USB 头部和 IMU 可用后，再分支检查 20 个 ID 与方向。每台机器需独立标定，ZERO 3W 读取 calibration/hd1910_neutral.json。保留运动锁定直至零位、卸力和结构间隙均通过台架验证。不要把离线推理通过作为真实步态验证。
