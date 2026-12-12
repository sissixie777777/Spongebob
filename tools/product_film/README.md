# Drowsy Sponge 产品说明动画

40 秒横屏短片，带中文动效字幕和原创立体声配乐。运行下方命令后，以下文件会生成在 `outputs/drowsy-sponge-film/`。

| 文件 | 用途 |
| --- | --- |
| `Drowsy-Sponge.mp4` | 1920 × 1080，60 帧/秒，H.264 与 AAC |
| `Drowsy-Sponge.jpg` | 3840 × 2160 封面，独立渲染 |
| `score.wav` | 48 kHz 双声道配乐与拟音，16 位 PCM |

## 镜头与交互

| 时间 | 画面 |
| --- | --- |
| 0–8 秒 | 光扫过外壳，眼睑抬起。环绕镜头展示笑嘴、门牙和侧面通风孔。 |
| 8–16 秒 | 气流汇入 MQ135，外壳、眼睑组件、电子层与背盖分离后合拢。 |
| 16–24 秒 | 眼皮逐渐垂下，计时动画将持续异常的 30 分钟压缩展示。 |
| 24–28 秒 | 眨眼一次，三次振动分别从 24.25、25.25、26.25 秒开始，每次持续 0.5 秒。 |
| 28–36 秒 | 通风后，空气指标回落，眼睑重新打开。 |
| 36–40 秒 | 产品名与片尾文案。 |

外观参考项目的 150 mm 外壳、眼部装配与[概念封面](../../assets/design-cover.webp)。镜头中的曲面、彩色虹膜、眼睑开合范围与金属饰边按广告画面重建，内部器件位置仅作示意。动画没有使用实机测量数据。MQ135 表达相对趋势，提醒时序取自 Nano 正式版[配置](../../firmware/config.h)和[控制逻辑](../../firmware/controller.h)。

## 修改和重新渲染

在 Windows 项目根目录运行。需要 Python、支持 CUDA 的 NVIDIA 显卡、兼容当前显卡架构的 NVRTC 和本机字体 Noto Sans SC、Segoe UI。渲染器依次从 `NVRTC_DIR`、`CUDA_PATH` 下的 `bin` 以及当前 Python 环境的 `torch/lib` 查找 NVRTC。若使用其他环境的运行库，请将 `NVRTC_DIR` 设为包含 NVRTC 与 builtins DLL 的目录。

```powershell
python -m pip install --target build/film-lib numpy scipy pillow imageio-ffmpeg
$env:PYTHONPATH = (Resolve-Path build/film-lib).Path
python tools/product_film/score.py
python tools/product_film/film.py --final
python tools/product_film/film.py --width 3840 --poster --stills 6.55
```

只预览几个时间点时可运行下列命令。帧图会写到 `build/film/`。附加 `--clean` 可隐藏字幕。

```powershell
python tools/product_film/film.py --width 960 --samples 4 --stills 6.55 13.9 19 23 25.5 34
```

| 文件 | 修改内容 |
| --- | --- |
| `camera.py` | 时间线、镜头焦距、姿态、眼睑和振动 |
| `geometry.cuh`、`board.cuh` | 机身、五官、眼睑转动、结构分解及电子元件 |
| `studio.cuh`、`lens.cuh` | 材质、照明、日光场景、景深、粒子和合成 |
| `titles.py` | 字幕内容、计时圆环及振动标记 |
| `score.py` | 原创乐句、机械声、风声和混音 |
| `film.py` | GPU 编译和渲染、FFmpeg 输出 |
