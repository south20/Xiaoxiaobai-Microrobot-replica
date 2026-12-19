# Core bill of materials

[简体中文](BOM.md) · **English** · [Project overview](README.en.md)

Quantities are per robot. Pending costs are unknown, not zero. Wait for tested manufacturing files before ordering custom boards.

| Part | Specification | Quantity | Notes |
| --- | --- | ---: | --- |
| Bus servos | Feetech HD-1910-C001 | 20 | 12 legs, 6 arms, 2 head |
| Main board | Radxa ZERO 3W (RK3566) or Allwinner A733 | 1 | Image scripts target the ZERO 3W. A733 validation is pending. |
| Storage | microSD | 1 | Size for the uncompressed disk image |
| Head and camera | XIAO ESP32S3 Sense | 1 set | Camera and microphone included |
| Display | ST7789 | 1 | Check flex cable, opening and firmware pins |
| Chest PCB | IMU, servo bus and power distribution | 1 | Fabricated. Files will follow assembly and testing. |
| Printed parts | [Nine-plate project](hardware/mechanical/打印盘/), select optional parts as needed | 1 set | Include filament, supports and reprints |
| Power, protection and wiring | Select after load tests and interface verification | TBD | Electrical validation pending |
| Horns, fasteners, wheels and fittings | Check hardware supplied with the servos | TBD | Confirm during assembly |
