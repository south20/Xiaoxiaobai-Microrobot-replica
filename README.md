# 小小白 Xiaoxiaobai · 低成本复刻项目

**简体中文** · [English](README.en.md) · **[3D 打印盘](hardware/mechanical/打印盘/)** · [下载完整 3MF](https://raw.githubusercontent.com/south20/Xiaoxiaobai-Microrobot-replica/main/hardware/mechanical/%E6%89%93%E5%8D%B0%E7%9B%98/HD1910-full.3mf)

## 01　小小白介绍和低成本复刻

小小白是一台会做表情的桌面人形机器人。它通过摄像头进行视觉识别与监控，用国产低成本舵机驱动全身 20 个关节。你可以先在浏览器里转动三维模型、查看部件、试选表情，再用 MuJoCo 和 PPO 算法在仿真环境中训练定制动作。

项目已实现行走、跑步、跳跃、打招呼、比心、站军姿和 30 秒舞蹈等动作。当前仓库提供控制程序与部分动作策略，未收录完整训练工程。不同动作在 HD1910 实机上的验证进度各有不同。

![小小白原型和电脑中的三维模型，工作室背景经 AI 编辑](assets/hero.png)

**Xiaoxiaobai-Microrobot-replica** 是一个独立维护的整机复刻项目，覆盖选型、打印、电路、装配、系统部署和标定。实机已完成原型装配和表情显示，运动与交互功能分阶段验证。

| 功能 | 可以做什么 |
| --- | --- |
| 表情与声音 | 在控制台挑选微笑、好奇、害羞等表情，在头部屏幕上展示，也可以配置语音对话 |
| 运动控制 | 通过虚拟模型预览动作，查看站立、上肢和走跑等控制入口。 |
| 视觉交互 | 头部集成摄像头和麦克风 |
| 个性化外壳 | 用一句话生成换装概念图，后续计划输出适配现有结构的 3D 打印文件 |

### 低成本方案

原型使用 **20 颗飞特 HD1910**。目前观察到偶发通信丢包和定位误差，下一步计划测试与 XL330 通信协议兼容的定制金属齿轮舵机。头部先使用 XIAO ESP32S3 Sense，再与定制摄像头板比较成本。胸部采用一体板方案，将 IMU、舵机通信与躯干分电集成在同一块 PCB 上。

[查看核心物料与成本计算方法](BOM.md) · 整机实付总价待补齐线束、紧固件、打印耗材和板卡打样费用后公布。

### 小小白复刻交流群

欢迎交流低成本复刻方案，训练模型和硬件设计思路。

<a href="assets/wechat-group.jpg"><img src="assets/wechat-group.jpg" width="300" alt="小小白复刻群微信二维码"></a>

当前群码请在 **2026 年 12 月 21 日前** 使用。过期后请查看本页更新。

## 02　两款主控方案

两条路线共用同一套机械设计。主控负责运行机器人控制程序和网页服务，头部的 XIAO 单独运行固件。

| 对比项 | Radxa ZERO 3W（RK3566） | 全志 A733 |
| --- | --- | --- |
| 定位 | 首台原型与软件开发基线 | 面向端侧推理，[A733 MX-HN3](https://docs.allwinnertech.com/docs/soc/a733-aiot-linux/) 的 NPU 峰值为 3 TOPS，具体板型待定 |
| 系统 | 已有 ARM64 Debian 镜像构建脚本 | 待确定具体板卡和系统底包 |
| 外设 | 已有舵机串口、I²C 姿态采集和 USB 头部通信代码 | 待核对串口、I²C、USB 和扩展板接口 |
| 复刻进度 | 可[从源码构建](robot/README.md)，整盘冷启动验收待完成 | 尚无可用镜像 |

确认全志板型后，将用同一套动作和外设对比控制周期、通信稳定性与整机成本。

## 03　原型实拍、当前进度与待办

<img src="assets/prototype.jpg" width="390" alt="小小白原型实拍，屏幕显示笑脸，肩部、舵机和线束外露">

*装配中的小小白。肩部外壳尚未装上，可以看到舵机、支架和外露线束。第一部分的工作室主图基于另一张实拍照片编辑。*

### 已完成

- [x] 搭建实体原型，点亮头部屏幕并显示表情。
- [x] 将 HD1910 全身试装件汇总为一份 3MF，共 9 盘、92 个对象，已通过 Bambu Studio 全盘切片。
- [x] 完成躯干分电部分的首版设计。
- [x] 编译 XIAO USB 头部固件，通过 6 项离线回归测试，运行网页控制台模拟模式。
- [x] 联合验证分电板与胸部外壳，检查插拔空间、线束、压降和温升。
- [x] 完成定制 IMU 扩展板的原理图、PCB、物料表和首轮打样。

### 接下来要做

- [ ] 完成一体板贴片和整板测试，通过后公开原理图、PCB 和物料表。
- [ ] 解决并脚时内侧轮重叠、屈髋叠加横滚或偏航时碰壳的问题，逐项复核实机动作。
- [ ] 补齐装配照片和实付成本，完成镜像首启、凭据与台架验收后发布烧录包。
- [ ] 验证全志候选主控和低成本头部板，从左肩开始试做可打印换装件。

[详细开发计划](docs/roadmap.md) · [装配与标定清单](docs/build.md) · [已知干涉与试装限制](hardware/validation/试装与复核说明.md)

## 04　舵机与电路适配

### 20 颗飞特 HD-1910-C001

左右以机器人自身为准。髋部编号有交叉，装配时请按关节核对 [ID 映射](robot/src/constants.py)。

| 部位 | 关节顺序 | 左侧 ID | 右侧 ID | 数量 |
| --- | --- | --- | --- | ---: |
| 髋部 | 偏航、横滚、俯仰 | 7、2、3 | 1、8、9 | 6 |
| 膝部 | 屈伸 | 4 | 10 | 2 |
| 踝部 | 俯仰、横滚 | 5、6 | 11、12 | 4 |
| 手臂 | 肩俯仰、肩横滚、肘 | 16、17、18 | 13、14、15 | 6 |
| 头部 | 偏航 19、俯仰 20 | — | — | 2 |

打开[完整 3D 打印盘](hardware/mechanical/打印盘/)，第 3 盘是 V2 双肩，第 4 盘包含后撑加长、短柱、双侧开口胸壳，第 5 盘包含 ST7789 无柱面板。另提供 [24 个单件 STL](hardware/mechanical/STL/) 和[试装基线接触记录](hardware/validation/trial-20261215.csv)。肩部和面板改版后需重新核对间隙。

### 电路与头部

| 模块 | 设计用途与进度 |
| --- | --- |
| [定制 IMU 扩展板](hardware/electronics/imu/) | 一体板上的姿态采集与舵机通信部分。仓库提供 LSM6DSV16X 驱动，最终接口以测试后发布的文件为准 |
| [躯干分电部分](hardware/electronics/power/) | 左右供电支路与舵机通信总线。仓库保留早期 42 × 28 mm 独立布局草案作参考 |
| [XIAO ESP32S3 Sense](robot/firmware/xiao_face/) | 通过 USB 连接主控，负责表情屏、摄像头和麦克风。后续评估集成摄像头的低成本定制板 |

**一体板已打样，贴片后仍需完成整板测试。** 当前公开的分电布局只用于结构讨论，请勿直接投板或按草案接线通电。

## 05　软件与控制台

主控运行 [Python 控制程序](robot/src/)和 [Web 控制台](robot/webui/)，通过[总线驱动](robot/src/hd1910.py)读取关节反馈，通过 [IMU 驱动](robot/src/lsm6dsv16x.py)采集姿态。头部使用独立的 [ESP32S3 固件](robot/firmware/xiao_face/)。

以下截图来自本仓库的**本地模拟模式**。页面中的虚拟姿态和动作选项用于演示，实机验证进度见第三部分。

### 控制台总览

左侧可以查看虚拟机器人、部件位置和运动模式，右侧是对话与快捷指令。

![小小白控制台总览，显示三维模型、电子部件和对话区](assets/ui/home.png)

### 运动控制与表情声音

点击截图可查看大图。

| 运动控制 | 表情与声音 |
| --- | --- |
| [![运动模式选择与状态说明](assets/ui/motion.png)](assets/ui/motion.png) | [![表情选择界面](assets/ui/interaction.png)](assets/ui/interaction.png) |
| 查看零力矩、位控站立、走跑和上肢控制模式 | 浏览 88 种表情，切换屏幕显示并设置声音 |

### 在电脑上试用

安装 uv 后，在仓库根目录执行以下命令。模拟模式无需连接机器人。

```sh
cd robot
PYTHONPATH=src uv run --no-project --python 3.12 --with numpy,pyserial,smbus3,ahrs,onnxruntime,pyyaml,pillow,websockets \
  python -m api --mock --host 127.0.0.1 --port 8000 --no-ble
```

启动后在浏览器打开 `http://127.0.0.1:8000/`，按 Ctrl+C 停止。准备部署到主控时，请阅读[系统镜像、固件构建与离线测试指南](robot/README.md)。

部署到实机前，请检查并更换默认登录和 OTA 更新密码。

### 自然语言换装 Skill

> 用 $robot-restyle 给小小白换上红金竞速涂装，肩部标出 20，保留屏幕笑脸。

![红金竞速换装概念设计](assets/restyle.png)

[robot-restyle](skills/robot-restyle/) 在支持图像生成的 Codex 中运行，独立于机器人控制台。当前输出为概念图，后续按[可打印外壳流程](skills/robot-restyle/references/printable-shell.md)验证建模、干涉和试装。

---

**致谢与[许可说明](LICENSE.md)**

感谢 **AI 研究室·帆哥、启元机器人团队**及 [A-MicroRobot-that-can-Rollerskate](https://github.com/AI-FanGe/A-MicroRobot-that-can-Rollerskate) 的贡献者公开小小白的设计。这里沿用其基础外形、部分打印件、控制框架和运动策略，围绕低成本复刻重新整理机械、电子、部署与验收流程。HD1910 改件、干涉记录、主控移植与换装工具均在本仓库维护。

感谢 [microban](https://github.com/Rhoban/microban)、[mjlab_microban](https://github.com/MarcDcls/mjlab_microban) 和 [microduck](https://github.com/pollen-robotics/microduck) 对原项目的贡献。硬件衍生设计采用 [CC BY-NC-SA 4.0](hardware/LICENSE)，含非商业和相同方式共享条件。软件及第三方组件见[许可说明](LICENSE.md)。
