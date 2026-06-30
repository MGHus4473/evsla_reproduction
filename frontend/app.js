(function () {
  // Python 脚本或交互式后端会把实验元数据写入这个对象。
  // 页面只展示结果；新的仿真由 /api/run 后端接口执行。
  const initialData = window.EVSLA_RESULTS;
  if (!initialData) {
    document.body.innerHTML = "<main class='shell'><h1>EVSLA data not found</h1></main>";
    return;
  }

  let resultData = initialData;

  const state = {
    scenarioIndex: 0,
    running: false,
  };

  const els = {
    runtime: document.getElementById("runtime"),
    statusSamples: document.getElementById("statusSamples"),
    statusBand: document.getElementById("statusBand"),
    runForm: document.getElementById("runForm"),
    runButton: document.getElementById("runButton"),
    resetButton: document.getElementById("resetButton"),
    runMessage: document.getElementById("runMessage"),
    summaryLink: document.getElementById("summaryLink"),
    targetKind: document.getElementById("targetKind"),
    targetDiameter: document.getElementById("targetDiameter"),
    targetAxis: document.getElementById("targetAxis"),
    targetSide: document.getElementById("targetSide"),
    targetContrast: document.getElementById("targetContrast"),
    headAxis: document.getElementById("headAxis"),
    headWidth: document.getElementById("headWidth"),
    healthyEps: document.getElementById("healthyEps"),
    bloodEps: document.getElementById("bloodEps"),
    ischemicEps: document.getElementById("ischemicEps"),
    freqMin: document.getElementById("freqMin"),
    freqMax: document.getElementById("freqMax"),
    freqPoints: document.getElementById("freqPoints"),
    scenarioList: document.getElementById("scenarioList"),
    scenarioTitle: document.getElementById("scenarioTitle"),
    scenarioKind: document.getElementById("scenarioKind"),
    resultImage: document.getElementById("resultImage"),
    metricError: document.getElementById("metricError"),
    metricSize: document.getElementById("metricSize"),
    metricPeak: document.getElementById("metricPeak"),
    paramAntennas: document.getElementById("paramAntennas"),
    paramFields: document.getElementById("paramFields"),
    paramTopFields: document.getElementById("paramTopFields"),
    paramPixel: document.getElementById("paramPixel"),
    paramSmooth: document.getElementById("paramSmooth"),
    processSteps: document.getElementById("processSteps"),
    fieldList: document.getElementById("fieldList"),
    geometryCanvas: document.getElementById("geometryCanvas"),
  };

  function init() {
    // 初始表单使用当前静态结果中的论文复现场景，便于直接微调。
    populateFormFromData(initialData);
    bindEvents();
    updateUi();
  }

  function bindEvents() {
    els.runForm.addEventListener("submit", runCustomSimulation);
    els.resetButton.addEventListener("click", () => {
      resultData = initialData;
      state.scenarioIndex = 0;
      populateFormFromData(initialData);
      setRunMessage("已恢复默认结果", false);
      updateUi();
    });
  }

  function populateFormFromData(data) {
    const defaultScenario =
      data.scenarios.find((scenario) => scenario.key === "hemorrhage_d35") || data.scenarios[0];
    els.targetKind.value = defaultScenario.target_kind;
    els.targetDiameter.value = formatInput(defaultScenario.diameter_cm, 1);
    els.targetAxis.value = formatInput(defaultScenario.local_center_cm[0], 1);
    els.targetSide.value = formatInput(defaultScenario.local_center_cm[1], 1);
    els.targetContrast.value = formatInput(defaultScenario.contrast_scale, 2);
    els.headAxis.value = formatInput(data.phantom.head_axis_radius_m * 100, 1);
    els.headWidth.value = formatInput(data.phantom.head_half_width_m * 100, 1);
    els.healthyEps.value = formatInput(data.phantom.healthy_brain_relative_permittivity, 1);
    els.bloodEps.value = formatInput(data.phantom.blood_relative_permittivity, 1);
    els.ischemicEps.value = formatInput(data.phantom.ischemic_relative_permittivity, 1);
    els.freqMin.value = formatInput(data.config.frequency_min_hz / 1e9, 1);
    els.freqMax.value = formatInput(data.config.frequency_max_hz / 1e9, 1);
    els.freqPoints.value = String(data.config.frequency_points);
  }

  function updateUi() {
    renderStatus();
    renderScenarioButtons();
    renderProcess();
    selectScenario(Math.min(state.scenarioIndex, resultData.scenarios.length - 1));
  }

  function renderStatus() {
    const config = resultData.config;
    els.runtime.textContent = `${resultData.runtime_total_s.toFixed(1)} s`;
    els.statusSamples.textContent = `${config.frequency_points} samples`;
    els.statusBand.textContent = `${(config.frequency_min_hz / 1e9).toFixed(1)}-${(
      config.frequency_max_hz / 1e9
    ).toFixed(1)} GHz`;
    els.paramAntennas.textContent = String(resultData.antenna_coordinates_m.length);
    els.paramFields.textContent = String(resultData.field_count_generated);
    els.paramTopFields.textContent = String(config.top_fields);
    els.paramPixel.textContent = `${(config.pixel_size_m * 1000).toFixed(0)} mm`;
    els.paramSmooth.textContent = `${config.smoothing_pixels} px`;
    if (resultData.interactive_run) {
      els.summaryLink.href = `../results/runs/${resultData.interactive_run.run_id}/evsla_summary.json`;
      els.summaryLink.textContent = "输出 JSON";
    } else {
      els.summaryLink.href = "./evsla_results.js";
      els.summaryLink.textContent = "当前数据";
    }
  }

  function renderScenarioButtons() {
    // 左侧按钮按场景生成，显示目标类型、直径和当前重建定位误差。
    els.scenarioList.innerHTML = "";
    resultData.scenarios.forEach((scenario, index) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "scenario-button";
      button.innerHTML = `
        <strong>${scenario.label}</strong>
        <span><em>${kindLabel(scenario.target_kind)}</em><b>${scenario.diameter_cm.toFixed(1)} cm</b></span>
        <span><em>error</em><b>${formatCm(scenario.metrics.localization_error_cm)}</b></span>
      `;
      button.addEventListener("click", () => selectScenario(index));
      els.scenarioList.appendChild(button);
    });
  }

  function renderProcess() {
    // 流程区与 Python 主流程一一对应，频段和采样点跟随当前结果刷新。
    const config = resultData.config;
    const process = [
      ["阵列几何", "读取 antenna_locations_16.xlsx，按 1-9 天线连线定义镜像轴。"],
      [
        "频域采样",
        `生成 ${(config.frequency_min_hz / 1e9).toFixed(1)}-${(
          config.frequency_max_hz / 1e9
        ).toFixed(1)} GHz 的 ${config.frequency_points} 点 multistatic S 参数。`,
      ],
      ["时域转换", "对每条 S 参数做 IFFT，得到论文 EVSLA 使用的时域信号。"],
      ["dCorr 统计", "生成半侧四天线和轴锚定三角镜像统计场，计算左右侧多变量距离相关。"],
      ["残差校准", "用参考场残差决定异常侧和 top 统计场，降低阵列非完美镜像误差。"],
      ["反投影", "用异常通道频域残差做时延匹配反投影，并做 5 像素平滑。"],
    ];
    els.processSteps.innerHTML = process
      .map(
        (step, index) => `
          <div class="step">
            <div class="step-index">${index + 1}</div>
            <div><strong>${step[0]}</strong><span>${step[1]}</span></div>
          </div>
        `
      )
      .join("");
  }

  function selectScenario(index) {
    // 切换场景时更新 PNG 结果图、指标卡、top 统计场列表和几何示意图。
    state.scenarioIndex = index;
    const scenario = resultData.scenarios[index];
    document.querySelectorAll(".scenario-button").forEach((button, buttonIndex) => {
      button.classList.toggle("active", buttonIndex === index);
    });
    els.scenarioTitle.textContent = scenario.label;
    els.scenarioKind.textContent = `${kindLabel(scenario.target_kind)} / ${scenario.description}`;
    els.resultImage.src = scenario.image;
    els.metricError.textContent = formatCm(scenario.metrics.localization_error_cm);
    els.metricSize.textContent = scenario.metrics.size_factor.toFixed(2);
    els.metricPeak.textContent = scenario.metrics.peak_value.toFixed(2);
    renderFieldList(scenario);
    drawGeometry(scenario);
  }

  function renderFieldList(scenario) {
    // 展示参与最终成像的 top EVSLA 统计场，以及它们对应的原始/镜像通道。
    if (!scenario.top_fields.length) {
      els.fieldList.innerHTML = "<div class='empty-state'>无统计场</div>";
      return;
    }
    els.fieldList.innerHTML = scenario.top_fields
      .slice(0, 6)
      .map((field) => {
        const side = field.chosen_side === "negative" ? "negative side" : "positive side";
        const channelText = field.channels.map((pair) => pair.join("-")).join(", ");
        const mirrorText = field.mirror_channels.map((pair) => pair.join("-")).join(", ");
        return `
          <div class="field-item">
            <div class="field-rank">#${field.rank}</div>
            <div>
              <strong>${side}</strong>
              <span>${channelText}</span>
              <span>${mirrorText}</span>
            </div>
            <div class="score-pill">${field.anomaly_score.toFixed(3)}</div>
          </div>
        `;
      })
      .join("");
  }

  async function runCustomSimulation(event) {
    event.preventDefault();
    if (state.running) return;
    if (window.location.protocol === "file:") {
      setRunMessage("请通过 python server.py 打开页面", true);
      return;
    }
    const payload = buildPayload();
    const localError = validatePayload(payload);
    if (localError) {
      setRunMessage(localError, true);
      return;
    }

    state.running = true;
    els.runButton.disabled = true;
    setRunMessage("仿真运行中...", false);
    try {
      const response = await fetch("/api/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const json = await response.json();
      if (!response.ok || !json.ok) {
        throw new Error(json.error || "仿真接口返回错误");
      }
      resultData = json.metadata;
      state.scenarioIndex = 0;
      updateUi();
      setRunMessage(`完成：${resultData.runtime_total_s.toFixed(1)} s`, false);
    } catch (error) {
      setRunMessage(error.message || String(error), true);
    } finally {
      state.running = false;
      els.runButton.disabled = false;
    }
  }

  function buildPayload() {
    return {
      scenario: {
        target_kind: els.targetKind.value,
        diameter_cm: numberFromInput(els.targetDiameter),
        center_axis_cm: numberFromInput(els.targetAxis),
        center_side_cm: numberFromInput(els.targetSide),
        contrast_scale: numberFromInput(els.targetContrast),
      },
      phantom: {
        head_axis_radius_cm: numberFromInput(els.headAxis),
        head_half_width_cm: numberFromInput(els.headWidth),
        healthy_eps: numberFromInput(els.healthyEps),
        blood_eps: numberFromInput(els.bloodEps),
        ischemic_eps: numberFromInput(els.ischemicEps),
      },
      config: {
        frequency_min_ghz: numberFromInput(els.freqMin),
        frequency_max_ghz: numberFromInput(els.freqMax),
        frequency_points: Math.round(numberFromInput(els.freqPoints)),
      },
    };
  }

  function validatePayload(payload) {
    if (payload.config.frequency_max_ghz <= payload.config.frequency_min_ghz) {
      return "最大频率必须大于最小频率";
    }
    const axis = payload.scenario.center_axis_cm / payload.phantom.head_axis_radius_cm;
    const side = payload.scenario.center_side_cm / payload.phantom.head_half_width_cm;
    if (axis * axis + side * side > 0.95) {
      return "异常中心过于接近或超出头颅边界";
    }
    return "";
  }

  function drawGeometry(scenario) {
    // Canvas 使用 Python 导出的 1-9 轴局部坐标，确保目标圆、天线和对称轴同坐标系。
    const canvas = els.geometryCanvas;
    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = "#101716";
    ctx.fillRect(0, 0, width, height);

    const antennas = resultData.antenna_coordinates_local_m.map((point) => [point[0], point[1]]);
    const maxX = Math.max(
      resultData.phantom.head_axis_radius_m,
      ...antennas.map((point) => Math.abs(point[0]))
    );
    const maxY = Math.max(
      resultData.phantom.head_half_width_m,
      ...antennas.map((point) => Math.abs(point[1]))
    );
    const scale = Math.min((width - 54) / (2 * maxX), (height - 54) / (2 * maxY));
    const toCanvas = (point) => [width / 2 + point[0] * scale, height / 2 - point[1] * scale];

    // 绘制顺序从背景到前景：网格、头颅轮廓、对称轴、真实目标、通道、天线编号。
    drawGrid(ctx, width, height);
    drawEllipse(
      ctx,
      toCanvas,
      resultData.phantom.head_axis_radius_m,
      resultData.phantom.head_half_width_m
    );
    drawAxis(ctx, toCanvas, maxX);
    drawTarget(ctx, toCanvas, scenario);
    drawFieldPolygons(ctx, toCanvas, scenario);
    drawFieldChannels(ctx, toCanvas, antennas, scenario);
    drawAntennas(ctx, toCanvas, antennas);
  }

  function drawGrid(ctx, width, height) {
    // 低对比网格只用于帮助观察局部坐标，不代表成像像素网格。
    ctx.save();
    ctx.strokeStyle = "rgba(216, 236, 232, 0.08)";
    ctx.lineWidth = 1;
    for (let x = 20; x < width; x += 28) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, height);
      ctx.stroke();
    }
    for (let y = 20; y < height; y += 28) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(width, y);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawEllipse(ctx, toCanvas, axisRadius, halfWidth) {
    // 椭圆对应简化二维头颅横截面，半轴来自 PhantomConfig。
    const center = toCanvas([0, 0]);
    const rx = Math.abs(toCanvas([axisRadius, 0])[0] - center[0]);
    const ry = Math.abs(toCanvas([0, halfWidth])[1] - center[1]);
    ctx.save();
    ctx.fillStyle = "rgba(216, 236, 232, 0.10)";
    ctx.strokeStyle = "rgba(216, 236, 232, 0.42)";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(center[0], center[1], rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function drawAxis(ctx, toCanvas, maxX) {
    // y=0 即 1-9 号天线连线，在局部坐标中作为左右镜像轴。
    const start = toCanvas([-maxX, 0]);
    const end = toCanvas([maxX, 0]);
    ctx.save();
    ctx.strokeStyle = "#68c5bf";
    ctx.lineWidth = 1.6;
    ctx.setLineDash([7, 6]);
    ctx.beginPath();
    ctx.moveTo(start[0], start[1]);
    ctx.lineTo(end[0], end[1]);
    ctx.stroke();
    ctx.restore();
  }

  function drawTarget(ctx, toCanvas, scenario) {
    // 绿色圆为仿真真实异常区域，用于和成像亮区直接对照。
    const center = toCanvas([
      scenario.local_center_cm[0] / 100,
      scenario.local_center_cm[1] / 100,
    ]);
    const edge = toCanvas([
      scenario.local_center_cm[0] / 100 + scenario.diameter_cm / 200,
      scenario.local_center_cm[1] / 100,
    ]);
    ctx.save();
    ctx.strokeStyle = "#a8ee5b";
    ctx.fillStyle = "rgba(168, 238, 91, 0.10)";
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.arc(center[0], center[1], Math.abs(edge[0] - center[0]), 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function drawFieldPolygons(ctx, toCanvas, scenario) {
    // 浅蓝区域表示 top 统计场的实际几何支持域；轴锚定三角场会显示为三角形。
    ctx.save();
    scenario.top_fields.slice(0, 5).forEach((field, index) => {
      if (!field.polygon_local_cm || field.polygon_local_cm.length < 3) return;
      const alpha = 0.18 - index * 0.02;
      const points = field.polygon_local_cm.map((point) => toCanvas([point[0] / 100, point[1] / 100]));
      ctx.beginPath();
      points.forEach((point, pointIndex) => {
        if (pointIndex === 0) {
          ctx.moveTo(point[0], point[1]);
        } else {
          ctx.lineTo(point[0], point[1]);
        }
      });
      ctx.closePath();
      ctx.fillStyle = `rgba(127, 219, 225, ${alpha})`;
      ctx.strokeStyle = `rgba(127, 219, 225, ${Math.min(alpha + 0.16, 0.42)})`;
      ctx.lineWidth = 1.1;
      ctx.fill();
      ctx.stroke();
    });
    ctx.restore();
  }

  function drawFieldChannels(ctx, toCanvas, antennas, scenario) {
    // 橙色线段表示 top 统计场中被判定异常侧的双站通道。
    ctx.save();
    ctx.lineWidth = 1.8;
    scenario.top_fields.slice(0, 5).forEach((field, index) => {
      const alpha = 0.48 - index * 0.055;
      ctx.strokeStyle = `rgba(217, 93, 57, ${alpha})`;
      const channels = field.chosen_side === "negative" ? field.channels : field.mirror_channels;
      channels.forEach((pair) => {
        const a = toCanvas(antennas[pair[0] - 1]);
        const b = toCanvas(antennas[pair[1] - 1]);
        ctx.beginPath();
        ctx.moveTo(a[0], a[1]);
        ctx.lineTo(b[0], b[1]);
        ctx.stroke();
      });
    });
    ctx.restore();
  }

  function drawAntennas(ctx, toCanvas, antennas) {
    // 天线编号保持 1-based，和 Excel 坐标表、论文描述一致。
    ctx.save();
    antennas.forEach((point, index) => {
      const pos = toCanvas(point);
      ctx.fillStyle = "#f6f8f5";
      ctx.strokeStyle = "#2e8b88";
      ctx.lineWidth = 1.3;
      ctx.beginPath();
      ctx.arc(pos[0], pos[1], 6.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#17201f";
      ctx.font = "700 9px Segoe UI, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(String(index + 1), pos[0], pos[1] + 0.2);
    });
    ctx.restore();
  }

  function setRunMessage(message, isError) {
    els.runMessage.textContent = message;
    els.runMessage.style.color = isError ? "#b84127" : "#17201f";
  }

  function kindLabel(kind) {
    // 将机器可读类型转换成界面展示文本。
    return kind === "ischemic" ? "缺血" : "出血";
  }

  function formatCm(value) {
    // 指标缺失时显示占位符，避免 NaN 直接出现在界面中。
    if (!Number.isFinite(value)) return "--";
    return `${value.toFixed(2)} cm`;
  }

  function numberFromInput(input) {
    return Number(input.value);
  }

  function formatInput(value, digits) {
    return Number(value).toFixed(digits).replace(/\.0+$/, "");
  }

  init();
})();
