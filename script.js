const dataStatus = document.querySelector("#data-status");
const metricCards = document.querySelector("#metric-cards");
const dataTableWrapper = document.querySelector("#data-table-wrapper");
const dataHeadings = document.querySelector("#data-headings");
const dataRows = document.querySelector("#data-rows");

const fieldColors = ["#55d6be", "#8ba7ff", "#ffbd69", "#f28d9b", "#c79cff"];

function parseCsv(text) {
  if (text.charCodeAt(0) === 0xfeff) {
    text = text.slice(1);
  }

  const rows = [];
  let row = [];
  let value = "";
  let insideQuotes = false;

  for (let index = 0; index < text.length; index += 1) {
    const character = text[index];

    if (insideQuotes) {
      if (character === '"' && text[index + 1] === '"') {
        value += '"';
        index += 1;
      } else if (character === '"') {
        insideQuotes = false;
      } else {
        value += character;
      }
    } else if (character === '"') {
      insideQuotes = true;
    } else if (character === ",") {
      row.push(value);
      value = "";
    } else if (character === "\n" || character === "\r") {
      row.push(value);
      rows.push(row);
      row = [];
      value = "";
      if (character === "\r" && text[index + 1] === "\n") {
        index += 1;
      }
    } else {
      value += character;
    }
  }

  if (insideQuotes) {
    throw new Error("CSV contains an unclosed quoted field.");
  }
  if (value !== "" || row.length > 0) {
    row.push(value);
    rows.push(row);
  }

  return rows.filter((csvRow) => csvRow.some((cell) => cell !== ""));
}

function formatTimestamp(value) {
  const timestamp = new Date(value);
  if (Number.isNaN(timestamp.getTime())) {
    return value || "—";
  }

  return new Intl.DateTimeFormat("zh-TW", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(timestamp);
}

function fieldLabel(header) {
  const labels = {
    field1: "溫度",
    field2: "濕度",
    field3: "亮度",
  };

  return labels[header] ?? `欄位 ${header.slice(5)}`;
}

function createSparkline(values, color, label) {
  const width = 300;
  const height = 76;
  const padding = 5;
  const minimum = Math.min(...values);
  const maximum = Math.max(...values);
  const range = maximum - minimum || 1;
  const points = values.map((value, index) => {
    const x = padding + (index * (width - padding * 2)) / Math.max(values.length - 1, 1);
    const y = height - padding - ((value - minimum) / range) * (height - padding * 2);
    return `${x},${y}`;
  });

  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `${label}最近 ${values.length} 筆數據趨勢`);

  const baseline = document.createElementNS("http://www.w3.org/2000/svg", "path");
  baseline.setAttribute("d", `M 0 ${height - 1} H ${width}`);
  baseline.setAttribute("class", "sparkline-baseline");
  svg.append(baseline);

  const line = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
  line.setAttribute("points", points.join(" "));
  line.setAttribute("fill", "none");
  line.setAttribute("stroke", color);
  line.setAttribute("stroke-width", "3");
  line.setAttribute("stroke-linecap", "round");
  line.setAttribute("stroke-linejoin", "round");
  svg.append(line);

  const lastPoint = points.at(-1).split(",");
  const marker = document.createElementNS("http://www.w3.org/2000/svg", "circle");
  marker.setAttribute("cx", lastPoint[0]);
  marker.setAttribute("cy", lastPoint[1]);
  marker.setAttribute("r", "4");
  marker.setAttribute("fill", color);
  svg.append(marker);

  return svg;
}

function renderMetricCards(records, fieldHeaders) {
  for (const [index, header] of fieldHeaders.entries()) {
    const values = records
      .map((record) => record[header].trim())
      .filter((value) => value !== "")
      .map(Number)
      .filter(Number.isFinite);
    const latestValue = records.find((record) => record[header] !== "")?.[header] ?? "—";
    const label = fieldLabel(header);
    const color = fieldColors[index % fieldColors.length];

    const card = document.createElement("article");
    card.className = "metric-card";
    card.style.setProperty("--metric-color", color);

    const top = document.createElement("div");
    top.className = "metric-top";
    const name = document.createElement("h2");
    name.textContent = label;
    const indicator = document.createElement("span");
    indicator.className = "metric-indicator";
    indicator.setAttribute("aria-hidden", "true");
    top.append(name, indicator);

    const value = document.createElement("p");
    value.className = "metric-value";
    value.textContent = latestValue;

    const trend = document.createElement("div");
    trend.className = "metric-trend";
    if (values.length > 0) {
      trend.append(createSparkline(values, color, label));
    } else {
      trend.classList.add("metric-trend-empty");
      trend.textContent = "沒有數值紀錄";
    }

    const footer = document.createElement("p");
    footer.className = "metric-caption";
    footer.textContent = `最近趨勢 · ${values.length} 筆`;
    card.append(top, value, trend, footer);
    metricCards.append(card);
  }
}

function renderTable(headers, records) {
  const columns = headers.map((header) => {
    if (header === "created_at") {
      return [header, "時間"];
    }
    if (header === "entry_id") {
      return [header, "紀錄編號"];
    }
    if (/^field\d+$/.test(header)) {
      return [header, fieldLabel(header)];
    }
    return [header, header];
  });

  for (const [, label] of columns) {
    const heading = document.createElement("th");
    heading.scope = "col";
    heading.textContent = label;
    dataHeadings.append(heading);
  }

  for (const record of records) {
    const row = document.createElement("tr");
    for (const [key] of columns) {
      const cell = document.createElement("td");
      const value = record[key];
      if (key === "created_at") {
        const time = document.createElement("time");
        time.dateTime = value;
        time.textContent = formatTimestamp(value);
        cell.append(time);
      } else {
        cell.textContent = value === "" ? "—" : value;
      }
      row.append(cell);
    }
    dataRows.append(row);
  }
  dataTableWrapper.hidden = false;
}

async function loadThingSpeakData() {
  try {
    const response = await fetch("./thingspeak_data.csv", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`CSV request failed with status ${response.status}.`);
    }

    const [headers, ...csvRows] = parseCsv(await response.text());
    if (!headers || !headers.includes("created_at")) {
      throw new Error("CSV is missing the created_at column.");
    }

    const fieldHeaders = headers.filter((header) => /^field\d+$/.test(header));
    const records = csvRows.map((csvRow) => {
      return Object.fromEntries(
        headers.map((header, index) => [header, csvRow[index] ?? ""]),
      );
    });

    if (records.length === 0) {
      dataStatus.textContent = "CSV 目前沒有可顯示的紀錄。";
      return;
    }

    records.sort((left, right) => {
      const difference = Date.parse(left.created_at) - Date.parse(right.created_at);
      return Number.isNaN(difference) ? 0 : difference;
    });
    renderMetricCards(records, fieldHeaders);
    renderTable(headers, [...records].reverse());

    const latest = records.at(-1);
    dataStatus.textContent = `最新紀錄 · ${formatTimestamp(latest.created_at)} · 共 ${records.length} 筆`;
  } catch (error) {
    console.error("Unable to load ThingSpeak data:", error);
    dataStatus.textContent = "CSV 載入失敗，請稍後再試。";
  }
}

loadThingSpeakData();
