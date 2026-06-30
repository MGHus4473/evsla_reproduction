(function () {
  // Python 脚本或交互式后端会把实验元数据写入这个对象。
  // 页面只展示结果；新的仿真由 /api/run 后端接口执行。
  const initialData = window.EVSLA_RESULTS;
  if (!initialData) {
    document.body.innerHTML = "<main class='shell'><h1>EVSLA data not found</h1></main>";
    return;
  }

  let resultData = initialData;
  const TOP_FIELD_DISPLAY_LIMIT = 30;

  const state = {
    scenarioIndex: 0,
    running: false,
    axisEstimation: null,
    selectedAxisCandidateRank: 1,
  };

  const els = {
    runtime: document.getElementById("runtime"),
    statusSamples: document.getElementById("statusSamples"),
    statusBand: document.getElementById("statusBand"),
    runForm: document.getElementById("runForm"),
    runButton: document.getElementById("runButton"),
    estimateAxisButton: document.getElementById("estimateAxisButton"),
    runRealButton: document.getElementById("runRealButton"),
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
    couplingEps: document.getElementById("couplingEps"),
    skinRatio: document.getElementById("skinRatio"),
    skinEps: document.getElementById("skinEps"),
    skullRatio: document.getElementById("skullRatio"),
    skullEps: document.getElementById("skullEps"),
    csfRatio: document.getElementById("csfRatio"),
    csfEps: document.getElementById("csfEps"),
    healthyEps: document.getElementById("healthyEps"),
    bloodEps: document.getElementById("bloodEps"),
    ischemicEps: document.getElementById("ischemicEps"),
    antennaRadius: document.getElementById("antennaRadius"),
    antennaFile: document.getElementById("antennaFile"),
    fieldGeometryMode: document.getElementById("fieldGeometryMode"),
    colorMap: document.getElementById("colorMap"),
    colorLow: document.getElementById("colorLow"),
    colorMid: document.getElementById("colorMid"),
    colorHigh: document.getElementById("colorHigh"),
    axisMode: document.getElementById("axisMode"),
    axisAntennaA: document.getElementById("axisAntennaA"),
    axisAntennaB: document.getElementById("axisAntennaB"),
    realBackgroundEps: document.getElementById("realBackgroundEps"),
    realReconstructionMode: document.getElementById("realReconstructionMode"),
    realDataFile: document.getElementById("realDataFile"),
    realBackgroundFiles: document.getElementById("realBackgroundFiles"),
    realReciprocityThreshold: document.getElementById("realReciprocityThreshold"),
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
    paramAntennaRadius: document.getElementById("paramAntennaRadius"),
    paramFields: document.getElementById("paramFields"),
    paramTopFields: document.getElementById("paramTopFields"),
    paramPixel: document.getElementById("paramPixel"),
    paramSmooth: document.getElementById("paramSmooth"),
    processSteps: document.getElementById("processSteps"),
    fieldList: document.getElementById("fieldList"),
    geometryCanvas: document.getElementById("geometryCanvas"),
    tissueLegend: document.getElementById("tissueLegend"),
    axisEstimatePanel: document.getElementById("axisEstimatePanel"),
    axisEstimateSummary: document.getElementById("axisEstimateSummary"),
    axisEstimateSource: document.getElementById("axisEstimateSource"),
    axisEstimateCanvas: document.getElementById("axisEstimateCanvas"),
    axisCandidateList: document.getElementById("axisCandidateList"),
  };

  function init() {
    // 初始表单使用当前静态结果中的论文复现场景，便于直接微调。
    populateFormFromData(initialData);
    bindEvents();
    updateUi();
  }

  function bindEvents() {
    els.runForm.addEventListener("submit", runCustomSimulation);
    els.estimateAxisButton.addEventListener("click", estimateSymmetryAxis);
    els.runRealButton.addEventListener("click", runRealDataImaging);
    [els.colorLow, els.colorMid, els.colorHigh].forEach((input) => {
      input.addEventListener("input", () => {
        els.colorMap.value = "custom";
      });
    });
    els.resetButton.addEventListener("click", () => {
      resultData = initialData;
      state.scenarioIndex = 0;
      state.axisEstimation = null;
      state.selectedAxisCandidateRank = 1;
      populateFormFromData(initialData);
      renderAxisEstimation();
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
    els.couplingEps.value = formatInput(finiteOr(data.phantom.coupling_relative_permittivity, 45), 1);
    els.skinRatio.value = formatInput(layerRatioFromData(data.phantom, "skin", 0.04), 2);
    els.skinEps.value = formatInput(finiteOr(data.phantom.skin_relative_permittivity, 41), 1);
    els.skullRatio.value = formatInput(layerRatioFromData(data.phantom, "skull", 0.07), 2);
    els.skullEps.value = formatInput(finiteOr(data.phantom.skull_relative_permittivity, 12.5), 1);
    els.csfRatio.value = formatInput(layerRatioFromData(data.phantom, "csf", 0.03), 2);
    els.csfEps.value = formatInput(finiteOr(data.phantom.csf_relative_permittivity, 68), 1);
    els.healthyEps.value = formatInput(data.phantom.healthy_brain_relative_permittivity, 1);
    els.bloodEps.value = formatInput(data.phantom.blood_relative_permittivity, 1);
    els.ischemicEps.value = formatInput(data.phantom.ischemic_relative_permittivity, 1);
    els.antennaRadius.value = formatInput(antennaRingRadius(data) * 100, 1);
    els.fieldGeometryMode.value = data.config?.field_geometry_mode || "triangular";
    els.colorMap.value = data.config?.color_map || "magma";
    els.colorLow.value = data.config?.colorbar_low_color || "#000000";
    els.colorMid.value = data.config?.colorbar_mid_color || "#8a2fa8";
    els.colorHigh.value = data.config?.colorbar_high_color || "#fff2a8";
    els.axisMode.value = data.config?.axis_mode || data.symmetry_axis?.axis_mode || "line";
    const axisAntennas = data.config?.axis_antennas || data.symmetry_axis?.axis_antennas || [1, 9];
    els.axisAntennaA.value = String(axisAntennas[0] || 1);
    els.axisAntennaB.value = String(axisAntennas[1] || 9);
    els.realBackgroundEps.value = formatInput(data.phantom.healthy_brain_relative_permittivity, 1);
    els.realReconstructionMode.value = data.real_data?.reconstruction_mode || "evsla";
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
    els.paramAntennaRadius.textContent = `${(antennaRingRadius(resultData) * 100).toFixed(1)} cm`;
    els.paramFields.textContent = String(resultData.field_count_generated);
    els.paramTopFields.textContent = String(config.top_fields);
    els.paramPixel.textContent = `${(config.pixel_size_m * 1000).toFixed(0)} mm`;
    els.paramSmooth.textContent = `${config.smoothing_pixels} px`;
    if (resultData.interactive_run) {
      const runFolder = resultData.mode === "real_data" ? "real_runs" : "runs";
      els.summaryLink.href = `../results/${runFolder}/${resultData.interactive_run.run_id}/evsla_summary.json`;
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
      const targetText = scenario.has_target_marker === false
        ? "无仿真标记"
        : `${scenario.diameter_cm.toFixed(1)} cm`;
      button.innerHTML = `
        <strong>${scenario.label}</strong>
        <span><em>${kindLabel(scenario.target_kind)}</em><b>${targetText}</b></span>
        <span><em>error</em><b>${formatCm(scenario.metrics.localization_error_cm)}</b></span>
      `;
      button.addEventListener("click", () => selectScenario(index));
      els.scenarioList.appendChild(button);
    });
  }

  function renderProcess() {
    // 流程区与 Python 主流程一一对应，频段和采样点跟随当前结果刷新。
    const config = resultData.config;
    const fieldGeometryText =
      config.field_geometry_mode === "quadrilateral"
        ? "使用 xiangsidu.m 固定四边形候选场，并按当前对称轴生成镜像四边形统计场。"
        : "生成半侧四天线、同侧和跨轴轴锚定三角镜像统计场。";
    const realMode = resultData.real_data?.reconstruction_mode || "evsla";
    const realReconstructionSteps =
      realMode === "point"
        ? [
            ["点目标模型", "关闭统计场支持域和线段灵敏度，只用 tx-候选点-rx 双程相位匹配残差。"],
            ["反投影", "按通道残差能量加权累加自由空间点散射响应，输出单点定位图。"],
          ]
        : [
            ["dCorr 统计", `${fieldGeometryText} 计算左右侧多变量距离相关。`],
            ["统计场成像", "把 top 统计场的不相似度写入异常侧镜像区域，并做 5 像素平滑。"],
          ];
    const process =
      resultData.mode === "real_data"
        ? [
            ["真实数据", "读取 .txt 或 .mat；.txt 按自发自收占位行规则解析，.mat 读取 b_full 或 r/i 复数矩阵。"],
            ["背景参考", "优先平均上传的背景数据；未上传时用背景 εr 生成均匀参考场。"],
            ["频域采样", `使用真实文件中的 ${config.frequency_points} 个频点。`],
            ["通道策略", "先保留有向通道，只有互易性误差低于阈值时才合并正反向通道。"],
            ["残差校准", "按通道把背景参考谱复比例校准到真实测量谱，再计算残差。"],
            ...realReconstructionSteps,
          ]
        : [
      ["阵列几何", "读取默认或上传的 16 天线坐标表，按当前选择的对称轴规则建立镜像坐标。"],
      [
        "频域采样",
        `生成 ${(config.frequency_min_hz / 1e9).toFixed(1)}-${(
          config.frequency_max_hz / 1e9
        ).toFixed(1)} GHz 的 ${config.frequency_points} 点 multistatic S 参数。`,
      ],
      ["时域转换", "对每条 S 参数做 IFFT，得到论文 EVSLA 使用的时域信号。"],
      ["dCorr 统计", `${fieldGeometryText} 计算左右侧多变量距离相关。`],
      ["残差校准", "用参考场残差决定异常侧和 top 统计场，降低阵列非完美镜像误差。"],
      ["统计场成像", "将 top 镜像统计场的不相似度映射到异常侧区域，并做 5 像素平滑。"],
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
    els.resultImage.src = scenarioImageUrl(scenario);
    els.metricError.textContent = formatCm(scenario.metrics.localization_error_cm);
    els.metricSize.textContent = formatNumber(scenario.metrics.size_factor);
    els.metricPeak.textContent = formatNumber(scenario.metrics.peak_value);
    renderFieldList(scenario);
    drawGeometry(scenario);
    renderTissueLegend(scenario);
  }

  function scenarioImageUrl(scenario) {
    if (!resultData.interactive_run) {
      return scenario.image;
    }
    const version =
      resultData.interactive_run.generated_at_unix_s ||
      resultData.interactive_run.run_id ||
      Date.now();
    const separator = scenario.image.includes("?") ? "&" : "?";
    return `${scenario.image}${separator}v=${encodeURIComponent(version)}`;
  }

  function renderFieldList(scenario) {
    // 展示参与最终成像的 top EVSLA 统计场，以及它们对应的原始/镜像通道。
    if (!scenario.top_fields.length) {
      els.fieldList.innerHTML = "<div class='empty-state'>无统计场</div>";
      return;
    }
    els.fieldList.innerHTML = scenario.top_fields
      .slice(0, TOP_FIELD_DISPLAY_LIMIT)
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
    const antennaFile = els.antennaFile.files && els.antennaFile.files[0];
    if (antennaFile && !isAntennaTableFile(antennaFile)) {
      setRunMessage("天线坐标表必须是 .xlsx、.xls、.csv 或 .txt", true);
      return;
    }

    state.running = true;
    setButtonsDisabled(true);
    setRunMessage(antennaFile ? "读取天线坐标表..." : "仿真运行中...", false);
    try {
      if (antennaFile) {
        payload.antenna_file = await fileToPayload(antennaFile);
      }
      setRunMessage("仿真运行中...", false);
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
      setButtonsDisabled(false);
    }
  }

  async function estimateSymmetryAxis() {
    if (state.running) return;
    if (window.location.protocol === "file:") {
      setRunMessage("请通过 python server.py 打开页面", true);
      return;
    }
    const file = els.realDataFile.files && els.realDataFile.files[0];
    if (!file) {
      setRunMessage("请选择真实数据 .txt 或 .mat 文件", true);
      return;
    }
    if (!isRealDataFile(file)) {
      setRunMessage("真实数据文件必须是 .txt 或 .mat", true);
      return;
    }
    const backgroundFiles = Array.from(els.realBackgroundFiles.files || []);
    const invalidBackground = backgroundFiles.find((item) => !isRealDataFile(item));
    if (invalidBackground) {
      setRunMessage(`背景数据文件必须是 .txt 或 .mat：${invalidBackground.name}`, true);
      return;
    }
    const antennaFile = els.antennaFile.files && els.antennaFile.files[0];
    if (antennaFile && !isAntennaTableFile(antennaFile)) {
      setRunMessage("天线坐标表必须是 .xlsx、.xls、.csv 或 .txt", true);
      return;
    }
    const antennaRadiusCm = optionalNumberFromInput(els.antennaRadius);
    if (antennaRadiusCm !== null && (!Number.isFinite(antennaRadiusCm) || antennaRadiusCm <= 0)) {
      setRunMessage("天线圈半径必须大于 0", true);
      return;
    }

    state.running = true;
    setButtonsDisabled(true);
    setRunMessage("读取真实数据并估计对称轴...", false);
    try {
      const uploadedFile = await fileToPayload(file);
      const backgroundPayload = [];
      for (const backgroundFile of backgroundFiles) {
        backgroundPayload.push(await fileToPayload(backgroundFile));
      }
      const antennaPayload = antennaFile ? await fileToPayload(antennaFile) : null;
      const payload = {
        real: {
          sample_points: 8,
          axis_estimate_max_results: 8,
        },
        config: {
          antenna_ring_radius_cm: antennaRadiusCm,
        },
        ...uploadedFile,
        background_files: backgroundPayload,
      };
      if (antennaPayload) {
        payload.antenna_file = antennaPayload;
      }
      const response = await fetch("/api/estimate-axis", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const json = await response.json();
      if (!response.ok || !json.ok) {
        throw new Error(json.error || "对称轴估计接口返回错误");
      }
      state.axisEstimation = json.metadata;
      state.selectedAxisCandidateRank = 1;
      applyAxisCandidate(json.metadata.recommended, false);
      renderAxisEstimation();
      const recommended = json.metadata.recommended;
      setRunMessage(
        `已推荐对称轴：${axisModeLabel(recommended.axis_mode)} ${recommended.axis_antennas.join("-")}，综合评分 ${formatScore(recommended.score)}`,
        false
      );
    } catch (error) {
      setRunMessage(error.message || String(error), true);
    } finally {
      state.running = false;
      setButtonsDisabled(false);
    }
  }

  async function runRealDataImaging() {
    if (state.running) return;
    if (window.location.protocol === "file:") {
      setRunMessage("请通过 python server.py 打开页面", true);
      return;
    }
    const file = els.realDataFile.files && els.realDataFile.files[0];
    if (!file) {
      setRunMessage("请选择真实数据 .txt 或 .mat 文件", true);
      return;
    }
    if (!isRealDataFile(file)) {
      setRunMessage("真实数据文件必须是 .txt 或 .mat", true);
      return;
    }
    const backgroundFiles = Array.from(els.realBackgroundFiles.files || []);
    const invalidBackground = backgroundFiles.find((item) => !isRealDataFile(item));
    if (invalidBackground) {
      setRunMessage(`背景数据文件必须是 .txt 或 .mat：${invalidBackground.name}`, true);
      return;
    }
    const antennaFile = els.antennaFile.files && els.antennaFile.files[0];
    if (antennaFile && !isAntennaTableFile(antennaFile)) {
      setRunMessage("天线坐标表必须是 .xlsx、.xls、.csv 或 .txt", true);
      return;
    }
    const backgroundEps = numberFromInput(els.realBackgroundEps);
    if (!Number.isFinite(backgroundEps) || backgroundEps <= 0) {
      setRunMessage("背景 εr 必须是大于 0 的数字", true);
      return;
    }
    const displayAxis = displayAxisPayload();
    const displayAxisError = validateDisplayAxis(displayAxis);
    if (displayAxisError) {
      setRunMessage(displayAxisError, true);
      return;
    }
    state.running = true;
    setButtonsDisabled(true);
    setRunMessage("读取真实数据...", false);
    try {
      const uploadedFile = await fileToPayload(file);
      const backgroundPayload = [];
      for (const backgroundFile of backgroundFiles) {
        backgroundPayload.push(await fileToPayload(backgroundFile));
      }
      const antennaPayload = antennaFile ? await fileToPayload(antennaFile) : null;
      const payload = {
        real: {
          background_eps: backgroundEps,
          sample_points: 8,
          reciprocity_threshold: numberFromInput(els.realReciprocityThreshold),
          reconstruction_mode: els.realReconstructionMode.value,
        },
        config: {
          antenna_ring_radius_cm: optionalNumberFromInput(els.antennaRadius),
          ...displayAxis,
        },
        ...uploadedFile,
        background_files: backgroundPayload,
      };
      if (antennaPayload) {
        payload.antenna_file = antennaPayload;
      }
      setRunMessage("真实数据成像中...", false);
      const response = await fetch("/api/run-real", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const json = await response.json();
      if (!response.ok || !json.ok) {
        throw new Error(json.error || "真实数据接口返回错误");
      }
      resultData = json.metadata;
      state.scenarioIndex = 0;
      updateUi();
      const channelCount = resultData.real_data?.reciprocity_info?.analysis_channel_count ?? "--";
      const backgroundCount = resultData.real_data?.background_average_info?.background_file_count ?? 0;
      const modeLabel = resultData.real_data?.reconstruction_mode === "point" ? "点目标" : "EVSLA";
      setRunMessage(`真实数据完成：${modeLabel}，${channelCount} 个通道，${backgroundCount} 个背景参考`, false);
    } catch (error) {
      setRunMessage(error.message || String(error), true);
    } finally {
      state.running = false;
      setButtonsDisabled(false);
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
        head_axis_radius_cm: optionalNumberFromInput(els.headAxis),
        head_half_width_cm: optionalNumberFromInput(els.headWidth),
        coupling_eps: numberFromInput(els.couplingEps),
        skin_ratio: numberFromInput(els.skinRatio),
        skin_eps: numberFromInput(els.skinEps),
        skull_ratio: numberFromInput(els.skullRatio),
        skull_eps: numberFromInput(els.skullEps),
        csf_ratio: numberFromInput(els.csfRatio),
        csf_eps: numberFromInput(els.csfEps),
        healthy_eps: numberFromInput(els.healthyEps),
        blood_eps: numberFromInput(els.bloodEps),
        ischemic_eps: numberFromInput(els.ischemicEps),
      },
      config: {
        frequency_min_ghz: numberFromInput(els.freqMin),
        frequency_max_ghz: numberFromInput(els.freqMax),
        frequency_points: Math.round(numberFromInput(els.freqPoints)),
        antenna_ring_radius_cm: optionalNumberFromInput(els.antennaRadius),
        ...displayAxisPayload(),
      },
    };
  }

  function displayAxisPayload() {
    return {
      color_map: els.colorMap.value,
      colorbar_low_color: els.colorLow.value,
      colorbar_mid_color: els.colorMid.value,
      colorbar_high_color: els.colorHigh.value,
      field_geometry_mode: els.fieldGeometryMode.value,
      axis_mode: els.axisMode.value,
      axis_antenna_a: Math.round(numberFromInput(els.axisAntennaA)),
      axis_antenna_b: Math.round(numberFromInput(els.axisAntennaB)),
    };
  }

  function applyAxisCandidate(candidate, rerender = true) {
    if (!candidate) return;
    els.axisMode.value = candidate.axis_mode;
    els.axisAntennaA.value = String(candidate.axis_antennas[0]);
    els.axisAntennaB.value = String(candidate.axis_antennas[1]);
    state.selectedAxisCandidateRank = candidate.rank || 1;
    if (rerender) {
      renderAxisEstimation();
      setRunMessage(
        `已选择对称轴：${axisModeLabel(candidate.axis_mode)} ${candidate.axis_antennas.join("-")}`,
        false
      );
    }
  }

  function renderAxisEstimation() {
    const data = state.axisEstimation;
    if (!data) {
      els.axisEstimatePanel.classList.add("is-hidden");
      els.axisCandidateList.innerHTML = "";
      return;
    }
    els.axisEstimatePanel.classList.remove("is-hidden");
    const recommended = data.recommended;
    els.axisEstimateSummary.textContent = `推荐 ${axisModeLabel(recommended.axis_mode)} ${recommended.axis_antennas.join("-")} · 置信度 ${formatPercent(recommended.confidence)}`;
    els.axisEstimateSource.textContent = data.uses_background ? "背景区域对称评分" : "真实数据非异常区评分";
    els.axisCandidateList.innerHTML = data.candidates
      .map((candidate) => {
        const active = candidate.rank === state.selectedAxisCandidateRank ? " active" : "";
        return `
          <button class="axis-candidate-card${active}" type="button" data-rank="${candidate.rank}">
            <strong>#${candidate.rank} ${axisModeLabel(candidate.axis_mode)} ${candidate.axis_antennas.join("-")}</strong>
            <span><em>综合评分</em><b>${formatScore(candidate.score)}</b></span>
            <span><em>区域对称</em><b>${formatScore(candidate.imaging_symmetry_score)}</b></span>
            <span><em>非异常差异</em><b>${formatScore(candidate.non_anomaly_asymmetry_error)}</b></span>
            <span><em>非异常场</em><b>${candidate.non_anomaly_field_count}/${candidate.field_record_count}</b></span>
          </button>
        `;
      })
      .join("");
    els.axisCandidateList.querySelectorAll(".axis-candidate-card").forEach((button) => {
      button.addEventListener("click", () => {
        const rank = Number(button.getAttribute("data-rank"));
        const candidate = data.candidates.find((item) => item.rank === rank);
        applyAxisCandidate(candidate);
      });
    });
    drawAxisEstimation();
  }

  function drawAxisEstimation() {
    const data = state.axisEstimation;
    if (!data) return;
    const canvas = els.axisEstimateCanvas;
    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = "#101716";
    ctx.fillRect(0, 0, width, height);

    const selected =
      data.candidates.find((candidate) => candidate.rank === state.selectedAxisCandidateRank) ||
      data.recommended;
    const antennas = selected.antenna_coordinates_local_m.map((point) => [point[0], point[1]]);
    const centroid = [0, 0];
    const radii = antennas.map((point) => Math.hypot(point[0], point[1]));
    const radius = Math.max(...radii, 0.001);
    const scale = Math.min((width - 56) / (2.4 * radius), (height - 48) / (2.4 * radius));
    const toCanvas = (point) => [
      width / 2 + point[0] * scale,
      height / 2 - point[1] * scale,
    ];

    drawAxisEstimateGrid(ctx, width, height);
    drawAxisEstimateRing(ctx, toCanvas, antennas, centroid);
    drawAxisEstimateFields(ctx, toCanvas, selected);
    drawAxisEstimateSelectedAxis(ctx, toCanvas, radius);
    drawAxisEstimateAntennas(ctx, toCanvas, antennas);
    drawAxisEstimateCenter(ctx, toCanvas, centroid);
    drawAxisEstimateOverlay(ctx, selected);
  }

  function drawAxisEstimateGrid(ctx, width, height) {
    ctx.save();
    ctx.strokeStyle = "rgba(216, 236, 232, 0.07)";
    ctx.lineWidth = 1;
    for (let x = 24; x < width; x += 32) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, height);
      ctx.stroke();
    }
    for (let y = 24; y < height; y += 32) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(width, y);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawAxisEstimateRing(ctx, toCanvas, antennas, centroid) {
    const ordered = [...antennas].sort(
      (a, b) => Math.atan2(a[1] - centroid[1], a[0] - centroid[0]) - Math.atan2(b[1] - centroid[1], b[0] - centroid[0])
    );
    ctx.save();
    ctx.strokeStyle = "rgba(118, 198, 192, 0.22)";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ordered.forEach((point, index) => {
      const [x, y] = toCanvas(point);
      if (index === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.closePath();
    ctx.stroke();
    ctx.restore();
  }

  function drawAxisEstimateSelectedAxis(ctx, toCanvas, radius) {
    const a = toCanvas([-radius * 1.2, 0]);
    const b = toCanvas([radius * 1.2, 0]);
    ctx.save();
    ctx.strokeStyle = "#76c6c0";
    ctx.lineWidth = 2.6;
    ctx.setLineDash([7, 5]);
    ctx.beginPath();
    ctx.moveTo(a[0], a[1]);
    ctx.lineTo(b[0], b[1]);
    ctx.stroke();
    ctx.restore();
  }

  function drawAxisEstimateFields(ctx, toCanvas, candidate) {
    const drawField = (field, color, alpha) => {
      [field.negative_polygon_local_m, field.positive_polygon_local_m].forEach((polygon) => {
        if (!polygon || polygon.length < 3) return;
        ctx.save();
        ctx.fillStyle = color;
        ctx.strokeStyle = color;
        ctx.globalAlpha = alpha;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        polygon.forEach((point, index) => {
          const [x, y] = toCanvas(point);
          if (index === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.closePath();
        ctx.fill();
        ctx.globalAlpha = Math.min(alpha + 0.18, 0.72);
        ctx.stroke();
        ctx.restore();
      });
    };
    (candidate.non_anomaly_fields || []).slice(0, 5).forEach((field) => drawField(field, "#76c6c0", 0.13));
    (candidate.asymmetric_fields || []).slice(0, 3).forEach((field) => drawField(field, "#d95d39", 0.10));
  }

  function drawAxisEstimateAntennas(ctx, toCanvas, antennas) {
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "10px Aptos, Segoe UI, sans-serif";
    antennas.forEach((point, index) => {
      const [x, y] = toCanvas(point);
      ctx.fillStyle = "#e8f5ee";
      ctx.strokeStyle = "#0b1c1f";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.arc(x, y, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#17201f";
      ctx.fillText(String(index + 1), x, y + 0.3);
    });
    ctx.restore();
  }

  function drawAxisEstimateCenter(ctx, toCanvas, centroid) {
    const [x, y] = toCanvas(centroid);
    ctx.save();
    ctx.strokeStyle = "rgba(255, 255, 255, 0.72)";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(x - 6, y);
    ctx.lineTo(x + 6, y);
    ctx.moveTo(x, y - 6);
    ctx.lineTo(x, y + 6);
    ctx.stroke();
    ctx.restore();
  }

  function drawAxisEstimateOverlay(ctx, candidate) {
    const lines = [
      `${axisModeLabel(candidate.axis_mode)} ${candidate.axis_antennas.join("-")}`,
      `综合评分 ${formatScore(candidate.score)}`,
      `区域对称 ${formatScore(candidate.imaging_symmetry_score)}`,
      `非异常场 ${candidate.non_anomaly_field_count}/${candidate.field_record_count}`,
    ];
    ctx.save();
    ctx.fillStyle = "rgba(16, 23, 22, 0.72)";
    ctx.strokeStyle = "rgba(118, 198, 192, 0.26)";
    ctx.lineWidth = 1;
    ctx.fillRect(12, 12, 170, 86);
    ctx.strokeRect(12, 12, 170, 86);
    ctx.fillStyle = "#e8f5ee";
    ctx.font = "11px Aptos, Segoe UI, sans-serif";
    lines.forEach((line, index) => {
      ctx.fillText(line, 24, 34 + index * 16);
    });
    ctx.restore();
  }

  function validatePayload(payload) {
    if (payload.config.frequency_max_ghz <= payload.config.frequency_min_ghz) {
      return "最大频率必须大于最小频率";
    }
    const headAxisCm = payload.phantom.head_axis_radius_cm;
    const headWidthCm = payload.phantom.head_half_width_cm;
    if (headAxisCm !== null && (!Number.isFinite(headAxisCm) || headAxisCm <= 0)) {
      return "头颅 axis 半轴必须是大于 0 的数字";
    }
    if (headWidthCm !== null && (!Number.isFinite(headWidthCm) || headWidthCm <= 0)) {
      return "头颅 left-right 半轴必须是大于 0 的数字";
    }
    const antennaRadiusCm = payload.config.antenna_ring_radius_cm;
    const axisError = validateDisplayAxis(payload.config);
    if (axisError) {
      return axisError;
    }
    const uploadedAntennaWithUnknownRadius = Boolean(els.antennaFile.files && els.antennaFile.files[0] && antennaRadiusCm === null);
    const knownAntennaRadiusCm = antennaRadiusCm ?? (uploadedAntennaWithUnknownRadius ? null : antennaRingRadius(resultData) * 100);
    if (antennaRadiusCm !== null) {
      if (!Number.isFinite(antennaRadiusCm) || antennaRadiusCm <= 0) {
        return "天线圈半径必须大于 0";
      }
    }
    if (knownAntennaRadiusCm !== null) {
      if (headAxisCm !== null && headAxisCm > knownAntennaRadiusCm) {
        return "头颅 axis 半轴不能超过天线半径";
      }
      if (headWidthCm !== null && headWidthCm > knownAntennaRadiusCm) {
        return "头颅 left-right 半轴不能超过天线半径";
      }
    }
    const resolvedHeadAxisCm = headAxisCm ?? knownAntennaRadiusCm;
    const resolvedHeadWidthCm = headWidthCm ?? knownAntennaRadiusCm;
    if (resolvedHeadAxisCm !== null && resolvedHeadWidthCm !== null) {
      const axis = payload.scenario.center_axis_cm / resolvedHeadAxisCm;
      const side = payload.scenario.center_side_cm / resolvedHeadWidthCm;
      if (axis * axis + side * side > 0.95) {
        return "异常中心过于接近或超出头颅边界";
      }
    }
    const ratioError = validateLayerRatios(payload.phantom);
    if (ratioError) {
      return ratioError;
    }
    const epsError = validatePermittivities(payload.phantom);
    if (epsError) {
      return epsError;
    }
    return "";
  }

  function validateDisplayAxis(config) {
    const colorMaps = new Set(["magma", "viridis", "plasma", "inferno", "cividis", "turbo", "gray", "custom"]);
    if (!colorMaps.has(config.color_map)) {
      return "色条配色无效";
    }
    const hexPattern = /^#[0-9a-fA-F]{6}$/;
    if (![config.colorbar_low_color, config.colorbar_mid_color, config.colorbar_high_color].every((value) => hexPattern.test(value))) {
      return "自定义色条颜色必须是 #RRGGBB";
    }
    if (!["triangular", "quadrilateral"].includes(config.field_geometry_mode)) {
      return "统计场几何无效";
    }
    if (!["line", "center"].includes(config.axis_mode)) {
      return "对称轴模式无效";
    }
    const a = config.axis_antenna_a;
    const b = config.axis_antenna_b;
    if (!Number.isInteger(a) || !Number.isInteger(b) || a < 1 || a > 16 || b < 1 || b > 16) {
      return "对称轴天线编号必须是 1 到 16 的整数";
    }
    if (a === b) {
      return "对称轴需要选择两个不同天线";
    }
    return "";
  }

  function validateLayerRatios(phantom) {
    const ratios = [
      ["皮肤比例", phantom.skin_ratio],
      ["颅骨比例", phantom.skull_ratio],
      ["脑脊液比例", phantom.csf_ratio],
    ];
    for (const [label, value] of ratios) {
      if (!Number.isFinite(value) || value < 0 || value >= 1) {
        return `${label}必须在 0 到 1 之间，且不能等于 1`;
      }
    }
    const sum = phantom.skin_ratio + phantom.skull_ratio + phantom.csf_ratio;
    if (sum >= 1) {
      return "皮肤、颅骨和脑脊液比例之和必须小于 1";
    }
    return "";
  }

  function validatePermittivities(phantom) {
    const values = [
      ["耦合介质 εr", phantom.coupling_eps],
      ["皮肤 εr", phantom.skin_eps],
      ["颅骨 εr", phantom.skull_eps],
      ["脑脊液 εr", phantom.csf_eps],
      ["正常脑 εr", phantom.healthy_eps],
      ["出血 εr", phantom.blood_eps],
      ["缺血 εr", phantom.ischemic_eps],
    ];
    for (const [label, value] of values) {
      if (!Number.isFinite(value) || value <= 0) {
        return `${label}必须是大于 0 的数字`;
      }
    }
    return "";
  }

  function drawGeometry(scenario) {
    // Canvas 使用 Python 导出的当前对称轴局部坐标，确保目标圆、天线和对称轴同坐标系。
    const canvas = els.geometryCanvas;
    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = "#101716";
    ctx.fillRect(0, 0, width, height);

    const antennas = resultData.antenna_coordinates_local_m.map((point) => [point[0], point[1]]);
    const previewLayers = brainLayerDefinitions(resultData.phantom, null);
    const maxX = Math.max(
      resultData.phantom.head_axis_radius_m,
      ...previewLayers.map((layer) => layer.axisRadius || 0),
      ...antennas.map((point) => Math.abs(point[0]))
    );
    const maxY = Math.max(
      resultData.phantom.head_half_width_m,
      ...previewLayers.map((layer) => layer.halfWidth || 0),
      ...antennas.map((point) => Math.abs(point[1]))
    );
    const scale = Math.min((width - 54) / (2 * maxX), (height - 54) / (2 * maxY));
    const toCanvas = (point) => [width / 2 + point[0] * scale, height / 2 - point[1] * scale];

    // 绘制顺序从背景到前景：网格、分层头模、对称轴、真实目标、通道、天线编号。
    drawGrid(ctx, width, height);
    drawLayeredBrain(ctx, toCanvas, resultData.phantom);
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

  function drawLayeredBrain(ctx, toCanvas, phantom) {
    // 外到内依次绘制耦合介质、皮肤、颅骨、脑脊液和正常脑组织。
    ctx.save();
    brainLayerDefinitions(phantom, null).forEach((layer) => {
      drawTissueEllipse(ctx, toCanvas, layer);
    });
    ctx.restore();
  }

  function drawTissueEllipse(ctx, toCanvas, layer) {
    const center = toCanvas([0, 0]);
    const rx = Math.abs(toCanvas([layer.axisRadius, 0])[0] - center[0]);
    const ry = Math.abs(toCanvas([0, layer.halfWidth])[1] - center[1]);
    ctx.save();
    ctx.fillStyle = layer.fill;
    ctx.strokeStyle = layer.stroke;
    ctx.lineWidth = layer.lineWidth;
    ctx.beginPath();
    ctx.ellipse(center[0], center[1], rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function brainLayerDefinitions(phantom, scenario) {
    const headAxis = finiteOr(phantom.head_axis_radius_m, 0.10);
    const headWidth = finiteOr(phantom.head_half_width_m, 0.08);
    const skinRatio = layerRatioFromData(phantom, "skin", 0.04);
    const skullRatio = layerRatioFromData(phantom, "skull", 0.07);
    const csfRatio = layerRatioFromData(phantom, "csf", 0.03);
    const brainRatio = Math.max(1 - skinRatio - skullRatio - csfRatio, 0);
    const referenceRadius = Math.max(Math.min(headAxis, headWidth), 0.001);
    const skin = finiteOr(phantom.skin_thickness_m, skinRatio * referenceRadius);
    const skull = finiteOr(phantom.skull_thickness_m, skullRatio * referenceRadius);
    const csf = finiteOr(phantom.csf_thickness_m, csfRatio * referenceRadius);
    const minRadius = 0.004;
    const inset = (total) => ({
      axisRadius: Math.max(headAxis - total, minRadius),
      halfWidth: Math.max(headWidth - total, minRadius),
    });
    const couplingPad = Math.max(0.012, (skin + skull + csf) * 0.65);
    const layers = [
      {
        key: "coupling",
        label: "耦合介质",
        value: `εr ${formatNumber(finiteOr(phantom.coupling_relative_permittivity, 45))}`,
        axisRadius: headAxis + couplingPad,
        halfWidth: headWidth + couplingPad,
        fill: "rgba(58, 144, 161, 0.20)",
        stroke: "rgba(125, 220, 226, 0.30)",
        legendColor: "#3a90a1",
        lineWidth: 1.4,
      },
      {
        key: "skin",
        label: "皮肤层",
        value: `${formatRatio(skinRatio)} · ${formatMm(skin)} · εr ${formatNumber(finiteOr(phantom.skin_relative_permittivity, 41))}`,
        axisRadius: headAxis,
        halfWidth: headWidth,
        fill: "rgba(228, 125, 103, 0.48)",
        stroke: "rgba(248, 174, 146, 0.72)",
        legendColor: "#e47d67",
        lineWidth: 1.4,
      },
      {
        key: "skull",
        label: "颅骨层",
        value: `${formatRatio(skullRatio)} · ${formatMm(skull)} · εr ${formatNumber(finiteOr(phantom.skull_relative_permittivity, 12.5))}`,
        ...inset(skin),
        fill: "rgba(228, 210, 162, 0.58)",
        stroke: "rgba(250, 235, 196, 0.70)",
        legendColor: "#e4d2a2",
        lineWidth: 1.3,
      },
      {
        key: "csf",
        label: "脑脊液",
        value: `${formatRatio(csfRatio)} · ${formatMm(csf)} · εr ${formatNumber(finiteOr(phantom.csf_relative_permittivity, 68))}`,
        ...inset(skin + skull),
        fill: "rgba(90, 184, 213, 0.48)",
        stroke: "rgba(146, 225, 240, 0.68)",
        legendColor: "#5ab8d5",
        lineWidth: 1.2,
      },
      {
        key: "brain",
        label: "正常脑组织",
        value: `${formatRatio(brainRatio)} · εr ${formatNumber(phantom.healthy_brain_relative_permittivity)}`,
        ...inset(skin + skull + csf),
        fill: "rgba(176, 89, 118, 0.58)",
        stroke: "rgba(235, 146, 166, 0.72)",
        legendColor: "#b05976",
        lineWidth: 1.5,
      },
    ];

    if (scenario && scenario.has_target_marker !== false) {
      const targetValue =
        scenario.target_kind === "ischemic"
          ? `εr ${formatNumber(phantom.ischemic_relative_permittivity)}`
          : `εr ${formatNumber(phantom.blood_relative_permittivity)}`;
      layers.push({
        key: "target",
        label: scenario.target_kind === "ischemic" ? "缺血区域" : "出血区域",
        value: targetValue,
        legendColor: scenario.target_kind === "ischemic" ? "#69a7ff" : "#ff6b57",
      });
    }
    return layers;
  }

  function drawAxis(ctx, toCanvas, maxX) {
    // y=0 即当前对称轴，在局部坐标中作为左右镜像轴。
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
    // 仿真真实异常区域用于和成像亮区直接对照；出血/缺血使用不同颜色。
    if (scenario.has_target_marker === false || !Number.isFinite(scenario.diameter_cm) || scenario.diameter_cm <= 0) {
      return;
    }
    const center = toCanvas([
      scenario.local_center_cm[0] / 100,
      scenario.local_center_cm[1] / 100,
    ]);
    const edge = toCanvas([
      scenario.local_center_cm[0] / 100 + scenario.diameter_cm / 200,
      scenario.local_center_cm[1] / 100,
    ]);
    const targetColor = scenario.target_kind === "ischemic" ? "#69a7ff" : "#ff6b57";
    ctx.save();
    ctx.strokeStyle = targetColor;
    ctx.fillStyle = scenario.target_kind === "ischemic" ? "rgba(105, 167, 255, 0.16)" : "rgba(255, 107, 87, 0.17)";
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.arc(center[0], center[1], Math.abs(edge[0] - center[0]), 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function renderTissueLegend(scenario) {
    const layers = brainLayerDefinitions(resultData.phantom, scenario);
    els.tissueLegend.innerHTML = "";
    layers.forEach((layer) => {
      const item = document.createElement("div");
      item.className = "tissue-item";
      const swatch = document.createElement("span");
      swatch.className = "tissue-swatch";
      swatch.style.backgroundColor = layer.legendColor;
      const label = document.createElement("span");
      label.textContent = layer.label;
      const value = document.createElement("strong");
      value.textContent = layer.value;
      item.append(swatch, label, value);
      els.tissueLegend.appendChild(item);
    });
  }

  function drawFieldPolygons(ctx, toCanvas, scenario) {
    // 浅蓝区域表示 top 统计场的实际几何支持域；轴锚定三角场会显示为三角形。
    ctx.save();
    scenario.top_fields.slice(0, TOP_FIELD_DISPLAY_LIMIT).forEach((field, index) => {
      if (!field.polygon_local_cm || field.polygon_local_cm.length < 3) return;
      const alpha = Math.max(0.045, 0.18 - index * 0.006);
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
    scenario.top_fields.slice(0, TOP_FIELD_DISPLAY_LIMIT).forEach((field, index) => {
      const alpha = Math.max(0.08, 0.48 - index * 0.014);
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

  function setButtonsDisabled(disabled) {
    els.runButton.disabled = disabled;
    els.estimateAxisButton.disabled = disabled;
    els.runRealButton.disabled = disabled;
    els.resetButton.disabled = disabled;
  }

  function kindLabel(kind) {
    // 将机器可读类型转换成界面展示文本。
    if (kind === "real_data") return "真实数据";
    return kind === "ischemic" ? "缺血" : "出血";
  }

  function formatCm(value) {
    // 指标缺失时显示占位符，避免 NaN 直接出现在界面中。
    if (!Number.isFinite(value)) return "--";
    return `${value.toFixed(2)} cm`;
  }

  function formatNumber(value) {
    if (!Number.isFinite(value)) return "--";
    return value.toFixed(2);
  }

  function formatScore(value) {
    if (!Number.isFinite(value)) return "--";
    return value.toFixed(3);
  }

  function formatPercent(value) {
    if (!Number.isFinite(value)) return "--";
    return `${(value * 100).toFixed(1)}%`;
  }

  function axisModeLabel(mode) {
    return mode === "center" ? "中点轴" : "连线轴";
  }

  function formatMm(value) {
    if (!Number.isFinite(value)) return "--";
    return `${(value * 1000).toFixed(1)} mm`;
  }

  function formatRatio(value) {
    if (!Number.isFinite(value)) return "--";
    return `${(value * 100).toFixed(0)}%`;
  }

  function finiteOr(value, fallback) {
    return Number.isFinite(value) ? value : fallback;
  }

  function layerRatioFromData(phantom, key, fallback) {
    const direct = phantom?.[`${key}_thickness_ratio`];
    if (Number.isFinite(direct)) {
      return direct;
    }
    const axis = finiteOr(phantom?.head_axis_radius_m, 0.10);
    const width = finiteOr(phantom?.head_half_width_m, 0.08);
    const reference = Math.max(Math.min(axis, width), 0.001);
    const thickness = phantom?.[`${key}_thickness_m`];
    if (Number.isFinite(thickness)) {
      return Math.max(thickness / reference, 0);
    }
    return fallback;
  }

  function antennaRingRadius(data) {
    if (Number.isFinite(data.config?.antenna_ring_radius_m)) {
      return data.config.antenna_ring_radius_m;
    }
    if (Number.isFinite(data.antenna_geometry?.target_radius_m)) {
      return data.antenna_geometry.target_radius_m;
    }
    const points = data.antenna_coordinates_local_m || [];
    const radii = points.map((point) => Math.hypot(point[0], point[1]));
    return Math.max(...radii, 0);
  }

  function numberFromInput(input) {
    return Number(input.value);
  }

  function optionalNumberFromInput(input) {
    return input.value.trim() === "" ? null : Number(input.value);
  }

  function isRealDataFile(file) {
    const name = file.name.toLowerCase();
    return name.endsWith(".txt") || name.endsWith(".mat");
  }

  function isAntennaTableFile(file) {
    const name = file.name.toLowerCase();
    return name.endsWith(".xlsx") || name.endsWith(".xls") || name.endsWith(".csv") || name.endsWith(".txt");
  }

  async function fileToPayload(file) {
    const buffer = await file.arrayBuffer();
    const bytes = new Uint8Array(buffer);
    const chunkSize = 32768;
    let binary = "";
    for (let index = 0; index < bytes.length; index += chunkSize) {
      binary += String.fromCharCode(...bytes.subarray(index, index + chunkSize));
    }
    return {
      file_name: file.name,
      file_data_base64: window.btoa(binary),
    };
  }

  function formatInput(value, digits) {
    return Number(value).toFixed(digits).replace(/\.0+$/, "");
  }

  init();
})();
