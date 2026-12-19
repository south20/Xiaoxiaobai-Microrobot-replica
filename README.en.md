# Xiaoxiaobai · A Low-Cost Desktop Humanoid Replica

[简体中文](README.md) · **English** · **[3D Print Plates](hardware/mechanical/打印盘/)** · [Download full 3MF](https://raw.githubusercontent.com/south20/Xiaoxiaobai-Microrobot-replica/main/hardware/mechanical/%E6%89%93%E5%8D%B0%E7%9B%98/HD1910-full.3mf)

## 01　Meet Xiaoxiaobai

Xiaoxiaobai is a desktop humanoid with an expressive screen, a camera for visual recognition and monitoring, and 20 joints driven by affordable Chinese servos. Start in a browser to rotate the 3D model, inspect the components and try facial expressions. To develop custom motions, you can train policies in MuJoCo using proximal policy optimization (PPO).

The project has implemented walking, running, jumping, waving, making a heart with both hands, standing at attention and a 30-second dance. This repository includes the controller and selected policies. The full training environment is separate, and validation on the HD1910 prototype varies by motion.

![Xiaoxiaobai next to its 3D model on a laptop. The workshop background was edited with AI.](assets/hero.png)

**Xiaoxiaobai-Microrobot-replica** is an independently maintained project covering component selection, 3D printing, electronics, assembly, deployment and calibration. The physical prototype is assembled and displays expressions. Motion and interaction tests are ongoing.

| Feature | What you can try |
| --- | --- |
| Expressions and audio | Choose a smile, a curious look or a shy face for the head display. Configure voice chat for spoken interaction. |
| Motion control | Preview commands on the virtual robot and explore standing, upper-body control, walking and running modes. |
| Vision | The head houses a camera and microphone. |
| Custom shells | Describe a new look to generate concept art. Printable shells are on the roadmap. |

### Keeping the build affordable

The prototype uses **20 Feetech HD1910 servos**. We have observed occasional packet loss and positioning errors. We plan to test custom metal-geared servos compatible with the XL330 communication protocol. For the head, we will compare the existing XIAO ESP32S3 Sense with a custom camera board. A single chest PCB combines the IMU, servo communications and power distribution.

See the [bill of materials](BOM.en.md). The final build cost is pending receipts for wiring, fasteners, filament and prototype boards.

### WeChat community

Join the group to compare builds and discuss policy training and electronics. Click the QR code for the original image.

<a href="assets/wechat-group.jpg"><img src="assets/wechat-group.jpg" width="300" alt="WeChat invitation for the Xiaoxiaobai replica group"></a>

Use this code **before December 21, 2026**. Check this page for a replacement after it expires.

## 02　Choosing a main controller

Both options share the same mechanical design. The main controller runs the robot software and web console. The XIAO runs its own firmware.

| | Radxa ZERO 3W (RK3566) | Allwinner A733 |
| --- | --- | --- |
| Role | Reference platform for the first prototype | Candidate for local inference. The [A733 MX-HN3](https://docs.allwinnertech.com/docs/soc/a733-aiot-linux/) NPU offers up to 3 TOPS. Board selection is pending. |
| Operating system | ARM64 Debian image scripts included | Board and base image pending |
| Interfaces | Code for servo UART, I²C IMU and USB head link | UART, I²C, USB and expansion connectors need verification |
| Availability | [Build from source](robot/README.md). Cold-boot validation is pending. | No image available yet |

Once an A733 board is selected, we will compare control-loop timing, communication reliability and total cost using the same peripherals and motions.

## 03　Prototype and progress

<img src="assets/prototype.jpg" width="390" alt="Smiling robot prototype with exposed shoulder brackets, servos and wiring">

*The shoulder covers are off in this assembly photo. The opening image uses a separate prototype photo with an AI-edited workshop background.*

### Completed

- [x] Assembled the physical prototype and displayed expressions on the head screen.
- [x] Combined the HD1910 build into one 3MF with 9 plates and 92 objects. All plates sliced successfully in Bambu Studio.
- [x] Designed the first power distribution layout.
- [x] Checked connector clearance, cable routing, voltage drop and temperature rise with the chest enclosure.
- [x] Prepared the custom IMU board schematic, PCB and parts list, and fabricated the first prototype boards.
- [x] Compiled the XIAO USB firmware, passed six offline regression tests and ran the web console in mock mode.

### Next steps

- [ ] Assemble and test the integrated chest PCB, then publish the schematic, layout and bill of materials.
- [ ] Address overlapping inner wheels with the feet together and shell collisions during combined hip flexion, roll and yaw. Validate each motion on hardware.
- [ ] Add assembly photos and actual costs. Check first boot, credentials and bench performance before releasing flashable images.
- [ ] Evaluate the A733 and a lower-cost head board. Start printable shell experiments with the left shoulder.

[Roadmap](docs/roadmap.md) · [Assembly and calibration](docs/build.md) · [Known clearance issues](hardware/validation/试装与复核说明.md) — detailed guides are in Chinese.

## 04　Servos and electronics

### 20 Feetech HD-1910-C001 servos

Left and right refer to the robot’s own sides. Hip IDs cross between sides. Check the [joint mapping](robot/src/constants.py) before assembly.

| Assembly | Joint order | Left IDs | Right IDs | Count |
| --- | --- | --- | --- | ---: |
| Hip | Yaw, roll, pitch | 7, 2, 3 | 1, 8, 9 | 6 |
| Knee | Flexion | 4 | 10 | 2 |
| Ankle | Pitch, roll | 5, 6 | 11, 12 | 4 |
| Arm | Shoulder pitch, shoulder roll, elbow | 16, 17, 18 | 13, 14, 15 | 6 |
| Head | Yaw 19, pitch 20 | — | — | 2 |

Open the [complete 9-plate project](hardware/mechanical/打印盘/) in Bambu Studio. It includes the V2 shoulder mounts, revised short-post chest with openings on both sides and the V2 ST7789 panel. [Individual STL files](hardware/mechanical/STL/) cover the 24 modified parts. Check [baseline clearance data](hardware/validation/trial-20261215.csv) and verify the revised parts on your own build.

### Chest and head

| Module | Design and status |
| --- | --- |
| [IMU and servo interface](hardware/electronics/imu/) | The repository includes an LSM6DSV16X driver. Final connections will be documented after board testing. |
| [Power distribution](hardware/electronics/power/) | Left and right power branches share the chest PCB with the servo bus. The earlier 42 × 28 mm standalone layout is available for reference. |
| [XIAO ESP32S3 Sense](robot/firmware/xiao_face/) | Connects over USB and handles the screen, camera and microphone. A custom camera board is under consideration. |

**The integrated PCB still needs testing after component assembly.** Do not fabricate or power hardware from the preliminary distribution layout.

## 05　Software and web console

The main board runs the [Python controller](robot/src/) and [web console](robot/webui/). The [servo driver](robot/src/hd1910.py) reads joint feedback, and the [IMU driver](robot/src/lsm6dsv16x.py) reads orientation data. The head runs separate [ESP32S3 firmware](robot/firmware/xiao_face/).

The screenshots below show the local console in **mock mode**. The virtual pose illustrates commands. See section 03 for physical testing progress.

### Dashboard

Inspect the virtual robot and its components on the left. Use the chat panel and command shortcuts on the right.

![Web console showing the robot, electronic components and chat](assets/ui/home.png)

### Motion, expressions and sound

| Motion control | Expressions and sound |
| --- | --- |
| [![Motion modes](assets/ui/motion.png)](assets/ui/motion.png) | [![Expression picker](assets/ui/interaction.png)](assets/ui/interaction.png) |
| Explore torque-off, position-controlled standing, locomotion and upper-body control. | Browse 88 expressions and adjust audio settings. |

### Try it without hardware

Install uv and run these commands from the repository root.

```sh
cd robot
PYTHONPATH=src uv run --no-project --python 3.12 --with numpy,pyserial,smbus3,ahrs,onnxruntime,pyyaml,pillow,websockets \
  python -m api --mock --host 127.0.0.1 --port 8000 --no-ble
```

Open `http://127.0.0.1:8000/` and press Ctrl+C in the terminal to stop. Before deployment, review the [image, firmware and offline testing guide](robot/README.md) and change default login and OTA update passwords.

### Restyle the robot with natural language

> Use $robot-restyle to give Xiaoxiaobai a red and gold racing finish. Put 20 on the shoulder and keep the smiling display.

![Red and gold shell concept](assets/restyle.png)

The [robot-restyle skill](skills/robot-restyle/) runs in Codex with image generation enabled, separately from the web console. It produces concept art. The [printable shell plan](skills/robot-restyle/references/printable-shell.md) covers CAD, clearance checks and test fitting.

---

**Acknowledgments and [licenses](LICENSE.md)**

Thank you to **AI-FanGe, the Qiyuan Robotics team** and the contributors to [A-MicroRobot-that-can-Rollerskate](https://github.com/AI-FanGe/A-MicroRobot-that-can-Rollerskate) for sharing Xiaoxiaobai. This project reuses the basic shell design, selected printed parts, control framework and motion policies. It maintains HD1910 mechanical changes, clearance records, controller ports and customization tools for a low-cost build.

We also thank [microban](https://github.com/Rhoban/microban), [mjlab_microban](https://github.com/MarcDcls/mjlab_microban) and [microduck](https://github.com/pollen-robotics/microduck). Derived mechanical designs are shared under [CC BY-NC-SA 4.0](hardware/LICENSE), which requires attribution, noncommercial use and sharing adaptations under the same terms. See [software licensing](robot/LICENSE) and [component notices](LICENSE.md) for details.
