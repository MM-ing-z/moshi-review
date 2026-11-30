function parseDate(s) {
  if (!s) return null;
  const d = new Date(`${String(s).slice(0, 10)}T00:00:00`);
  return Number.isNaN(d.getTime()) ? null : d;
}

function isWeekend(d) {
  const w = d.getDay();
  return w === 0 || w === 6;
}

function fmt(d) {
  const p = (v) => String(v).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function todayStr() {
  return fmt(new Date());
}

export function tradeDayNo(start, end) {
  const a = parseDate(start);
  if (!a) return 0;
  const b = parseDate(end) || parseDate(todayStr());
  if (!b || b < a) return 0;
  let n = 0;
  const cur = new Date(a.getTime());
  while (cur <= b) {
    if (!isWeekend(cur)) n += 1;
    cur.setDate(cur.getDate() + 1);
  }
  return n;
}

export function tradeDaysBack(n, end) {
  const b = parseDate(end) || parseDate(todayStr());
  if (!b || !n || n < 1) return todayStr();
  let count = 0;
  const cur = new Date(b.getTime());
  while (count < n) {
    if (!isWeekend(cur)) count += 1;
    if (count >= n) break;
    cur.setDate(cur.getDate() - 1);
  }
  return fmt(cur);
}

export function parseBasis(raw) {
  if (!raw) return [];
  try {
    const arr = JSON.parse(raw);
    return Array.isArray(arr) ? arr.filter(Boolean) : [];
  } catch {
    return raw ? [raw] : [];
  }
}

export function serializeBasis(arr) {
  return arr && arr.length ? JSON.stringify(arr) : '';
}

export function inRange(cycle, date) {
  if (!cycle || !date) return false;
  if (cycle.start_date && cycle.start_date > date) return false;
  if (cycle.end_date && cycle.end_date < date) return false;
  return true;
}

export function runningCycles(cycles) {
  return (cycles || []).filter((c) => !c.end_date);
}

export function dayNoWithin(cycle, date) {
  if (!cycle) return 0;
  return tradeDayNo(cycle.start_date, date);
}

export function convictionType(v) {
  return {
    安心持股: 'success',
    谨慎观察: 'warning',
    准备减仓: 'danger',
    已结束: 'info',
  }[v] || 'info';
}

export function statusOf(cycle) {
  if (!cycle) return { text: '未匹配周期', type: 'info' };
  if (!cycle.end_date) return { text: '进行中', type: 'success' };
  return { text: '已结束', type: 'info' };
}