async function request(url, options = {}) {
  const res = await fetch(url, options);
  const text = await res.text();
  try {
    return JSON.parse(text);
  } catch {
    return { error: `响应解析失败 (${res.status})` };
  }
}

export const api = {
  get(url) {
    return request(url);
  },
  post(url, body) {
    return request(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  },
  del(url) {
    return request(url, { method: 'DELETE' });
  },
};

export const WEEKDAYS = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'];

export function weekdayCN(dateStr) {
  if (!dateStr) return '';
  return WEEKDAYS[new Date(`${dateStr}T00:00:00`).getDay()];
}

export function today() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}