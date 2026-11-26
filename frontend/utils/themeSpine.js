import { ENV_COLOR, LIFECYCLE_COLOR } from '../constants/theme.js';

function dayDiff(from, to) {
  if (!from) return 0;
  const a = new Date(`${from}T00:00:00`);
  const b = to ? new Date(`${to}T00:00:00`) : new Date();
  if (Number.isNaN(a.getTime()) || Number.isNaN(b.getTime())) return 0;
  return Math.max(0, Math.round((b - a) / 86400000) + 1);
}

export function buildSpine(theme) {
  let phases = [];
  if (theme.phases) {
    try {
      const arr = JSON.parse(theme.phases);
      if (Array.isArray(arr)) phases = arr;
    } catch {
      phases = [];
    }
  }

  if (!phases.length) {
    if (!theme.start_date) return [];
    phases = [{ name: theme.lifecycle || '进行中', from: theme.start_date, to: '', note: '' }];
  }

  const sorted = phases
    .filter((p) => p.from)
    .sort((a, b) => (a.from < b.from ? -1 : 1));

  return sorted.map((p) => {
    const to = p.to || '';
    const days = dayDiff(p.from, to);
    return {
      ...p,
      to,
      days,
      ongoing: !p.to,
      color: LIFECYCLE_COLOR[p.name] || '#94a3b8',
      envColor: ENV_COLOR[p.env] || '#cbd5e1',
    };
  });
}

export function totalDays(spine) {
  return spine.reduce((s, p) => s + (p.days || 0), 0);
}

export function envBreakdown(theme) {
  const spine = buildSpine(theme);
  const agg = {};
  spine.forEach((p) => {
    const e = p.env || '未标注';
    agg[e] = (agg[e] || 0) + p.days;
  });
  return agg;
}