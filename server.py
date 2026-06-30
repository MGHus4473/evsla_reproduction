"""EVSLA 交互式演示服务器。

该服务器使用 Python 标准库实现：
- 直接托管 `frontend/`、`results/` 等静态文件。
- 提供 `/api/run`，接收前端参数并调用 `evsla_reproduction.run_experiment()`。

启动方式：
    python server.py --port 8010
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import re
import time
import traceback
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from evsla_reproduction import (
    ExperimentConfig,
    PhantomConfig,
    Scenario,
    estimate_real_data_symmetry_axis,
    run_experiment,
    run_real_data_experiment,
)


EVSLA_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = EVSLA_ROOT.parent
ANTENNA_FILE = WORKSPACE_ROOT / "antenna_locations_16.xlsx"
ANTENNA_TABLE_SUFFIXES = {".xlsx", ".xls", ".csv", ".txt"}
COLOR_MAPS = {"magma", "viridis", "plasma", "inferno", "cividis", "turbo", "gray", "custom"}
FIELD_GEOMETRY_MODES = {"triangular", "quadrilateral"}
HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def as_float(value: Any, name: str, default: float, minimum: float, maximum: float) -> float:
    """读取并限制浮点参数。"""

    if value in (None, ""):
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} 必须是数字") from exc
    if not minimum <= parsed <= maximum:
        raise ValueError(f"{name} 必须在 {minimum} 到 {maximum} 之间")
    return parsed


def as_positive_float(value: Any, name: str, default: float) -> float:
    """读取只要求为正数的浮点参数，不设置人工上下限。"""

    if value in (None, ""):
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} 必须是数字") from exc
    if not math.isfinite(parsed) or parsed <= 0:
        raise ValueError(f"{name} 必须是大于 0 的有限数字")
    return parsed


def as_finite_float(value: Any, name: str, default: float) -> float:
    """读取有限浮点参数，允许正负值，不设置人工上下限。"""

    if value in (None, ""):
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} 必须是数字") from exc
    if not math.isfinite(parsed):
        raise ValueError(f"{name} 必须是有限数字")
    return parsed


def as_ratio(value: Any, name: str, default: float) -> float:
    """读取 0-1 区间内的分层比例。"""

    if value in (None, ""):
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} 必须是数字") from exc
    if not math.isfinite(parsed) or parsed < 0.0 or parsed >= 1.0:
        raise ValueError(f"{name} 必须在 0 到 1 之间，且不能等于 1")
    return parsed


def as_optional_float(value: Any, name: str, minimum: float, maximum: float) -> float | None:
    """读取可选浮点参数。"""

    if value in (None, ""):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} 必须是数字") from exc
    if not minimum <= parsed <= maximum:
        raise ValueError(f"{name} 必须在 {minimum} 到 {maximum} 之间")
    return parsed


def as_optional_positive_float(value: Any, name: str) -> float | None:
    """读取可选正浮点参数，不设置人为上限。"""

    if value in (None, ""):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} 必须是数字") from exc
    if not math.isfinite(parsed) or parsed <= 0:
        raise ValueError(f"{name} 必须是大于 0 的有限数字")
    return parsed


def as_int(value: Any, name: str, default: int, minimum: int, maximum: int) -> int:
    """读取并限制整数参数。"""

    if value in (None, ""):
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} 必须是整数") from exc
    if not minimum <= parsed <= maximum:
        raise ValueError(f"{name} 必须在 {minimum} 到 {maximum} 之间")
    return parsed


def as_hex_color(value: Any, name: str, default: str) -> str:
    """读取前端颜色输入。"""

    if value in (None, ""):
        return default
    parsed = str(value).strip()
    if not HEX_COLOR_RE.fullmatch(parsed):
        raise ValueError(f"{name} 必须是 #RRGGBB 格式颜色")
    return parsed


def read_config_options(config_payload: dict[str, Any]) -> dict[str, object]:
    """读取对称轴和显示配色等通用实验参数。"""

    axis_mode = str(config_payload.get("axis_mode") or "line")
    if axis_mode not in {"line", "center"}:
        raise ValueError("对称轴模式必须是 line 或 center")
    axis_a = as_int(config_payload.get("axis_antenna_a"), "对称轴天线 A", 1, 1, 16)
    axis_b = as_int(config_payload.get("axis_antenna_b"), "对称轴天线 B", 9, 1, 16)
    if axis_a == axis_b:
        raise ValueError("对称轴需要选择两个不同天线")

    color_map = str(config_payload.get("color_map") or "magma")
    if color_map not in COLOR_MAPS:
        raise ValueError(f"色条配色必须是以下之一：{', '.join(sorted(COLOR_MAPS))}")
    field_geometry_mode = str(config_payload.get("field_geometry_mode") or "triangular")
    if field_geometry_mode not in FIELD_GEOMETRY_MODES:
        raise ValueError("统计场几何必须是 triangular 或 quadrilateral")
    return {
        "axis_mode": axis_mode,
        "axis_antennas": (axis_a, axis_b),
        "field_geometry_mode": field_geometry_mode,
        "color_map": color_map,
        "colorbar_low_color": as_hex_color(config_payload.get("colorbar_low_color"), "色条低值颜色", "#000000"),
        "colorbar_mid_color": as_hex_color(config_payload.get("colorbar_mid_color"), "色条中值颜色", "#8a2fa8"),
        "colorbar_high_color": as_hex_color(config_payload.get("colorbar_high_color"), "色条高值颜色", "#fff2a8"),
    }


def build_run_from_payload(payload: dict[str, Any]) -> tuple[PhantomConfig, ExperimentConfig, Scenario]:
    """将前端 JSON 参数转换为仿真配置对象。"""

    phantom_payload = payload.get("phantom", {})
    config_payload = payload.get("config", {})
    scenario_payload = payload.get("scenario", {})

    head_axis_cm = as_optional_positive_float(phantom_payload.get("head_axis_radius_cm"), "头颅 axis 半轴")
    head_half_width_cm = as_optional_positive_float(phantom_payload.get("head_half_width_cm"), "头颅 left-right 半轴")
    coupling_eps = as_positive_float(phantom_payload.get("coupling_eps"), "耦合介质介电常数", 45.0)
    skin_eps = as_positive_float(phantom_payload.get("skin_eps"), "皮肤介电常数", 41.0)
    skull_eps = as_positive_float(phantom_payload.get("skull_eps"), "颅骨介电常数", 12.5)
    csf_eps = as_positive_float(phantom_payload.get("csf_eps"), "脑脊液介电常数", 68.0)
    healthy_eps = as_positive_float(phantom_payload.get("healthy_eps"), "正常脑组织介电常数", 45.0)
    blood_eps = as_positive_float(phantom_payload.get("blood_eps"), "出血介电常数", 60.0)
    ischemic_eps = as_positive_float(phantom_payload.get("ischemic_eps"), "缺血介电常数", 34.0)
    skin_ratio = as_ratio(phantom_payload.get("skin_ratio"), "皮肤层半径比例", 0.04)
    skull_ratio = as_ratio(phantom_payload.get("skull_ratio"), "颅骨层半径比例", 0.07)
    csf_ratio = as_ratio(phantom_payload.get("csf_ratio"), "脑脊液层半径比例", 0.03)
    if skin_ratio + skull_ratio + csf_ratio >= 1.0:
        raise ValueError("皮肤、颅骨和脑脊液比例之和必须小于 1")

    freq_min_ghz = as_float(config_payload.get("frequency_min_ghz"), "最小频率", 2.0, 0.5, 10.0)
    freq_max_ghz = as_float(config_payload.get("frequency_max_ghz"), "最大频率", 5.5, 0.6, 12.0)
    if freq_max_ghz <= freq_min_ghz:
        raise ValueError("最大频率必须大于最小频率")
    frequency_points = as_int(config_payload.get("frequency_points"), "采样点数量", 1001, 8, 1501)
    antenna_ring_radius_cm = as_optional_positive_float(
        config_payload.get("antenna_ring_radius_cm"),
        "天线圈半径",
    )
    config_options = read_config_options(config_payload)

    target_kind = str(scenario_payload.get("target_kind") or "hemorrhage")
    if target_kind not in {"hemorrhage", "ischemic"}:
        raise ValueError("异常类型必须是 hemorrhage 或 ischemic")
    diameter_cm = as_float(scenario_payload.get("diameter_cm"), "异常直径", 3.5, 0.5, 6.0)
    center_axis_cm = as_finite_float(scenario_payload.get("center_axis_cm"), "异常 axis 坐标", 2.8)
    center_side_cm = as_finite_float(scenario_payload.get("center_side_cm"), "异常 left-right 坐标", 4.4)
    contrast_scale = as_float(scenario_payload.get("contrast_scale"), "异常对比强度", 0.88, 0.1, 1.5)

    head_axis_m = head_axis_cm / 100.0 if head_axis_cm is not None else None
    head_half_width_m = head_half_width_cm / 100.0 if head_half_width_cm is not None else None
    center_axis_m = center_axis_cm / 100.0
    center_side_m = center_side_cm / 100.0
    phantom = PhantomConfig(
        head_axis_radius_m=head_axis_m,
        head_half_width_m=head_half_width_m,
        skin_thickness_ratio=skin_ratio,
        skull_thickness_ratio=skull_ratio,
        csf_thickness_ratio=csf_ratio,
        coupling_relative_permittivity=coupling_eps,
        skin_relative_permittivity=skin_eps,
        skull_relative_permittivity=skull_eps,
        csf_relative_permittivity=csf_eps,
        healthy_brain_relative_permittivity=healthy_eps,
        blood_relative_permittivity=blood_eps,
        ischemic_relative_permittivity=ischemic_eps,
    )
    config = ExperimentConfig(
        frequency_min_hz=freq_min_ghz * 1.0e9,
        frequency_max_hz=freq_max_ghz * 1.0e9,
        frequency_points=frequency_points,
        antenna_ring_radius_m=antenna_ring_radius_cm / 100.0 if antenna_ring_radius_cm is not None else None,
        **config_options,
    )
    run_stamp = int(time.time() * 1000)
    kind_label = "Hemorrhage" if target_kind == "hemorrhage" else "Ischemic"
    scenario = Scenario(
        key=f"interactive_{target_kind}_{run_stamp}",
        label=f"Interactive {kind_label} D={diameter_cm:.1f} cm",
        target_kind=target_kind,
        diameter_m=diameter_cm / 100.0,
        local_center_m=(center_axis_m, center_side_m),
        contrast_scale=contrast_scale,
        description="Interactive frontend parameter run.",
    )
    return phantom, config, scenario


def execute_interactive_run(payload: dict[str, Any]) -> dict[str, Any]:
    """执行一次前端提交的自定义仿真。"""

    antenna_upload = antenna_upload_from_payload(payload)
    if not antenna_upload and not ANTENNA_FILE.exists():
        raise FileNotFoundError(f"找不到天线坐标文件：{ANTENNA_FILE}")

    phantom, config, scenario = build_run_from_payload(payload)
    run_id = scenario.key
    output_dir = EVSLA_ROOT / "results" / "runs" / run_id
    result_url_prefix = f"../results/runs/{run_id}"
    metadata = run_experiment(
        WORKSPACE_ROOT,
        ANTENNA_FILE,
        output_dir,
        EVSLA_ROOT / "frontend",
        phantom=phantom,
        config=config,
        scenarios=[scenario],
        result_url_prefix=result_url_prefix,
        write_frontend_bundle=False,
        antenna_file_name=str(antenna_upload.get("file_name")) if antenna_upload else None,
        antenna_file_bytes=antenna_upload.get("file_bytes") if antenna_upload else None,
    )
    metadata["interactive_run"] = {
        "run_id": run_id,
        "output_dir": str(output_dir),
        "submitted_payload": {
            **payload,
            "antenna_file": {"file_name": antenna_upload.get("file_name")} if antenna_upload else None,
        },
        "generated_at_unix_s": time.time(),
    }
    (output_dir / "evsla_summary.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return metadata


def build_real_data_scenario(file_name: str) -> Scenario:
    """构造真实数据成像场景，不放置任何仿真异常目标。"""

    run_stamp = int(time.time() * 1000)
    return Scenario(
        key=f"real_data_{run_stamp}",
        label=f"Real data: {file_name}",
        target_kind="real_data",
        diameter_m=0.0,
        local_center_m=(0.0, 0.0),
        contrast_scale=1.0,
        description="Uploaded real measurement data; no simulated target marker.",
    )


def uploaded_file_from_payload(item: dict[str, Any], default_name: str, label: str) -> dict[str, object]:
    """读取前端上传的 `.txt` 或 `.mat` 文件内容。"""

    file_name = str(item.get("file_name") or default_name)
    suffix = file_name.lower().rsplit(".", 1)[-1] if "." in file_name else ""
    if suffix not in {"txt", "mat"}:
        raise ValueError(f"{label}文件必须是 .txt 或 .mat：{file_name}")

    file_text = str(item.get("file_text") or "")
    file_bytes: bytes | None = None
    encoded = item.get("file_data_base64")
    if encoded:
        try:
            file_bytes = base64.b64decode(str(encoded), validate=True)
        except Exception as exc:
            raise ValueError(f"{label}文件 base64 内容无法解码：{file_name}") from exc

    if suffix == "txt":
        if not file_text and file_bytes is not None:
            try:
                file_text = file_bytes.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ValueError(f"{label}.txt 文件不是 UTF-8 文本：{file_name}") from exc
        if not file_text.strip():
            raise ValueError(f"{label}文件内容为空：{file_name}")
        return {"file_name": file_name, "file_text": file_text}

    if file_bytes is None or len(file_bytes) == 0:
        raise ValueError(f"{label}.mat 文件需要二进制内容：{file_name}")
    return {"file_name": file_name, "file_bytes": file_bytes}


def antenna_upload_from_payload(payload: dict[str, Any]) -> dict[str, object]:
    """读取可选上传天线坐标表。"""

    item = payload.get("antenna_file")
    if item in (None, ""):
        return {}
    if not isinstance(item, dict):
        raise ValueError("天线坐标表必须是文件对象")
    file_name = str(item.get("file_name") or "uploaded_antenna_locations.xlsx")
    suffix = Path(file_name).suffix.lower()
    if suffix not in ANTENNA_TABLE_SUFFIXES:
        raise ValueError("天线坐标表必须是 .xlsx、.xls、.csv 或 .txt")
    encoded = item.get("file_data_base64")
    if not encoded:
        raise ValueError(f"天线坐标表内容为空：{file_name}")
    try:
        file_bytes = base64.b64decode(str(encoded), validate=True)
    except Exception as exc:
        raise ValueError(f"天线坐标表 base64 内容无法解码：{file_name}") from exc
    if not file_bytes:
        raise ValueError(f"天线坐标表内容为空：{file_name}")
    return {"file_name": file_name, "file_bytes": file_bytes}


def execute_real_data_run(payload: dict[str, Any]) -> dict[str, Any]:
    """执行一次真实 `.txt` 或 `.mat` 数据成像。"""

    antenna_upload = antenna_upload_from_payload(payload)
    if not antenna_upload and not ANTENNA_FILE.exists():
        raise FileNotFoundError(f"找不到天线坐标文件：{ANTENNA_FILE}")
    uploaded_file = uploaded_file_from_payload(payload, "uploaded_real_data.txt", "真实数据")
    file_name = str(uploaded_file["file_name"])
    file_text = str(uploaded_file.get("file_text") or "")
    file_bytes = uploaded_file.get("file_bytes")
    if not isinstance(file_bytes, bytes):
        file_bytes = None
    real_payload = payload.get("real", {})
    config_payload = payload.get("config", {})
    background_eps = as_positive_float(real_payload.get("background_eps"), "背景相对介电常数", 45.0)
    sample_points = as_int(real_payload.get("sample_points"), "真实数据采样点", 8, 8, 8)
    antenna_ring_radius_cm = as_optional_positive_float(
        config_payload.get("antenna_ring_radius_cm"),
        "天线圈半径",
    )
    config_options = read_config_options(config_payload)
    reciprocity_threshold = as_float(
        real_payload.get("reciprocity_threshold"),
        "互易性合并阈值",
        0.15,
        0.0,
        2.0,
    )
    reconstruction_mode = str(real_payload.get("reconstruction_mode") or "evsla")
    if reconstruction_mode not in {"evsla", "point"}:
        raise ValueError("真实数据重建模式必须是 evsla 或 point")
    background_files_payload = payload.get("background_files", [])
    if background_files_payload in (None, ""):
        background_files_payload = []
    if not isinstance(background_files_payload, list):
        raise ValueError("背景数据必须是文件列表")
    background_files: list[dict[str, object]] = []
    for item in background_files_payload:
        if not isinstance(item, dict):
            raise ValueError("背景数据文件条目必须是 JSON 对象")
        background_files.append(uploaded_file_from_payload(item, "background.txt", "背景数据"))

    scenario = build_real_data_scenario(file_name)
    run_id = scenario.key
    output_dir = EVSLA_ROOT / "results" / "real_runs" / run_id
    result_url_prefix = f"../results/real_runs/{run_id}"
    metadata = run_real_data_experiment(
        WORKSPACE_ROOT,
        ANTENNA_FILE,
        output_dir,
        file_name=file_name,
        file_text=file_text,
        file_bytes=file_bytes,
        background_relative_permittivity=background_eps,
        scenario=scenario,
        result_url_prefix=result_url_prefix,
        sample_points=sample_points,
        background_files=background_files,
        reciprocity_threshold=reciprocity_threshold,
        reconstruction_mode=reconstruction_mode,
        antenna_ring_radius_m=antenna_ring_radius_cm / 100.0 if antenna_ring_radius_cm is not None else None,
        **config_options,
        antenna_file_name=str(antenna_upload.get("file_name")) if antenna_upload else None,
        antenna_file_bytes=antenna_upload.get("file_bytes") if antenna_upload else None,
    )
    metadata["interactive_run"] = {
        "run_id": run_id,
        "output_dir": str(output_dir),
        "submitted_payload": {
            "file_name": file_name,
            "background_file_names": [item["file_name"] for item in background_files],
            "antenna_file_name": antenna_upload.get("file_name") if antenna_upload else None,
            "real": real_payload,
            "config": {
                "antenna_ring_radius_cm": antenna_ring_radius_cm,
                **config_payload,
            },
        },
        "generated_at_unix_s": time.time(),
    }
    (output_dir / "evsla_summary.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return metadata


def execute_axis_estimation(payload: dict[str, Any]) -> dict[str, Any]:
    """根据真实数据和可选背景数据估计对称轴。"""

    antenna_upload = antenna_upload_from_payload(payload)
    if not antenna_upload and not ANTENNA_FILE.exists():
        raise FileNotFoundError(f"找不到天线坐标文件：{ANTENNA_FILE}")
    uploaded_file = uploaded_file_from_payload(payload, "uploaded_real_data.txt", "真实数据")
    file_name = str(uploaded_file["file_name"])
    file_text = str(uploaded_file.get("file_text") or "")
    file_bytes = uploaded_file.get("file_bytes")
    if not isinstance(file_bytes, bytes):
        file_bytes = None

    real_payload = payload.get("real", {})
    config_payload = payload.get("config", {})
    sample_points = as_int(real_payload.get("sample_points"), "真实数据采样点", 8, 8, 8)
    max_results = as_int(real_payload.get("axis_estimate_max_results"), "轴候选数量", 8, 3, 16)
    antenna_ring_radius_cm = as_optional_positive_float(
        config_payload.get("antenna_ring_radius_cm"),
        "天线圈半径",
    )

    background_files_payload = payload.get("background_files", [])
    if background_files_payload in (None, ""):
        background_files_payload = []
    if not isinstance(background_files_payload, list):
        raise ValueError("背景数据必须是文件列表")
    background_files: list[dict[str, object]] = []
    for item in background_files_payload:
        if not isinstance(item, dict):
            raise ValueError("背景数据文件条目必须是 JSON 对象")
        background_files.append(uploaded_file_from_payload(item, "background.txt", "背景数据"))

    estimation = estimate_real_data_symmetry_axis(
        WORKSPACE_ROOT,
        ANTENNA_FILE,
        file_name=file_name,
        file_text=file_text,
        file_bytes=file_bytes,
        sample_points=sample_points,
        background_files=background_files,
        antenna_ring_radius_m=antenna_ring_radius_cm / 100.0 if antenna_ring_radius_cm is not None else None,
        antenna_file_name=str(antenna_upload.get("file_name")) if antenna_upload else None,
        antenna_file_bytes=antenna_upload.get("file_bytes") if antenna_upload else None,
        max_results=max_results,
    )
    estimation["interactive_run"] = {
        "submitted_payload": {
            "file_name": file_name,
            "background_file_names": [item["file_name"] for item in background_files],
            "antenna_file_name": antenna_upload.get("file_name") if antenna_upload else None,
            "real": real_payload,
            "config": {
                "antenna_ring_radius_cm": antenna_ring_radius_cm,
            },
        },
        "generated_at_unix_s": time.time(),
    }
    return estimation


class EVSLARequestHandler(SimpleHTTPRequestHandler):
    """静态文件和 EVSLA API 共用的 HTTP handler。"""

    server_version = "EVSLADemo/1.0"

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", "/frontend/index.html")
            self.end_headers()
            return
        if path == "/api/health":
            self.send_json({"ok": True})
            return
        super().do_GET()

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path not in {"/api/run", "/api/run-real", "/api/estimate-axis"}:
            self.send_error(HTTPStatus.NOT_FOUND, "Unknown API route")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            max_length = 50_000_000 if path in {"/api/run-real", "/api/estimate-axis"} else 2_000_000
            if length <= 0 or length > max_length:
                raise ValueError("请求体为空或过大")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("请求体必须是 JSON 对象")
            if path == "/api/run-real":
                metadata = execute_real_data_run(payload)
            elif path == "/api/estimate-axis":
                metadata = execute_axis_estimation(payload)
            else:
                metadata = execute_interactive_run(payload)
            self.send_json({"ok": True, "metadata": metadata})
        except ValueError as exc:
            self.send_json({"ok": False, "error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
        except Exception as exc:  # pragma: no cover - 运行期错误需要返回给前端显示
            traceback.print_exc()
            self.send_json(
                {"ok": False, "error": f"仿真执行失败：{exc}"},
                status=HTTPStatus.INTERNAL_SERVER_ERROR,
            )

    def send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the interactive EVSLA frontend.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8010)
    args = parser.parse_args()

    handler = partial(EVSLARequestHandler, directory=str(EVSLA_ROOT))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"EVSLA demo server: http://{args.host}:{args.port}/frontend/index.html")
    server.serve_forever()


if __name__ == "__main__":
    main()
