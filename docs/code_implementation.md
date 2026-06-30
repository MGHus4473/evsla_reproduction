# EVSLA 代码实现文档

本文档说明 `EVSLA/evsla_reproduction.py` 和前端演示代码的实现方式。阅读顺序建议为：先看数据流，再看核心函数，最后看输出文件和调参入口。

## 文件结构

```text
EVSLA/
├── evsla_reproduction.py          # 主仿真、成像和导出脚本
├── server.py                      # 交互式前端后端服务
├── README.md                      # 快速运行说明
├── docs/
│   ├── reproduction_notes.md      # 实验参数、设置和实现方法
│   └── code_implementation.md     # 本代码实现文档
├── frontend/
│   ├── index.html                 # 静态前端页面
│   ├── styles.css                 # 前端样式
│   ├── app.js                     # 前端交互和 canvas 绘图
│   └── evsla_results.js           # Python 脚本生成的前端数据
└── results/
    ├── evsla_summary.json         # 完整实验元数据和指标
    ├── *.png                      # 每个场景的重建图
    └── *.npz                      # 每个场景的数值数组
```

## 整体数据流

`evsla_reproduction.py` 的主流程位于 `run_experiment()`：

1. 创建 `PhantomConfig` 和 `ExperimentConfig`。
2. 从 `antenna_locations_16.xlsx` 读取 16 天线坐标。
3. 用 1 号和 9 号天线建立局部坐标系。
4. 将天线转换到局部坐标，并计算镜像天线映射。
5. 枚举半侧四天线镜像统计场和轴锚定三角镜像统计场。
6. 为每个异常场景合成参考 S 参数和异常 S 参数。
7. 将频域 S 参数转为时域信号。
8. 计算每个统计场的 dCorr 和异常分数。
9. 结合 top 统计场和频域残差匹配反投影生成图像。
10. 渲染 PNG，保存 NPZ，计算指标。
11. 写出 `evsla_summary.json` 和 `frontend/evsla_results.js`。

前端不在浏览器中重新计算仿真。`frontend/app.js` 读取 `window.EVSLA_RESULTS` 展示已有结果；当页面由 `server.py` 托管时，前端会把可调参数提交到 `/api/run`，由后端调用同一套 Python EVSLA 代码生成新结果。

## 配置类

### `PhantomConfig`

`PhantomConfig` 保存头颅和介质参数：

- `head_axis_radius_m = 0.100`：局部 axis 方向半轴。
- `head_half_width_m = 0.080`：局部 left-right 方向半轴。
- `skin_thickness_m`、`skull_thickness_m`、`csf_thickness_m`：记录组织层参数。
- `coupling_relative_permittivity = 45.0`。
- `coupling_conductivity_s_m = 0.1`。
- `healthy_brain_relative_permittivity = 45.0`。
- `blood_relative_permittivity = 60.0`。
- `ischemic_relative_permittivity = 34.0`。

当前二维前向模型没有显式求解分层组织传播。组织层厚度保留为实验记录，异常成像主要由正常脑组织和出血/缺血介质对比决定。

### `ExperimentConfig`

`ExperimentConfig` 保存数值实验参数：

- `frequency_min_hz = 2.0e9`。
- `frequency_max_hz = 5.5e9`。
- `frequency_points = 1001`。
- `pixel_size_m = 0.003`。
- `smoothing_pixels = 5`。
- `candidate_fields = 51`。
- `top_fields = 30`。
- `display_power = 1.8`。
- `random_seed = 20260630`。
- `axis_antennas = (1, 9)`。

如果要调整频段、网格、平滑或 top 统计场数量，应优先改这个类，而不是在算法函数中硬编码。

### `Scenario`

`Scenario` 描述一个异常目标：

- `key`：文件名和数据索引用的机器可读名称。
- `label`：图和前端显示名称。
- `target_kind`：`hemorrhage` 或 `ischemic`。
- `diameter_m`：异常圆直径。
- `local_center_m`：在 1-9 轴局部坐标中的目标中心。
- `contrast_scale`：异常散射强度缩放。
- `description`：场景说明。

`default_scenarios()` 统一创建当前 5 个测试场景。

### `FieldCandidate`

`FieldCandidate` 表示一个 EVSLA 镜像统计场。它可以是半侧四天线场，也可以是 1/9 号轴上天线锚定的三角场，同时保存几何信息和运行时评分：

- `side_indices`：负侧天线编号，0-based；三角场中会包含 1 或 9 号轴上天线。
- `mirror_indices`：镜像侧对应天线编号，0-based。
- `side_channels`：负侧双站通道。
- `mirror_channels`：镜像侧双站通道。
- `negative_polygon_local`：负侧统计场多边形。
- `positive_polygon_local`：正侧统计场多边形。
- `dcor_left_right`：左右镜像测量场 dCorr。
- `dcor_negative_reference`：负侧测量场与负侧参考场 dCorr。
- `dcor_positive_reference`：正侧测量场与正侧参考场 dCorr。
- `residual_negative`、`residual_positive`：两侧平均残差能量。
- `chosen_side`：判定为异常的一侧。
- `anomaly_score`：归一化异常分数。
- `rank`：当前场景中的排序。

因为评分字段会随场景变化，主流程在每个场景开始时调用 `clone_fields()` 复制模板。

## 坐标系统实现

### `load_antennas(path)`

读取 Excel 坐标表，并检查形状必须为 16 x 3。坐标单位按米处理。

### `symmetry_axis_from_antennas(antennas, config)`

由 `axis_antennas = (1, 9)` 得到：

- `point_a = antennas[0]`。
- `point_b = antennas[8]`。
- `origin = (point_a + point_b) / 2`。
- `u = normalize(point_b - point_a)`。
- `n = [-u_y, u_x, 0]`。

代码会把 z 方向置零，确保局部坐标位于横截面平面内。

### `to_local()` 与 `to_world()`

`to_local()` 使用点积把世界坐标投影到 `(axis, left-right)`：

```text
axis = (point - origin) dot u
side = (point - origin) dot n
```

`to_world()` 做相反变换：

```text
world = origin + axis * u + side * n
```

成像图、真实目标圆、统计场和前端 canvas 都使用同一局部坐标。因此如果发现标注和图像错位，首先检查这里的轴定义和 `axis_antennas`。

### `mirror_mapping()`

镜像映射不是简单的编号公式，而是几何计算：

1. 把天线转换到局部坐标。
2. 将 `side` 分量取负，得到关于 1-9 轴反射后的点。
3. 转回世界坐标。
4. 在真实 16 个天线中找最近点作为镜像天线。

这种实现能处理轻微不规则阵列。当前坐标表刚好接近完美对称，得到 `2<->16`、`3<->15` 等映射。

## 统计场生成

### `generate_fields()`

输入为局部天线坐标、镜像映射、头模参数和实验配置。主要步骤：

1. 取 `left-right < 0` 的半侧天线作为枚举基础。
2. 按 axis 坐标排序。
3. 枚举半侧四天线组合。
4. 对组合内天线生成双站通道。
5. 过滤环形距离小于 2 的相邻通道。
6. 用 `mirror_mapping` 生成镜像四天线和镜像通道。
7. 根据四天线 axis 范围生成四边形统计场。
8. 额外枚举 1、9 号轴上天线与半侧相邻天线对形成的三角统计场。
9. 按覆盖面积和通道数排序，取最多 `candidate_fields` 个。

### `half_field_polygon()`

统计场多边形为四边形：

- 两个点在对称轴 `side = 0` 上。
- 两个点在椭圆头颅边界上。
- axis 范围由四天线组合的最小/最大 axis 坐标决定。
- 正侧统计场通过负侧多边形的 `side` 分量取反得到。

统计场的作用是给出粗空间支持，不直接决定最终亮区面积。

### 轴锚定三角统计场

1 号和 9 号天线落在真实对称轴上，既不属于 `left-right < 0`，也不属于 `left-right > 0`。旧实现只枚举半侧四天线组合，因此会漏掉以轴上天线为顶点的对称三角区域。

当前实现会把 1、9 号天线作为轴上锚点，与半侧相邻天线对构成三角场，再通过镜像映射得到对侧三角场。例如：

```text
负侧三角场：1-8-7
正侧镜像场：1-10-11
```

这两块区域关于 1-9 轴对称，因此现在会参与 dCorr 排序和后续重建。相邻边通道仍按统一规则过滤，通常保留轴上天线到两个半侧天线的长通道。

## 前向仿真实现

### `simulate_frequency_sparameters()`

该函数输出两个字典：

```python
reference_spectrum: dict[tuple[int, int], np.ndarray]
measured_spectrum: dict[tuple[int, int], np.ndarray]
```

每个 key 是一个 0-based 双站通道 `(i, j)`，value 是长度为 1001 的复数频域序列。

参考场模型：

```text
velocity = C0 / sqrt(eps_eff)
tau_direct = antenna_distance / velocity
baseline = attenuation * exp(-j 2π f tau_direct) * frequency_ripple
```

异常散射模型：

```text
scatter_tau = (distance(tx, target) + distance(target, rx)) / scatter_speed
scatter = amplitude * contrast * path_weight * exp(-j 2π f scatter_tau)
```

其中：

- `path_weight` 由目标到通道线段的距离和端点 taper 决定。
- `size_gain` 随目标半径增大而增大。
- `material_sign` 出血为正，缺血为较弱负值。
- `contrast_scale` 控制不同场景的异常强度。
- `cable_ripple` 是固定随机种子下的小幅复噪声。

这个模型不是全波模型，目的是提供与 EVSLA 流程一致、可重复、几何上可解释的 synthetic S 参数。

## dCorr 评分实现

### `spectra_to_time()`

对每条频域通道：

1. 乘 Hann 窗。
2. 执行 IFFT。
3. 取实部。
4. 去均值。
5. 除标准差。

归一化后每条通道的幅值量级接近，dCorr 更关注波形结构差异。

### `distance_correlation(x, y)`

实现多变量距离相关：

1. 计算样本间欧氏距离矩阵。
2. 对距离矩阵双中心化。
3. 计算距离协方差和距离方差。
4. 返回归一化后的相关系数。

输入可以是一维信号，也可以是多通道矩阵。EVSLA 统计场使用多通道矩阵。

### `score_fields()`

每个统计场计算三类 dCorr：

- `dcor_left_right`：负侧测量通道 vs 正侧镜像测量通道。
- `dcor_negative_reference`：负侧测量通道 vs 负侧参考通道。
- `dcor_positive_reference`：正侧测量通道 vs 正侧参考通道。

异常侧判定：

```text
if dcor_negative_reference <= dcor_positive_reference:
    chosen_side = "negative"
else:
    chosen_side = "positive"
```

异常分数：

```text
pair_dissimilarity = max(1 - dcor_left_right, 0)
side_dissimilarity = max(1 - dcor_to_reference, 0)
anomaly_score = 0.70 * pair_dissimilarity + 0.30 * side_dissimilarity
```

最后按场景最大分数归一化，并从高到低排序。

## 图像重建实现

### 为什么加入匹配反投影

EVSLA 统计场是区域级判断。若直接把 top 统计场叠加显示，亮色区域会覆盖较大四边形，不适合与真实圆形目标对照。当前版本保留统计场用于“异常侧和通道选择”，但最终亮区主要由频域残差匹配反投影决定。

### `reconstruct_image()`

主要步骤：

1. 取 `ranked_fields[:top_fields]`。
2. 将这些统计场的异常侧多边形累加为 `support_scores`。
3. 根据 top 统计场中的通道残差能量，为相关通道增加轻微权重。
4. 计算所有通道的频域残差能量。
5. 对每个通道调用 `matched_channel_response()`。
6. 按通道权重累加网格点响应。
7. 将响应归一化，和 EVSLA 支持域轻量相乘。
8. 写回二维图像网格。
9. 使用 5 像素移动平均平滑。
10. 生成 `ev_image` 和 `display_image`。

关键公式：

```text
point_image = response^2.60 * (0.92 + 0.08 * support)
display_image = normalize(smoothed)^display_power
```

`support` 只占 8% 的乘性调节，避免大面积统计场直接变成高亮区域。

### `matched_channel_response()`

对每个候选网格点：

1. 计算 `tx -> point -> rx` 路径长度。
2. 根据血液介电常数估计传播速度。
3. 得到路径延迟 `tau`。
4. 使用 `exp(j 2π f tau)` 与残差谱做相干求和。
5. 用残差谱范数和频点数归一化。
6. 乘以通道线段灵敏度，压低远离传播路径或靠近端点的点。

为了控制内存，函数按 `block_size = 512` 分块计算相位矩阵。

## 指标和输出

### `image_metrics()`

输出定位和亮区面积指标：

- 峰值坐标：图像最大值点。
- 估计中心：`>= 70%` 峰值区域的加权中心。
- 定位误差：估计中心到真实目标中心的欧氏距离，单位 cm。
- 亮区面积因子：检测亮区面积除以真实目标圆面积。
- 峰值：归一化后通常为 1.0。

`size_factor` 不一定越小越好。如果远小于 1，说明只显示目标内部最强部分；如果远大于 1，说明亮区过宽。当前 1.0 cm 小目标的 `size_factor` 最大，符合低分辨率小目标更难成像的预期。

### `render_scenario_png()`

输出 PNG 图，包括：

- 归一化成像热力图。
- 椭圆头颅边界。
- 16 个天线点和编号。
- 1-9 对称轴虚线。
- 真实异常目标绿色圆。
- top 5 统计场多边形。

### `np.savez_compressed()`

每个场景保存一个 `.npz`：

- `ev_image`：平滑后的连续响应图。
- `display_image`：前端和 PNG 使用的增强显示图。
- `axis_values`：axis 坐标数组。
- `side_values`：left-right 坐标数组。
- `target_mask`：真实目标区域掩膜。

## 交互式前端与后端

### `server.py`

`server.py` 使用 Python 标准库 `ThreadingHTTPServer` 实现，不依赖额外 Web 框架。启动命令：

```bash
cd EVSLA
python server.py --port 8010
```

访问：

```text
http://127.0.0.1:8010/frontend/index.html
```

服务端路由：

- `GET /`：跳转到 `/frontend/index.html`。
- `GET /api/health`：返回健康检查 JSON。
- `POST /api/run`：接收前端参数，运行一次自定义仿真，返回新的 metadata。
- 其他路径：按静态文件服务，从 EVSLA 目录读取 `frontend/`、`results/` 等文件。

`POST /api/run` 的参数分为三组：

- `scenario`：异常类型、直径、局部中心坐标和对比强度。
- `phantom`：头颅半轴、正常脑组织/出血/缺血相对介电常数。
- `config`：频率最小值、最大值和采样点数量。

后端会进行范围校验，避免目标中心超出头颅椭圆边界，也避免采样点过大导致 dCorr 计算过慢。每次运行输出到：

```text
EVSLA/results/runs/<运行编号>/
```

该目录包含本次运行的 PNG、NPZ 和 `evsla_summary.json`。`results/runs/` 已加入 `.gitignore`，用于存放临时演示输出。

## 前端实现

### `frontend/evsla_results.js`

该文件由 `write_frontend_data()` 自动生成：

```javascript
window.EVSLA_RESULTS = { ... };
```

前端通过这个全局变量读取所有参数和结果。

### `frontend/app.js`

主要职责：

- 初始化参数栏。
- 初始化可调参数表单。
- 生成场景按钮。
- 切换场景结果图。
- 显示定位误差、面积因子和峰值。
- 显示 top 统计场通道。
- 用 canvas 绘制天线、头颅椭圆、真实目标、对称轴、top 统计场多边形和 top 通道。
- 通过 `/api/run` 提交自定义仿真参数，并用返回的 metadata 刷新结果区。

Canvas 使用 `antenna_coordinates_local_m`，因此它与 Python 成像图使用相同局部坐标。

## 常见修改入口

### 修改频率范围

修改 `ExperimentConfig`：

```python
frequency_min_hz: float = 2.0e9
frequency_max_hz: float = 5.5e9
```

修改后重新运行 `python EVSLA/evsla_reproduction.py`。

### 修改对称轴

修改：

```python
axis_antennas: tuple[int, int] = (1, 9)
```

如果未来天线编号规则变化，先确认 Excel 坐标和前端编号仍为 1-based。

### 修改异常目标

在 `default_scenarios()` 中增加或修改 `Scenario`。目标中心必须使用 1-9 轴局部坐标，单位为米。

### 修改亮区大小

优先检查这些参数：

- `display_power`：越大越压低弱背景。
- `top_fields`：影响统计场支持域范围。
- `point_image = response**2.60 * (0.92 + 0.08 * support)` 中的反投影幂次和支持域权重。
- `matched_channel_response()` 中的线段灵敏度宽度 `0.018`。
- `image_metrics()` 中的亮区阈值 `0.70 * max(image)`。

修改这些参数会影响显示效果和指标，应在 `results/evsla_summary.json` 中记录对比。

## 调试建议

- 如果目标标注和图像整体错位，检查 `symmetry_axis_from_antennas()` 和 `to_local()`。
- 如果左右侧异常判断反了，检查 `mirror_mapping()` 和 `chosen_side`。
- 如果亮区过大，检查 `support` 权重、反投影幂次和 `display_power`。
- 如果 dCorr 全部接近 1，检查异常散射强度、目标位置是否接近有效通道路径。
- 如果结果不可重复，检查 `random_seed` 和 `stable_key_int()` 是否被改动。
- 如果前端没有数据，先确认 `frontend/evsla_results.js` 是否由脚本重新生成。

## 验证命令

仅检查语法：

```bash
python -m py_compile EVSLA/evsla_reproduction.py
python -m py_compile EVSLA/server.py
node --check EVSLA/frontend/app.js
```

完整重新生成结果：

```bash
python EVSLA/evsla_reproduction.py
```

完整运行会覆盖 `EVSLA/results/` 中的结果文件和 `EVSLA/frontend/evsla_results.js`。

启动交互式前端：

```bash
cd EVSLA
python server.py --port 8010
```
