# HD1910 全身试装版 · 3D 打印盘

**[下载完整 3MF · 9 盘](https://raw.githubusercontent.com/south20/Xiaoxiaobai-Microrobot-replica/main/hardware/mechanical/%E6%89%93%E5%8D%B0%E7%9B%98/HD1910-full.3mf)** · [逐件来源与尺寸](parts.csv) · [单件 STL](../STL/) · [试装源工程](../reference/trial/)

![第 04 盘胸颈组件，左侧为双侧开口胸壳，右上为颈部叉架，右下为头部内架](previews/plate-04-guide.png)

*第 04 盘主图取自 Bambu Studio 的 3MF 视图。下表中的 9 张缩略图可点击放大。*

## 先选要打印的盘

在 Bambu Studio 里选择“打开项目”，保留多盘布局。**不装轮组可跳过第 08 盘。第 09 盘请先清点舵机随附的舵盘和盖件，再按缺件数量选打。** 如果使用其他屏幕，请先核对第 05 盘转接槽和安装孔。

| 打印范围 | 盘内对象 | 预计 PLA 用量 | 预计打印时间 |
| --- | ---: | ---: | ---: |
| 01–07 全部打印 | 41 | 642.4 g | 33 小时 07 分 |
| 01–09 全部打印，含选打件 | 92 | 715.9 g | 37 小时 26 分 |

## 逐盘零件与选打说明

零件后的数字对应切片软件中的“原版附件-编号”。这些附件按外形和装配位置标注，换用其他硬件时请按编号核对[尺寸和来源](parts.csv)。表中数量为盘内数量，耗材与时间按整盘切片估算。

| 盘号与预览 | 零件名称与数量 | 打印选择 | 用料与时间 |
| :---: | --- | --- | ---: |
| **01 左腿**<br><a href="previews/plate-01.png"><img src="previews/plate-01.png" width="144" alt="左腿排盘"></a> | **6 件**<br>左脚掌、左踝双舵机座、左小腿叉架、左大腿叉架、左髋双舵机座、左髋上叉架各 1 件 | 基础件。建议先试装这一侧 | 91.8 g<br>4 h 11 min |
| **02 右腿**<br><a href="previews/plate-02.png"><img src="previews/plate-02.png" width="144" alt="右腿排盘"></a> | **6 件**<br>右脚掌、右踝双舵机座、右小腿叉架、右大腿叉架、右髋双舵机座、右髋上叉架各 1 件 | 基础件。注意区分左右侧 | 91.1 g<br>4 h 19 min |
| **03 双臂 V2**<br><a href="previews/plate-03.png"><img src="previews/plate-03.png" width="144" alt="双臂 V2排盘"></a> | **8 件**<br>肩外壳、V2 肩连接座、上臂座、前臂叉架各 2 件，左右各 1 套 | 基础件。连接座 13 号在右，16 号在左 | 94.9 g<br>5 h 02 min |
| **04 胸颈**<br><a href="previews/plate-04.png"><img src="previews/plate-04.png" width="144" alt="胸颈排盘"></a> | **3 件**<br>后撑加长、短柱、双侧开口胸壳 × 1，颈部叉架 × 1，头部内架 × 1 | 基础件。改用新版胸壳时只需补打缺件 | 115.1 g<br>6 h 27 min |
| **05 头部**<br><a href="previews/plate-05.png"><img src="previews/plate-05.png" width="144" alt="头部排盘"></a> | **4 件**<br>头部前后壳各 1 件（2、4），ST7789 无柱面板 × 1，内侧支架 × 1（19） | 面板按屏幕选打。宜星 2 英寸 ST7789 配 25 × 15 mm 转接板，见[安装剖面](../reference/trial/ST7789.html) | 80.1 g<br>4 h 31 min |
| **06 腰部与腿罩**<br><a href="previews/plate-06.png"><img src="previews/plate-06.png" width="144" alt="腰部与腿罩排盘"></a> | **6 件**<br>骨盆下壳 × 1（6），腰部围壳 × 1（15），大腿罩 × 2（79、83），小腿罩 × 2（81、85） | 骨盆下壳用于装配。外罩可等关节试装后再打 | 126.3 g<br>6 h 20 min |
| **07 手部与附件**<br><a href="previews/plate-07.png"><img src="previews/plate-07.png" width="144" alt="手部与附件排盘"></a> | **8 件**<br>手部外壳 × 2（138、140），小盖板 × 1（65），大盖板 × 1（67），短条连接件 × 4（57、59、61、63） | 按装配选件。先核对盖板与线束空间 | 43.2 g<br>2 h 17 min |
| **08 轮组**<br><a href="previews/plate-08.png"><img src="previews/plate-08.png" width="144" alt="轮组排盘"></a> | **10 件**<br>轮架 × 2（91、94），轮子 × 8（93、95–101），每侧 1 架 4 轮 | **整盘选打**。仅装轮组时需要，装好后检查并脚间隙 | 55.8 g<br>2 h 55 min |
| **09 舵盘小件**<br><a href="previews/plate-09.png"><img src="previews/plate-09.png" width="144" alt="舵盘小件排盘"></a> | **41 件**<br>圆盘件 × 16（29–43 的奇数编号、68–75），从动端盖 idle_cap × 25（103–126、128） | **按需选打**。先比对轴端、孔距和随附配件，不必一次打完 41 件 | 17.7 g<br>1 h 24 min |

## 01–09 盘共用打印参数

九盘使用同一套配置，已逐盘核对切片输出。以下是工程保存的参数，换用其他打印机、耗材或热床时，请选择匹配的预设重新切片。

| 项目 | 工程设置 |
| --- | --- |
| 机型与喷嘴 | Bambu Lab A1，0.4 mm 喷嘴，纹理 PEI 板 |
| 材料与温度 | Generic PLA，第一料槽，喷嘴 220 °C，热床 65 °C |
| 层高 | 首层 0.20 mm，其余层 0.20 mm |
| 外墙与封顶 | 3 圈墙，顶面 5 层，底面 3 层 |
| 稀疏填充 | 30%，Zig-zag 折线 |
| 支撑 | 自动树状支撑，阈值角度 30°，顶部 Z 间距 0.20 mm |
| 外沿 | 自动外沿，宽度设置 5 mm，实际生成范围以切片预览为准 |

## 版本与验证

- 2026-12-19 汇总。24 个 HD1910 试装及改版件，68 个沿用件。重新排盘以留出支撑和外沿空间，统一映射到第一料槽，换色请按需重新指定。每件的源工程、对象编号、面数和摆放尺寸见清单。
- 使用 Bambu Studio 02.09.02.65 完成全部 9 盘切片。92 个对象的流形检查均通过。以上是切片估算，未逐件重新打印验证。换机型或材料后请重新切片，检查首层、支撑和螺孔。
- 先试装一侧。查看[试装基线的 20 轴接触记录](../../validation/trial-20261215.csv)，该记录早于肩部与面板 V2，不能当作新版本的运动限位。重点复核肩部前抬、低头、髋部和并脚轮组间隙。
- 早期[行程复核版六盘](https://github.com/south20/Xiaoxiaobai-Microrobot-replica/tree/4a904036cae1b54fc031c1035d03fab937fb5f34/hardware/mechanical)留在历史版本。避免与当前文件混打。
- 基于 [AI-FanGe 与启元机器人团队的小小白](https://github.com/AI-FanGe/A-MicroRobot-that-can-Rollerskate)改制，沿用 [CC BY-NC-SA 4.0](../../LICENSE)。

SHA-256 · `b2ccf313c07e756ab0f9f94b5ce56c26e5a2842e3d5b530fb378cc3c6119aa7d`

## English

Open the [complete 3MF](https://raw.githubusercontent.com/south20/Xiaoxiaobai-Microrobot-replica/main/hardware/mechanical/%E6%89%93%E5%8D%B0%E7%9B%98/HD1910-full.3mf) as a project in Bambu Studio. Plates 1–7 contain the legs, V2 arms, revised chest and neck, ST7789 head, body covers and hands. Select plates 8–9 according to the wheel and servo hardware you use. The file includes a short-post chest with extended rear supports and openings on both sides. All nine plates sliced successfully on the A1 profile above. Verify fit and clearance on your own build before moving the joints.
