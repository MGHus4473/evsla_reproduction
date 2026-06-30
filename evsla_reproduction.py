"""EVSLA 16 天线脑异常定位复现实验。

本脚本将论文中的 EVSLA 思路落实为一个可重复运行的二维仿真实验：
1. 读取 16 个天线坐标，并按配置生成左右镜像对称轴；默认使用 1-9 连线。
2. 构造 MIDA 风格的二维头颅横截面、目标异常区域和频域 S 参数。
3. 将频域信号转到时域，计算镜像统计场的多变量距离相关 dCorr。
4. 将 EVSLA 镜像统计场的不相似度映射回成像区域，生成论文式统计场图像。

说明：论文原实验依赖 CST 和三维 MIDA 头模源文件，本仓库没有这些源文件。
因此这里复现的是 EVSLA 的成像流程和参数设置，而不是原 CST 全波求解器的逐点结果。
"""

from __future__ import annotations

import argparse
import io
import json
import math
import os
import time
from dataclasses import dataclass, asdict, replace
from pathlib import Path
from typing import Iterable

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp")

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from matplotlib.colors import LinearSegmentedColormap, is_color_like
from matplotlib.path import Path as MplPath
from scipy.io import loadmat
from scipy.ndimage import uniform_filter
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import pdist, squareform


# 真空光速，用于把介电常数转换为等效传播速度。
C0 = 299_792_458.0
CONFIG_PATH = Path(__file__).resolve().with_name("config.yaml")

# `cluster_matlab/xiangsidu.m` 中预定义的 16 天线固定四边形候选场。
# 这里保留 1-based 天线编号，生成统计场时再转换为 Python 的 0-based 索引。
FIXED_XIANGSIDU_QUADRILATERALS_1BASED: tuple[tuple[int, int, int, int], ...] = (
    (1, 3, 13, 15),
    (2, 4, 14, 16),
    (1, 4, 13, 16),
    (1, 3, 14, 16),
    (2, 4, 13, 15),
    (5, 7, 9, 11),
    (6, 8, 10, 12),
    (5, 8, 9, 12),
    (5, 7, 10, 12),
    (6, 8, 9, 11),
    (1, 5, 10, 14),
    (2, 6, 9, 15),
    (3, 7, 10, 16),
    (4, 8, 9, 13),
    (1, 6, 11, 16),
    (2, 7, 10, 13),
    (3, 8, 11, 14),
    (4, 5, 12, 15),
    (1, 7, 11, 16),
    (2, 8, 10, 13),
    (3, 5, 10, 14),
    (4, 6, 11, 15),
    (1, 8, 11, 14),
    (2, 5, 12, 15),
    (3, 6, 9, 16),
    (4, 7, 11, 13),
    (1, 4, 14, 15),
    (5, 8, 10, 12),
    (3, 5, 13, 15),
    (7, 9, 10, 12),
    (1, 3, 5, 7),
    (6, 8, 13, 15),
    (2, 4, 6, 8),
    (5, 7, 14, 16),
    (1, 5, 9, 13),
    (5, 7, 13, 15),
    (6, 8, 14, 16),
    (1, 6, 9, 14),
    (2, 7, 12, 15),
    (3, 8, 10, 16),
    (4, 6, 11, 16),
    (1, 7, 12, 14),
    (2, 6, 11, 15),
    (3, 7, 10, 16),
    (4, 8, 9, 14),
    (1, 8, 10, 14),
    (2, 7, 9, 13),
    (3, 6, 11, 15),
    (4, 7, 10, 15),
    (1, 5, 10, 14),
    (2, 6, 12, 14),
)


@dataclass(frozen=True)
class PhantomConfig:
    """二维 MIDA 风格头颅横截面和介质参数。

    半轴尺寸按论文中的头颅尺度设置，介质参数保留论文表格中的主要对比关系：
    正常脑组织和耦合介质接近，出血区域介电常数更高，缺血区域介电常数更低。
    """

    # 椭圆头颅横截面：留空时在运行时自动取最终天线半径。
    head_axis_radius_m: float | None = 0.100
    head_half_width_m: float | None = 0.080

    # 分层比例按头颅较短半轴计算，保证椭圆两个方向都有可用的内层区域。
    skin_thickness_ratio: float = 0.04
    skull_thickness_ratio: float = 0.07
    csf_thickness_ratio: float = 0.03

    # 组织层厚度由分层比例在几何解析后生成；默认值对应 10 cm 参考半径。
    skin_thickness_m: float = 0.004
    skull_thickness_m: float = 0.007
    csf_thickness_m: float = 0.003

    # 论文耦合介质参数：相对介电常数 45，电导率 0.1 S/m。
    coupling_relative_permittivity: float = 45.0
    coupling_conductivity_s_m: float = 0.1

    # 简化前向模型使用的分层、脑组织和异常组织介电常数。
    skin_relative_permittivity: float = 41.0
    skull_relative_permittivity: float = 12.5
    csf_relative_permittivity: float = 68.0
    healthy_brain_relative_permittivity: float = 45.0
    blood_relative_permittivity: float = 60.0
    ischemic_relative_permittivity: float = 34.0


@dataclass(frozen=True)
class ExperimentConfig:
    """EVSLA 复现实验的全局数值参数。"""

    # 用户指定频段：2.0-5.5 GHz；采样点数保持论文仿真的 1001 点。
    frequency_min_hz: float = 2.0e9
    frequency_max_hz: float = 5.5e9
    frequency_points: int = 1001

    # 论文成像网格为 3 mm 像素，结果图使用 5 像素移动平均平滑。
    pixel_size_m: float = 0.003
    smoothing_pixels: int = 5

    # 候选统计场数量和最终参与重建的 top 统计场数量。
    candidate_fields: int = 51
    top_fields: int = 30
    field_geometry_mode: str = "triangular"
    adaptive_top_fields: bool = False
    max_adaptive_top_fields: int = 30
    field_score_mad_multiplier: float = 1.5
    channel_score_mad_multiplier: float = 0.0

    # EVSLA 统计场显示参数；场内路径宽度用于把区域级统计场细分到像素级。
    display_power: float = 1.8
    display_floor_percentile: float = 0.0
    backprojection_power: float = 2.60
    support_prior_weight: float = 0.08
    field_path_width_m: float = 0.020
    compact_focus_percentile: float = 90.0
    compact_focus_sigma_m: float = 0.022
    compact_focus_floor: float = 0.05
    point_backprojection_power: float = 6.0
    random_seed: int = 20260630

    # 对称轴默认使用 1 号天线到 9 号天线连线；前端可改为其他天线组合。
    axis_mode: str = "line"
    axis_antennas: tuple[int, int] = (1, 9)

    # 仿真默认天线环半径为 12.5 cm；显式传入 None 时使用坐标表原始半径。
    antenna_ring_radius_m: float | None = 0.125

    # PNG 输出色条配色。`custom` 时使用低/中/高三色生成线性色图。
    color_map: str = "magma"
    colorbar_low_color: str = "#000000"
    colorbar_mid_color: str = "#8a2fa8"
    colorbar_high_color: str = "#fff2a8"


@dataclass(frozen=True)
class Scenario:
    """一个异常目标仿真场景。"""

    key: str
    label: str
    target_kind: str
    diameter_m: float
    local_center_m: tuple[float, float]
    contrast_scale: float
    description: str


@dataclass
class FieldCandidate:
    """镜像统计场及其 EVSLA 评分结果。

    negative/positive 表示一对镜像统计场的两个方向。统计场可以由半侧
    4 个天线形成，也可以由轴上天线和同侧/跨轴天线对形成轴锚定三角场；
    二者都会通过镜像映射得到另一侧对应天线和通道。
    """

    field_id: int
    side_indices: tuple[int, ...]
    mirror_indices: tuple[int, ...]
    side_channels: tuple[tuple[int, int], ...]
    mirror_channels: tuple[tuple[int, int], ...]
    negative_polygon_local: np.ndarray
    positive_polygon_local: np.ndarray
    dcor_left_right: float = 1.0
    dcor_negative_reference: float = 1.0
    dcor_positive_reference: float = 1.0
    residual_negative: float = 0.0
    residual_positive: float = 0.0
    side_channel_scores: tuple[float, ...] = ()
    mirror_channel_scores: tuple[float, ...] = ()
    chosen_side: str = "negative"
    anomaly_score: float = 0.0
    rank: int = 0


def default_scenarios() -> list[Scenario]:
    """定义与论文目标尺寸对应的出血/缺血仿真场景。

    目标直径沿用论文中的 5.0、3.5、2.0、1.0 cm 出血目标，
    并补充一个 3.5 cm 缺血目标。目标中心使用当前对称轴局部坐标，
    使不同象限都能被测试，便于检查镜像轴和成像坐标是否一致。
    """

    return [
        Scenario(
            key="hemorrhage_d50",
            label="Hemorrhage D=5.0 cm",
            target_kind="hemorrhage",
            diameter_m=0.050,
            local_center_m=(-0.030, -0.038),
            contrast_scale=1.00,
            description="Large spherical hemorrhagic target, paper Fig. 8(a) analogue.",
        ),
        Scenario(
            key="hemorrhage_d35",
            label="Hemorrhage D=3.5 cm",
            target_kind="hemorrhage",
            diameter_m=0.035,
            local_center_m=(0.028, 0.044),
            contrast_scale=0.88,
            description="Medium hemorrhagic target, paper Fig. 8(b) analogue.",
        ),
        Scenario(
            key="hemorrhage_d20",
            label="Hemorrhage D=2.0 cm",
            target_kind="hemorrhage",
            diameter_m=0.020,
            local_center_m=(-0.046, 0.035),
            contrast_scale=0.72,
            description="Small hemorrhagic target, paper Fig. 8(c) analogue.",
        ),
        Scenario(
            key="hemorrhage_d10",
            label="Hemorrhage D=1.0 cm",
            target_kind="hemorrhage",
            diameter_m=0.010,
            local_center_m=(0.048, -0.050),
            contrast_scale=0.48,
            description="Sub-resolution hemorrhagic target, paper Fig. 8(d) analogue.",
        ),
        Scenario(
            key="ischemic_d35",
            label="Ischemic D=3.5 cm",
            target_kind="ischemic",
            diameter_m=0.035,
            local_center_m=(0.020, -0.046),
            contrast_scale=0.45,
            description="Lower-contrast ischemic target, paper Fig. 9 analogue.",
        ),
    ]


REAL_DATA_CONFIG_DEFAULTS: dict[str, object] = {
    # 真实数据默认使用连续响应图，不再删除连通域。
    "smoothing_pixels": 5,
    "top_fields": 30,
    "field_geometry_mode": "triangular",
    "adaptive_top_fields": False,
    "max_adaptive_top_fields": 30,
    "field_score_mad_multiplier": 1.5,
    "channel_score_mad_multiplier": 0.0,
    "display_power": 1.2,
    "display_floor_percentile": 0.0,
    "backprojection_power": 2.0,
    "support_prior_weight": 0.12,
    "field_path_width_m": 0.020,
    "compact_focus_percentile": 90.0,
    "compact_focus_sigma_m": 0.022,
    "compact_focus_floor": 0.05,
    "point_backprojection_power": 4.0,
}
REAL_DATA_CONFIG_KEYS = set(REAL_DATA_CONFIG_DEFAULTS)


def load_runtime_yaml(path: Path = CONFIG_PATH) -> dict[str, object]:
    """读取运行时 YAML 配置；文件缺失时返回空配置。"""

    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} 顶层必须是 YAML 字典")
    return data


def coerce_config_value(key: str, value: object, default: object) -> object:
    """按默认值类型转换 YAML 配置值。"""

    if isinstance(default, bool):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"true", "yes", "1", "on"}:
                return True
            if lowered in {"false", "no", "0", "off"}:
                return False
        raise ValueError(f"config.yaml 中 {key} 必须是布尔值")
    if isinstance(default, int) and not isinstance(default, bool):
        parsed = int(value)  # type: ignore[arg-type]
        if parsed < 0:
            raise ValueError(f"config.yaml 中 {key} 不能为负数")
        return parsed
    if isinstance(default, float):
        parsed = float(value)  # type: ignore[arg-type]
        if not math.isfinite(parsed):
            raise ValueError(f"config.yaml 中 {key} 必须是有限数字")
        return parsed
    return value


def real_data_config_overrides(path: Path = CONFIG_PATH) -> dict[str, object]:
    """从 `config.yaml` 读取真实数据成像参数覆盖。"""

    data = load_runtime_yaml(path)
    section = data.get("real_data", {})
    if section is None:
        section = {}
    if not isinstance(section, dict):
        raise ValueError("config.yaml 中 real_data 必须是字典")

    overrides = dict(REAL_DATA_CONFIG_DEFAULTS)
    unknown_keys = sorted(set(section) - REAL_DATA_CONFIG_KEYS)
    if unknown_keys:
        unknown = ", ".join(unknown_keys)
        raise ValueError(f"config.yaml real_data 中存在不支持的参数：{unknown}")
    for key, value in section.items():
        if value is None:
            continue
        overrides[key] = coerce_config_value(key, value, REAL_DATA_CONFIG_DEFAULTS[key])
    return overrides


def layer_ratio_summary(phantom: PhantomConfig) -> dict[str, float]:
    """返回按头颅半径划分的组织比例，正常脑组织取外层后的剩余比例。"""

    skin = max(float(phantom.skin_thickness_ratio), 0.0)
    skull = max(float(phantom.skull_thickness_ratio), 0.0)
    csf = max(float(phantom.csf_thickness_ratio), 0.0)
    brain = max(1.0 - skin - skull - csf, 0.0)
    return {
        "skin": skin,
        "skull": skull,
        "csf": csf,
        "brain": brain,
    }


def effective_head_relative_permittivity(phantom: PhantomConfig) -> float:
    """用分层比例计算二维近似前向模型的等效头颅介电常数。"""

    ratios = layer_ratio_summary(phantom)
    eps_eff = (
        ratios["skin"] * phantom.skin_relative_permittivity
        + ratios["skull"] * phantom.skull_relative_permittivity
        + ratios["csf"] * phantom.csf_relative_permittivity
        + ratios["brain"] * phantom.healthy_brain_relative_permittivity
    )
    return float(max(eps_eff, 1.0))


def validate_scenario_inside_phantom(scenario: Scenario, phantom: PhantomConfig) -> None:
    """确认仿真异常中心位于当前头颅椭圆内。"""

    if scenario.target_kind == "real_data":
        return
    head_axis = float(phantom.head_axis_radius_m)
    head_width = float(phantom.head_half_width_m)
    center_axis, center_side = scenario.local_center_m
    normalized_center = (center_axis / head_axis) ** 2 + (center_side / head_width) ** 2
    if normalized_center > 0.95:
        raise ValueError("异常中心过于接近或超出当前头颅椭圆边界，请调小坐标或增大头颅尺寸")


def load_antennas(path: Path) -> np.ndarray:
    """从默认路径读取 16 天线三维坐标表。"""

    return load_antennas_table(path=path)


def load_antennas_table(
    path: Path | None = None,
    file_name: str | None = None,
    file_bytes: bytes | None = None,
) -> np.ndarray:
    """读取 16 天线三维坐标表。

    输入表每行对应一个天线的 x/y/z 坐标，单位按米处理。支持默认 Excel 文件，
    也支持前端上传的 `.xlsx/.xls/.csv/.txt` 表格。若表格包含 1-16 编号列，
    会自动使用编号列之后的三列坐标。
    """

    if file_bytes is None:
        if path is None:
            raise ValueError("缺少天线坐标表路径或上传内容")
        file_name = path.name
        suffix = path.suffix.lower()
        if suffix in {".xlsx", ".xls"}:
            frame = pd.read_excel(path, header=None)
        elif suffix in {".csv", ".txt"}:
            frame = pd.read_csv(path, header=None, sep=r"[\s,;]+", engine="python")
        else:
            raise ValueError("天线坐标表必须是 .xlsx、.xls、.csv 或 .txt")
    else:
        file_name = file_name or "uploaded_antenna_locations.xlsx"
        suffix = Path(file_name).suffix.lower()
        stream = io.BytesIO(file_bytes)
        if suffix in {".xlsx", ".xls"}:
            frame = pd.read_excel(stream, header=None)
        elif suffix in {".csv", ".txt"}:
            frame = pd.read_csv(stream, header=None, sep=r"[\s,;]+", engine="python")
        else:
            raise ValueError("天线坐标表必须是 .xlsx、.xls、.csv 或 .txt")
    return normalize_antenna_table(frame, file_name)


def normalize_antenna_table(frame: pd.DataFrame, source_name: str) -> np.ndarray:
    """把上传表格规整为 16 x 3 的天线坐标矩阵。"""

    numeric = frame.apply(pd.to_numeric, errors="coerce")
    numeric = numeric.dropna(axis=0, how="all").dropna(axis=1, how="all")
    if numeric.shape[0] < 16:
        raise ValueError(f"{source_name} 至少需要 16 行天线坐标")
    if numeric.shape[1] < 3:
        raise ValueError(f"{source_name} 至少需要 3 列坐标")

    values = numeric.to_numpy(dtype=float)
    candidate = values[:16, :]
    if candidate.shape[1] >= 4 and np.allclose(candidate[:, 0], np.arange(1, 17), atol=1e-6):
        coords = candidate[:, 1:4]
    else:
        coords = candidate[:, :3]
    if coords.shape != (16, 3) or not np.all(np.isfinite(coords)):
        raise ValueError(f"{source_name} 必须能解析为 16 x 3 的有限数值坐标")
    return coords.astype(float)


def symmetry_axis_from_antennas(
    antennas: np.ndarray, config: ExperimentConfig
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """由用户指定的对称轴规则生成局部坐标系。

    返回值为：
    - origin：对称轴上的坐标原点。
    - u：沿对称轴方向的单位向量，对应局部 axis 坐标。
    - n：与 u 垂直的单位向量，对应局部 left-right 坐标。

    这样可以避免直接使用原始坐标的 x/y 方向造成目标标注和图像错位。
    """

    axis_a, axis_b = config.axis_antennas
    point_a = antennas[axis_a - 1]
    point_b = antennas[axis_b - 1]
    if config.axis_mode == "line":
        origin = (point_a + point_b) * 0.5
        direction = point_b - point_a
    elif config.axis_mode == "center":
        origin = np.mean(antennas, axis=0)
        midpoint = (point_a + point_b) * 0.5
        direction = midpoint - origin
    else:
        raise ValueError("对称轴模式必须是 line 或 center")
    direction[2] = 0.0
    origin = origin.copy()
    origin[2] = 0.0
    norm = np.linalg.norm(direction)
    if norm <= 0:
        raise ValueError("对称轴方向无法确定，请更换天线组合或模式")
    u = direction / norm
    n = np.array([-u[1], u[0], 0.0])
    return origin, u, n


def scale_antenna_ring(
    antennas_local: np.ndarray,
    target_radius_m: float | None,
) -> tuple[np.ndarray, dict[str, float]]:
    """按目标天线环半径缩放局部天线坐标。

    半径定义为当前局部坐标系中天线到原点的最大距离。缩放只改变本次运行的
    阵列几何，不回写 Excel 原始坐标。
    """

    original_radius = float(np.max(np.linalg.norm(antennas_local, axis=1)))
    if original_radius <= 0:
        raise ValueError("天线坐标半径为 0，无法缩放阵列")
    if target_radius_m is None:
        target_radius = original_radius
    else:
        target_radius = float(target_radius_m)
        if target_radius <= 0:
            raise ValueError("天线圈半径必须大于 0")
    scale = target_radius / original_radius
    scaled = antennas_local * scale
    return scaled, {
        "original_radius_m": original_radius,
        "target_radius_m": target_radius,
        "scale_factor": float(scale),
    }


def resolve_phantom_geometry(phantom: PhantomConfig, antenna_radius_m: float) -> tuple[PhantomConfig, dict[str, object]]:
    """根据最终天线半径补齐并校验头颅几何。

    前端允许头颅 axis/left-right 半轴留空；留空时使用最终天线半径。若用户填写
    半轴，则该半轴不能超过最终天线半径。组织层厚度按较短半轴和分层比例换算。
    """

    if not math.isfinite(antenna_radius_m) or antenna_radius_m <= 0:
        raise ValueError("最终天线半径必须是大于 0 的有限数字")

    axis_auto = phantom.head_axis_radius_m is None
    width_auto = phantom.head_half_width_m is None
    head_axis = antenna_radius_m if axis_auto else float(phantom.head_axis_radius_m)
    head_width = antenna_radius_m if width_auto else float(phantom.head_half_width_m)
    if not math.isfinite(head_axis) or head_axis <= 0:
        raise ValueError("头颅 axis 半轴必须是大于 0 的有限数字")
    if not math.isfinite(head_width) or head_width <= 0:
        raise ValueError("头颅 left-right 半轴必须是大于 0 的有限数字")
    if head_axis > antenna_radius_m + 1e-12 or head_width > antenna_radius_m + 1e-12:
        raise ValueError("头颅半轴必须小于或等于最终天线半径；留空可自动使用天线半径")

    ratios = {
        "skin": float(phantom.skin_thickness_ratio),
        "skull": float(phantom.skull_thickness_ratio),
        "csf": float(phantom.csf_thickness_ratio),
    }
    for label, ratio in ratios.items():
        if not math.isfinite(ratio) or ratio < 0:
            raise ValueError(f"{label} 分层比例必须是不小于 0 的有限数字")
    shell_ratio = ratios["skin"] + ratios["skull"] + ratios["csf"]
    if shell_ratio >= 1.0:
        raise ValueError("皮肤、颅骨和脑脊液比例之和必须小于 1")

    reference_radius = min(head_axis, head_width)
    resolved = replace(
        phantom,
        head_axis_radius_m=head_axis,
        head_half_width_m=head_width,
        skin_thickness_m=ratios["skin"] * reference_radius,
        skull_thickness_m=ratios["skull"] * reference_radius,
        csf_thickness_m=ratios["csf"] * reference_radius,
    )
    geometry = {
        "head_axis_auto_from_antenna": axis_auto,
        "head_half_width_auto_from_antenna": width_auto,
        "head_radius_limit_m": antenna_radius_m,
        "layer_reference_radius_m": reference_radius,
        "layer_ratio_sum": shell_ratio,
        "healthy_brain_radius_ratio": 1.0 - shell_ratio,
    }
    return resolved, geometry


def to_local(points: np.ndarray, origin: np.ndarray, u: np.ndarray, n: np.ndarray) -> np.ndarray:
    """将世界坐标投影到当前对称轴局部二维坐标。"""

    pts = np.atleast_2d(points) - origin
    return np.column_stack((pts @ u, pts @ n))


def to_world(local_points: np.ndarray, origin: np.ndarray, u: np.ndarray, n: np.ndarray) -> np.ndarray:
    """将局部二维坐标转换回世界坐标中的横截面位置。"""

    loc = np.atleast_2d(local_points)
    world = origin + loc[:, 0:1] * u + loc[:, 1:2] * n
    return world


def display_colormap(config: ExperimentConfig):
    """根据运行配置生成 Matplotlib 色图。"""

    if config.color_map == "custom":
        colors = [
            config.colorbar_low_color,
            config.colorbar_mid_color,
            config.colorbar_high_color,
        ]
        if not all(is_color_like(color) for color in colors):
            raise ValueError("自定义色条颜色必须是 Matplotlib 可识别颜色")
        cmap = LinearSegmentedColormap.from_list("evsla_custom_colorbar", colors)
    else:
        try:
            cmap = plt.get_cmap(config.color_map).copy()
        except ValueError as exc:
            raise ValueError(f"不支持的色条配色：{config.color_map}") from exc
    cmap.set_bad((0.94, 0.96, 0.95, 0.0))
    return cmap


def mirror_mapping(
    antennas: np.ndarray, origin: np.ndarray, u: np.ndarray, n: np.ndarray
) -> dict[int, int]:
    """计算每个天线关于当前对称轴的镜像天线编号。

    实际阵列可能不是完美几何对称，因此这里先把天线点反射到对侧，
    再寻找最近的真实天线作为镜像对应点。
    """

    mapping: dict[int, int] = {}
    local = to_local(antennas, origin, u, n)
    for idx, loc in enumerate(local):
        reflected = to_world(np.array([[loc[0], -loc[1]]]), origin, u, n)[0]
        distances = np.linalg.norm(antennas - reflected, axis=1)
        mapping[idx] = int(np.argmin(distances))
    return mapping


def assigned_mirror_mapping(
    antennas: np.ndarray,
    origin: np.ndarray,
    u: np.ndarray,
    n: np.ndarray,
) -> tuple[dict[int, int], dict[str, object]]:
    """用一一分配计算候选轴的镜像天线映射和几何误差。"""

    local = to_local(antennas, origin, u, n)
    mirrored_world = to_world(np.column_stack((local[:, 0], -local[:, 1])), origin, u, n)
    distances = np.linalg.norm(mirrored_world[:, None, :] - antennas[None, :, :], axis=2)
    rows, cols = linear_sum_assignment(distances)
    assigned = distances[rows, cols]
    radius = float(np.max(np.linalg.norm(local, axis=1)))
    if radius <= 0:
        radius = 1.0
    mapping = {int(row): int(col) for row, col in zip(rows, cols)}
    info = {
        "geometry_error_rms_m": float(np.sqrt(np.mean(assigned**2))),
        "geometry_error_max_m": float(np.max(assigned)),
        "geometry_error_rms_normalized": float(np.sqrt(np.mean(assigned**2)) / radius),
        "geometry_error_max_normalized": float(np.max(assigned) / radius),
        "assignment_distances_m": assigned.tolist(),
    }
    return mapping, info


def symmetry_axis_candidate_configs(antenna_count: int) -> list[dict[str, object]]:
    """生成真实数据轴估计的离散候选轴。

    `line` 候选表示两个天线的连线；`center` 候选表示阵列中心到两个天线
    中点的轴。后者用于描述轴位于相邻两天线中间的常见几何。
    """

    candidates: list[dict[str, object]] = []
    for a in range(1, antenna_count + 1):
        for b in range(a + 1, antenna_count + 1):
            candidates.append({"axis_mode": "line", "axis_antennas": (a, b)})
            candidates.append({"axis_mode": "center", "axis_antennas": (a, b)})
    return candidates


def complex_mirror_error(
    spectrum: np.ndarray,
    mirrored_spectrum: np.ndarray,
) -> float | None:
    """计算两条镜像通道复频谱在复比例校准后的相对误差。"""

    left = np.asarray(spectrum, dtype=np.complex128)
    right = np.asarray(mirrored_spectrum, dtype=np.complex128)
    if left.shape != right.shape or left.size == 0:
        return None
    left_rms = float(np.sqrt(np.mean(np.abs(left) ** 2)))
    right_rms = float(np.sqrt(np.mean(np.abs(right) ** 2)))
    denom = left_rms + right_rms
    if denom <= 1e-18:
        return None
    fit_denom = np.vdot(right, right)
    alpha = 1.0 + 0.0j if abs(fit_denom) <= 1e-18 else np.vdot(right, left) / fit_denom
    residual = left - alpha * right
    residual_rms = float(np.sqrt(np.mean(np.abs(residual) ** 2)))
    return 2.0 * residual_rms / denom


def mirrored_spectrum_errors(
    spectra: dict[tuple[int, int], np.ndarray],
    mapping: dict[int, int],
) -> list[float]:
    """在不合并有向通道的前提下计算候选轴的镜像频谱误差集合。"""

    errors: list[float] = []
    for channel, spectrum in spectra.items():
        mirrored = (mapping[channel[0]], mapping[channel[1]])
        if mirrored == channel:
            continue
        mirrored_spectrum = spectra.get(mirrored)
        if mirrored_spectrum is None:
            continue
        error = complex_mirror_error(spectrum, mirrored_spectrum)
        if error is not None and math.isfinite(error):
            errors.append(float(error))
    return errors


def robust_axis_spectrum_score(
    spectra_list: list[dict[tuple[int, int], np.ndarray]],
    mapping: dict[int, int],
    use_background: bool,
) -> dict[str, object]:
    """用背景或真实数据给候选轴打镜像谱一致性分数。"""

    all_errors: list[float] = []
    per_file_scores: list[float] = []
    trim_fraction = 1.0 if use_background else 0.72
    for spectra in spectra_list:
        errors = mirrored_spectrum_errors(spectra, mapping)
        if not errors:
            continue
        errors_array = np.sort(np.asarray(errors, dtype=float))
        keep_count = max(1, int(math.ceil(errors_array.size * trim_fraction)))
        kept = errors_array[:keep_count]
        per_file_scores.append(float(np.median(kept)))
        all_errors.extend(float(value) for value in kept)

    if not all_errors:
        return {
            "spectrum_error": 2.0,
            "spectrum_error_median": None,
            "spectrum_error_mean": None,
            "channel_error_count": 0,
            "trim_fraction": trim_fraction,
            "per_file_scores": per_file_scores,
        }

    all_array = np.asarray(all_errors, dtype=float)
    return {
        "spectrum_error": float(np.median(all_array)),
        "spectrum_error_median": float(np.median(all_array)),
        "spectrum_error_mean": float(np.mean(all_array)),
        "channel_error_count": int(all_array.size),
        "trim_fraction": trim_fraction,
        "per_file_scores": per_file_scores,
    }


def directed_field_channel_pairs(
    field: FieldCandidate,
    signals: dict[tuple[int, int], np.ndarray],
) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """按统计场定义取出两侧可比较的有向通道。"""

    side_channels: list[tuple[int, int]] = []
    mirror_channels: list[tuple[int, int]] = []
    for side_channel, mirror_channel in zip(field.side_channels, field.mirror_channels):
        side_a, side_b = side_channel
        mirror_a, mirror_b = mirror_channel
        candidates = (
            ((side_a, side_b), (mirror_a, mirror_b)),
            ((side_b, side_a), (mirror_b, mirror_a)),
        )
        for side_directed, mirror_directed in candidates:
            if side_directed in signals and mirror_directed in signals:
                side_channels.append(side_directed)
                mirror_channels.append(mirror_directed)
    return side_channels, mirror_channels


def field_symmetry_records(
    time_signals: dict[tuple[int, int], np.ndarray],
    fields: list[FieldCandidate],
) -> list[dict[str, object]]:
    """计算候选轴下每个理论镜像统计场的区域对称性。"""

    records: list[dict[str, object]] = []
    for field in fields:
        side_channels, mirror_channels = directed_field_channel_pairs(field, time_signals)
        if not side_channels:
            continue
        left = channel_matrix(time_signals, tuple(side_channels))
        right = channel_matrix(time_signals, tuple(mirror_channels))
        similarity = distance_correlation(left, right)
        error = max(1.0 - similarity, 0.0)
        records.append(
            {
                "field_id": int(field.field_id),
                "symmetry_score": float(similarity),
                "asymmetry_error": float(error),
                "channel_count": int(len(side_channels)),
                "side_indices": [int(index + 1) for index in field.side_indices],
                "mirror_indices": [int(index + 1) for index in field.mirror_indices],
                "side_channels": [[int(a + 1), int(b + 1)] for a, b in side_channels],
                "mirror_channels": [[int(a + 1), int(b + 1)] for a, b in mirror_channels],
                "negative_polygon_local_m": field.negative_polygon_local.tolist(),
                "positive_polygon_local_m": field.positive_polygon_local.tolist(),
            }
        )
    return records


def robust_field_symmetry_score(
    spectra_list: list[dict[tuple[int, int], np.ndarray]],
    fields: list[FieldCandidate],
    use_background: bool,
) -> dict[str, object]:
    """用理论镜像统计场的非异常区域对称性给候选轴打分。

    背景数据应整体对称，因此保留全部统计场；只有真实测量数据时，会保留
    差异较小的一部分统计场作为非异常区域，避免病灶本身拉低正确轴分数。
    """

    trim_fraction = 1.0 if use_background else 0.72
    combined_records: list[dict[str, object]] = []
    all_kept_errors: list[float] = []
    per_file_scores: list[float] = []
    for spectra in spectra_list:
        time_signals = spectra_to_time(spectra)
        records = field_symmetry_records(time_signals, fields)
        if not records:
            continue
        records.sort(key=lambda item: float(item["asymmetry_error"]))
        keep_count = max(1, int(math.ceil(len(records) * trim_fraction)))
        for record in records[:keep_count]:
            record = dict(record)
            record["used_as_non_anomaly"] = True
            combined_records.append(record)
            all_kept_errors.append(float(record["asymmetry_error"]))
        for record in records[keep_count:]:
            record = dict(record)
            record["used_as_non_anomaly"] = False
            combined_records.append(record)
        per_file_scores.append(float(np.median([float(item["symmetry_score"]) for item in records[:keep_count]])))

    if not all_kept_errors:
        return {
            "imaging_symmetry_score": 0.0,
            "non_anomaly_asymmetry_error": 1.0,
            "non_anomaly_field_count": 0,
            "field_record_count": 0,
            "non_anomaly_trim_fraction": trim_fraction,
            "per_file_imaging_scores": per_file_scores,
            "non_anomaly_fields": [],
            "asymmetric_fields": [],
        }

    kept_errors = np.asarray(all_kept_errors, dtype=float)
    imaging_score = 1.0 - float(np.median(kept_errors))
    imaging_score = float(max(0.0, min(imaging_score, 1.0)))
    combined_records.sort(key=lambda item: float(item["asymmetry_error"]))
    non_anomaly_fields = [
        item for item in combined_records if bool(item.get("used_as_non_anomaly"))
    ][:8]
    asymmetric_fields = sorted(
        [item for item in combined_records if not bool(item.get("used_as_non_anomaly"))],
        key=lambda item: float(item["asymmetry_error"]),
        reverse=True,
    )[:5]
    return {
        "imaging_symmetry_score": imaging_score,
        "non_anomaly_asymmetry_error": float(np.median(kept_errors)),
        "non_anomaly_field_count": int(len(all_kept_errors)),
        "field_record_count": int(len(combined_records)),
        "non_anomaly_trim_fraction": trim_fraction,
        "per_file_imaging_scores": per_file_scores,
        "non_anomaly_fields": non_anomaly_fields,
        "asymmetric_fields": asymmetric_fields,
    }


def estimate_axis_confidence(best_score: float, second_score: float | None, geometry_score: float) -> float:
    """把候选轴分数间隔和几何误差转换为 0-1 置信度。"""

    if second_score is None:
        separation = 0.0
    else:
        separation = max(best_score - second_score, 0.0) / max(abs(best_score), 1e-6)
    confidence = 0.25 + 0.45 * min(separation, 1.0) + 0.30 * geometry_score
    return float(max(0.0, min(confidence, 1.0)))


def axis_line_signature(origin: np.ndarray, u: np.ndarray, antennas: np.ndarray) -> tuple[int, int]:
    """把候选轴转换成去重用的无限直线签名。"""

    normal = np.array([-u[1], u[0]], dtype=float)
    norm = np.linalg.norm(normal)
    if norm <= 0:
        return (0, 0)
    normal /= norm
    normal_angle = math.atan2(float(normal[1]), float(normal[0]))
    if normal_angle < 0:
        normal_angle += math.pi
        normal *= -1.0
    if normal_angle >= math.pi:
        normal_angle -= math.pi
        normal *= -1.0
    centroid = np.mean(antennas[:, :2], axis=0)
    radius = float(np.max(np.linalg.norm(antennas[:, :2] - centroid, axis=1)))
    radius = max(radius, 1e-9)
    offset = float(np.dot(normal, origin[:2]))
    return (int(round(normal_angle * 10_000)), int(round(offset / radius * 10_000)))


def axis_candidate_preference(mode: str, antennas_pair: tuple[int, int], antenna_count: int) -> int:
    """同分轴候选的显示优先级。"""

    if mode == "line":
        return 0
    a, b = antennas_pair
    gap = abs(a - b)
    cyclic_gap = min(gap, antenna_count - gap)
    return 1 if cyclic_gap == 1 else 2


def estimate_symmetry_axis_candidates(
    antennas: np.ndarray,
    spectra_list: list[dict[tuple[int, int], np.ndarray]],
    use_background: bool,
    phantom_radius_m: float | None = None,
    max_results: int = 8,
) -> dict[str, object]:
    """根据理论镜像统计场的区域对称性估计真实数据对称轴。"""

    antenna_count = int(antennas.shape[0])
    candidates: list[dict[str, object]] = []
    radius_hint = float(phantom_radius_m) if phantom_radius_m and phantom_radius_m > 0 else None
    for candidate in symmetry_axis_candidate_configs(antenna_count):
        config = ExperimentConfig(
            axis_mode=str(candidate["axis_mode"]),
            axis_antennas=tuple(candidate["axis_antennas"]),  # type: ignore[arg-type]
        )
        try:
            origin, u, n = symmetry_axis_from_antennas(antennas, config)
        except ValueError:
            continue

        mapping, geometry_info = assigned_mirror_mapping(antennas, origin, u, n)
        local = to_local(antennas, origin, u, n)
        antenna_radius = float(np.max(np.linalg.norm(local, axis=1)))
        phantom_radius = radius_hint or antenna_radius
        phantom = PhantomConfig(
            head_axis_radius_m=phantom_radius,
            head_half_width_m=phantom_radius,
        )
        phantom, _ = resolve_phantom_geometry(phantom, phantom_radius)
        fields = generate_fields(local, mapping, phantom, config)
        spectrum_info = robust_axis_spectrum_score(spectra_list, mapping, use_background)
        field_symmetry_info = robust_field_symmetry_score(spectra_list, fields, use_background)
        axis_pair = tuple(config.axis_antennas)

        geometry_error = float(geometry_info["geometry_error_rms_normalized"])
        geometry_score = max(0.0, 1.0 - min(geometry_error / 0.08, 1.0))
        imaging_symmetry_score = float(field_symmetry_info["imaging_symmetry_score"])
        field_coverage_score = min(len(fields) / 24.0, 1.0)
        total_score = (
            0.70 * imaging_symmetry_score
            + 0.20 * geometry_score
            + 0.10 * field_coverage_score
        )

        candidates.append(
            {
                "axis_mode": config.axis_mode,
                "axis_antennas": list(config.axis_antennas),
                "score": float(total_score),
                "geometry_score": float(geometry_score),
                "imaging_symmetry_component": float(imaging_symmetry_score),
                "field_coverage_component": float(field_coverage_score),
                "field_count": int(len(fields)),
                "axis_side_antenna_count": int(
                    np.count_nonzero(np.abs(local[:, 1]) <= max(config.pixel_size_m * 0.10, 1e-10))
                ),
                "origin_world_m": origin.tolist(),
                "axis_unit_world": u.tolist(),
                "normal_unit_world": n.tolist(),
                "antenna_coordinates_local_m": local.tolist(),
                "mirror_map_1based": {str(k + 1): v + 1 for k, v in mapping.items()},
                "_axis_signature": axis_line_signature(origin, u, antennas),
                "_axis_preference": axis_candidate_preference(config.axis_mode, axis_pair, antenna_count),
                **geometry_info,
                **spectrum_info,
                **field_symmetry_info,
            }
        )

    if not candidates:
        raise ValueError("没有生成可用的对称轴候选，请检查天线坐标")

    candidates.sort(
        key=lambda item: (
            -float(item["score"]),
            -float(item["imaging_symmetry_score"]),
            -float(item["geometry_score"]),
            int(item["_axis_preference"]),
            str(item["axis_mode"]),
        )
    )
    deduped_candidates: list[dict[str, object]] = []
    seen_signatures: set[tuple[int, int]] = set()
    for item in candidates:
        signature = item.pop("_axis_signature")  # type: ignore[arg-type]
        item.pop("_axis_preference", None)
        if signature in seen_signatures:
            continue
        seen_signatures.add(signature)  # type: ignore[arg-type]
        deduped_candidates.append(item)
    candidates = deduped_candidates
    best_score = float(candidates[0]["score"])
    second_score = float(candidates[1]["score"]) if len(candidates) > 1 else None
    for rank, item in enumerate(candidates, start=1):
        item["rank"] = rank
        item["confidence"] = estimate_axis_confidence(
            float(item["score"]),
            second_score if rank == 1 else best_score,
            float(item["geometry_score"]),
        )

    returned = candidates[:max_results]
    return {
        "recommended": returned[0],
        "candidates": returned,
        "candidate_count": int(len(candidates)),
        "scoring_source": "background_region_symmetry" if use_background else "measurement_region_symmetry_trimmed",
        "uses_background": bool(use_background),
        "score_direction": "higher_is_better",
        "weights": {"imaging_region_symmetry": 0.70, "geometry": 0.20, "field_coverage": 0.10},
    }


def cyclic_distance(i: int, j: int, total: int) -> int:
    """计算环形阵列中两个天线编号的最短间隔。"""

    d = abs(i - j)
    return min(d, total - d)


def canonical_channel(i: int, j: int) -> tuple[int, int]:
    """把双站通道编号规范化为升序 `(tx, rx)`。"""

    i = int(i)
    j = int(j)
    return (i, j) if i < j else (j, i)


def canonical_field_pair_key(
    indices: tuple[int, ...],
    mirror_indices: tuple[int, ...],
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """生成与左右顺序无关的镜像统计场去重键。"""

    side_key = tuple(sorted(int(idx) for idx in indices))
    mirror_key = tuple(sorted(int(idx) for idx in mirror_indices))
    return (side_key, mirror_key) if side_key <= mirror_key else (mirror_key, side_key)


def ordered_polygon_vertices(points: np.ndarray) -> np.ndarray:
    """按几何中心环绕顺序排列多边形顶点，避免跨轴三角形顶点顺序不稳定。"""

    poly = np.asarray(points, dtype=float)
    if poly.shape[0] < 3:
        return poly
    center = np.mean(poly[:, :2], axis=0)
    angles = np.arctan2(poly[:, 1] - center[1], poly[:, 0] - center[0])
    return poly[np.argsort(angles)]


def generate_fields(
    antennas_local: np.ndarray,
    mapping: dict[int, int],
    phantom: PhantomConfig,
    config: ExperimentConfig,
) -> list[FieldCandidate]:
    """按当前几何模式生成 EVSLA 镜像统计场。"""

    if config.field_geometry_mode == "triangular":
        return generate_triangular_fields(antennas_local, mapping, phantom, config)
    if config.field_geometry_mode == "quadrilateral":
        return generate_fixed_quadrilateral_fields(antennas_local, mapping, config)
    raise ValueError("统计场几何模式必须是 triangular 或 quadrilateral")


def add_field_candidate(
    candidates: list[FieldCandidate],
    used_field_pairs: set[tuple[tuple[int, ...], tuple[int, ...]]],
    antennas_local: np.ndarray,
    mapping: dict[int, int],
    indices: tuple[int, ...],
    mirror_indices: tuple[int, ...],
    negative_polygon: np.ndarray,
    positive_polygon: np.ndarray,
    allow_duplicate: bool = False,
    allow_self_mirror: bool = False,
) -> None:
    """添加一个镜像统计场，可按几何模式选择是否过滤自镜像和重复场。"""

    side_tuple = tuple(int(idx) for idx in indices)
    mirror_tuple = tuple(int(idx) for idx in mirror_indices)
    if not allow_self_mirror and tuple(sorted(side_tuple)) == tuple(sorted(mirror_tuple)):
        return
    field_key = canonical_field_pair_key(side_tuple, mirror_tuple)
    if not allow_duplicate and field_key in used_field_pairs:
        return

    # 忽略紧邻天线通道，减少直达耦合过强的通道对统计量的支配。
    channels = valid_field_channels(side_tuple, len(antennas_local))
    if len(channels) < 2:
        return
    mirror_channels = tuple(
        canonical_channel(mapping[a], mapping[b]) for a, b in channels
    )
    coverage_score = polygon_area_local(negative_polygon) * (1.0 + 0.05 * len(channels))

    if not allow_duplicate:
        used_field_pairs.add(field_key)
    candidates.append(
        FieldCandidate(
            field_id=len(candidates),
            side_indices=side_tuple,
            mirror_indices=mirror_tuple,
            side_channels=tuple(channels),
            mirror_channels=mirror_channels,
            negative_polygon_local=negative_polygon,
            positive_polygon_local=positive_polygon,
            anomaly_score=coverage_score,
        )
    )


def finalize_field_candidates(candidates: list[FieldCandidate], config: ExperimentConfig) -> list[FieldCandidate]:
    """按几何覆盖分数裁剪候选场，并重新编号。"""

    candidates.sort(key=lambda item: (-item.anomaly_score, item.side_indices))
    selected = candidates[: config.candidate_fields]
    for new_id, candidate in enumerate(selected):
        candidate.field_id = new_id
    return selected


def generate_triangular_fields(
    antennas_local: np.ndarray,
    mapping: dict[int, int],
    phantom: PhantomConfig,
    config: ExperimentConfig,
) -> list[FieldCandidate]:
    """生成半侧四边形场、同侧三角场和跨轴三角场。

    主要统计场由四个半侧天线围成，并与对侧镜像统计场比较。若当前对称轴
    穿过某些天线，轴上天线本身也可以和相邻天线对形成三角统计场。三角场
    不再限制为同一半侧，也会枚举跨越对称轴的轴锚定三角形，再通过镜像映射
    得到对应统计场。
    """

    signed = antennas_local[:, 1]
    axis_tolerance = max(config.pixel_size_m * 0.10, 1e-10)
    negative_side = sorted(
        np.flatnonzero(signed < -axis_tolerance),
        key=lambda idx: antennas_local[idx, 0],
    )
    positive_side = sorted(
        np.flatnonzero(signed > axis_tolerance),
        key=lambda idx: antennas_local[idx, 0],
    )
    axis_side = sorted(
        np.flatnonzero(np.abs(signed) <= axis_tolerance),
        key=lambda idx: antennas_local[idx, 0],
    )
    negative_set = set(negative_side)
    candidates: list[FieldCandidate] = []
    used_field_pairs: set[tuple[tuple[int, ...], tuple[int, ...]]] = set()

    for quadruple in combinations(negative_side, 4):
        mirror_quadruple = tuple(mapping[idx] for idx in quadruple)
        if any(idx in negative_set for idx in mirror_quadruple):
            continue
        quadruple_local = antennas_local[list(quadruple), :]
        a_min = float(np.min(quadruple_local[:, 0]))
        a_max = float(np.max(quadruple_local[:, 0]))
        if a_max - a_min < config.pixel_size_m * 2:
            continue

        # 统计场多边形就是 EVSLA 成像的空间支持域。
        neg_poly = half_field_polygon(a_min, a_max, -1.0, phantom)
        pos_poly = neg_poly.copy()
        pos_poly[:, 1] *= -1.0
        add_field_candidate(
            candidates,
            used_field_pairs,
            antennas_local,
            mapping,
            tuple(int(idx) for idx in quadruple),
            mirror_quadruple,
            neg_poly,
            pos_poly,
        )

    # 轴锚定三角场：位于当前对称轴上的天线不属于任一半侧，但它们与一侧
    # 相邻天线对可以形成合法镜像三角区域；默认 1-9 轴会包含 1/9 号锚点。
    for axis_idx in axis_side:
        for first, second in zip(negative_side[:-1], negative_side[1:]):
            triangle = (int(axis_idx), int(first), int(second))
            mirror_triangle = tuple(mapping[idx] for idx in triangle)
            if any(idx in negative_set and idx != axis_idx for idx in mirror_triangle):
                continue
            neg_poly = ordered_polygon_vertices(antennas_local[list(triangle), :])
            pos_poly = ordered_polygon_vertices(antennas_local[list(mirror_triangle), :])
            add_field_candidate(
                candidates,
                used_field_pairs,
                antennas_local,
                mapping,
                triangle,
                tuple(int(idx) for idx in mirror_triangle),
                neg_poly,
                pos_poly,
            )

    # 跨轴轴锚定三角场：同一个轴上锚点可以连接左右两侧天线形成穿过对称轴的
    # 三角支持域。只取每个锚点附近的两侧天线，避免远端任意组合生成过宽区域。
    cross_neighbor_count = min(4, len(negative_side), len(positive_side))
    if cross_neighbor_count >= 2:
        for axis_idx in axis_side:
            anchor_axis = float(antennas_local[axis_idx, 0])
            negative_near = sorted(
                negative_side,
                key=lambda idx: abs(float(antennas_local[idx, 0]) - anchor_axis),
            )[:cross_neighbor_count]
            positive_near = sorted(
                positive_side,
                key=lambda idx: abs(float(antennas_local[idx, 0]) - anchor_axis),
            )[:cross_neighbor_count]
            for first in negative_near:
                for second in positive_near:
                    triangle = (int(axis_idx), int(first), int(second))
                    mirror_triangle = tuple(mapping[idx] for idx in triangle)
                    neg_poly = ordered_polygon_vertices(antennas_local[list(triangle), :])
                    pos_poly = ordered_polygon_vertices(antennas_local[list(mirror_triangle), :])
                    add_field_candidate(
                        candidates,
                        used_field_pairs,
                        antennas_local,
                        mapping,
                        triangle,
                        tuple(int(idx) for idx in mirror_triangle),
                        neg_poly,
                        pos_poly,
                    )

    return finalize_field_candidates(candidates, config)


def generate_fixed_quadrilateral_fields(
    antennas_local: np.ndarray,
    mapping: dict[int, int],
    config: ExperimentConfig,
) -> list[FieldCandidate]:
    """使用 `xiangsidu.m` 的固定四边形候选表生成镜像统计场。

    MATLAB 版本默认用 `i -> 17-i` 表示某一固定轴的镜像。这里只沿用
    候选四边形编号，镜像侧统一由当前对称轴下的 `mapping` 计算，因此
    当前端切换为其他轴时，四边形统计场也会随轴重新配对。
    """

    if len(antennas_local) < 16:
        raise ValueError("固定四边形统计场需要至少 16 个天线坐标")

    candidates: list[FieldCandidate] = []
    used_field_pairs: set[tuple[tuple[int, ...], tuple[int, ...]]] = set()
    for quad_1based in FIXED_XIANGSIDU_QUADRILATERALS_1BASED:
        quad = tuple(int(idx - 1) for idx in quad_1based)
        if any(idx < 0 or idx >= len(antennas_local) for idx in quad):
            continue
        mirror_quad = tuple(mapping[idx] for idx in quad)
        neg_poly = ordered_polygon_vertices(antennas_local[list(quad), :])
        pos_poly = ordered_polygon_vertices(antennas_local[list(mirror_quad), :])
        add_field_candidate(
            candidates,
            used_field_pairs,
            antennas_local,
            mapping,
            quad,
            tuple(int(idx) for idx in mirror_quad),
            neg_poly,
            pos_poly,
            allow_duplicate=True,
            allow_self_mirror=True,
        )

    return finalize_field_candidates(candidates, config)


def valid_field_channels(indices: tuple[int, ...], total_antennas: int) -> tuple[tuple[int, int], ...]:
    """生成统计场内参与 dCorr 的有效双站通道。

    相邻天线之间直达耦合通常更强，容易掩盖异常散射，因此仍沿用原规则：
    环形编号距离小于 2 的通道不参与统计。
    """

    return tuple(
        sorted(
            {
                canonical_channel(a, b)
                for a, b in combinations(indices, 2)
                if cyclic_distance(a, b, total_antennas) >= 2
            }
        )
    )


def combinations(items: Iterable[int], r: int) -> Iterable[tuple[int, ...]]:
    """轻量级组合生成器，避免为一个小功能额外依赖 itertools 导入。"""

    pool = tuple(items)
    n = len(pool)
    if r > n:
        return
    indices = list(range(r))
    yield tuple(pool[i] for i in indices)
    while True:
        for i in reversed(range(r)):
            if indices[i] != i + n - r:
                break
        else:
            return
        indices[i] += 1
        for j in range(i + 1, r):
            indices[j] = indices[j - 1] + 1
        yield tuple(pool[i] for i in indices)


def half_field_polygon(a_min: float, a_max: float, side_sign: float, phantom: PhantomConfig) -> np.ndarray:
    """按 axis 坐标范围生成一侧统计场四边形。

    四边形的一条边贴在对称轴上，另一条边沿椭圆头颅边界截取，
    对应论文中用于 EVSLA 期望值统计的四边形场区域。
    """

    a0 = np.clip(a_min, -phantom.head_axis_radius_m, phantom.head_axis_radius_m)
    a1 = np.clip(a_max, -phantom.head_axis_radius_m, phantom.head_axis_radius_m)
    if a1 < a0:
        a0, a1 = a1, a0
    b0 = side_sign * head_boundary_b(a0, phantom)
    b1 = side_sign * head_boundary_b(a1, phantom)
    return np.array(
        [
            [a0, 0.0],
            [a1, 0.0],
            [a1, b1],
            [a0, b0],
        ],
        dtype=float,
    )


def head_boundary_b(a_value: float, phantom: PhantomConfig) -> float:
    """给定 axis 坐标，返回椭圆头颅边界的 left-right 半宽。"""

    frac = 1.0 - (a_value / phantom.head_axis_radius_m) ** 2
    return phantom.head_half_width_m * math.sqrt(max(frac, 0.0))


def polygon_area_local(poly: np.ndarray) -> float:
    """使用鞋带公式计算局部二维多边形面积。"""

    x = poly[:, 0]
    y = poly[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def make_grid(phantom: PhantomConfig, config: ExperimentConfig) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """生成 3 mm 成像网格和椭圆头颅掩膜。"""

    axis_values = np.arange(
        -phantom.head_axis_radius_m,
        phantom.head_axis_radius_m + config.pixel_size_m * 0.5,
        config.pixel_size_m,
    )
    side_values = np.arange(
        -phantom.head_half_width_m,
        phantom.head_half_width_m + config.pixel_size_m * 0.5,
        config.pixel_size_m,
    )
    aa, bb = np.meshgrid(axis_values, side_values, indexing="xy")
    head_mask = (aa / phantom.head_axis_radius_m) ** 2 + (bb / phantom.head_half_width_m) ** 2 <= 1.0
    points = np.column_stack((aa[head_mask], bb[head_mask]))
    return axis_values, side_values, head_mask, points


def distance_point_to_segment(point: np.ndarray, a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    """计算点到通道线段的距离，以及投影在线段上的归一化位置。"""

    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom <= 0:
        return float(np.linalg.norm(point - a)), 0.0
    t = float(np.clip(np.dot(point - a, ab) / denom, 0.0, 1.0))
    closest = a + t * ab
    return float(np.linalg.norm(point - closest)), t


def simulate_frequency_sparameters(
    antennas_local: np.ndarray,
    frequencies: np.ndarray,
    scenario: Scenario,
    phantom: PhantomConfig,
    config: ExperimentConfig,
) -> tuple[dict[tuple[int, int], np.ndarray], dict[tuple[int, int], np.ndarray]]:
    """合成参考头颅和异常头颅的频域 S 参数。

    由于仓库没有论文使用的 CST/MIDA 三维全波模型，这里采用可重复的二维近似：
    - 参考信号由天线间传播距离、频率相关有效介电常数和衰减项组成。
    - 异常散射项由目标到发射/接收天线的双程路径、目标尺寸、介质对比度决定。
    - 只让穿过目标附近且投影落在发射-接收线段内部的通道获得较强扰动。

    返回两个字典：健康参考 S 参数和含异常的测量 S 参数。
    """

    rng = np.random.default_rng(config.random_seed + stable_key_int(scenario.key))
    channels = [
        canonical_channel(i, j)
        for i in range(len(antennas_local))
        for j in range(i + 1, len(antennas_local))
    ]
    reference: dict[tuple[int, int], np.ndarray] = {}
    measured: dict[tuple[int, int], np.ndarray] = {}
    target_center = np.asarray(scenario.local_center_m, dtype=float)
    target_radius = scenario.diameter_m * 0.5
    f_norm = (frequencies - frequencies.min()) / (frequencies.max() - frequencies.min())

    background_eps = effective_head_relative_permittivity(phantom)
    for ch in channels:
        i, j = ch
        tx = antennas_local[i]
        rx = antennas_local[j]

        # 健康参考场：用有效介电常数控制传播速度，并加入轻微频率纹波。
        direct_distance = float(np.linalg.norm(rx - tx))
        eps_eff = background_eps - 0.08 * background_eps * f_norm
        velocity = C0 / np.sqrt(np.maximum(eps_eff, 1.0))
        tau_direct = direct_distance / velocity
        attenuation = np.exp(-7.5 * direct_distance) / (direct_distance + 0.035)
        baseline = attenuation * np.exp(-2j * np.pi * frequencies * tau_direct)
        baseline *= 0.85 + 0.15 * np.cos(2.0 * np.pi * f_norm + 0.05 * (i - j))

        # 异常散射权重：通道越靠近目标、目标越大、介质对比越强，残差越明显。
        d_line, t_line = distance_point_to_segment(target_center, tx, rx)
        on_path = math.exp(-((d_line / (target_radius * 0.95 + 0.006)) ** 2))
        endpoint_taper = math.sin(math.pi * t_line) ** 0.6 if 0.0 < t_line < 1.0 else 0.0
        path_weight = on_path * endpoint_taper
        d_tx = float(np.linalg.norm(tx - target_center))
        d_rx = float(np.linalg.norm(rx - target_center))
        target_eps = (
            phantom.blood_relative_permittivity
            if scenario.target_kind == "hemorrhage"
            else phantom.ischemic_relative_permittivity
        )
        scatter_tau = (d_tx + d_rx) / (C0 / np.sqrt(target_eps))
        size_gain = (max(target_radius, 0.004) / 0.025) ** 1.35
        material_sign = 1.0 if scenario.target_kind == "hemorrhage" else -0.72
        contrast = material_sign * scenario.contrast_scale * size_gain
        scatter = (
            np.mean(np.abs(baseline))
            * 0.030
            * contrast
            * path_weight
            * (0.65 + 0.55 * f_norm)
            * np.exp(-2j * np.pi * frequencies * scatter_tau)
            / ((d_tx + 0.025) * (d_rx + 0.025))
        )
        # 固定随机种子的小幅复噪声模拟电缆/数值扰动，同时保持复现实验可重复。
        cable_ripple = 0.0004 * (
            rng.normal(size=frequencies.size) + 1j * rng.normal(size=frequencies.size)
        )
        reference[ch] = baseline
        measured[ch] = baseline + scatter + cable_ripple * np.max(np.abs(baseline))
    return reference, measured


def simulate_background_sparameters(
    antennas_local: np.ndarray,
    frequencies: np.ndarray,
    phantom: PhantomConfig,
    directed: bool = False,
) -> dict[tuple[int, int], np.ndarray]:
    """生成没有异常散射项的健康背景 S 参数。

    真实数据成像时只有测量场，没有同批健康参考场。这里使用可调背景介电常数
    生成一个健康背景模型，再按通道对真实测量谱做复数比例校准。真实数据解析阶段
    会保留发射/接收方向，因此这里可按需要生成有向通道。
    """

    if directed:
        channels = [
            (i, j)
            for i in range(len(antennas_local))
            for j in range(len(antennas_local))
            if i != j
        ]
    else:
        channels = [
            canonical_channel(i, j)
            for i in range(len(antennas_local))
            for j in range(i + 1, len(antennas_local))
        ]
    reference: dict[tuple[int, int], np.ndarray] = {}
    f_norm = (frequencies - frequencies.min()) / max(frequencies.max() - frequencies.min(), 1.0)
    background_eps = effective_head_relative_permittivity(phantom)
    for channel in channels:
        i, j = channel
        tx = antennas_local[i]
        rx = antennas_local[j]
        direct_distance = float(np.linalg.norm(rx - tx))
        eps_eff = background_eps - 0.08 * background_eps * f_norm
        velocity = C0 / np.sqrt(np.maximum(eps_eff, 1.0))
        tau_direct = direct_distance / velocity
        attenuation = np.exp(-7.5 * direct_distance) / (direct_distance + 0.035)
        baseline = attenuation * np.exp(-2j * np.pi * frequencies * tau_direct)
        baseline *= 0.85 + 0.15 * np.cos(2.0 * np.pi * f_norm + 0.05 * (i - j))
        reference[channel] = baseline.astype(np.complex128)
    return reference


def parse_real_data_txt(
    text: str,
    sample_points: int = 8,
    antenna_count: int = 16,
    selected_frequencies: np.ndarray | None = None,
) -> tuple[np.ndarray, dict[tuple[int, int], np.ndarray], dict[str, object]]:
    """解析真实实验 `.txt` 文件为有向双站复数 S 参数。

    文件每行 8 列：频率、接收天线、发射天线、实部、虚部、线性度、分贝值、
    相位。与同名 `.mat` 中 `b_full` 的解析方式保持一致：成像只使用前 5 列，
    第 6-8 列作为仪器导出诊断量忽略。每个频点、每个发射天线包含 16 行，
    其中第 `tx` 个位置是自发自收占位行，需要跳过；剩余 15 行构成 `(tx, rx)`
    有向通道。
    """

    try:
        raw = np.loadtxt(io.StringIO(text), dtype=float)
    except ValueError as exc:
        raise ValueError("真实数据文件无法解析为数值表，请确认是空白分隔的 .txt") from exc
    if raw.ndim == 1:
        raw = raw[None, :]
    if raw.shape[1] < 5:
        raise ValueError("真实数据至少需要前 5 列：频率、接收天线、发射天线、实部、虚部")

    all_frequencies = np.unique(raw[:, 0])
    all_frequencies.sort()
    if selected_frequencies is not None:
        selected_frequencies = np.asarray(selected_frequencies, dtype=float)
        missing_freqs = [
            float(freq)
            for freq in selected_frequencies
            if not np.any(np.isclose(all_frequencies, freq, rtol=0.0, atol=max(1.0, abs(freq) * 1e-12)))
        ]
        if missing_freqs:
            shown = ", ".join(f"{freq:.0f}" for freq in missing_freqs[:5])
            raise ValueError(f"背景数据缺少测量文件使用的频点：{shown} Hz")
    elif all_frequencies.size < sample_points:
        raise ValueError(f"真实数据只有 {all_frequencies.size} 个频点，少于请求的 {sample_points} 个")
    elif all_frequencies.size == sample_points:
        selected_frequencies = all_frequencies
    else:
        selected_indices = np.linspace(0, all_frequencies.size - 1, sample_points).round().astype(int)
        selected_frequencies = all_frequencies[np.unique(selected_indices)]
        if selected_frequencies.size != sample_points:
            selected_frequencies = all_frequencies[:sample_points]

    freq_to_index = {float(freq): idx for idx, freq in enumerate(selected_frequencies)}
    channel_buckets: dict[tuple[int, int], list[list[complex]]] = {
        (tx, rx): [[] for _ in range(selected_frequencies.size)]
        for tx in range(antenna_count)
        for rx in range(antenna_count)
        if tx != rx
    }
    used_rows = 0
    skipped_rows = 0
    self_slot_rows_skipped = 0
    fallback_tx_blocks = 0
    rounded_tx = np.rint(raw[:, 2]).astype(int)
    for freq in selected_frequencies:
        freq_mask = np.isclose(raw[:, 0], freq, rtol=0.0, atol=max(1.0, abs(float(freq)) * 1e-12))
        freq_rows = raw[freq_mask]
        freq_tx = rounded_tx[freq_mask]
        freq_index = freq_to_index[float(freq)]
        for tx in range(1, antenna_count + 1):
            tx_rows = freq_rows[freq_tx == tx]
            if tx_rows.size == 0:
                continue
            if tx_rows.shape[0] >= antenna_count:
                rows_to_use = []
                for slot, row in enumerate(tx_rows[:antenna_count]):
                    if slot == tx - 1:
                        self_slot_rows_skipped += 1
                        continue
                    rows_to_use.append(row)
            else:
                # 非标准文件退化处理：没有完整 16 行发射块时，只能按显式 rx==tx 跳过。
                fallback_tx_blocks += 1
                rows_to_use = [row for row in tx_rows if int(round(row[1])) != tx]

            for row in rows_to_use:
                rx = int(round(row[1]))
                if not (1 <= rx <= antenna_count and 1 <= tx <= antenna_count) or rx == tx:
                    skipped_rows += 1
                    continue
                channel = (tx - 1, rx - 1)
                value = complex(float(row[3]), float(row[4]))
                channel_buckets[channel][freq_index].append(value)
                used_rows += 1

    measured: dict[tuple[int, int], np.ndarray] = {}
    missing_channels: list[list[int]] = []
    duplicate_records = 0
    for channel, buckets in channel_buckets.items():
        values: list[complex] = []
        complete = True
        for bucket in buckets:
            if not bucket:
                complete = False
                break
            duplicate_records += max(len(bucket) - 1, 0)
            values.append(complex(np.mean(bucket)))
        if complete:
            measured[channel] = np.asarray(values, dtype=np.complex128)
        else:
            missing_channels.append([channel[0] + 1, channel[1] + 1])

    if not measured:
        raise ValueError("真实数据没有解析出有效双站通道")
    parse_info: dict[str, object] = {
        "file_format": "txt",
        "rows": int(raw.shape[0]),
        "used_rows": int(used_rows),
        "skipped_rows": int(skipped_rows),
        "self_slot_rows_skipped": int(self_slot_rows_skipped),
        "fallback_tx_blocks": int(fallback_tx_blocks),
        "all_frequency_points": int(all_frequencies.size),
        "selected_frequency_points": int(selected_frequencies.size),
        "selected_frequencies_hz": selected_frequencies.tolist(),
        "channel_count": int(len(measured)),
        "expected_directed_channel_count": int(antenna_count * (antenna_count - 1)),
        "missing_channel_count": int(len(missing_channels)),
        "missing_channels_1based": missing_channels[:20],
        "duplicate_records_averaged": int(duplicate_records),
        "directed_channels": True,
        "mat_compatible_self_slot_skip": True,
        "column_mapping": {
            "frequency": 1,
            "receiver": 2,
            "transmitter": 3,
            "real": 4,
            "imag": 5,
            "linearity": 6,
            "db": 7,
            "phase": 8,
            "ignored_for_imaging": [6, 7, 8],
        },
    }
    return selected_frequencies.astype(float), measured, parse_info


def select_frequency_subset(
    all_frequencies: np.ndarray,
    sample_points: int,
    selected_frequencies: np.ndarray | None,
    label: str,
) -> tuple[np.ndarray, np.ndarray]:
    """按请求频点选出实际使用的频率和列索引。"""

    all_frequencies = np.asarray(all_frequencies, dtype=float).ravel()
    if selected_frequencies is not None:
        selected_frequencies = np.asarray(selected_frequencies, dtype=float)
        indices: list[int] = []
        missing: list[float] = []
        for freq in selected_frequencies:
            matches = np.flatnonzero(
                np.isclose(all_frequencies, freq, rtol=0.0, atol=max(1.0, abs(float(freq)) * 1e-12))
            )
            if matches.size == 0:
                missing.append(float(freq))
            else:
                indices.append(int(matches[0]))
        if missing:
            shown = ", ".join(f"{freq:.0f}" for freq in missing[:5])
            raise ValueError(f"{label} 缺少测量文件使用的频点：{shown} Hz")
        return selected_frequencies.astype(float), np.asarray(indices, dtype=int)

    if all_frequencies.size < sample_points:
        raise ValueError(f"{label} 只有 {all_frequencies.size} 个频点，少于请求的 {sample_points} 个")
    if all_frequencies.size == sample_points:
        return all_frequencies.astype(float), np.arange(all_frequencies.size, dtype=int)
    selected_indices = np.linspace(0, all_frequencies.size - 1, sample_points).round().astype(int)
    selected_indices = np.unique(selected_indices)
    if selected_indices.size != sample_points:
        selected_indices = np.arange(sample_points, dtype=int)
    return all_frequencies[selected_indices].astype(float), selected_indices.astype(int)


def mat_frequency_vector(mat_data: dict[str, object], frequency_count: int) -> tuple[np.ndarray, str]:
    """从 `.mat` 中读取频率变量；缺失时使用真实实验默认 2.0-5.5 GHz。"""

    candidate_names = ("frequency", "frequencies", "freq", "freqs", "f", "F")
    for name in candidate_names:
        if name not in mat_data:
            continue
        values = np.asarray(mat_data[name]).squeeze()
        if values.size == frequency_count:
            return values.astype(float).ravel(), name
    return np.linspace(2.0e9, 5.5e9, frequency_count), "default_2_0_to_5_5_ghz"


def mat_spectrum_matrix(
    mat_data: dict[str, object],
    expected_rows: int,
) -> tuple[np.ndarray, str]:
    """从 `.mat` 中取出真实数据复数矩阵。"""

    matrix_variable = next((name for name in ("b_full", "b_data") if name in mat_data), None)
    if matrix_variable is not None:
        matrix = np.asarray(mat_data[matrix_variable]).squeeze()
        source_variable = matrix_variable
    elif "r" in mat_data and "i" in mat_data:
        real_part = np.asarray(mat_data["r"]).squeeze()
        imag_part = np.asarray(mat_data["i"]).squeeze()
        if real_part.shape != imag_part.shape:
            raise ValueError(".mat 中 r 和 i 的形状不一致，无法组成复数矩阵")
        matrix = real_part + 1j * imag_part
        source_variable = "r+i"
    else:
        raise ValueError(".mat 文件需要包含 b_full/b_data 复数矩阵，或同时包含 r 和 i 变量")

    if matrix.ndim != 2:
        raise ValueError(f".mat 复数矩阵必须是二维，当前维度为 {matrix.ndim}")
    if matrix.shape[0] != expected_rows and matrix.shape[1] == expected_rows:
        matrix = matrix.T
    if matrix.shape[0] != expected_rows:
        raise ValueError(
            f".mat 复数矩阵行数应为 {expected_rows}，对应 16x15 个有向通道，当前为 {matrix.shape[0]}"
        )
    return matrix.astype(np.complex128), source_variable


def parse_real_data_mat(
    data: bytes,
    sample_points: int = 8,
    antenna_count: int = 16,
    selected_frequencies: np.ndarray | None = None,
) -> tuple[np.ndarray, dict[tuple[int, int], np.ndarray], dict[str, object]]:
    """解析真实实验 `.mat` 文件为有向双站复数 S 参数。

    当前实验组 `.mat` 的 `b_full`/`b_data` 为 `240 x 8` 复数矩阵，行顺序与 `.txt` 的
    `.mat` 兼容解析一致：按发射天线 1-16 分块，每个发射天线依次包含除自身外
    的 15 个接收天线。
    """

    try:
        mat_data = loadmat(io.BytesIO(data))
    except Exception as exc:
        raise ValueError(".mat 文件无法读取，请确认是 MATLAB v5/v7 格式") from exc

    expected_rows = antenna_count * (antenna_count - 1)
    matrix, source_variable = mat_spectrum_matrix(mat_data, expected_rows)
    all_frequencies, frequency_source = mat_frequency_vector(mat_data, matrix.shape[1])
    if selected_frequencies is not None and frequency_source == "default_2_0_to_5_5_ghz":
        selected_frequencies = np.asarray(selected_frequencies, dtype=float)
        if selected_frequencies.size == matrix.shape[1]:
            frequencies = selected_frequencies
            selected_indices = np.arange(matrix.shape[1], dtype=int)
        else:
            raise ValueError("背景 .mat 没有频率变量，且频点数量与测量文件不一致")
    else:
        frequencies, selected_indices = select_frequency_subset(
            all_frequencies,
            sample_points,
            selected_frequencies,
            ".mat 数据",
        )
    selected_matrix = matrix[:, selected_indices]

    measured: dict[tuple[int, int], np.ndarray] = {}
    row_index = 0
    for tx in range(antenna_count):
        for rx in range(antenna_count):
            if tx == rx:
                continue
            measured[(tx, rx)] = selected_matrix[row_index, :].astype(np.complex128)
            row_index += 1

    parse_info: dict[str, object] = {
        "file_format": "mat",
        "source_variable": source_variable,
        "frequency_source": frequency_source,
        "rows": int(matrix.shape[0]),
        "all_frequency_points": int(matrix.shape[1]),
        "selected_frequency_points": int(frequencies.size),
        "selected_frequencies_hz": frequencies.tolist(),
        "channel_count": int(len(measured)),
        "expected_directed_channel_count": int(expected_rows),
        "missing_channel_count": 0,
        "missing_channels_1based": [],
        "duplicate_records_averaged": 0,
        "directed_channels": True,
        "mat_compatible_self_slot_skip": True,
        "column_mapping": {
            "matrix_rows": "tx-major directed channels excluding self channel",
            "matrix_columns": "frequency samples",
        },
    }
    return frequencies.astype(float), measured, parse_info


def parse_real_data_file(
    file_name: str,
    file_text: str = "",
    file_bytes: bytes | None = None,
    sample_points: int = 8,
    antenna_count: int = 16,
    selected_frequencies: np.ndarray | None = None,
) -> tuple[np.ndarray, dict[tuple[int, int], np.ndarray], dict[str, object]]:
    """按扩展名解析 `.txt` 或 `.mat` 真实数据文件。"""

    suffix = Path(file_name).suffix.lower()
    if suffix == ".txt":
        if not file_text and file_bytes is not None:
            file_text = file_bytes.decode("utf-8")
        return parse_real_data_txt(
            file_text,
            sample_points=sample_points,
            antenna_count=antenna_count,
            selected_frequencies=selected_frequencies,
        )
    if suffix == ".mat":
        if file_bytes is None:
            raise ValueError(".mat 文件需要通过二进制内容上传")
        return parse_real_data_mat(
            file_bytes,
            sample_points=sample_points,
            antenna_count=antenna_count,
            selected_frequencies=selected_frequencies,
        )
    raise ValueError("真实数据文件必须是 .txt 或 .mat")


def average_background_spectra(
    backgrounds: list[dict[tuple[int, int], np.ndarray]],
) -> tuple[dict[tuple[int, int], np.ndarray], dict[str, object]]:
    """对多个真实背景文件的有向通道谱求平均。

    多次背景测量可以降低偶然噪声和短时硬件漂移。这里按通道逐频点平均；若某个
    背景文件缺少某条通道，则该通道使用其余可用背景文件，不强行填补。
    """

    if not backgrounds:
        raise ValueError("至少需要一个背景数据文件才能求平均参考")
    all_channels = sorted({channel for background in backgrounds for channel in background})
    averaged: dict[tuple[int, int], np.ndarray] = {}
    missing_records = 0
    channel_file_counts: dict[tuple[int, int], int] = {}
    for channel in all_channels:
        channel_values = [background[channel] for background in backgrounds if channel in background]
        missing_records += len(backgrounds) - len(channel_values)
        if not channel_values:
            continue
        averaged[channel] = np.mean(np.stack(channel_values, axis=0), axis=0).astype(np.complex128)
        channel_file_counts[channel] = len(channel_values)
    info: dict[str, object] = {
        "background_file_count": int(len(backgrounds)),
        "averaged_channel_count": int(len(averaged)),
        "missing_channel_file_records": int(missing_records),
        "min_files_per_channel": int(min(channel_file_counts.values(), default=0)),
        "max_files_per_channel": int(max(channel_file_counts.values(), default=0)),
    }
    return averaged, info


def reciprocal_pair_error(
    spectra: dict[tuple[int, int], np.ndarray],
    a: int,
    b: int,
) -> float | None:
    """计算一对正反向通道的相对 RMS 差异。"""

    forward = spectra.get((a, b))
    backward = spectra.get((b, a))
    if forward is None or backward is None:
        return None
    forward_rms = float(np.sqrt(np.mean(np.abs(forward) ** 2)))
    backward_rms = float(np.sqrt(np.mean(np.abs(backward) ** 2)))
    denom = forward_rms + backward_rms
    if denom <= 1e-18:
        return None
    diff_rms = float(np.sqrt(np.mean(np.abs(forward - backward) ** 2)))
    return 2.0 * diff_rms / denom


def reduce_channels_by_reciprocity(
    reference: dict[tuple[int, int], np.ndarray],
    measured: dict[tuple[int, int], np.ndarray],
    antenna_count: int,
    threshold: float,
) -> tuple[
    dict[tuple[int, int], np.ndarray],
    dict[tuple[int, int], np.ndarray],
    dict[tuple[int, int], dict[str, object]],
    dict[str, object],
]:
    """按互易性误差决定每个天线对是否合并正反向通道。

    当 `(tx, rx)` 与 `(rx, tx)` 的相对误差不超过阈值时，把二者平均为一个无向通道；
    否则保留两个有向通道。阈值判断同时参考测量谱和背景参考谱，避免把硬件方向性
    明显不同的通道提前平均掉。
    """

    reduced_reference: dict[tuple[int, int], np.ndarray] = {}
    reduced_measured: dict[tuple[int, int], np.ndarray] = {}
    channel_policy: dict[tuple[int, int], dict[str, object]] = {}
    pair_records: list[dict[str, object]] = []
    merged_pairs = 0
    directed_pairs = 0
    incomplete_pairs = 0
    measured_errors: list[float] = []
    reference_errors: list[float] = []

    for a in range(antenna_count):
        for b in range(a + 1, antenna_count):
            pair_key = (a, b)
            common_directions = [
                channel
                for channel in ((a, b), (b, a))
                if channel in measured and channel in reference
            ]
            if not common_directions:
                incomplete_pairs += 1
                continue

            measured_error = reciprocal_pair_error(measured, a, b)
            reference_error = reciprocal_pair_error(reference, a, b)
            if measured_error is not None:
                measured_errors.append(measured_error)
            if reference_error is not None:
                reference_errors.append(reference_error)
            available_errors = [
                value for value in (measured_error, reference_error) if value is not None
            ]
            decision_error = max(available_errors) if available_errors else None
            should_merge = (
                len(common_directions) == 2
                and decision_error is not None
                and decision_error <= threshold
            )

            if should_merge:
                merged_pairs += 1
                merged_channel = canonical_channel(a, b)
                reduced_measured[merged_channel] = np.mean(
                    np.stack([measured[(a, b)], measured[(b, a)]], axis=0),
                    axis=0,
                )
                reduced_reference[merged_channel] = np.mean(
                    np.stack([reference[(a, b)], reference[(b, a)]], axis=0),
                    axis=0,
                )
                analysis_channels = [merged_channel]
                mode = "merged"
            else:
                directed_pairs += 1
                analysis_channels = []
                for channel in common_directions:
                    reduced_measured[channel] = measured[channel]
                    reduced_reference[channel] = reference[channel]
                    analysis_channels.append(channel)
                mode = "directed"

            channel_policy[pair_key] = {
                "mode": mode,
                "channels": tuple(analysis_channels),
                "measured_reciprocity_error": measured_error,
                "reference_reciprocity_error": reference_error,
                "decision_error": decision_error,
            }
            pair_records.append(
                {
                    "pair_1based": [a + 1, b + 1],
                    "mode": mode,
                    "channels_1based": [[tx + 1, rx + 1] for tx, rx in analysis_channels],
                    "measured_reciprocity_error": measured_error,
                    "reference_reciprocity_error": reference_error,
                    "decision_error": decision_error,
                }
            )

    if not reduced_measured:
        raise ValueError("互易性筛选后没有可用于成像的真实数据通道")

    info: dict[str, object] = {
        "threshold": float(threshold),
        "merged_pair_count": int(merged_pairs),
        "directed_pair_count": int(directed_pairs),
        "incomplete_pair_count": int(incomplete_pairs),
        "analysis_channel_count": int(len(reduced_measured)),
        "measured_reciprocity_error_mean": float(np.mean(measured_errors)) if measured_errors else None,
        "measured_reciprocity_error_max": float(np.max(measured_errors)) if measured_errors else None,
        "reference_reciprocity_error_mean": float(np.mean(reference_errors)) if reference_errors else None,
        "reference_reciprocity_error_max": float(np.max(reference_errors)) if reference_errors else None,
        "pair_records": pair_records[:120],
    }
    return reduced_reference, reduced_measured, channel_policy, info


def expand_channels_for_policy(
    base_channel: tuple[int, int],
    channel_policy: dict[tuple[int, int], dict[str, object]],
) -> tuple[tuple[int, int], ...]:
    """把一个无向基础通道展开为合并通道或有向通道。"""

    pair_key = canonical_channel(*base_channel)
    policy = channel_policy.get(pair_key)
    if policy is None:
        return ()
    return tuple(policy["channels"])  # type: ignore[arg-type]


def mirrored_policy_channel(
    channel: tuple[int, int],
    mapping: dict[int, int],
    channel_policy: dict[tuple[int, int], dict[str, object]],
) -> tuple[int, int] | None:
    """按照同一通道策略寻找有向通道的镜像通道。"""

    mirrored = (mapping[channel[0]], mapping[channel[1]])
    pair_key = canonical_channel(*mirrored)
    policy = channel_policy.get(pair_key)
    if policy is None:
        return None
    policy_channels = tuple(policy["channels"])  # type: ignore[arg-type]
    if policy["mode"] == "merged":
        candidate = canonical_channel(*mirrored)
        return candidate if candidate in policy_channels else None
    if mirrored in policy_channels:
        return mirrored
    reverse = (mirrored[1], mirrored[0])
    return reverse if reverse in policy_channels else None


def orient_fields_for_channel_policy(
    fields: list[FieldCandidate],
    mapping: dict[int, int],
    channel_policy: dict[tuple[int, int], dict[str, object]],
) -> list[FieldCandidate]:
    """将基础镜像统计场转换为当前真实通道策略可用的通道集合。"""

    oriented: list[FieldCandidate] = []
    for field in clone_fields(fields):
        paired_channels: list[tuple[tuple[int, int], tuple[int, int]]] = []
        seen_pairs: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        for base_channel in field.side_channels:
            for side_channel in expand_channels_for_policy(base_channel, channel_policy):
                mirror_channel = mirrored_policy_channel(side_channel, mapping, channel_policy)
                if mirror_channel is None:
                    continue
                pair = (side_channel, mirror_channel)
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                paired_channels.append(pair)
        if len(paired_channels) < 2:
            continue
        field.side_channels = tuple(pair[0] for pair in paired_channels)
        field.mirror_channels = tuple(pair[1] for pair in paired_channels)
        oriented.append(field)
    return oriented


def calibrate_reference_to_measured(
    reference: dict[tuple[int, int], np.ndarray],
    measured: dict[tuple[int, int], np.ndarray],
) -> tuple[dict[tuple[int, int], np.ndarray], dict[tuple[int, int], np.ndarray], dict[str, int]]:
    """把背景参考谱按通道复比例校准到真实测量谱尺度。"""

    calibrated_reference: dict[tuple[int, int], np.ndarray] = {}
    completed_measured: dict[tuple[int, int], np.ndarray] = {}
    missing_measured = 0
    for channel, ref in reference.items():
        meas = measured.get(channel)
        if meas is None:
            calibrated_reference[channel] = ref
            completed_measured[channel] = ref.copy()
            missing_measured += 1
            continue
        denom = np.vdot(ref, ref)
        if abs(denom) <= 1e-18:
            alpha = 1.0 + 0.0j
        else:
            alpha = np.vdot(ref, meas) / denom
        calibrated_reference[channel] = alpha * ref
        completed_measured[channel] = meas
    return calibrated_reference, completed_measured, {"filled_missing_channels": missing_measured}


def stable_key_int(key: str) -> int:
    """把场景 key 转成稳定整数，用于派生可重复随机种子。"""

    total = 0
    for char in key:
        total = (total * 131 + ord(char)) % 1_000_003
    return total


def spectra_to_time(
    spectra: dict[tuple[int, int], np.ndarray],
) -> dict[tuple[int, int], np.ndarray]:
    """将频域 S 参数转换成归一化时域信号。

    论文在时域信号上计算 dCorr，因此这里先加 Hann 窗再 IFFT，
    并对每条通道去均值、除标准差，避免幅值量级差异支配相关性。
    """

    window = np.hanning(next(iter(spectra.values())).size)
    time_signals: dict[tuple[int, int], np.ndarray] = {}
    for ch, spec in spectra.items():
        trace = np.fft.ifft(spec * window).real
        trace = trace - trace.mean()
        scale = trace.std()
        if scale > 0:
            trace = trace / scale
        time_signals[ch] = trace.astype(np.float64)
    return time_signals


def channel_matrix(
    signals: dict[tuple[int, int], np.ndarray],
    channels: tuple[tuple[int, int], ...],
) -> np.ndarray:
    """把多个通道的时域信号拼成 dCorr 所需的多变量样本矩阵。"""

    return np.column_stack([signals[channel] for channel in channels])


def distance_correlation(x: np.ndarray, y: np.ndarray) -> float:
    """计算多变量距离相关系数 dCorr。

    dCorr 越接近 1，表示两个多变量信号集合越相似；异常侧与其镜像侧或参考侧
    的 dCorr 会下降，因此 EVSLA 使用 `1 - dCorr` 作为异常不相似度。
    """

    x2 = np.asarray(x, dtype=float)
    y2 = np.asarray(y, dtype=float)
    if x2.ndim == 1:
        x2 = x2[:, None]
    if y2.ndim == 1:
        y2 = y2[:, None]
    if x2.shape[0] != y2.shape[0]:
        raise ValueError("distance correlation inputs must have equal sample counts")
    if np.allclose(x2.std(axis=0), 0) or np.allclose(y2.std(axis=0), 0):
        return 0.0
    a = squareform(pdist(x2, metric="euclidean"))
    b = squareform(pdist(y2, metric="euclidean"))
    a_centered = a - a.mean(axis=0)[None, :] - a.mean(axis=1)[:, None] + a.mean()
    b_centered = b - b.mean(axis=0)[None, :] - b.mean(axis=1)[:, None] + b.mean()
    dcov2 = float(np.mean(a_centered * b_centered))
    dvarx = float(np.mean(a_centered * a_centered))
    dvary = float(np.mean(b_centered * b_centered))
    denom = math.sqrt(max(dvarx * dvary, 0.0))
    if denom <= 1e-15:
        return 0.0
    r2 = max(dcov2 / denom, 0.0)
    return float(math.sqrt(min(r2, 1.0)))


def score_fields(
    fields: list[FieldCandidate],
    reference_time: dict[tuple[int, int], np.ndarray],
    measured_time: dict[tuple[int, int], np.ndarray],
) -> list[FieldCandidate]:
    """按 EVSLA 逻辑给每个镜像统计场打分。

    评分由两部分组成：
    - 左右镜像场的 dCorr 下降：反映对称性被异常破坏。
    - 与健康参考场的 dCorr 下降：帮助判断异常位于哪一侧。

    这样可以保留论文的无监督镜像比较思想，同时在 16 天线非完美镜像阵列下
    用参考残差抑制纯几何误差。
    """

    for field in fields:
        left_measured = channel_matrix(measured_time, field.side_channels)
        right_measured = channel_matrix(measured_time, field.mirror_channels)
        left_reference = channel_matrix(reference_time, field.side_channels)
        right_reference = channel_matrix(reference_time, field.mirror_channels)
        field.dcor_left_right = distance_correlation(left_measured, right_measured)
        field.dcor_negative_reference = distance_correlation(left_measured, left_reference)
        field.dcor_positive_reference = distance_correlation(right_measured, right_reference)
        side_scores = channel_residual_energy(left_measured, left_reference)
        mirror_scores = channel_residual_energy(right_measured, right_reference)
        field.side_channel_scores = tuple(float(value) for value in side_scores)
        field.mirror_channel_scores = tuple(float(value) for value in mirror_scores)
        field.residual_negative = float(np.mean(side_scores))
        field.residual_positive = float(np.mean(mirror_scores))
        # 与参考场差异更大的一侧被视为异常侧。
        if field.dcor_negative_reference <= field.dcor_positive_reference:
            field.chosen_side = "negative"
            side_reference_score = field.dcor_negative_reference
        else:
            field.chosen_side = "positive"
            side_reference_score = field.dcor_positive_reference
        pair_dissimilarity = max(1.0 - field.dcor_left_right, 0.0)
        side_dissimilarity = max(1.0 - side_reference_score, 0.0)
        field.anomaly_score = 0.70 * pair_dissimilarity + 0.30 * side_dissimilarity
    # 归一化后排序，便于不同场景之间展示 top 统计场。
    max_score = max((field.anomaly_score for field in fields), default=0.0)
    if max_score > 0:
        for field in fields:
            field.anomaly_score /= max_score
    ranked = sorted(fields, key=lambda item: item.anomaly_score, reverse=True)
    for rank, field in enumerate(ranked, start=1):
        field.rank = rank
    return ranked


def residual_energy(measured: np.ndarray, reference: np.ndarray) -> float:
    """计算单个信号矩阵的平均残差能量。"""

    residual = measured - reference
    return float(np.mean(np.abs(residual) ** 2))


def channel_residual_energy(measured: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """逐通道计算测量场相对参考场的残差能量。"""

    residual = measured - reference
    return np.mean(np.abs(residual) ** 2, axis=0)


def polygon_mask(points_local: np.ndarray, polygon_local: np.ndarray) -> np.ndarray:
    """判断局部网格点是否落在统计场多边形内部。"""

    return MplPath(polygon_local).contains_points(points_local, radius=1e-12)


def select_reconstruction_fields(ranked_fields: list[FieldCandidate], config: ExperimentConfig) -> list[FieldCandidate]:
    """按固定 top 或鲁棒阈值选择参与重建的异常统计场。"""

    if not ranked_fields:
        return []
    if not config.adaptive_top_fields:
        return ranked_fields[: min(config.top_fields, len(ranked_fields))]

    scores = np.asarray([field.anomaly_score for field in ranked_fields], dtype=float)
    median = float(np.median(scores))
    mad = float(np.median(np.abs(scores - median)))
    if mad <= 1e-12:
        threshold = float(np.percentile(scores, 85))
    else:
        threshold = median + config.field_score_mad_multiplier * 1.4826 * mad
    threshold = max(threshold, float(np.percentile(scores, 75)))
    selected = [field for field in ranked_fields if field.anomaly_score >= threshold]
    if len(selected) < 3:
        selected = ranked_fields[: min(3, len(ranked_fields))]
    return selected[: min(config.max_adaptive_top_fields, len(selected))]


def relative_channel_residual_scores(
    reference_spectrum: dict[tuple[int, int], np.ndarray],
    measured_spectrum: dict[tuple[int, int], np.ndarray],
) -> dict[tuple[int, int], float]:
    """计算按背景幅度归一化的通道残差能量。"""

    reference_powers = [
        float(np.mean(np.abs(reference) ** 2))
        for reference in reference_spectrum.values()
        if reference.size > 0
    ]
    eps = max(float(np.median(reference_powers)) * 1e-3, 1e-18) if reference_powers else 1e-18
    scores: dict[tuple[int, int], float] = {}
    for channel, measured in measured_spectrum.items():
        reference = reference_spectrum.get(channel)
        if reference is None:
            continue
        residual = measured - reference
        scores[channel] = float(np.mean(np.abs(residual) ** 2 / (np.abs(reference) ** 2 + eps)))
    return scores


def filter_channel_scores_by_mad(
    scores: dict[tuple[int, int], float],
    mad_multiplier: float,
) -> tuple[dict[tuple[int, int], float], dict[str, object]]:
    """用 MAD 保留残差明显的通道，同时剔除极端坏通道。"""

    if not scores:
        return scores, {"enabled": False, "kept_channel_count": 0, "input_channel_count": 0}
    values = np.asarray(list(scores.values()), dtype=float)
    if mad_multiplier <= 0 or values.size < 8:
        return scores, {
            "enabled": False,
            "kept_channel_count": int(values.size),
            "input_channel_count": int(values.size),
        }
    median = float(np.median(values))
    mad = float(np.median(np.abs(values - median)))
    scale = 1.4826 * mad
    lower = median + mad_multiplier * scale if scale > 1e-18 else float(np.percentile(values, 75))
    upper = float(np.percentile(values, 99.0))
    kept = {
        channel: score
        for channel, score in scores.items()
        if score >= lower and score <= upper
    }
    if len(kept) < max(6, int(0.05 * len(scores))):
        cutoff = float(np.percentile(values, 90.0))
        kept = {channel: score for channel, score in scores.items() if score >= cutoff}
    return kept, {
        "enabled": True,
        "input_channel_count": int(len(scores)),
        "kept_channel_count": int(len(kept)),
        "median": median,
        "mad": mad,
        "lower_threshold": float(lower),
        "upper_threshold": float(upper),
    }


def normalize_channel_scores(scores: dict[tuple[int, int], float]) -> dict[tuple[int, int], float]:
    """把通道分数归一化到 0-1。"""

    max_score = max(scores.values(), default=0.0)
    if max_score <= 0:
        return scores
    return {channel: score / max_score for channel, score in scores.items()}


def display_response_image(image: np.ndarray, head_mask: np.ndarray, config: ExperimentConfig) -> np.ndarray:
    """把重建响应转换为连续显示图。

    真实数据中正常伪峰和异常响应可能分布在多个区域，默认不删除连通域，只做
    归一化、可选低值地板和幂次增强。这样可以保留大部分成像信息，避免把整张
    图剪成少数亮点和大片黑区。
    """

    if not np.any(np.isfinite(image) & head_mask) or np.nanmax(image) <= 0:
        return image
    normalized = image / np.nanmax(image)
    valid = np.isfinite(normalized) & head_mask
    shaped = np.zeros_like(normalized, dtype=float)
    shaped[valid] = normalized[valid]

    if config.display_floor_percentile > 0:
        percentile = min(max(config.display_floor_percentile, 0.0), 99.5)
        floor = float(np.nanpercentile(shaped[valid], percentile))
        if floor < 1.0:
            shaped = np.clip((shaped - floor) / max(1.0 - floor, 1e-12), 0.0, 1.0)
        else:
            shaped = np.where(shaped >= floor, shaped, 0.0)

    if config.display_power > 0:
        shaped = np.clip(shaped, 0.0, 1.0)
        shaped = shaped**config.display_power

    display = np.full_like(image, np.nan, dtype=float)
    display[head_mask] = shaped[head_mask]
    return display


def apply_compact_focus(
    image: np.ndarray,
    axis_values: np.ndarray,
    side_values: np.ndarray,
    head_mask: np.ndarray,
    config: ExperimentConfig,
) -> np.ndarray:
    """用紧凑异常先验把条带响应压缩成局部量斑。

    EVSLA 统计场和通道路径会先给出异常侧的证据分布；该分布常沿双站通道
    形成条带。论文仿真目标是局部出血/缺血区域，因此这里从高响应像素自动估计
    一个鲁棒中心，再用温和高斯包络压低远离该中心的条带尾部。包络下限保证
    其它有效区域仍保留弱响应，不会被剪成无效像素。
    """

    sigma = float(config.compact_focus_sigma_m)
    if sigma <= 0:
        return image

    valid = np.isfinite(image) & head_mask & (image > 0)
    if not np.any(valid):
        return image

    percentile = float(np.clip(config.compact_focus_percentile, 0.0, 99.5))
    floor = float(np.clip(config.compact_focus_floor, 0.0, 1.0))
    threshold = float(np.nanpercentile(image[valid], percentile))
    focus_mask = valid & (image >= threshold)
    if np.count_nonzero(focus_mask) < 3:
        return image

    aa, bb = np.meshgrid(axis_values, side_values, indexing="xy")
    weights = np.where(focus_mask, image, 0.0)
    total_weight = float(np.sum(weights))
    if total_weight <= 0:
        return image

    center_a = float(np.sum(weights * aa) / total_weight)
    center_b = float(np.sum(weights * bb) / total_weight)
    envelope = np.exp(-(((aa - center_a) ** 2 + (bb - center_b) ** 2) / (2.0 * sigma**2)))
    focused = image * (floor + (1.0 - floor) * envelope)
    focused[~head_mask] = np.nan
    return focused


def reconstruct_image(
    ranked_fields: list[FieldCandidate],
    antennas_local: np.ndarray,
    axis_values: np.ndarray,
    side_values: np.ndarray,
    head_mask: np.ndarray,
    points_local: np.ndarray,
    config: ExperimentConfig,
    frequencies: np.ndarray,
    reference_spectrum: dict[tuple[int, int], np.ndarray],
    measured_spectrum: dict[tuple[int, int], np.ndarray],
    phantom: PhantomConfig,
) -> tuple[np.ndarray, np.ndarray, list[FieldCandidate]]:
    """按论文 EVSLA 思路由镜像统计场生成异常图像。

    EVSLA 的主成像量来自左右镜像统计场的 dCorr 不相似度，而不是点目标相位
    反投影。统计场本身是区域级判断；如果把整块多边形等权点亮，会在 16 天线
    几何中形成过宽的三角/四边形亮带。这里仍以统计场分数为主，但用场内通道
    残差和双站连线灵敏度把该区域级分数分配到更可能解释异常的像素。
    """

    selected = select_reconstruction_fields(ranked_fields, config)
    field_scores = np.zeros(points_local.shape[0], dtype=float)
    support_floor = float(np.clip(config.support_prior_weight, 0.0, 1.0))
    path_width = max(float(config.field_path_width_m), 0.0)
    for field in selected:
        # 只把被判定为异常的一侧镜像区域写入图像。
        polygon = (
            field.negative_polygon_local
            if field.chosen_side == "negative"
            else field.positive_polygon_local
        )
        mask = polygon_mask(points_local, polygon)
        if np.any(mask):
            if field.chosen_side == "negative":
                channels = field.side_channels
                channel_scores = field.side_channel_scores
            else:
                channels = field.mirror_channels
                channel_scores = field.mirror_channel_scores

            if path_width > 0:
                local_weight = channel_path_weight(
                    points_local,
                    channels,
                    channel_scores,
                    antennas_local,
                    width_m=path_width,
                )
                max_weight = float(np.max(local_weight, initial=0.0))
                if max_weight > 0:
                    local_weight = local_weight / max_weight
                else:
                    local_weight = np.ones(points_local.shape[0], dtype=float)
            else:
                local_weight = np.ones(points_local.shape[0], dtype=float)

            # 色条标注为 squared dissimilarity，因此先对已归一化不相似度平方；
            # support_floor 保留区域级统计场底色，避免真实数据被路径权重过度压黑。
            field_weight = support_floor + (1.0 - support_floor) * local_weight
            field_scores[mask] += max(float(field.anomaly_score), 0.0) ** 2 * field_weight[mask]

    # 按论文设置做 5 像素移动平均；掩膜外保持 NaN，方便绘图透明显示。
    image = np.full(head_mask.shape, np.nan, dtype=float)
    image[head_mask] = field_scores
    filled = np.nan_to_num(image, nan=0.0)
    smoothed = uniform_filter(filled, size=config.smoothing_pixels, mode="nearest")
    smoothed_counts = uniform_filter(head_mask.astype(float), size=config.smoothing_pixels, mode="nearest")
    smoothed = np.divide(smoothed, smoothed_counts, out=np.zeros_like(smoothed), where=smoothed_counts > 0)
    smoothed[~head_mask] = np.nan
    smoothed = apply_compact_focus(smoothed, axis_values, side_values, head_mask, config)
    display_image = display_response_image(smoothed, head_mask, config)
    return smoothed, display_image, selected


def reconstruct_point_scatter_image(
    antennas_local: np.ndarray,
    axis_values: np.ndarray,
    side_values: np.ndarray,
    head_mask: np.ndarray,
    points_local: np.ndarray,
    config: ExperimentConfig,
    frequencies: np.ndarray,
    reference_spectrum: dict[tuple[int, int], np.ndarray],
    measured_spectrum: dict[tuple[int, int], np.ndarray],
    phantom: PhantomConfig,
) -> tuple[np.ndarray, np.ndarray, dict[str, object]]:
    """用自由空间点散射模型直接反投影真实数据残差。

    该模式面向自由空间/空气背景中的单点合成数据。它不叠加 EVSLA 统计场支持域，
    也不使用“靠近双站连线更敏感”的经验权重，而是只检查每个候选点的
    `tx -> 点 -> rx` 双程相位能否解释背景差分残差。
    """

    point_scores = np.zeros(points_local.shape[0], dtype=float)
    total_channel_weight = 0.0
    channel_scores = relative_channel_residual_scores(reference_spectrum, measured_spectrum)
    channel_scores, channel_filter_info = filter_channel_scores_by_mad(
        channel_scores,
        config.channel_score_mad_multiplier,
    )
    channel_scores = normalize_channel_scores(channel_scores)

    for channel, channel_score in channel_scores.items():
        if channel_score <= 1e-9:
            continue
        residual = measured_spectrum[channel] - reference_spectrum[channel]
        response = matched_channel_response(
            points_local,
            channel,
            antennas_local,
            frequencies,
            residual,
            phantom,
            line_width_m=None,
        )
        point_scores += channel_score * response
        total_channel_weight += channel_score
    if total_channel_weight > 0:
        point_scores /= total_channel_weight

    response = np.divide(
        point_scores,
        np.max(point_scores) if np.max(point_scores, initial=0.0) > 0 else 1.0,
        out=np.zeros_like(point_scores),
        where=True,
    )
    point_image = response**config.point_backprojection_power

    image = np.full(head_mask.shape, np.nan, dtype=float)
    image[head_mask] = point_image
    smooth_size = max(1, int(config.smoothing_pixels))
    if smooth_size > 1:
        filled = np.nan_to_num(image, nan=0.0)
        smoothed = uniform_filter(filled, size=smooth_size, mode="nearest")
        smoothed_counts = uniform_filter(head_mask.astype(float), size=smooth_size, mode="nearest")
        smoothed = np.divide(smoothed, smoothed_counts, out=np.zeros_like(smoothed), where=smoothed_counts > 0)
        smoothed[~head_mask] = np.nan
    else:
        smoothed = image
    display_image = display_response_image(smoothed, head_mask, config)
    info = {
        "model": "free_space_point_scatter",
        "line_sensitivity": False,
        "support_fields": False,
        "channel_count": int(len(measured_spectrum)),
        "used_channel_count": int(len(channel_scores)),
        "channel_filter": channel_filter_info,
        "background_relative_permittivity": float(phantom.healthy_brain_relative_permittivity),
        "propagation_speed_m_s": float(C0 / math.sqrt(max(phantom.healthy_brain_relative_permittivity, 1e-12))),
        "smoothing_pixels": int(smooth_size),
    }
    return smoothed, display_image, info


def normalize_scores(scores: tuple[float, ...]) -> np.ndarray:
    """把一组通道残差权重归一化到 0-1。"""

    values = np.asarray(scores, dtype=float)
    if values.size == 0 or np.max(values, initial=0.0) <= 0:
        return np.ones(values.size, dtype=float)
    return values / np.max(values)


def matched_channel_response(
    points_local: np.ndarray,
    channel: tuple[int, int],
    antennas_local: np.ndarray,
    frequencies: np.ndarray,
    residual_spectrum: np.ndarray,
    phantom: PhantomConfig,
    line_width_m: float | None = 0.018,
) -> np.ndarray:
    """计算单条双站通道对每个网格点的匹配响应。

    对某个候选点，发射天线到该点再到接收天线的距离决定相位延迟。
    如果这个相位模型能与实际残差谱对齐，该点响应会增大。`line_width_m`
    不为空时启用线段灵敏度约束，用于表达双站通道对传播路径附近区域更敏感；
    点目标自由空间模式会关闭该约束，避免把响应压成环状或弧状伪影。
    """

    tx = antennas_local[channel[0]]
    rx = antennas_local[channel[1]]
    distances = np.linalg.norm(points_local - tx[None, :], axis=1) + np.linalg.norm(
        points_local - rx[None, :], axis=1
    )
    speed = C0 / np.sqrt(phantom.blood_relative_permittivity)
    tau = distances / speed
    residual = np.asarray(residual_spectrum, dtype=np.complex64)
    residual_norm = float(np.linalg.norm(residual))
    if residual_norm <= 1e-18:
        return np.zeros(points_local.shape[0], dtype=float)
    block_size = 512
    out = np.zeros(points_local.shape[0], dtype=float)
    freqs = frequencies.astype(np.float32)
    for start in range(0, points_local.shape[0], block_size):
        stop = min(points_local.shape[0], start + block_size)
        phase = np.exp(2j * np.pi * freqs[:, None] * tau[None, start:stop]).astype(np.complex64)
        out[start:stop] = np.abs(np.sum(residual[:, None] * phase, axis=0))
    out /= residual_norm * np.sqrt(frequencies.size)
    if line_width_m is not None and line_width_m > 0:
        line_distances, line_taper = point_segment_distances_and_taper(points_local, tx, rx)
        # 离通道连线过远或靠近端点的点灵敏度较低，减少弧形伪影。
        line_sensitivity = np.exp(-((line_distances / line_width_m) ** 2)) * line_taper
        out *= line_sensitivity
    return out


def channel_path_weight(
    points_local: np.ndarray,
    channels: tuple[tuple[int, int], ...],
    channel_scores: tuple[float, ...],
    antennas_local: np.ndarray,
    width_m: float = 0.020,
) -> np.ndarray:
    """按通道几何路径生成空间权重。

    EVSLA 主重建用它做统计场内部的空间分配；它只使用通道几何和通道残差权重，
    不执行 `tx -> point -> rx` 相位匹配，因此不同于点目标反投影。
    """

    if points_local.size == 0:
        return np.array([], dtype=float)
    weights = np.zeros(points_local.shape[0], dtype=float)
    scores = np.asarray(channel_scores, dtype=float)
    if scores.size != len(channels) or np.max(scores, initial=0.0) <= 0:
        scores = np.ones(len(channels), dtype=float)
    else:
        scores = scores / np.max(scores)
    score_sum = float(np.sum(scores))
    for channel, score in zip(channels, scores):
        a = antennas_local[channel[0]]
        b = antennas_local[channel[1]]
        distances, taper = point_segment_distances_and_taper(points_local, a, b)
        sensitivity = np.exp(-((distances / width_m) ** 2)) * taper
        weights += float(score) * sensitivity
    mean_weight = weights / max(score_sum, 1e-12)
    return mean_weight**1.8


def point_segment_distances(points: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """批量计算网格点到线段的最短距离。"""

    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom <= 0:
        return np.linalg.norm(points - a, axis=1)
    t = np.clip(((points - a) @ ab) / denom, 0.0, 1.0)
    closest = a[None, :] + t[:, None] * ab[None, :]
    return np.linalg.norm(points - closest, axis=1)


def point_segment_distances_and_taper(
    points: np.ndarray, a: np.ndarray, b: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """批量计算点到线段距离，并给出端点衰减系数。"""

    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom <= 0:
        return np.linalg.norm(points - a, axis=1), np.zeros(points.shape[0], dtype=float)
    t = np.clip(((points - a) @ ab) / denom, 0.0, 1.0)
    closest = a[None, :] + t[:, None] * ab[None, :]
    distances = np.linalg.norm(points - closest, axis=1)
    taper = np.sin(np.pi * t) ** 0.8
    return distances, taper


def target_mask(
    axis_values: np.ndarray,
    side_values: np.ndarray,
    head_mask: np.ndarray,
    scenario: Scenario | None,
) -> np.ndarray:
    """生成真实目标区域掩膜，用于保存数组和计算对照指标。"""

    if scenario is None or scenario.diameter_m <= 0:
        return np.zeros(head_mask.shape, dtype=bool)
    aa, bb = np.meshgrid(axis_values, side_values, indexing="xy")
    center = np.asarray(scenario.local_center_m, dtype=float)
    radius = scenario.diameter_m * 0.5
    return ((aa - center[0]) ** 2 + (bb - center[1]) ** 2 <= radius**2) & head_mask


def image_metrics(
    image: np.ndarray,
    axis_values: np.ndarray,
    side_values: np.ndarray,
    head_mask: np.ndarray,
    scenario: Scenario | None,
) -> dict[str, float | list[float] | None]:
    """计算图像定位误差和亮区面积指标。

    定位中心按 70% 峰值以上的高亮区域加权平均得到；
    size_factor 为检测亮区面积与真实目标圆面积之比，用来观察亮区是否过宽。
    """

    valid = np.isfinite(image) & head_mask
    if not np.any(valid) or np.nanmax(image) <= 0:
        return {
            "peak_local_m": [None, None],
            "estimated_center_local_m": [None, None],
            "target_center_local_m": None,
            "localization_error_cm": None,
            "size_factor": None,
            "peak_value": 0.0,
        }
    aa, bb = np.meshgrid(axis_values, side_values, indexing="xy")
    peak_flat = int(np.nanargmax(np.where(valid, image, np.nan)))
    peak_idx = np.unravel_index(peak_flat, image.shape)
    peak = [float(aa[peak_idx]), float(bb[peak_idx])]
    threshold = 0.70 * float(np.nanmax(image))
    detected = valid & (image >= threshold)
    if not np.any(detected):
        detected = valid & (image >= np.nanpercentile(image[valid], 95))
    weights = np.where(detected, image, 0.0)
    total_weight = float(np.sum(weights))
    if total_weight <= 0:
        center = peak
    else:
        center = [
            float(np.sum(weights * aa) / total_weight),
            float(np.sum(weights * bb) / total_weight),
        ]
    result: dict[str, float | list[float] | None] = {
        "peak_local_m": peak,
        "estimated_center_local_m": center,
        "target_center_local_m": None,
        "localization_error_cm": None,
        "size_factor": None,
        "peak_value": float(np.nanmax(image)),
    }
    if scenario is not None and scenario.diameter_m > 0:
        target_center = np.asarray(scenario.local_center_m, dtype=float)
        localization_error = float(np.linalg.norm(np.asarray(center) - target_center) * 100.0)
        pixel_area = abs(float(axis_values[1] - axis_values[0]) * float(side_values[1] - side_values[0]))
        detected_area = float(np.sum(detected) * pixel_area)
        true_area = math.pi * (scenario.diameter_m * 0.5) ** 2
        result.update(
            {
                "target_center_local_m": [float(target_center[0]), float(target_center[1])],
                "localization_error_cm": localization_error,
                "size_factor": detected_area / true_area if true_area > 0 else None,
            }
        )
    return result


def render_scenario_png(
    output_path: Path,
    image: np.ndarray,
    axis_values: np.ndarray,
    side_values: np.ndarray,
    antennas_local: np.ndarray,
    scenario: Scenario,
    selected_fields: list[FieldCandidate],
    phantom: PhantomConfig,
    display_config: ExperimentConfig | None = None,
    show_target: bool = True,
    colorbar_label: str = "normalized squared dissimilarity",
) -> None:
    """渲染单个场景的成像 PNG。

    图中绿色圆圈为真实异常目标，虚线为当前对称轴，浅蓝多边形为 top 统计场。
    """

    fig, ax = plt.subplots(figsize=(7.6, 7.0), dpi=160)
    extent = [
        axis_values[0] * 1000,
        axis_values[-1] * 1000,
        side_values[0] * 1000,
        side_values[-1] * 1000,
    ]
    cmap = display_colormap(display_config or ExperimentConfig())
    im = ax.imshow(image, extent=extent, origin="lower", cmap=cmap, vmin=0, vmax=1)
    theta = np.linspace(0, 2 * np.pi, 361)
    ax.plot(
        phantom.head_axis_radius_m * 1000 * np.cos(theta),
        phantom.head_half_width_m * 1000 * np.sin(theta),
        color="#d9e3dc",
        lw=2.4,
        alpha=0.28,
    )
    ax.plot(
        antennas_local[:, 0] * 1000,
        antennas_local[:, 1] * 1000,
        "o",
        ms=5,
        color="#0b1c1f",
        markerfacecolor="#e8f5ee",
        markeredgewidth=1.0,
    )
    for idx, point in enumerate(antennas_local, start=1):
        ax.text(
            point[0] * 1000,
            point[1] * 1000,
            str(idx),
            fontsize=6.5,
            ha="center",
            va="center",
            clip_on=True,
        )
    ax.axhline(0, color="#76c6c0", lw=1.3, ls=(0, (5, 3)), alpha=0.9)
    if show_target and scenario.diameter_m > 0:
        target = plt.Circle(
            (scenario.local_center_m[0] * 1000, scenario.local_center_m[1] * 1000),
            scenario.diameter_m * 500,
            edgecolor="#aef05b",
            facecolor="none",
            lw=1.7,
            alpha=0.95,
        )
        ax.add_patch(target)
    for field in selected_fields[:5]:
        poly = field.negative_polygon_local if field.chosen_side == "negative" else field.positive_polygon_local
        closed = np.vstack([poly, poly[0]])
        ax.plot(closed[:, 0] * 1000, closed[:, 1] * 1000, color="#7fdbe1", lw=0.65, alpha=0.28)
    ax.set_title(scenario.label, fontsize=13, pad=9)
    ax.set_xlabel("axis coordinate / mm")
    ax.set_ylabel("left-right coordinate / mm")
    ax.set_aspect("equal")
    x_min = min(axis_values[0], float(np.min(antennas_local[:, 0])) - 0.010) * 1000
    x_max = max(axis_values[-1], float(np.max(antennas_local[:, 0])) + 0.010) * 1000
    y_min = min(side_values[0], float(np.min(antennas_local[:, 1])) - 0.010) * 1000
    y_max = max(side_values[-1], float(np.max(antennas_local[:, 1])) + 0.010) * 1000
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.grid(color="white", alpha=0.10, lw=0.6)
    cbar = fig.colorbar(im, ax=ax, fraction=0.040, pad=0.025)
    cbar.set_label(colorbar_label)
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def run_experiment(
    repo_root: Path,
    antenna_path: Path,
    output_dir: Path,
    frontend_dir: Path,
    phantom: PhantomConfig | None = None,
    config: ExperimentConfig | None = None,
    scenarios: list[Scenario] | None = None,
    result_url_prefix: str = "../results",
    write_frontend_bundle: bool = True,
    antenna_file_name: str | None = None,
    antenna_file_bytes: bytes | None = None,
) -> dict:
    """执行完整 EVSLA 仿真实验并导出结果。

    主流程为：读取天线 -> 建立当前对称轴局部坐标 -> 生成统计场 -> 遍历场景合成信号 ->
    dCorr 排序 -> 图像重建 -> 保存 PNG/NPZ/JSON/前端数据。
    """

    phantom = phantom or PhantomConfig()
    config = config or ExperimentConfig()

    # 所有几何计算都转换到当前对称轴局部坐标中，保证目标标注和成像网格同轴。
    antennas = load_antennas_table(
        path=antenna_path,
        file_name=antenna_file_name,
        file_bytes=antenna_file_bytes,
    )
    origin, u, n = symmetry_axis_from_antennas(antennas, config)
    original_antennas_local = to_local(antennas, origin, u, n)
    antennas_local, antenna_geometry = scale_antenna_ring(
        original_antennas_local,
        config.antenna_ring_radius_m,
    )
    phantom, phantom_geometry = resolve_phantom_geometry(
        phantom,
        float(antenna_geometry["target_radius_m"]),
    )
    antennas_scaled = to_world(antennas_local, origin, u, n)
    mapping = mirror_mapping(antennas_scaled, origin, u, n)
    scenarios = scenarios or default_scenarios()
    for scenario in scenarios:
        validate_scenario_inside_phantom(scenario, phantom)

    # 统计场只与阵列几何有关，因此在所有异常场景之间复用模板。
    fields = generate_fields(antennas_local, mapping, phantom, config)
    if not fields:
        raise RuntimeError("No EVSLA field candidates were generated")

    axis_values, side_values, head_mask, points_local = make_grid(phantom, config)
    frequencies = np.linspace(config.frequency_min_hz, config.frequency_max_hz, config.frequency_points)
    scenario_results = []

    start_all = time.perf_counter()
    for scenario in scenarios:
        start = time.perf_counter()

        # 每个场景单独生成健康参考场和含异常测量场，再按论文流程转到时域计算 dCorr。
        reference_spectrum, measured_spectrum = simulate_frequency_sparameters(
            antennas_local, frequencies, scenario, phantom, config
        )
        reference_time = spectra_to_time(reference_spectrum)
        measured_time = spectra_to_time(measured_spectrum)

        # FieldCandidate 会写入评分，因此每个场景使用一份独立拷贝。
        scenario_fields = clone_fields(fields)
        ranked = score_fields(scenario_fields, reference_time, measured_time)

        # `ev_image` 为连续归一化响应，`display_image` 为用于展示的幂次增强图。
        ev_image, display_image, selected = reconstruct_image(
            ranked,
            antennas_local,
            axis_values,
            side_values,
            head_mask,
            points_local,
            config,
            frequencies,
            reference_spectrum,
            measured_spectrum,
            phantom,
        )
        png_name = f"{scenario.key}.png"
        npz_name = f"{scenario.key}.npz"
        render_scenario_png(
            output_dir / png_name,
            display_image,
            axis_values,
            side_values,
            antennas_local,
            scenario,
            selected,
            phantom,
            display_config=config,
        )
        np.savez_compressed(
            output_dir / npz_name,
            ev_image=ev_image,
            display_image=display_image,
            axis_values=axis_values,
            side_values=side_values,
            target_mask=target_mask(axis_values, side_values, head_mask, scenario),
        )
        metrics = image_metrics(display_image, axis_values, side_values, head_mask, scenario)
        scenario_results.append(
            {
                "key": scenario.key,
                "label": scenario.label,
                "target_kind": scenario.target_kind,
                "diameter_cm": scenario.diameter_m * 100.0,
                "local_center_cm": [scenario.local_center_m[0] * 100.0, scenario.local_center_m[1] * 100.0],
                "contrast_scale": scenario.contrast_scale,
                "description": scenario.description,
                "has_target_marker": True,
                "image": f"{result_url_prefix.rstrip('/')}/{png_name}",
                "array": f"{result_url_prefix.rstrip('/')}/{npz_name}",
                "metrics": metrics,
                "top_fields": [
                    {
                        "rank": field.rank,
                        "field_id": field.field_id,
                        "chosen_side": field.chosen_side,
                        "dcor_left_right": field.dcor_left_right,
                        "dcor_to_reference": min(field.dcor_negative_reference, field.dcor_positive_reference),
                        "residual_negative": field.residual_negative,
                        "residual_positive": field.residual_positive,
                        "anomaly_score": field.anomaly_score,
                        "channels": [[int(a + 1), int(b + 1)] for a, b in field.side_channels],
                        "mirror_channels": [[int(a + 1), int(b + 1)] for a, b in field.mirror_channels],
                        "polygon_local_cm": (
                            (
                                field.negative_polygon_local
                                if field.chosen_side == "negative"
                                else field.positive_polygon_local
                            )
                            * 100.0
                        ).tolist(),
                    }
                    for field in selected
                ],
                "runtime_s": time.perf_counter() - start,
            }
        )

    metadata = {
        "paper": {
            "title": "Unsupervised Algorithm for Brain Anomalies Localization in Electromagnetic Imaging",
            "doi": "10.1109/TCI.2020.3041922",
            "source_pdf": str((repo_root / "EVSLA" / "Brankovic 等 - 2020 - Unsupervised Algorithm for Brain Anomalies Localization in Electromagnetic Imaging.pdf").resolve()),
            "paper_frequency_band_ghz": [0.5, 2.0],
            "reproduced_frequency_band_ghz": [config.frequency_min_hz / 1e9, config.frequency_max_hz / 1e9],
            "paper_frequency_points_simulation": 1001,
            "paper_pixel_size_mm": 3.0,
            "paper_smoothing_pixels": 5,
            "paper_polygon_type": "4-sided statistical fields",
        },
        "config": asdict(config),
        "phantom": asdict(phantom),
        "antenna_file": antenna_file_name or str(antenna_path.resolve()),
        "antenna_file_uploaded": antenna_file_bytes is not None,
        "antenna_coordinates_m": antennas_scaled.tolist(),
        "antenna_original_coordinates_m": antennas.tolist(),
        "antenna_coordinates_local_m": antennas_local.tolist(),
        "antenna_original_coordinates_local_m": original_antennas_local.tolist(),
        "antenna_geometry": antenna_geometry,
        "phantom_geometry": phantom_geometry,
        "symmetry_axis": {
            "axis_mode": config.axis_mode,
            "axis_antennas": list(config.axis_antennas),
            "origin_world_m": origin.tolist(),
            "axis_unit_world": u.tolist(),
            "normal_unit_world": n.tolist(),
            "mirror_map_1based": {str(k + 1): v + 1 for k, v in mapping.items()},
        },
        "field_count_generated": len(fields),
        "runtime_total_s": time.perf_counter() - start_all,
        "scenarios": scenario_results,
        "notes": [
            "The paper's CST/MIDA 3-D head file is not available in this repository, so this is a reproducible 2-D EVSLA reproduction using a MIDA-like transverse ellipse and the paper's dielectric ranges.",
            "The article's simulation sampled 1001 frequency points; this reproduction keeps 1001 points but uses the requested 2.0-5.5 GHz band.",
            "The symmetry axis is generated from the run configuration; the default is the line connecting antenna 1 and antenna 9.",
            f"The EVSLA field geometry mode is {config.field_geometry_mode}; quadrilateral mode uses fixed candidates from xiangsidu.m and mirrors them with the selected axis.",
            "The EVSLA display image maps statistical-field squared dissimilarity onto selected anomaly-side regions, distributes it inside each field with channel-path consistency, and applies a compact anomaly focus prior.",
        ],
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "evsla_summary.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    if write_frontend_bundle:
        write_frontend_data(frontend_dir / "evsla_results.js", metadata)
    return metadata


def estimate_real_data_symmetry_axis(
    repo_root: Path,
    antenna_path: Path,
    file_name: str,
    file_text: str,
    sample_points: int = 8,
    file_bytes: bytes | None = None,
    background_files: list[dict[str, object]] | None = None,
    antenna_ring_radius_m: float | None = None,
    antenna_file_name: str | None = None,
    antenna_file_bytes: bytes | None = None,
    max_results: int = 8,
) -> dict:
    """估计真实数据最可能的 EVSLA 对称轴。

    优先使用上传背景数据的镜像一致性；没有背景时使用真实测量数据的 trimmed
    镜像误差，降低异常区域本身对轴估计的干扰。
    """

    start = time.perf_counter()
    antennas = load_antennas_table(
        path=antenna_path,
        file_name=antenna_file_name,
        file_bytes=antenna_file_bytes,
    )
    frequencies, measured_raw, parse_info = parse_real_data_file(
        file_name,
        file_text=file_text,
        file_bytes=file_bytes,
        sample_points=sample_points,
        antenna_count=len(antennas),
    )

    background_files = background_files or []
    parsed_backgrounds: list[dict[tuple[int, int], np.ndarray]] = []
    background_parse_infos: list[dict[str, object]] = []
    for background_file in background_files:
        bg_name = str(background_file.get("file_name") or "background.txt")
        bg_text = str(background_file.get("file_text") or "")
        bg_bytes = background_file.get("file_bytes")
        if not isinstance(bg_bytes, bytes):
            bg_bytes = None
        if not bg_text.strip() and bg_bytes is None:
            raise ValueError(f"背景数据文件为空：{bg_name}")
        _, background_spectrum, background_parse_info = parse_real_data_file(
            bg_name,
            file_text=bg_text,
            file_bytes=bg_bytes,
            sample_points=sample_points,
            antenna_count=len(antennas),
            selected_frequencies=frequencies,
        )
        background_parse_info["file_name"] = bg_name
        background_parse_infos.append(background_parse_info)
        parsed_backgrounds.append(background_spectrum)

    spectra_list = parsed_backgrounds if parsed_backgrounds else [measured_raw]
    estimation = estimate_symmetry_axis_candidates(
        antennas,
        spectra_list,
        use_background=bool(parsed_backgrounds),
        phantom_radius_m=antenna_ring_radius_m,
        max_results=max_results,
    )
    estimation.update(
        {
            "mode": "axis_estimation",
            "paper": {
                "title": "Unsupervised Algorithm for Brain Anomalies Localization in Electromagnetic Imaging",
                "doi": "10.1109/TCI.2020.3041922",
            },
            "config": {
                "frequency_points": int(frequencies.size),
                "frequency_min_hz": float(frequencies[0]),
                "frequency_max_hz": float(frequencies[-1]),
                "antenna_ring_radius_m": antenna_ring_radius_m,
                "max_results": int(max_results),
            },
            "antenna_file": antenna_file_name or str(antenna_path.resolve()),
            "antenna_file_uploaded": antenna_file_bytes is not None,
            "antenna_coordinates_world_m": antennas.tolist(),
            "antenna_centroid_world_m": np.mean(antennas, axis=0).tolist(),
            "real_data": {
                "file_name": file_name,
                "parse_info": parse_info,
                "background_parse_infos": background_parse_infos,
                "background_file_count": len(parsed_backgrounds),
            },
            "runtime_total_s": time.perf_counter() - start,
            "notes": [
                "Axis estimation enumerates antenna-line and antenna-midpoint candidate axes.",
                "Directed channels are used as-is; reciprocal directions are not merged during axis estimation.",
                "Each candidate axis is scored by EVSLA theoretical mirror-region symmetry; higher score means a more likely symmetry axis.",
                "Background files, when uploaded, are used as non-anomalous data for region symmetry scoring.",
            ],
        }
    )
    return estimation


def run_real_data_experiment(
    repo_root: Path,
    antenna_path: Path,
    output_dir: Path,
    file_name: str,
    file_text: str,
    background_relative_permittivity: float,
    scenario: Scenario,
    result_url_prefix: str,
    sample_points: int = 8,
    file_bytes: bytes | None = None,
    background_files: list[dict[str, object]] | None = None,
    reciprocity_threshold: float = 0.15,
    reconstruction_mode: str = "evsla",
    antenna_ring_radius_m: float | None = None,
    axis_mode: str = "line",
    axis_antennas: tuple[int, int] = (1, 9),
    field_geometry_mode: str = "triangular",
    color_map: str = "magma",
    colorbar_low_color: str = "#000000",
    colorbar_mid_color: str = "#8a2fa8",
    colorbar_high_color: str = "#fff2a8",
    antenna_file_name: str | None = None,
    antenna_file_bytes: bytes | None = None,
) -> dict:
    """使用真实 `.txt` 或 `.mat` 测量数据执行 EVSLA 成像。

    实现方式为：
    1. 解析真实 `.txt` 或 `.mat` 文件得到 8 个频点的有向双站复数 S 参数。
    2. 将成像椭圆设置为圆形，半径等于天线阵列最大半径。
    3. 优先使用上传的一个或多个背景文件求平均参考；没有背景文件时才使用均匀背景模型。
    4. 按互易性误差决定每个 `(tx, rx)` 与 `(rx, tx)` 是否合并。
    5. 按重建模式输出图像：`evsla` 使用论文式统计场成像；`point`
       使用自由空间点散射反投影，适合单点合成数据。
    """

    if reconstruction_mode not in {"evsla", "point"}:
        raise ValueError("真实数据重建模式必须是 evsla 或 point")

    real_config = {
        **real_data_config_overrides(),
        "field_geometry_mode": field_geometry_mode,
    }
    config = ExperimentConfig(
        frequency_points=sample_points,
        antenna_ring_radius_m=antenna_ring_radius_m,
        axis_mode=axis_mode,
        axis_antennas=axis_antennas,
        color_map=color_map,
        colorbar_low_color=colorbar_low_color,
        colorbar_mid_color=colorbar_mid_color,
        colorbar_high_color=colorbar_high_color,
        **real_config,
    )
    antennas = load_antennas_table(
        path=antenna_path,
        file_name=antenna_file_name,
        file_bytes=antenna_file_bytes,
    )
    origin, u, n = symmetry_axis_from_antennas(antennas, config)
    original_antennas_local = to_local(antennas, origin, u, n)
    antennas_local, antenna_geometry = scale_antenna_ring(
        original_antennas_local,
        antenna_ring_radius_m,
    )
    antennas_scaled = to_world(antennas_local, origin, u, n)
    antenna_radius_m = float(np.max(np.linalg.norm(antennas_local, axis=1)))
    phantom = PhantomConfig(
        head_axis_radius_m=antenna_radius_m,
        head_half_width_m=antenna_radius_m,
        coupling_relative_permittivity=background_relative_permittivity,
        healthy_brain_relative_permittivity=background_relative_permittivity,
        blood_relative_permittivity=background_relative_permittivity,
        ischemic_relative_permittivity=background_relative_permittivity,
    )
    phantom, phantom_geometry = resolve_phantom_geometry(phantom, antenna_radius_m)
    frequencies, measured_raw, parse_info = parse_real_data_file(
        file_name,
        file_text=file_text,
        file_bytes=file_bytes,
        sample_points=sample_points,
        antenna_count=len(antennas),
    )
    config = ExperimentConfig(
        frequency_min_hz=float(frequencies[0]),
        frequency_max_hz=float(frequencies[-1]),
        frequency_points=int(frequencies.size),
        antenna_ring_radius_m=antenna_radius_m,
        axis_mode=axis_mode,
        axis_antennas=axis_antennas,
        color_map=color_map,
        colorbar_low_color=colorbar_low_color,
        colorbar_mid_color=colorbar_mid_color,
        colorbar_high_color=colorbar_high_color,
        **real_config,
    )

    mapping = mirror_mapping(antennas_scaled, origin, u, n)
    fields = generate_fields(antennas_local, mapping, phantom, config)
    if not fields:
        raise RuntimeError("No EVSLA field candidates were generated")

    axis_values, side_values, head_mask, points_local = make_grid(phantom, config)
    background_files = background_files or []
    background_parse_infos: list[dict[str, object]] = []
    if background_files:
        parsed_backgrounds: list[dict[tuple[int, int], np.ndarray]] = []
        for background_file in background_files:
            bg_name = str(background_file.get("file_name") or "background.txt")
            bg_text = str(background_file.get("file_text") or "")
            bg_bytes = background_file.get("file_bytes")
            if not isinstance(bg_bytes, bytes):
                bg_bytes = None
            if not bg_text.strip() and bg_bytes is None:
                raise ValueError(f"背景数据文件为空：{bg_name}")
            _, background_spectrum, background_parse_info = parse_real_data_file(
                bg_name,
                file_text=bg_text,
                file_bytes=bg_bytes,
                sample_points=sample_points,
                antenna_count=len(antennas),
                selected_frequencies=frequencies,
            )
            background_parse_info["file_name"] = bg_name
            background_parse_infos.append(background_parse_info)
            parsed_backgrounds.append(background_spectrum)
        reference_raw, background_average_info = average_background_spectra(parsed_backgrounds)
        reference_model = "uploaded background measurement average"
    else:
        reference_raw = simulate_background_sparameters(
            antennas_local,
            frequencies,
            phantom,
            directed=True,
        )
        background_average_info = {
            "background_file_count": 0,
            "averaged_channel_count": int(len(reference_raw)),
            "missing_channel_file_records": 0,
        }
        reference_model = "calibrated homogeneous brain-background model"

    reference_reduced, measured_reduced, channel_policy, reciprocity_info = reduce_channels_by_reciprocity(
        reference_raw,
        measured_raw,
        len(antennas),
        reciprocity_threshold,
    )
    reference_spectrum, measured_spectrum, calibration_info = calibrate_reference_to_measured(
        reference_reduced,
        measured_reduced,
    )

    start = time.perf_counter()
    reference_time = spectra_to_time(reference_spectrum)
    measured_time = spectra_to_time(measured_spectrum)
    scenario_fields = orient_fields_for_channel_policy(fields, mapping, channel_policy)
    selected: list[FieldCandidate] = []
    point_reconstruction_info: dict[str, object] | None = None
    if reconstruction_mode == "evsla":
        if not scenario_fields:
            raise RuntimeError("互易性通道策略后没有可用于 EVSLA 统计的镜像场")
        ranked = score_fields(scenario_fields, reference_time, measured_time)
        ev_image, display_image, selected = reconstruct_image(
            ranked,
            antennas_local,
            axis_values,
            side_values,
            head_mask,
            points_local,
            config,
            frequencies,
            reference_spectrum,
            measured_spectrum,
            phantom,
        )
    else:
        ev_image, display_image, point_reconstruction_info = reconstruct_point_scatter_image(
            antennas_local,
            axis_values,
            side_values,
            head_mask,
            points_local,
            config,
            frequencies,
            reference_spectrum,
            measured_spectrum,
            phantom,
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    png_name = f"{scenario.key}.png"
    npz_name = f"{scenario.key}.npz"
    render_scenario_png(
        output_dir / png_name,
        display_image,
        axis_values,
        side_values,
        antennas_local,
        scenario,
        selected,
        phantom,
        display_config=config,
        show_target=False,
        colorbar_label=(
            "normalized point-scatter response"
            if reconstruction_mode == "point"
            else "normalized squared dissimilarity"
        ),
    )
    np.savez_compressed(
        output_dir / npz_name,
        ev_image=ev_image,
        display_image=display_image,
        axis_values=axis_values,
        side_values=side_values,
        target_mask=target_mask(axis_values, side_values, head_mask, None),
    )
    metrics = image_metrics(display_image, axis_values, side_values, head_mask, None)
    runtime_s = time.perf_counter() - start
    scenario_result = {
        "key": scenario.key,
        "label": scenario.label,
        "target_kind": scenario.target_kind,
        "diameter_cm": scenario.diameter_m * 100.0,
        "local_center_cm": None,
        "contrast_scale": scenario.contrast_scale,
        "description": scenario.description,
        "has_target_marker": False,
        "reconstruction_mode": reconstruction_mode,
        "image": f"{result_url_prefix.rstrip('/')}/{png_name}",
        "array": f"{result_url_prefix.rstrip('/')}/{npz_name}",
        "metrics": metrics,
        "top_fields": [
            {
                "rank": field.rank,
                "field_id": field.field_id,
                "chosen_side": field.chosen_side,
                "dcor_left_right": field.dcor_left_right,
                "dcor_to_reference": min(field.dcor_negative_reference, field.dcor_positive_reference),
                "residual_negative": field.residual_negative,
                "residual_positive": field.residual_positive,
                "anomaly_score": field.anomaly_score,
                "channels": [[int(a + 1), int(b + 1)] for a, b in field.side_channels],
                "mirror_channels": [[int(a + 1), int(b + 1)] for a, b in field.mirror_channels],
                "polygon_local_cm": (
                    (
                        field.negative_polygon_local
                        if field.chosen_side == "negative"
                        else field.positive_polygon_local
                    )
                    * 100.0
                ).tolist(),
            }
            for field in selected
        ],
        "runtime_s": runtime_s,
    }
    metadata = {
        "mode": "real_data",
        "paper": {
            "title": "Unsupervised Algorithm for Brain Anomalies Localization in Electromagnetic Imaging",
            "doi": "10.1109/TCI.2020.3041922",
            "source_pdf": str((repo_root / "EVSLA" / "Brankovic 等 - 2020 - Unsupervised Algorithm for Brain Anomalies Localization in Electromagnetic Imaging.pdf").resolve()),
            "paper_frequency_points_simulation": 1001,
            "paper_pixel_size_mm": 3.0,
            "paper_smoothing_pixels": 5,
        },
        "config": asdict(config),
        "runtime_config": {
            "path": str(CONFIG_PATH.resolve()),
            "real_data": real_config,
        },
        "phantom": asdict(phantom),
        "real_data": {
            "file_name": file_name,
            "background_relative_permittivity": background_relative_permittivity,
            "reconstruction_mode": reconstruction_mode,
            "imaging_radius_m": antenna_radius_m,
            "antenna_ring_radius_m": antenna_radius_m,
            "reference_model": reference_model,
            "parse_info": parse_info,
            "background_parse_infos": background_parse_infos,
            "background_average_info": background_average_info,
            "reciprocity_info": reciprocity_info,
            "calibration_info": calibration_info,
            "point_reconstruction_info": point_reconstruction_info,
        },
        "antenna_file": antenna_file_name or str(antenna_path.resolve()),
        "antenna_file_uploaded": antenna_file_bytes is not None,
        "antenna_coordinates_m": antennas_scaled.tolist(),
        "antenna_original_coordinates_m": antennas.tolist(),
        "antenna_coordinates_local_m": antennas_local.tolist(),
        "antenna_original_coordinates_local_m": original_antennas_local.tolist(),
        "antenna_geometry": antenna_geometry,
        "phantom_geometry": phantom_geometry,
        "symmetry_axis": {
            "axis_mode": config.axis_mode,
            "axis_antennas": list(config.axis_antennas),
            "origin_world_m": origin.tolist(),
            "axis_unit_world": u.tolist(),
            "normal_unit_world": n.tolist(),
            "mirror_map_1based": {str(k + 1): v + 1 for k, v in mapping.items()},
        },
        "field_count_generated": len(fields),
        "field_count_after_channel_policy": len(scenario_fields),
        "runtime_total_s": runtime_s,
        "scenarios": [scenario_result],
        "notes": [
            "This run uses uploaded real .txt or .mat data as the measured multistatic S-parameters.",
            "The imaging radius is set equal to the maximum 16-antenna array radius.",
            "Columns 4 and 5 of the uploaded text are interpreted as real and imaginary parts after skipping the tx-position self slot in each transmitter block.",
            "Uploaded background files are averaged as the reference when provided; otherwise a homogeneous background reference is generated from the user-selected background relative permittivity.",
            "Directed channels are preserved unless the reciprocal pair error is below the configured threshold.",
            "The real-data reconstruction mode is either EVSLA statistical-field imaging or direct free-space point-scatter backprojection.",
            f"The EVSLA field geometry mode is {config.field_geometry_mode}; quadrilateral mode uses fixed candidates from xiangsidu.m and mirrors them with the selected axis.",
        ],
    }
    (output_dir / "evsla_summary.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return metadata


def clone_fields(fields: list[FieldCandidate]) -> list[FieldCandidate]:
    """复制统计场模板，避免不同场景的评分结果互相覆盖。"""

    clones: list[FieldCandidate] = []
    for field in fields:
        clones.append(
            FieldCandidate(
                field_id=field.field_id,
                side_indices=field.side_indices,
                mirror_indices=field.mirror_indices,
                side_channels=field.side_channels,
                mirror_channels=field.mirror_channels,
                negative_polygon_local=field.negative_polygon_local.copy(),
                positive_polygon_local=field.positive_polygon_local.copy(),
            )
        )
    return clones


def write_frontend_data(path: Path, metadata: dict) -> None:
    """把实验元数据写成静态前端可直接读取的 JavaScript 文件。"""

    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(metadata, ensure_ascii=False, indent=2)
    path.write_text(f"window.EVSLA_RESULTS = {payload};\n", encoding="utf-8")


def main() -> None:
    """命令行入口。"""

    parser = argparse.ArgumentParser(description="Run the 16-antenna EVSLA reproduction experiment.")
    parser.add_argument("--antenna", type=Path, default=Path("antenna_locations_16.xlsx"))
    parser.add_argument("--output-dir", type=Path, default=Path("EVSLA/results"))
    parser.add_argument("--frontend-dir", type=Path, default=Path("EVSLA/frontend"))
    args = parser.parse_args()
    repo_root = Path.cwd()
    metadata = run_experiment(repo_root, args.antenna, args.output_dir, args.frontend_dir)
    print(json.dumps({"scenarios": len(metadata["scenarios"]), "runtime_total_s": metadata["runtime_total_s"]}, indent=2))


if __name__ == "__main__":
    main()
