<div align="center">

<img src="assets/design-cover.webp" width="1200" alt="Drowsy Sponge 产品概念海报：深海蓝背景中的金黄色多孔桌面装置，机械眼睑半闭" />

# Drowsy Sponge · 会犯困的空气提醒器

**空气变差，它就慢慢闭上眼睛。持续异常，它会眨眼并振动，提醒你通风。**

[![Firmware validation](https://github.com/sissixie777777/Spongebob/actions/workflows/firmware.yml/badge.svg)](https://github.com/sissixie777777/Spongebob/actions/workflows/firmware.yml)
![Arduino Nano](https://img.shields.io/badge/ARDUINO-NANO-6ce4cb?style=flat-square&labelColor=103144)
![PlatformIO](https://img.shields.io/badge/PLATFORMIO-C%2B%2B-ffcf59?style=flat-square&labelColor=103144)
[![MIT License](https://img.shields.io/badge/LICENSE-MIT-eee7d5?style=flat-square&labelColor=103144)](LICENSE)

[**交互演示**](#01--交互演示) · [**结构设计**](#02--结构设计) · [**现场演示**](#03--现场演示) · [**工程资料**](#04--工程资料)

<sub>封面为 ImageGen 产品概念渲染，非实物照片。</sub>

</div>

<br />

<img src="assets/specs.svg" width="1000" alt="正式模式持续异常30分钟触发；三次振动；Nano默认三档角度控制；控制循环无阻塞等待" />

## 01 / 交互演示

**让人一眼看懂空气的变化。** 眼睑负责表达趋势，振动负责提醒行动。装置没有显示屏，日常使用时只需看它的表情。

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/hero-still.png" />
  <img src="assets/hero.gif" width="1000" alt="交互演示：睁眼、半闭、闭眼提醒、恢复睁眼" />
</picture>

| 发生了什么 | 海绵怎么回应 |
| --- | --- |
| 🌿 **空气良好** | 睁眼，保持安静。 |
| 💤 **空气变差** | Nano 相对指数达到 800 时半闭，达到 900 时全闭。 |
| 🔔 **持续异常** | 正式模式 **30 分钟**后眨眼并振动三次。若仍异常，每 **10 分钟**再提醒一次。 |
| ✨ **通风后恢复** | 当平滑读数回落到恢复阈值，停止剩余提醒、睁眼、清零计时。 |

<sub>动画压缩了时间，展示交互原理。MQ135 提供相对空气状态趋势，<code>air_index</code> 不是 CO₂ ppm。</sub>

## 02 / 结构设计

<img src="assets/design-exploded.webp" width="1200" alt="产品概念爆炸图，从前到后为金色多孔外壳、双眼睑机构、传感与驱动层以及深蓝电源背盖" />

<sub>ImageGen 结构概念图，展示外壳、眼睑机构、电子层和背部电源的布局意图。内部器件为示意，请以接线说明和实际装配为准。</sub>

| 设计层 | 在项目里负责什么 |
| --- | --- |
| **外观 / Enclosure** | 金黄色多孔外壳和深蓝色背盖，正面只保留可读的眼部表情。 |
| **眼睑 / Motion** | SG90 带动双眼睑。全开、半闭、全闭分别发送 170°、140°、75° 指令。 |
| **感知 / Sensing** | MQ135 每 100 ms 采样，平滑读数与阈值回差抑制临界抖动。 |
| **反馈 / Feedback** | 三线振动模块发出三次 0.5 秒触觉提醒。动作期间继续采样。 |

**默认硬件：** Arduino Nano · MQ135 · SG90 · 带驱动振动模块。Nano 默认关闭霍尔反馈，无法确认眼睑实际位置。另有 **XIAO ESP32S3 / N20 / L293D / 5 霍尔**配置，两者共享同一套交互逻辑。

<details>
<summary><b>展开查看控制流程、保护机制和原版设计</b></summary>

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/control-loop-still.png" />
  <img src="assets/control-loop.gif" width="1000" alt="控制流程：MQ135采样、判断阈值、霍尔定位和定时提醒" />
</picture>

上图展示可选霍尔反馈方案。默认 Nano 上电发送 170° 全开指令。仅启用霍尔反馈的配置需要寻找 H1，并设有 3 秒定位超时。XIAO 版一读到目标霍尔信号就暂停电机，信号稳定后才确认到位，减少错过狭窄感应区的机会。霍尔冲突、位置顺序反向或传感器持续贴近量程边缘都可能触发故障停机，详见[固件手册](docs/FIRMWARE.md)。

[默认接线](docs/WIRING.md) · [原 XIAO 概念解构图](spongebob_exploded_final_20260929.png) · [原 XIAO 电路图](spongebob_wiring_final_20260929.png) · [设计档案](docs/upstream/README.md)

</details>

## 03 / 现场演示

**用 `nano_demo` 演示完整交互，评审不用等 30 分钟。** 演示配置为 5 秒预热、30 秒首次提醒、10 秒重复提醒。完成后切回 `nano` 恢复正式时序。

1. **睁眼。** 上电后等待预热结束，确认 `NORMAL` 和 `position=1`。
2. **变困。** 用安全的可控 ADC 输入展示空气指标越过阈值，看眼睑变化及 `HIGH_AIR_TIMING`。
3. **提醒。** 维持异常到 30 秒，看眨眼与三次振动；再让指标回落，观察取消提醒和睁眼复位。

从全闭回落时，指数低于 860 转半闭，低于 760 睁眼。指数首次达到 800 开始计时，降至 700 或以下才清零。以上阈值依据样机观察选取。

模拟输入用于演示控制流程。实际 MQ135 阈值和舵机行程须先在实物上[标定](docs/CALIBRATION.md)。

<details>
<summary><b>展开烧录命令</b></summary>

安装 [PlatformIO](https://docs.platformio.org/en/latest/core/installation/index.html)，按[接线说明](docs/WIRING.md)完成连接。在仓库根目录运行，将 `COM5` 替换为实际端口：

```bash
pio run -e nano_demo -t upload --upload-port COM5
pio device monitor --port COM5 --baud 115200
```

新 bootloader 的 Nano 正式配置使用 `nano_new_bootloader`。测试串口可发送 `s` 查看状态；发生故障时先检查机械和接线，再发送 `r` 重试。更多配置见[固件手册](docs/FIRMWARE.md)。

</details>

## 04 / 工程资料

Arduino IDE 用户可打开 [DrowsySponge.ino](DrowsySponge/DrowsySponge.ino)，同目录的三个源码文件与 `firmware/` 保持一致。

| 继续了解 | 入口 |
| --- | --- |
| 接线、两套硬件的差异 | [接线说明](docs/WIRING.md) |
| 舵机行程、MQ135 阈值、实机验收 | [标定与验收](docs/CALIBRATION.md) |
| 构建、烧录、串口和故障码 | [固件手册](docs/FIRMWARE.md) |
| 控制器、参数和软件验证 | [控制核心](firmware/controller.h) · [配置](firmware/config.h) · [测试](tests/controller_test.cpp) · [CI](https://github.com/sissixie777777/Spongebob/actions/workflows/firmware.yml) |
| 需求追溯和视觉素材来源 | [要求对应](docs/REQUIREMENTS.md) · [素材说明](assets/README.md) |

自动化检查覆盖五套固件构建和控制核心测试。实机效果以标定和验收记录为准。

<div align="center">

<img src="assets/divider.svg" width="1000" alt="" />

**让房间透透气，也让小海绵醒一醒。**

<sub>课程创客项目 · [原始设计档案](docs/upstream/README.md) · [灵感来源](https://www.hackster.io/mondal3011/spongebob-that-can-detect-drowsiness-c610b4) · [MIT License](LICENSE)</sub>

</div>
