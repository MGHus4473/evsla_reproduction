# EVSLA 16 天线脑异常定位复现实验

本目录实现 Brankovic 等人在 2020 年论文 *Unsupervised Algorithm for Brain Anomalies Localization in Electromagnetic Imaging* 中 EVSLA 成像流程的二维可复现实验版本。当前版本按用户要求使用 16 个天线，天线坐标来自仓库根目录的 `antenna_locations_16.xlsx`，真实对称轴为 1 号天线到 9 号天线连线。

## 快速运行

在仓库根目录运行：

```bash
python EVSLA/evsla_reproduction.py
```

脚本会输出：

- `EVSLA/results/evsla_summary.json`：实验参数、天线坐标、镜像映射、指标和 top 统计场。
- `EVSLA/results/*.png`：每个异常场景的成像结果图。
- `EVSLA/results/*.npz`：每个场景的数值数组，包括重建图、显示图、坐标轴和真实目标掩膜。
- `EVSLA/frontend/evsla_results.js`：前端演示页读取的数据文件。

打开静态前端：

```text
EVSLA/frontend/index.html
```

## 当前核心参数

- 天线数量：16。
- 天线坐标：`antenna_locations_16.xlsx`，每行一个三维坐标，单位按米处理。
- 对称轴：1 号天线到 9 号天线连线。
- 频率范围：2.0-5.5 GHz。
- 采样点数：1001，与论文仿真采样点数量一致。
- 成像像素：3 mm。
- 图像平滑：5 像素移动平均。
- 候选统计场：最多 51 个；当前 16 天线几何实际生成 35 个有效四天线镜像统计场。
- 最终重建统计场：按分数取 top 30。
- 头颅模型：二维 MIDA 风格椭圆横截面，axis 半轴 10 cm，left-right 半轴 8 cm。

## 文档

- `EVSLA/docs/reproduction_notes.md`：论文参数、用户指定改动、仿真设置和实验实现方法。
- `EVSLA/docs/code_implementation.md`：代码结构、主要函数职责、数据流、重建算法和输出格式说明。

## 复现范围说明

论文原实验依赖 CST Microwave Studio 和三维 MIDA 头模源文件。本仓库没有这些源文件，因此当前实现不是 CST 全波结果的逐点复刻，而是保留 EVSLA 的关键流程：镜像统计场、时域 dCorr、异常侧判定、统计场排序和图像重建。为了避免单纯统计场导致亮色区域过宽，当前版本加入频域残差匹配反投影，使显示图更集中到实际出血/缺血区域附近。
