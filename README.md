# EVSLA 16 天线脑异常定位复现实验

本目录实现 Brankovic 等人在 2020 年论文 *Unsupervised Algorithm for Brain Anomalies Localization in Electromagnetic Imaging* 中 EVSLA 成像流程的二维可复现实验版本。当前版本按用户要求使用 16 个天线，天线坐标默认来自仓库根目录的 `antenna_locations_16.xlsx`，也可由前端上传坐标表覆盖；默认对称轴为 1 号天线到 9 号天线连线，前端可切换为其他天线组合定义的对称轴。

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

静态打开只能查看已有结果。要在前端调整头颅参数、异常位置、频率范围和采样点，并重新输出结果，需要启动交互式后端：

```bash
cd EVSLA
python server.py --port 8010
```

浏览器访问：

```text
http://127.0.0.1:8010/frontend/index.html
```

前端点击“运行仿真”后，会在 `EVSLA/results/runs/<运行编号>/` 下生成新的 PNG、NPZ 和 `evsla_summary.json`。

要使用真实数据，选择实验 `.txt` 或 `.mat` 文件后可以先点击“寻找对称轴”。后端会枚举“两天线连线”和“阵列中心到两天线中点轴”，对每条假定轴生成 EVSLA 理论镜像统计场，再用非异常区域的左右对称性评分；分数越高表示越可能是真实对称轴。前端会显示候选轴、区域对称评分和理论统计场可视化，并把推荐轴写入对称轴参数，确认后再点击“真实数据成像”。真实数据模式不安放仿真出血/缺血位置，页面中的“异常目标（仿真）”参数只用于合成仿真。真实模式固定使用文件中的 8 个频点，成像半径自动设置为 16 天线阵列最大半径。可同时上传一个或多个背景 `.txt/.mat` 文件作为参考；未上传背景时才使用页面中的“背景 εr”生成均匀背景参考。正反向通道会先保留为有向通道，仅当互易性误差低于阈值时合并。真实重建默认使用“EVSLA 统计场”，即按论文思路把镜像统计场的不相似度映射到异常侧区域；“点目标反投影”仅保留为自由空间单点合成数据对照。输出目录为：

```text
EVSLA/results/real_runs/<运行编号>/
```

## 真实数据算法配置

真实数据成像的剪枝和显示参数从 `EVSLA/config.yaml` 读取。当前默认策略已经回退为连续响应显示：

- 不按连通域删除成像区域。
- 不默认裁掉低分位像素。
- EVSLA 模式不做点目标相位反投影；统计场分数会在异常侧多边形内部按通道路径一致性分配。
- 使用 5 像素平滑，保持论文中的统计场显示流程。

常用调参项：

- `display_power`：越大越突出峰值，光斑越小。
- `display_floor_percentile`：大于 0 时裁掉低分位弱响应；设置过高会造成大片黑区。
- `top_fields`、`max_adaptive_top_fields`：参与真实数据重建的统计场数量；当前默认固定使用 top 30。
- `field_geometry_mode`：统计场几何模式，`triangular` 使用当前三角/半侧场，`quadrilateral` 使用 `xiangsidu.m` 固定四边形候选场。
- `field_path_width_m`：统计场内部通道路径权重宽度；越大亮区越宽。
- `support_prior_weight`：保留统计场均匀支持的比例；越大越接近整块统计场显示。
- `compact_focus_sigma_m`：紧凑异常量斑宽度；越小越集中。
- `compact_focus_percentile`：用于估计量斑中心的高响应分位；越高越偏向主峰。
- `point_backprojection_power`：仅点目标反投影对照模式使用。

`EVSLA/仿真数据/parameter_sweep_2.txt` 属于合成测试数据，不再作为真实数据算法优化依据。

## 当前核心参数

- 天线数量：16。
- 天线坐标：默认使用 `antenna_locations_16.xlsx`，也可在前端上传 `.xlsx/.xls/.csv/.txt` 坐标表；每行一个三维坐标，单位按米处理。
- 天线圈半径：默认约 12.5 cm，前端可调整；后端会等比例缩放本次运行的天线环。
- 头颅半径：axis/left-right 半轴填写时不能超过最终天线半径；留空时自动取最终天线半径，上传天线坐标表同样适用。
- 头颅分层：前端可调皮肤、颅骨、脑脊液占头颅较短半轴的比例，以及耦合介质、皮肤、颅骨、脑脊液、正常脑、出血、缺血的相对介电常数。
- 对称轴：默认 1 号天线到 9 号天线连线；前端可选择“两天线连线”或“阵列中心到两天线中点”的轴。
- 真实数据轴估计：前端可先运行“寻找对称轴”，候选轴按理论镜像统计场的非异常区域对称性、几何一致性和统计场可用性综合排序，综合分数越高越可能。
- 色条配色：PNG 输出默认使用 `magma`；前端可选择 `viridis/plasma/inferno/cividis/turbo/gray`，也可用低值、中值、高值三色生成自定义 color bar。
- 频率范围：2.0-5.5 GHz。
- 采样点数：1001，与论文仿真采样点数量一致。
- 成像像素：3 mm。
- 图像平滑：5 像素移动平均。
- 候选统计场：最多 51 个；可选择三角形几何或 `xiangsidu.m` 固定四边形几何。
- 最终重建统计场：按分数取 top 30。
- 头颅模型：二维 MIDA 风格椭圆横截面，默认 axis 半轴 10 cm、left-right 半轴 8 cm；可在前端改为不超过天线半径的自定义值或留空取天线半径。

## 文档

- `EVSLA/docs/reproduction_notes.md`：论文参数、用户指定改动、仿真设置和实验实现方法。
- `EVSLA/docs/code_implementation.md`：代码结构、主要函数职责、数据流、重建算法和输出格式说明。

## 复现范围说明

论文原实验依赖 CST Microwave Studio 和三维 MIDA 头模源文件。本仓库没有这些源文件，因此当前实现不是 CST 全波结果的逐点复刻，而是保留 EVSLA 的关键流程：镜像统计场、时域 dCorr、异常侧判定、统计场排序和统计场成像。EVSLA 模式不加入频域残差相位匹配反投影；仅用统计场内部通道路径一致性把区域级分数分配到像素级，并用紧凑异常先验把条带尾部压缩成局部量斑。
