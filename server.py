"""EVSLA 交互式演示服务器。

该服务器使用 Python 标准库实现：
- 直接托管 `frontend/`、`results/` 等静态文件。
- 提供 `/api/run`，接收前端参数并调用 `evsla_reproduction.run_experiment()`。

启动方式：
    python server.py --port 8010
"""

from __future__ import annotations

import argparse
import json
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
    run_experiment,
)


EVSLA_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = EVSLA_ROOT.parent
ANTENNA_FILE = WORKSPACE_ROOT / "antenna_locations_16.xlsx"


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


def build_run_from_payload(payload: dict[str, Any]) -> tuple[PhantomConfig, ExperimentConfig, Scenario]:
    """将前端 JSON 参数转换为仿真配置对象。"""

    phantom_payload = payload.get("phantom", {})
    config_payload = payload.get("config", {})
    scenario_payload = payload.get("scenario", {})

    head_axis_cm = as_float(phantom_payload.get("head_axis_radius_cm"), "头颅 axis 半轴", 10.0, 6.0, 14.0)
    head_half_width_cm = as_float(phantom_payload.get("head_half_width_cm"), "头颅 left-right 半轴", 8.0, 5.0, 12.0)
    healthy_eps = as_float(phantom_payload.get("healthy_eps"), "正常脑组织介电常数", 45.0, 20.0, 80.0)
    blood_eps = as_float(phantom_payload.get("blood_eps"), "出血介电常数", 60.0, 30.0, 95.0)
    ischemic_eps = as_float(phantom_payload.get("ischemic_eps"), "缺血介电常数", 34.0, 15.0, 65.0)

    freq_min_ghz = as_float(config_payload.get("frequency_min_ghz"), "最小频率", 2.0, 0.5, 10.0)
    freq_max_ghz = as_float(config_payload.get("frequency_max_ghz"), "最大频率", 5.5, 0.6, 12.0)
    if freq_max_ghz <= freq_min_ghz:
        raise ValueError("最大频率必须大于最小频率")
    frequency_points = as_int(config_payload.get("frequency_points"), "采样点数量", 1001, 8, 1501)

    target_kind = str(scenario_payload.get("target_kind") or "hemorrhage")
    if target_kind not in {"hemorrhage", "ischemic"}:
        raise ValueError("异常类型必须是 hemorrhage 或 ischemic")
    diameter_cm = as_float(scenario_payload.get("diameter_cm"), "异常直径", 3.5, 0.5, 6.0)
    center_axis_cm = as_float(scenario_payload.get("center_axis_cm"), "异常 axis 坐标", 2.8, -9.5, 9.5)
    center_side_cm = as_float(scenario_payload.get("center_side_cm"), "异常 left-right 坐标", 4.4, -7.5, 7.5)
    contrast_scale = as_float(scenario_payload.get("contrast_scale"), "异常对比强度", 0.88, 0.1, 1.5)

    head_axis_m = head_axis_cm / 100.0
    head_half_width_m = head_half_width_cm / 100.0
    center_axis_m = center_axis_cm / 100.0
    center_side_m = center_side_cm / 100.0
    normalized_center = (center_axis_m / head_axis_m) ** 2 + (center_side_m / head_half_width_m) ** 2
    if normalized_center > 0.95:
        raise ValueError("异常中心过于接近或超出当前头颅椭圆边界，请调小坐标或增大头颅尺寸")

    phantom = PhantomConfig(
        head_axis_radius_m=head_axis_m,
        head_half_width_m=head_half_width_m,
        healthy_brain_relative_permittivity=healthy_eps,
        blood_relative_permittivity=blood_eps,
        ischemic_relative_permittivity=ischemic_eps,
    )
    config = ExperimentConfig(
        frequency_min_hz=freq_min_ghz * 1.0e9,
        frequency_max_hz=freq_max_ghz * 1.0e9,
        frequency_points=frequency_points,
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

    if not ANTENNA_FILE.exists():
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
    )
    metadata["interactive_run"] = {
        "run_id": run_id,
        "output_dir": str(output_dir),
        "submitted_payload": payload,
        "generated_at_unix_s": time.time(),
    }
    (output_dir / "evsla_summary.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return metadata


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
        if path != "/api/run":
            self.send_error(HTTPStatus.NOT_FOUND, "Unknown API route")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 64_000:
                raise ValueError("请求体为空或过大")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("请求体必须是 JSON 对象")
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
