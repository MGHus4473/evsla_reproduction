"""EVSLA 16 天线脑异常定位复现实验。

本脚本将论文中的 EVSLA 思路落实为一个可重复运行的二维仿真实验：
1. 读取 16 个天线坐标，并以 1-9 号天线连线作为左右镜像对称轴。
2. 构造 MIDA 风格的二维头颅横截面、目标异常区域和频域 S 参数。
3. 将频域信号转到时域，计算镜像统计场的多变量距离相关 dCorr。
4. 结合 EVSLA 统计场支持域和频域残差匹配反投影，生成更集中的成像结果。

说明：论文原实验依赖 CST 和三维 MIDA 头模源文件，本仓库没有这些源文件。
因此这里复现的是 EVSLA 的成像流程和参数设置，而不是原 CST 全波求解器的逐点结果。
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp")

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.path import Path as MplPath
from scipy.ndimage import uniform_filter
from scipy.spatial.distance import pdist, squareform


# 真空光速，用于把介电常数转换为等效传播速度。
C0 = 299_792_458.0


@dataclass(frozen=True)
class PhantomConfig:
    """二维 MIDA 风格头颅横截面和介质参数。

    半轴尺寸按论文中的头颅尺度设置，介质参数保留论文表格中的主要对比关系：
    正常脑组织和耦合介质接近，出血区域介电常数更高，缺血区域介电常数更低。
    """

    # 椭圆头颅横截面：axis 方向半长轴 10 cm，left-right 方向半宽 8 cm。
    head_axis_radius_m: float = 0.100
    head_half_width_m: float = 0.080

    # 组织层厚度目前用于记录仿真设置；二维前向模型主要使用整体有效介质。
    skin_thickness_m: float = 0.004
    skull_thickness_m: float = 0.007
    csf_thickness_m: float = 0.003

    # 论文耦合介质参数：相对介电常数 45，电导率 0.1 S/m。
    coupling_relative_permittivity: float = 45.0
    coupling_conductivity_s_m: float = 0.1

    # 简化前向模型使用的脑组织和异常组织介电常数。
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

    # 显示图的幂次压缩参数，用来抑制弱背景并突出定位峰值。
    display_power: float = 1.8
    random_seed: int = 20260630

    # 当前修正后的真实对称轴：1 号天线到 9 号天线连线。
    axis_antennas: tuple[int, int] = (1, 9)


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

    negative/positive 表示以 1-9 对称轴分割后的两侧局部坐标区域。
    统计场可以由半侧 4 个天线形成，也可以由 1/9 号轴上天线和一侧相邻天线对
    形成轴锚定三角场；二者都会通过镜像映射得到另一侧对应天线和通道。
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
    并补充一个 3.5 cm 缺血目标。目标中心使用 1-9 轴局部坐标，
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


def load_antennas(path: Path) -> np.ndarray:
    """读取 16 天线三维坐标表。

    输入表 `antenna_locations_16.xlsx` 不含表头，每行对应一个天线的 x/y/z 坐标，
    单位按米处理。脚本后续只使用横截面内的 x/y 分量，z 分量保留用于轴向投影前
    的完整坐标校验。
    """

    antennas = pd.read_excel(path, header=None).to_numpy(dtype=float)
    if antennas.shape != (16, 3):
        raise ValueError(f"{path} must contain a 16 x 3 coordinate table")
    return antennas


def symmetry_axis_from_antennas(
    antennas: np.ndarray, config: ExperimentConfig
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """由指定天线连线生成局部坐标系。

    返回值为：
    - origin：1-9 连线中点。
    - u：沿 1->9 方向的单位向量，对应局部 axis 坐标。
    - n：与 u 垂直的单位向量，对应局部 left-right 坐标。

    这样可以避免直接使用原始坐标的 x/y 方向造成目标标注和图像错位。
    """

    axis_a, axis_b = config.axis_antennas
    point_a = antennas[axis_a - 1]
    point_b = antennas[axis_b - 1]
    direction = point_b - point_a
    direction[2] = 0.0
    norm = np.linalg.norm(direction)
    if norm <= 0:
        raise ValueError("Symmetry axis antennas collapse to the same point")
    u = direction / norm
    n = np.array([-u[1], u[0], 0.0])
    origin = (point_a + point_b) * 0.5
    return origin, u, n


def to_local(points: np.ndarray, origin: np.ndarray, u: np.ndarray, n: np.ndarray) -> np.ndarray:
    """将世界坐标投影到 1-9 对称轴局部二维坐标。"""

    pts = np.atleast_2d(points) - origin
    return np.column_stack((pts @ u, pts @ n))


def to_world(local_points: np.ndarray, origin: np.ndarray, u: np.ndarray, n: np.ndarray) -> np.ndarray:
    """将局部二维坐标转换回世界坐标中的横截面位置。"""

    loc = np.atleast_2d(local_points)
    world = origin + loc[:, 0:1] * u + loc[:, 1:2] * n
    return world


def mirror_mapping(
    antennas: np.ndarray, origin: np.ndarray, u: np.ndarray, n: np.ndarray
) -> dict[int, int]:
    """计算每个天线关于 1-9 轴的镜像天线编号。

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


def cyclic_distance(i: int, j: int, total: int) -> int:
    """计算环形阵列中两个天线编号的最短间隔。"""

    d = abs(i - j)
    return min(d, total - d)


def canonical_channel(i: int, j: int) -> tuple[int, int]:
    """把双站通道编号规范化为升序 `(tx, rx)`。"""

    i = int(i)
    j = int(j)
    return (i, j) if i < j else (j, i)


def generate_fields(
    antennas_local: np.ndarray,
    mapping: dict[int, int],
    phantom: PhantomConfig,
    config: ExperimentConfig,
) -> list[FieldCandidate]:
    """生成 EVSLA 镜像统计场。

    主要统计场由四个半侧天线围成，并与对侧镜像统计场比较。由于当前真实
    对称轴穿过 1 号和 9 号天线，轴上天线本身也可以和一侧相邻天线对形成
    三角统计场，例如 1-8-7 与 1-10-11。这里同时生成这两类统计场，
    每个场内的有效双站通道用于后续多变量 dCorr。
    """

    signed = antennas_local[:, 1]
    negative_side = sorted(np.flatnonzero(signed < 0), key=lambda idx: antennas_local[idx, 0])
    axis_side = sorted(
        np.flatnonzero(np.abs(signed) <= max(config.pixel_size_m * 0.10, 1e-10)),
        key=lambda idx: antennas_local[idx, 0],
    )
    side_set = set(negative_side)
    candidates: list[FieldCandidate] = []
    field_id = 0

    for quadruple in combinations(negative_side, 4):
        # 忽略紧邻天线通道，减少直达耦合过强的通道对统计量的支配。
        channels = valid_field_channels(quadruple, len(antennas_local))
        if len(channels) < 2:
            continue
        mirror_quadruple = tuple(mapping[idx] for idx in quadruple)
        if any(idx in side_set for idx in mirror_quadruple):
            continue
        mirror_channels = tuple(
            canonical_channel(mapping[a], mapping[b]) for a, b in channels
        )

        quadruple_local = antennas_local[list(quadruple), :]
        a_min = float(np.min(quadruple_local[:, 0]))
        a_max = float(np.max(quadruple_local[:, 0]))
        if a_max - a_min < config.pixel_size_m * 2:
            continue

        # 统计场多边形只描述 EVSLA 的粗支持域；最终亮区还要由残差反投影收缩。
        neg_poly = half_field_polygon(a_min, a_max, -1.0, phantom)
        pos_poly = neg_poly.copy()
        pos_poly[:, 1] *= -1.0
        coverage_score = polygon_area_local(neg_poly) * (1.0 + 0.05 * len(channels))
        candidates.append(
            FieldCandidate(
                field_id=field_id,
                side_indices=tuple(int(idx) for idx in quadruple),
                mirror_indices=tuple(int(idx) for idx in mirror_quadruple),
                side_channels=tuple(channels),
                mirror_channels=mirror_channels,
                negative_polygon_local=neg_poly,
                positive_polygon_local=pos_poly,
                anomaly_score=coverage_score,
            )
        )
        field_id += 1

    # 轴锚定三角场：1、9 号轴上天线不属于任一半侧，但它们与一侧相邻天线对
    # 可以形成合法镜像三角区域。用户指出的 1-8-7 与 1-10-11 就属于此类。
    for axis_idx in axis_side:
        for first, second in zip(negative_side[:-1], negative_side[1:]):
            triangle = (int(axis_idx), int(first), int(second))
            channels = valid_field_channels(triangle, len(antennas_local))
            if len(channels) < 2:
                continue
            mirror_triangle = tuple(mapping[idx] for idx in triangle)
            if any(idx in side_set and idx != axis_idx for idx in mirror_triangle):
                continue
            mirror_channels = tuple(
                canonical_channel(mapping[a], mapping[b]) for a, b in channels
            )
            neg_poly = antennas_local[list(triangle), :]
            pos_poly = antennas_local[list(mirror_triangle), :]
            coverage_score = polygon_area_local(neg_poly) * (1.0 + 0.05 * len(channels))
            candidates.append(
                FieldCandidate(
                    field_id=field_id,
                    side_indices=triangle,
                    mirror_indices=tuple(int(idx) for idx in mirror_triangle),
                    side_channels=tuple(channels),
                    mirror_channels=mirror_channels,
                    negative_polygon_local=neg_poly,
                    positive_polygon_local=pos_poly,
                    anomaly_score=coverage_score,
                )
            )
            field_id += 1

    candidates.sort(key=lambda item: (-item.anomaly_score, item.side_indices))
    selected = candidates[: config.candidate_fields]
    for new_id, candidate in enumerate(selected):
        candidate.field_id = new_id
    return selected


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

    for ch in channels:
        i, j = ch
        tx = antennas_local[i]
        rx = antennas_local[j]

        # 健康参考场：用有效介电常数控制传播速度，并加入轻微频率纹波。
        direct_distance = float(np.linalg.norm(rx - tx))
        eps_eff = phantom.healthy_brain_relative_permittivity - 5.0 * f_norm
        velocity = C0 / np.sqrt(eps_eff)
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
    """由 EVSLA 统计场和频域残差重建异常图像。

    原 EVSLA 统计场给出的是一个较粗的空间支持域，直接显示会形成过大的亮色区域。
    当前实现先选取 top 统计场得到异常侧和候选通道，再对所有通道的频域残差做
    时延匹配反投影。最终图像由残差反投影主导，统计场只作为轻量支持约束，
    以提高中心定位并收缩亮区面积。
    """

    selected = ranked_fields[: min(config.top_fields, len(ranked_fields))]
    point_scores = np.zeros(points_local.shape[0], dtype=float)
    support_scores = np.zeros(points_local.shape[0], dtype=float)
    selected_channel_scores: dict[tuple[int, int], float] = {}
    for field in selected:
        # 统计场支持域：只累加被判定为异常侧的半侧多边形。
        polygon = (
            field.negative_polygon_local
            if field.chosen_side == "negative"
            else field.positive_polygon_local
        )
        mask = polygon_mask(points_local, polygon)
        if np.any(mask):
            support_scores[mask] += field.anomaly_score
        if field.chosen_side == "negative":
            channels = field.side_channels
            channel_residual_scores = field.side_channel_scores
        else:
            channels = field.mirror_channels
            channel_residual_scores = field.mirror_channel_scores
        normalized_scores = normalize_scores(channel_residual_scores)
        for channel, channel_score in zip(channels, normalized_scores):
            selected_channel_scores[channel] = selected_channel_scores.get(channel, 0.0) + field.anomaly_score * float(channel_score)

    # 每条双站通道的全局权重来自频域残差能量；top 统计场中的通道获得轻微增强。
    channel_scores = {
        channel: float(np.mean(np.abs(measured_spectrum[channel] - reference_spectrum[channel]) ** 2))
        for channel in measured_spectrum
    }
    max_channel_score = max(channel_scores.values(), default=0.0)
    if max_channel_score > 0:
        channel_scores = {channel: score / max_channel_score for channel, score in channel_scores.items()}
    for channel, score in selected_channel_scores.items():
        channel_scores[channel] = channel_scores.get(channel, 0.0) * (1.0 + 0.20 * score)

    # 匹配反投影：假设每个网格点都是潜在散射中心，计算该点对应双程相位是否能解释残差。
    total_channel_weight = 0.0
    for channel, channel_score in channel_scores.items():
        if channel_score <= 1e-9:
            continue
        residual = measured_spectrum[channel] - reference_spectrum[channel]
        response = matched_channel_response(
            points_local, channel, antennas_local, frequencies, residual, phantom
        )
        point_scores += channel_score * response
        total_channel_weight += channel_score
    if total_channel_weight > 0:
        point_scores /= total_channel_weight

    # 支持域只占 8% 权重，防止粗统计场本身把整块区域照亮。
    support = np.divide(
        support_scores,
        np.max(support_scores) if np.max(support_scores, initial=0.0) > 0 else 1.0,
        out=np.zeros_like(support_scores),
        where=True,
    )
    response = np.divide(
        point_scores,
        np.max(point_scores) if np.max(point_scores, initial=0.0) > 0 else 1.0,
        out=np.zeros_like(point_scores),
        where=True,
    )
    point_image = (response**2.60) * (0.92 + 0.08 * support)

    # 按论文设置做 5 像素移动平均；掩膜外保持 NaN，方便绘图透明显示。
    image = np.full(head_mask.shape, np.nan, dtype=float)
    image[head_mask] = point_image
    filled = np.nan_to_num(image, nan=0.0)
    smoothed = uniform_filter(filled, size=config.smoothing_pixels, mode="nearest")
    smoothed_counts = uniform_filter(head_mask.astype(float), size=config.smoothing_pixels, mode="nearest")
    smoothed = np.divide(smoothed, smoothed_counts, out=np.zeros_like(smoothed), where=smoothed_counts > 0)
    smoothed[~head_mask] = np.nan
    if np.nanmax(smoothed) > 0:
        display_image = (smoothed / np.nanmax(smoothed)) ** config.display_power
    else:
        display_image = smoothed
    return smoothed, display_image, selected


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
) -> np.ndarray:
    """计算单条双站通道对每个网格点的匹配响应。

    对某个候选点，发射天线到该点再到接收天线的距离决定相位延迟。
    如果这个相位模型能与实际残差谱对齐，该点响应会增大。额外的线段灵敏度
    约束用于表达双站通道对其传播路径附近区域更敏感。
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
    line_distances, line_taper = point_segment_distances_and_taper(points_local, tx, rx)
    # 离通道连线过远或靠近端点的点灵敏度较低，减少弧形伪影。
    line_sensitivity = np.exp(-((line_distances / 0.018) ** 2)) * line_taper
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

    该函数保留为调试和对照用途；当前主重建流程使用 `matched_channel_response`。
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
    scenario: Scenario,
) -> np.ndarray:
    """生成真实目标区域掩膜，用于保存数组和计算对照指标。"""

    aa, bb = np.meshgrid(axis_values, side_values, indexing="xy")
    center = np.asarray(scenario.local_center_m, dtype=float)
    radius = scenario.diameter_m * 0.5
    return ((aa - center[0]) ** 2 + (bb - center[1]) ** 2 <= radius**2) & head_mask


def image_metrics(
    image: np.ndarray,
    axis_values: np.ndarray,
    side_values: np.ndarray,
    head_mask: np.ndarray,
    scenario: Scenario,
) -> dict[str, float | list[float]]:
    """计算图像定位误差和亮区面积指标。

    定位中心按 70% 峰值以上的高亮区域加权平均得到；
    size_factor 为检测亮区面积与真实目标圆面积之比，用来观察亮区是否过宽。
    """

    valid = np.isfinite(image) & head_mask
    if not np.any(valid) or np.nanmax(image) <= 0:
        return {
            "peak_local_m": [float("nan"), float("nan")],
            "estimated_center_local_m": [float("nan"), float("nan")],
            "localization_error_cm": float("nan"),
            "size_factor": float("nan"),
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
    target_center = np.asarray(scenario.local_center_m, dtype=float)
    localization_error = float(np.linalg.norm(np.asarray(center) - target_center) * 100.0)
    pixel_area = abs(float(axis_values[1] - axis_values[0]) * float(side_values[1] - side_values[0]))
    detected_area = float(np.sum(detected) * pixel_area)
    true_area = math.pi * (scenario.diameter_m * 0.5) ** 2
    return {
        "peak_local_m": peak,
        "estimated_center_local_m": center,
        "target_center_local_m": [float(target_center[0]), float(target_center[1])],
        "localization_error_cm": localization_error,
        "size_factor": detected_area / true_area if true_area > 0 else float("nan"),
        "peak_value": float(np.nanmax(image)),
    }


def render_scenario_png(
    output_path: Path,
    image: np.ndarray,
    axis_values: np.ndarray,
    side_values: np.ndarray,
    antennas_local: np.ndarray,
    scenario: Scenario,
    selected_fields: list[FieldCandidate],
) -> None:
    """渲染单个场景的成像 PNG。

    图中绿色圆圈为真实异常目标，虚线为 1-9 对称轴，浅蓝多边形为 top 统计场。
    """

    fig, ax = plt.subplots(figsize=(7.6, 7.0), dpi=160)
    extent = [
        axis_values[0] * 1000,
        axis_values[-1] * 1000,
        side_values[0] * 1000,
        side_values[-1] * 1000,
    ]
    cmap = plt.get_cmap("magma").copy()
    cmap.set_bad((0.94, 0.96, 0.95, 0.0))
    im = ax.imshow(image, extent=extent, origin="lower", cmap=cmap, vmin=0, vmax=1)
    theta = np.linspace(0, 2 * np.pi, 361)
    ax.plot(100.0 * np.cos(theta), 80.0 * np.sin(theta), color="#d9e3dc", lw=2.4, alpha=0.28)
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
    cbar.set_label("normalized squared dissimilarity")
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
) -> dict:
    """执行完整 EVSLA 仿真实验并导出结果。

    主流程为：读取天线 -> 建立 1-9 局部坐标 -> 生成统计场 -> 遍历场景合成信号 ->
    dCorr 排序 -> 图像重建 -> 保存 PNG/NPZ/JSON/前端数据。
    """

    phantom = phantom or PhantomConfig()
    config = config or ExperimentConfig()

    # 所有几何计算都转换到 1-9 轴局部坐标中，保证目标标注和成像网格同轴。
    antennas = load_antennas(antenna_path)
    origin, u, n = symmetry_axis_from_antennas(antennas, config)
    antennas_local = to_local(antennas, origin, u, n)
    mapping = mirror_mapping(antennas, origin, u, n)

    # 统计场只与阵列几何有关，因此在所有异常场景之间复用模板。
    fields = generate_fields(antennas_local, mapping, phantom, config)
    if not fields:
        raise RuntimeError("No EVSLA field candidates were generated")

    axis_values, side_values, head_mask, points_local = make_grid(phantom, config)
    frequencies = np.linspace(config.frequency_min_hz, config.frequency_max_hz, config.frequency_points)
    scenarios = scenarios or default_scenarios()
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
        render_scenario_png(output_dir / png_name, display_image, axis_values, side_values, antennas_local, scenario, selected)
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
                    for field in selected[:8]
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
        "antenna_file": str(antenna_path.resolve()),
        "antenna_coordinates_m": antennas.tolist(),
        "antenna_coordinates_local_m": antennas_local.tolist(),
        "symmetry_axis": {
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
            "The symmetry axis is the line connecting antenna 1 and antenna 9.",
            "Antenna 1 and antenna 9 are included through axis-anchored triangular mirror fields, such as 1-8-7 versus 1-10-11.",
            "The display image multiplies EVSLA statistical-field support with frequency-domain residual matched response to avoid broad bright regions from field support alone.",
        ],
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "evsla_summary.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    if write_frontend_bundle:
        write_frontend_data(frontend_dir / "evsla_results.js", metadata)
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
