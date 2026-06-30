(function () {
  // Python 脚本会把完整实验元数据写入 evsla_results.js，并挂载到 window.EVSLA_RESULTS。
  // 这个前端只负责展示仿真过程和结果，不在浏览器中重新计算成像。
  const data = window.EVSLA_RESULTS;
  if (!data) {
    document.body.innerHTML = "<main class='shell'><h1>EVSLA data not found</h1></main>";
    return;
  }

  const state = {
    scenarioIndex: 0,
  };

  const els = {
    runtime: document.getElementById("runtime"),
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

  const process = [
    ["阵列几何", "读取 antenna_locations_16.xlsx，按 1-9 天线连线定义镜像轴。"],
    ["频域采样", "生成 2.0-5.5 GHz 的 1001 点 multistatic S 参数。"],
    ["时域转换", "对每条 S 参数做 IFFT，得到论文 EVSLA 使用的时域信号。"],
    ["dCorr 统计", "生成 4 天线镜像统计场，计算左右侧多变量距离相关。"],
    ["残差校准", "用参考场残差决定异常侧和 top 统计场，降低阵列非完美镜像误差。"],
    ["反投影", "用异常通道频域残差做时延匹配反投影，并做 5 像素平滑。"],
  ];

  function init() {
    // 初始化参数栏、场景列表、流程说明，并默认显示第一个仿真场景。
    els.runtime.textContent = `${data.runtime_total_s.toFixed(1)} s`;
    els.paramAntennas.textContent = String(data.antenna_coordinates_m.length);
    els.paramFields.textContent = String(data.field_count_generated);
    els.paramTopFields.textContent = String(data.config.top_fields);
    els.paramPixel.textContent = `${(data.config.pixel_size_m * 1000).toFixed(0)} mm`;
    els.paramSmooth.textContent = `${data.config.smoothing_pixels} px`;
    renderScenarioButtons();
    renderProcess();
    selectScenario(0);
  }

  function renderScenarioButtons() {
    // 左侧按钮按场景生成，显示目标类型、直径和当前重建定位误差。
    els.scenarioList.innerHTML = "";
    data.scenarios.forEach((scenario, index) => {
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
    // 流程区与 Python 主流程一一对应，便于对照脚本和实验结果。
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
    const scenario = data.scenarios[index];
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

  function drawGeometry(scenario) {
    // Canvas 使用 Python 导出的 1-9 轴局部坐标，确保目标圆、天线和对称轴同坐标系。
    const canvas = els.geometryCanvas;
    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = "#101716";
    ctx.fillRect(0, 0, width, height);

    const antennas = data.antenna_coordinates_local_m.map((point) => [point[0], point[1]]);
    const maxX = Math.max(
      data.phantom.head_axis_radius_m,
      ...antennas.map((point) => Math.abs(point[0]))
    );
    const maxY = Math.max(
      data.phantom.head_half_width_m,
      ...antennas.map((point) => Math.abs(point[1]))
    );
    const scale = Math.min((width - 54) / (2 * maxX), (height - 54) / (2 * maxY));
    const toCanvas = (point) => [width / 2 + point[0] * scale, height / 2 - point[1] * scale];

    // 绘制顺序从背景到前景：网格、头颅轮廓、对称轴、真实目标、通道、天线编号。
    drawGrid(ctx, width, height);
    drawEllipse(ctx, toCanvas, data.phantom.head_axis_radius_m, data.phantom.head_half_width_m);
    drawAxis(ctx, toCanvas, maxX);
    drawTarget(ctx, toCanvas, scenario);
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

  function kindLabel(kind) {
    // 将机器可读类型转换成界面展示文本。
    return kind === "ischemic" ? "缺血" : "出血";
  }

  function formatCm(value) {
    // 指标缺失时显示占位符，避免 NaN 直接出现在界面中。
    if (!Number.isFinite(value)) return "--";
    return `${value.toFixed(2)} cm`;
  }

  init();
})();
