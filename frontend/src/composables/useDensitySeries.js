const SQRT_2PI = Math.sqrt(2 * Math.PI);

const toFiniteArray = (values = []) => {
  if (!Array.isArray(values)) return [];
  return values.map(v => Number(v)).filter(v => Number.isFinite(v));
};

export function computeHistogram(values, numBins = 40) {
  const vals = toFiniteArray(values);
  if (vals.length < 3) return [];

  let yMin = Math.min(...vals);
  let yMax = Math.max(...vals);

  if (Math.abs(yMax - yMin) < 1e-12) {
    const pad = Math.max(1e-6, Math.abs(yMin) * 0.01);
    yMin -= pad;
    yMax += pad;
  }

  const bins = Math.max(10, Number(numBins) || 40);
  const width = (yMax - yMin) / bins;
  const counts = new Array(bins).fill(0);

  vals.forEach(v => {
    let index = Math.floor((v - yMin) / width);
    if (index < 0) index = 0;
    if (index >= bins) index = bins - 1;
    counts[index] += 1;
  });

  return counts.map((count, i) => ({
    count,
    yLow: yMin + i * width,
    yHigh: yMin + (i + 1) * width
  }));
}

export function computeKDE(values, numPoints = 200) {
  const vals = toFiniteArray(values);
  if (vals.length < 5) return { yGrid: [], density: [] };

  const yMin = Math.min(...vals);
  const yMax = Math.max(...vals);
  if (!Number.isFinite(yMin) || !Number.isFinite(yMax) || Math.abs(yMax - yMin) < 1e-12) {
    return { yGrid: [], density: [] };
  }

  const n = vals.length;
  const mean = vals.reduce((acc, v) => acc + v, 0) / n;
  const variance = vals.reduce((acc, v) => acc + (v - mean) ** 2, 0) / n;
  const std = Math.sqrt(Math.max(variance, 0));

  let bw = std > 1e-12 ? 1.06 * std * Math.pow(n, -0.2) : (yMax - yMin) / 20;
  bw = Math.max(bw, (yMax - yMin) / 200);
  if (!Number.isFinite(bw) || bw <= 0) return { yGrid: [], density: [] };

  const points = Math.max(100, Number(numPoints) || 200);
  const step = (yMax - yMin) / (points - 1);
  const yGrid = [];
  const density = [];

  for (let i = 0; i < points; i += 1) {
    const y = yMin + step * i;
    let sum = 0;
    for (let j = 0; j < n; j += 1) {
      const z = (y - vals[j]) / bw;
      sum += Math.exp(-0.5 * z * z);
    }
    yGrid.push(y);
    density.push(sum / (n * bw * SQRT_2PI));
  }

  return { yGrid, density };
}

export function buildDensitySeries(values, axisIndex, groupName = 'main') {
  const vals = toFiniteArray(values);
  if (vals.length < 3) return [];

  const bins = computeHistogram(vals, 40);
  const { yGrid, density } = computeKDE(vals, 200);

  const histSeries = {
    name: `${groupName}_hist`,
    type: 'custom',
    xAxisIndex: axisIndex,
    yAxisIndex: axisIndex,
    silent: true,
    z: 1,
    data: bins.map(item => [item.count, item.yLow, item.yHigh]),
    renderItem: (params, api) => {
      const count = api.value(0);
      const yLow = api.value(1);
      const yHigh = api.value(2);

      const x0 = api.coord([0, yLow])[0];
      const x1 = api.coord([count, yLow])[0];
      const y0 = api.coord([0, yLow])[1];
      const y1 = api.coord([0, yHigh])[1];

      const rectShape = {
        x: Math.min(x0, x1),
        y: Math.min(y0, y1),
        width: Math.abs(x1 - x0),
        height: Math.max(1, Math.abs(y1 - y0))
      };
      return {
        type: 'rect',
        shape: rectShape,
        style: api.style({
          fill: '#9bbcf4',
          opacity: 0.45,
          stroke: '#9bbcf4'
        })
      };
    }
  };

  const kdeSeries = {
    name: `${groupName}_kde`,
    type: 'line',
    xAxisIndex: axisIndex,
    yAxisIndex: axisIndex,
    silent: true,
    showSymbol: false,
    z: 2,
    lineStyle: { width: 1.8, color: '#5470c6' },
    data: yGrid.map((y, i) => [density[i], y])
  };

  return density.length > 0 ? [histSeries, kdeSeries] : [histSeries];
}
