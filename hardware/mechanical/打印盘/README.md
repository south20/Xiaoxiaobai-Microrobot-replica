# HD1910 全身试装版 · 3D 打印盘

**[下载完整 3MF · 9 盘](https://raw.githubusercontent.com/south20/Xiaoxiaobai-Microrobot-replica/main/hardware/mechanical/%E6%89%93%E5%8D%B0%E7%9B%98/HD1910-full.3mf)** · [逐件来源与尺寸](parts.csv) · [单件 STL](../STL/) · [试装源工程](../reference/trial/)

在 Bambu Studio 中选择“打开项目”，保留多盘布局。第 4 盘使用**后撑加长、短柱、双侧开口**的胸壳，另含颈部叉架和头部内架。第 3 盘采用 13、16 号 V2 双肩连接座。第 5 盘适用于宜星 2 英寸 ST7789，采用 25 × 15 mm 转接板无柱槽，见[安装剖面文件](../reference/trial/ST7789.html)。

| 盘号 | 内容 | 对象 | 预计用料 | 预计时间 |
| --- | --- | ---: | ---: | ---: |
| 1 | 左腿 | 6 | 91.8 g | 4 h 11 min |
| 2 | 右腿 | 6 | 91.1 g | 4 h 19 min |
| 3 | 双臂 · V2 | 8 | 94.9 g | 5 h 02 min |
| 4 | 胸颈 · 短柱双侧开口 | 3 | 115.1 g | 6 h 27 min |
| 5 | 头壳与屏幕 · V2 | 4 | 80.1 g | 4 h 31 min |
| 6 | 腰部与腿罩 | 6 | 126.3 g | 6 h 20 min |
| 7 | 手部与附件 | 8 | 43.2 g | 2 h 17 min |
| 8 | 轮组 · 选用 | 10 | 55.8 g | 2 h 55 min |
| 9 | 小件 · 选用 | 41 | 17.7 g | 1 h 24 min |

全部切片共 **92 个对象，约 716 g、37 小时 26 分钟**。包含选用件。第 8 盘为轮组，第 9 盘为原版小件，按实际舵盘、轮组和紧固方式选打。请勿把盘内数量直接当成必装数量。

## 版本与验证

- 2026-12-19 汇总。24 个 HD1910 试装及改版件，68 个沿用件。重新排盘以留出支撑和外沿空间，统一映射到第一料槽，换色请按需重新指定。每件的源工程、对象编号、面数和摆放尺寸见清单。
- 以 Bambu Studio 02.09.02.65、A1、0.4 mm 喷嘴、0.2 mm 层高、Generic PLA、3 圈墙、30% 填充和自动树状支撑完成全部 9 盘切片。92 个对象的流形检查均通过。以上是切片估算，未逐件重新打印验证。换机型或材料后请重新切片，检查首层、支撑和螺孔。
- 先试装一侧。查看[试装基线的 20 轴接触记录](../../validation/trial-20261215.csv)，该记录早于肩部与面板 V2，不能当作新版本的运动限位。重点复核肩部前抬、低头、髋部和并脚轮组间隙。
- 早期[行程复核版六盘](https://github.com/south20/Xiaoxiaobai-Microrobot-replica/tree/4a904036cae1b54fc031c1035d03fab937fb5f34/hardware/mechanical)留在历史版本。避免与当前文件混打。
- 基于 [AI-FanGe 与启元机器人团队的小小白](https://github.com/AI-FanGe/A-MicroRobot-that-can-Rollerskate)改制，沿用 [CC BY-NC-SA 4.0](../../LICENSE)。

SHA-256 · `b2ccf313c07e756ab0f9f94b5ce56c26e5a2842e3d5b530fb378cc3c6119aa7d`

## English

Open the [complete 3MF](https://raw.githubusercontent.com/south20/Xiaoxiaobai-Microrobot-replica/main/hardware/mechanical/%E6%89%93%E5%8D%B0%E7%9B%98/HD1910-full.3mf) as a project in Bambu Studio. Plates 1–7 contain the legs, V2 arms, revised chest and neck, ST7789 head, body covers and hands. Select plates 8–9 according to the wheel and servo hardware you use. The file includes a short-post chest with extended rear supports and openings on both sides. All nine plates sliced successfully on the A1 profile above. Verify fit and clearance on your own build before moving the joints.
