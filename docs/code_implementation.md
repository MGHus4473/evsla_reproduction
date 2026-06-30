# EVSLA 代码实现文档

本文档说明 `EVSLA/evsla_reproduction.py` 和前端演示代码的实现方式。阅读顺序建议为：先看数据流，再看核心函数，最后看输出文件和调参入口。

## 文件结构

```text
EVSLA/
├── evsla_reproduction.py          # 主仿真、成像和导出脚本
├── server.py                      # 交互式前端后端服务
├── config.yaml                    # 真实数据成像运行时参数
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
2. 从默认 `antenna_locations_16.xlsx` 或前端上传的表格读取 16 天线坐标。
3. 用 1 号和 9 号天线建立局部坐标系。
4. 将天线转换到局部坐标，并计算镜像天线映射。
5. 枚举半侧四天线镜像统计场，以及同侧/跨轴轴锚定三角镜像统计场。
6. 为每个异常场景合成参考 S 参数和异常 S 参数。
7. 将频域 S 参数转为时域信号。
8. 计算每个统计场的 dCorr 和异常分数。
9. 将 top 统计场的不相似度映射到异常侧区域生成图像。
10. 渲染 PNG，保存 NPZ，计算指标。
11. 写出 `evsla_summary.json` 和 `frontend/evsla_results.js`。

前端不在浏览器中重新计算仿真。`frontend/app.js` 读取 `window.EVSLA_RESULTS` 展示已有结果；当页面由 `server.py` 托管时，前端会把可调参数提交到 `/api/run`，由后端调用同一套 Python EVSLA 代码生成新结果。

## 配置类

### `PhantomConfig`

`PhantomConfig` 保存头颅和介质参数：

- `head_axis_radius_m = 0.100`：局部 axis 方向半轴；前端留空时运行阶段自动取最终天线半径。
- `head_half_width_m = 0.080`：局部 left-right 方向半轴；前端留空时运行阶段自动取最终天线半径。
- `skin_thickness_ratio`、`skull_thickness_ratio`、`csf_thickness_ratio`：皮肤、颅骨、脑脊液占头颅较短半轴的比例，三者之和必须小于 1。
- `skin_thickness_m`、`skull_thickness_m`、`csf_thickness_m`：由上述比例和当前头颅较短半轴换算得到的实际层厚。
- `coupling_relative_permittivity = 45.0`。
- `coupling_conductivity_s_m = 0.1`。
- `skin_relative_permittivity = 41.0`。
- `skull_relative_permittivity = 12.5`。
- `csf_relative_permittivity = 68.0`。
- `healthy_brain_relative_permittivity = 45.0`。
- `blood_relative_permittivity = 60.0`。
- `ischemic_relative_permittivity = 34.0`。

当前二维前向模型没有显式求解分层折射和全波散射。皮肤、颅骨、脑脊液和正常脑组织比例会被加权为一个背景有效介电常数，用于合成传播相位；同时这些参数会写入 metadata，并由前端 Canvas 绘制分层头模。异常散射仍由目标尺寸、位置和出血/缺血介电常数对比决定。

### `ExperimentConfig`

`ExperimentConfig` 保存数值实验参数：

- `frequency_min_hz = 2.0e9`。
- `frequency_max_hz = 5.5e9`。
- `frequency_points = 1001`。
- `pixel_size_m = 0.003`。
- `smoothing_pixels = 5`。
- `candidate_fields = 51`。
- `top_fields = 30`。
- `field_geometry_mode = "triangular"`：统计场几何模式；`"quadrilateral"` 使用 `xiangsidu.m` 固定四边形候选表。
- `display_power = 1.8`。
- `display_floor_percentile = 0.0`：显示图低值地板；真实数据默认不裁剪低分位区域。
- `backprojection_power = 2.6`：兼容旧配置，EVSLA 统计场模式不再使用。
- `support_prior_weight = 0.08`：统计场内部成像的均匀支持比例。
- `field_path_width_m = 0.020`：统计场内部通道路径权重宽度，单位 m。
- `compact_focus_percentile = 90.0`：用于估计紧凑量斑中心的高响应分位。
- `compact_focus_sigma_m = 0.022`：紧凑量斑高斯包络宽度，单位 m。
- `compact_focus_floor = 0.05`：紧凑聚焦后保留的远端弱响应下限。
- `point_backprojection_power = 6.0`：点目标反投影对照模式的幂次。
- `random_seed = 20260630`。
- `axis_mode = "line"`：默认使用两个天线的连线；`"center"` 表示阵列中心到两个天线中点的轴。
- `axis_antennas = (1, 9)`：默认对称轴参考天线。
- `antenna_ring_radius_m = 0.125`：仿真默认天线圈半径 12.5 cm；显式传入 `None` 时使用坐标表原始半径。
- `color_map` 和 `colorbar_*_color`：控制 PNG 输出的 color bar。`color_map="custom"` 时使用低值、中值、高值三色生成线性色图。

仿真默认值由这个类给出。真实数据成像会先读取 `config.yaml` 的 `real_data` 段覆盖其中一部分参数，因此调整真实数据显示和剪枝强度时优先改 `config.yaml`，不要在算法函数中硬编码。

### `config.yaml`

`config.yaml` 是真实数据成像的运行时调参入口。当前可调参数包括：

- `smoothing_pixels`：显示前移动平均平滑窗口。
- `top_fields`、`adaptive_top_fields`、`max_adaptive_top_fields`、`field_score_mad_multiplier`：EVSLA 统计场选择。
- `channel_score_mad_multiplier`：仅点目标反投影对照模式使用的通道残差 MAD 筛选。
- `display_power`、`display_floor_percentile`：显示图增强和低值地板。
- `field_path_width_m`、`support_prior_weight`：EVSLA 统计场内部像素分配参数。
- `compact_focus_percentile`、`compact_focus_sigma_m`、`compact_focus_floor`：紧凑异常量斑参数。
- `point_backprojection_power`：点目标反投影对照模式的幂次。

当前默认真实数据策略是连续响应显示，不再按连通域删除区域。`display_floor_percentile` 设置过高会造成大面积黑区，应谨慎使用。

### `Scenario`

`Scenario` 描述一个异常目标：

- `key`：文件名和数据索引用的机器可读名称。
- `label`：图和前端显示名称。
- `target_kind`：`hemorrhage` 或 `ischemic`。
- `diameter_m`：异常圆直径。
- `local_center_m`：在当前对称轴局部坐标中的目标中心，默认等价于 1-9 轴局部坐标。
- `contrast_scale`：异常散射强度缩放。
- `description`：场景说明。

`default_scenarios()` 统一创建当前 5 个测试场景。

### `FieldCandidate`

`FieldCandidate` 表示一个 EVSLA 镜像统计场。它可以是半侧四天线场，也可以是 1/9 号轴上天线锚定的三角场；三角场既支持同一半侧，也支持跨越对称轴，同时保存几何信息和运行时评分：

- `side_indices`：统计场天线编号，0-based；三角场中会包含 1 或 9 号轴上天线，跨轴三角场还会同时包含轴两侧天线。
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

### `load_antennas_table(path, file_name, file_bytes)`

读取默认 Excel 坐标表或前端上传的 `.xlsx/.xls/.csv/.txt` 表格。坐标单位按米处理。表格可以是 16 x 3 的纯坐标，也可以多一列 1-16 天线编号；程序会忽略空行空列，并最终检查坐标必须能规整为 16 x 3。

### `symmetry_axis_from_antennas(antennas, config)`

该函数根据 `axis_mode` 和 `axis_antennas` 得到局部坐标轴。默认 `line + (1, 9)` 时：

- `point_a = antennas[0]`。
- `point_b = antennas[8]`。
- `origin = (point_a + point_b) / 2`。
- `u = normalize(point_b - point_a)`。
- `n = [-u_y, u_x, 0]`。

若 `axis_mode = "center"`，`origin` 改为 16 个天线的几何中心，`u` 指向两个指定天线的中点。代码会把 z 方向置零，确保局部坐标位于横截面平面内。若两点中点正好等于阵列中心，`center` 模式无法确定方向，后端会要求更换天线组合或改用 `line` 模式。

### `to_local()` 与 `to_world()`

`to_local()` 使用点积把世界坐标投影到 `(axis, left-right)`：

```text
axis = (point - origin) dot u
side = (point - origin) dot n
```

### `scale_antenna_ring()`

天线圈半径定义为局部坐标中 16 个天线点到原点的最大距离。仿真配置默认把阵列缩放到 12.5 cm；前端提交 `antenna_ring_radius_cm` 后，后端会在局部坐标中把所有天线点按同一比例缩放，再转换回世界坐标写入 metadata。若天线半径留空并显式传入 `None`，则使用表格中的原始半径。该缩放只影响本次仿真或真实数据成像，不修改 `antenna_locations_16.xlsx` 或上传文件。

`to_world()` 做相反变换：

```text
world = origin + axis * u + side * n
```

成像图、真实目标圆、统计场和前端 canvas 都使用同一局部坐标。因此如果发现标注和图像错位，首先检查这里的轴定义和 `axis_antennas`。

### `mirror_mapping()`

镜像映射不是简单的编号公式，而是几何计算：

1. 把天线转换到局部坐标。
2. 将 `side` 分量取负，得到关于当前对称轴反射后的点。
3. 转回世界坐标。
4. 在真实 16 个天线中找最近点作为镜像天线。

这种实现能处理轻微不规则阵列。当前坐标表刚好接近完美对称，得到 `2<->16`、`3<->15` 等映射。

## 统计场生成

### `generate_fields()`

输入为局部天线坐标、镜像映射、头模参数和实验配置。该函数先读取 `field_geometry_mode`：

- `triangular`：调用 `generate_triangular_fields()`，生成半侧四边形场、同侧轴锚定三角场和跨轴轴锚定三角场。
- `quadrilateral`：调用 `generate_fixed_quadrilateral_fields()`，使用 `cluster_matlab/xiangsidu.m` 中的固定四边形候选编号，再根据当前对称轴的 `mirror_mapping()` 生成镜像四边形。

`triangular` 模式主要步骤：

1. 取 `left-right < 0` 的半侧天线作为枚举基础。
2. 按 axis 坐标排序。
3. 枚举半侧四天线组合。
4. 对组合内天线生成双站通道。
5. 过滤环形距离小于 2 的相邻通道。
6. 用 `mirror_mapping` 生成镜像四天线和镜像通道。
7. 根据四天线 axis 范围生成四边形统计场。
8. 额外枚举 1、9 号轴上天线与半侧相邻天线对形成的同侧三角统计场。
9. 枚举轴上天线与轴两侧近邻天线形成的跨轴三角统计场，并用镜像场 key 去重。
10. 按覆盖面积和通道数排序，取最多 `candidate_fields` 个。

`quadrilateral` 模式不会使用 `xiangsidu.m` 中固定的 `i -> 17-i` 镜像规则，而是只沿用其候选四边形编号表。对于每个四边形，代码使用当前运行的对称轴映射 `mapping[idx]` 生成镜像四边形，因此 1-9 轴、其他天线连线轴和中心-中点轴都能复用同一候选表。

### `half_field_polygon()`

统计场多边形为四边形：

- 两个点在对称轴 `side = 0` 上。
- 两个点在椭圆头颅边界上。
- axis 范围由四天线组合的最小/最大 axis 坐标决定。
- 正侧统计场通过负侧多边形的 `side` 分量取反得到。

统计场的作用是给出粗空间支持，不直接决定最终亮区面积。

### 轴锚定三角统计场

当某些天线落在当前对称轴上时，它们既不属于 `left-right < 0`，也不属于 `left-right > 0`。旧实现只枚举半侧四天线组合，因此会漏掉以轴上天线为顶点的对称三角区域。

当前实现会把轴上天线作为锚点，与半侧相邻天线对构成同侧三角场，再通过镜像映射得到对侧三角场。默认 1-9 轴下的示例为：

```text
负侧三角场：1-8-7
正侧镜像场：1-10-11
```

同时，三角区域不再被限制在对称轴单侧。对于轴上锚点，代码会取轴两侧靠近该锚点的天线组合生成跨轴三角场，例如 `1-3-14` 与镜像 `1-15-4`。这类区域本身跨过 1-9 轴，但仍和另一块跨轴三角区域构成镜像对，因此可以参与 dCorr 排序和后续重建。相邻边通道仍按统一规则过滤，通常保留轴上天线到两个半侧天线的长通道。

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

### 论文式统计场成像

EVSLA 统计场是区域级判断。若把整个异常侧多边形等权点亮，16 天线几何下容易形成过宽三角或四边形亮带。当前 `evsla` 模式仍以镜像统计场 dCorr 不相似度为主，不使用频域残差相位匹配反投影；但在每个统计场内部用参与通道的残差权重和双站连线灵敏度分配像素亮度。随后使用紧凑异常先验，把高响应条带收缩成更接近论文图像的局部量斑。点目标反投影仍保留为独立对照模式，不属于 EVSLA 主算法。

### `reconstruct_image()`

主要步骤：

1. 用 `select_reconstruction_fields()` 选择参与成像的 top 统计场。
2. 对每个统计场取被判定为异常侧的多边形。
3. 从异常侧通道残差得到场内通道权重。
4. 用 `channel_path_weight()` 计算像素到这些双站通道连线的空间一致性。
5. 将该统计场的归一化不相似度平方按场内权重写入多边形内部像素。
6. 多个统计场重叠时分数累加，表示多个非对称统计场共同支持该区域。
7. 写回二维图像网格。
8. 使用 5 像素移动平均平滑。
9. 调用 `apply_compact_focus()`，从高响应像素估计量斑中心并乘以温和高斯包络。
10. 生成 `ev_image` 和 `display_image`。

关键公式：

```text
path_weight = channel_path_weight(...)
field_weight = support_prior_weight + (1 - support_prior_weight) * normalize(path_weight)
field_image[pixels in anomaly polygon] += anomaly_score^2 * field_weight
focus_center = weighted_centroid(field_image >= percentile(field_image, compact_focus_percentile))
field_image *= compact_focus_floor + (1 - compact_focus_floor) * gaussian(focus_center, compact_focus_sigma_m)
display_image = normalize(smoothed)^display_power
```

这里的 `anomaly_score` 已经由 dCorr 不相似度归一化得到，因此最终 color bar 表示归一化后的场约束 squared dissimilarity。`channel_path_weight()` 不使用 `tx -> point -> rx` 的频域相位匹配，所以它不是点目标反投影。`apply_compact_focus()` 只使用重建图自身的高响应区域估计中心，不读取仿真目标坐标。

### `matched_channel_response()`

该函数仅用于 `point` 对照模式，不参与 EVSLA 统计场成像。对每个候选网格点：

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
- 当前对称轴虚线。
- 真实异常目标绿色圆。
- top 5 统计场多边形。

热力图色图由 `ExperimentConfig.color_map` 控制。预设值直接调用 Matplotlib 色图；`custom` 会读取前端的低值、中值、高值三种颜色并生成线性 color bar。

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
- `POST /api/estimate-axis`：读取真实 `.txt/.mat` 和可选背景数据，返回推荐对称轴和候选轴列表，不生成成像 PNG。
- `POST /api/run-real`：接收前端上传的 `.txt` 或 `.mat` 真实测量数据，使用真实测量 S 参数成像，返回新的 metadata。
- 其他路径：按静态文件服务，从 EVSLA 目录读取 `frontend/`、`results/` 等文件。

`POST /api/run` 的参数分为三组：

- `scenario`：异常类型、直径、局部中心坐标和对比强度。
- `phantom`：头颅半轴、分层比例、耦合/皮肤/颅骨/脑脊液/正常脑/出血/缺血相对介电常数。头颅半轴可为空，空值在后端按最终天线半径补齐；若填写则不能超过最终天线半径。
- `config`：频率最小值、最大值、采样点数量、可选天线圈半径、对称轴模式/天线编号和 PNG 色条配色。

后端会进行几何和数值校验：头颅半轴不能超过最终天线半径，皮肤/颅骨/脑脊液比例之和必须小于 1，目标中心不能超出解析后的头颅椭圆边界，采样点不能过大以控制 dCorr 计算量。每次运行输出到：

```text
EVSLA/results/runs/<运行编号>/
```

该目录包含本次运行的 PNG、NPZ 和 `evsla_summary.json`。`results/runs/` 已加入 `.gitignore`，用于存放临时演示输出。

真实数据模式支持 `.txt` 和 `.mat` 两类输入。`.txt` 文件按如下列解释：

- 第 1 列：频率，单位 Hz。
- 第 2 列：接收天线编号。
- 第 3 列：发射天线编号。
- 第 4 列：接收信号实部。
- 第 5 列：接收信号虚部。
- 第 6 列：线性度。
- 第 7 列：分贝值。
- 第 8 列：相位。

真实数据接口固定取 8 个频点。若文件中正好有 8 个频点，则全部使用；若多于 8 个，会均匀选取 8 个。`.txt` 解析方式与同名 `.mat` 文件中的 `b_full` 保持一致：每个频点、每个发射天线有 16 行，跳过第 `tx` 个自发自收占位行，剩余 15 行按 `(tx, rx)` 保留为有向通道。当前重建只使用前 5 列，第 6-8 列作为仪器导出诊断量保留在列定义中，不参与成像计算。

`.mat` 解析优先读取 `b_full` 或 `b_data` 复数矩阵；若没有这两个变量，则读取 `r` 与 `i` 两个变量并组合为复数矩阵。矩阵期望形状为 `240 x 8`，即 16 个发射天线乘以 15 个非自身接收通道。若矩阵转置为 `8 x 240`，程序会自动转置。若 `.mat` 没有频率变量，程序默认其 8 个频点对应 2.0-5.5 GHz 等间隔采样。真实数据输出到：

```text
EVSLA/results/real_runs/<运行编号>/
```

真实数据可以同时上传多个背景 `.txt/.mat` 文件。后端会用同一解析规则读取背景文件，并逐通道、逐频点求平均作为参考谱；未上传背景时才使用“背景 εr”生成均匀脑背景参考谱。背景 εr 只要求为大于 0 的有限数字，因此真空背景可填 1。随后程序计算每个天线对的正反向相对 RMS 互易性误差，只有误差低于 `reciprocity_threshold` 时才把 `(tx, rx)` 和 `(rx, tx)` 合并，否则保留两个方向分别参与 dCorr。参考谱最后会按每个成像通道用复数比例校准到测量谱尺度。真实数据模式的成像半径自动取天线局部坐标最大半径，即与天线半径相同。

真实数据重建支持两种模式。`evsla` 模式调用 `score_fields()` 和 `reconstruct_image()`，按论文式统计场不相似度成像，并在统计场内部按通道路径一致性分配像素亮度。`point` 模式调用 `reconstruct_point_scatter_image()`，关闭统计场支持域和线段灵敏度，只用背景差分残差与 `tx -> 候选点 -> rx` 双程自由空间相位做匹配；该模式用于自由空间单点合成数据对照。

真实数据模式不安放仿真出血/缺血目标，也不会使用前端“异常目标（仿真）”中的位置和直径参数。输出指标中的定位误差和 size_factor 为 `null`，前端显示为 `--`；图中显示成像结果和天线几何。若使用 `evsla` 模式，还会叠加 EVSLA top 统计场。

真实数据成像前可以先调用 `/api/estimate-axis`。后端枚举 `line` 和 `center` 两类候选轴，用 Hungarian assignment 得到一一镜像天线映射；随后在该轴下生成 EVSLA 理论镜像统计场，并比较每对理论对称区域中的有向通道集合。若上传了背景数据，所有统计场都按非异常区域评分；没有背景时，只保留差异较小的一部分统计场作为非异常区域，避免异常区域本身影响轴估计。综合分数由区域对称评分、几何一致性和统计场覆盖度组成，分数越高越可能是真实对称轴。前端会把推荐候选写回 `axis_mode`、`axis_antenna_a` 和 `axis_antenna_b`，再由 `/api/run-real` 使用这些参数重新生成局部坐标、统计场和成像图。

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
- 用 canvas 绘制天线、分层头模、真实目标、对称轴、top 统计场多边形和 top 通道。
- 通过 `/api/run` 提交自定义仿真参数，并用返回的 metadata 刷新结果区。
- 通过 `/api/estimate-axis` 上传真实数据和背景数据，显示候选轴区域对称评分、理论统计场预览和几何预览，并将推荐轴写入表单。
- 通过 `/api/run-real` 上传真实 `.txt/.mat` 数据、多个背景 `.txt/.mat` 和互易性阈值，并用返回的 metadata 刷新真实数据成像结果。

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

默认配置为：

```python
axis_mode: str = "line"
axis_antennas: tuple[int, int] = (1, 9)
```

前端可直接修改这两个字段。`line` 模式使用两个天线的连线；`center` 模式使用阵列中心到两个天线中点的轴。若未来天线编号规则变化，先确认 Excel 坐标和前端编号仍为 1-based。

### 修改 PNG 色条

前端可以选择预设色图，也可以选择 `custom` 后提交：

```python
colorbar_low_color: str = "#000000"
colorbar_mid_color: str = "#8a2fa8"
colorbar_high_color: str = "#fff2a8"
```

后端要求颜色为 `#RRGGBB` 格式。该设置只影响 PNG 和前端展示，不改变重建数值。

### 修改异常目标

在 `default_scenarios()` 中增加或修改 `Scenario`。目标中心必须使用当前对称轴局部坐标，单位为米。

### 修改亮区大小

优先检查这些参数：

- `display_power`：越大越压低弱背景。
- `top_fields`：影响统计场支持域范围。
- `compact_focus_sigma_m`：越小，最终量斑越紧凑。
- `compact_focus_floor`：越大，越保留条带尾部和背景弱响应。
- `image_metrics()` 中的亮区阈值 `0.70 * max(image)`。

修改这些参数会影响显示效果和指标，应在 `results/evsla_summary.json` 中记录对比。

## 调试建议

- 如果目标标注和图像整体错位，检查 `symmetry_axis_from_antennas()` 和 `to_local()`。
- 如果左右侧异常判断反了，检查 `mirror_mapping()` 和 `chosen_side`。
- 如果亮区仍呈条带，检查 `compact_focus_sigma_m`、`compact_focus_percentile` 和 `field_path_width_m`。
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
