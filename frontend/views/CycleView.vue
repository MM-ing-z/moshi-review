<script setup>
import { computed, onMounted, reactive, ref } from 'vue';
import { Refresh, Search, ArrowDown, ArrowUp } from '@element-plus/icons-vue';
import { api } from '../api.js';
import { parseBasis, tradeDayNo, tradeDaysBack, todayStr, convictionType } from '../utils/cycle.js';

defineProps({
  meta: { type: Object, required: true },
});

const cycles = ref([]);
const loading = ref(false);

const dayDetails = reactive({});
const dayLoading = reactive({});
const expanded = reactive({});

function defaultRange() {
  const running = cycles.value.find((c) => !c.end_date);
  if (running) {
    return [running.start_date, running.end_date || todayStr()];
  }
  return [tradeDaysBack(20, todayStr()), todayStr()];
}

const queryRange = ref([tradeDaysBack(20, todayStr()), todayStr()]);
const queryResult = ref([]);
const activePreset = ref('cycle');

const fromDate = computed({
  get: () => queryRange.value[0],
  set: (v) => {
    queryRange.value = [v, queryRange.value[1]];
    activePreset.value = '';
  },
});

const toDate = computed({
  get: () => queryRange.value[1],
  set: (v) => {
    queryRange.value = [queryRange.value[0], v];
    activePreset.value = '';
  },
});

async function loadCycles() {
  loading.value = true;
  try {
    const list = await api.get('/api/cycles');
    cycles.value = (Array.isArray(list) ? list : []).map((c) => ({
      ...c,
      basis: parseBasis(c.basis),
    }));
  } finally {
    loading.value = false;
  }
}

function applyPreset(key) {
  activePreset.value = key;
  if (key === 'cycle') {
    queryRange.value = defaultRange();
  } else {
    const n = Number(key);
    queryRange.value = [tradeDaysBack(n, todayStr()), todayStr()];
  }
  doQuery();
}

function doQuery() {
  if (!queryRange.value || queryRange.value.length !== 2) {
    queryResult.value = [];
    return;
  }
  const [from, to] = queryRange.value;
  if (!from || !to) {
    queryResult.value = [];
    return;
    }
  const lo = from <= to ? from : to;
  const hi = from <= to ? to : from;

  const hits = [];
  cycles.value.forEach((c, idx) => {
    const cStart = c.start_date;
    const cEnd = c.end_date || todayStr();
    if (cStart > hi) return;
    if (cEnd < lo) return;
    const segFrom = cStart > lo ? cStart : lo;
    const segTo = cEnd < hi ? cEnd : hi;
    hits.push({
      index: idx + 1,
      ...c,
      seg_from: segFrom,
      seg_to: segTo,
      seg_days: tradeDayNo(segFrom, segTo),
      day_at_from: tradeDayNo(cStart, segFrom),
      day_at_to: tradeDayNo(cStart, segTo),
      cycle_total: tradeDayNo(cStart, cEnd),
      running: !c.end_date,
    });
  });
  queryResult.value = hits;
}

async function loadDays(c) {
  const key = c.id;
  dayLoading[key] = true;
  try {
    const res = await api.get(
      `/api/cycle-days?start=${c.start_date}&end=${c.end_date || todayStr()}`,
    );
    dayDetails[key] = (res && res.days) || [];
  } finally {
    dayLoading[key] = false;
  }
}

async function toggleDays(c) {
  const key = c.id;
  if (expanded[key]) {
    expanded[key] = false;
    return;
  }
  expanded[key] = true;
  if (!dayDetails[key]) await loadDays(c);
}

function fmtNum(v, digits = 2) {
  const n = Number(v);
  if (!Number.isFinite(n) || n === 0) return '—';
  return digits > 0 ? n.toFixed(digits) : String(Math.round(n));
}

function pctClass(v) {
  const n = Number(v);
  if (!Number.isFinite(n) || n === 0) return '';
  return n > 0 ? 'up' : 'down';
}

onMounted(async () => {
  await loadCycles();
  queryRange.value = defaultRange();
  doQuery();
});
</script>

<template>
  <div v-loading="loading">
    <div class="page-top">
      <div class="page-title-block">
        <span class="page-title">周期分析</span>
        <span class="page-sub">
          按时间段查询行情周期与运行进度；周期的填写与新建在「复盘日志」页的大盘周期位置卡片中完成
        </span>
      </div>
      <div class="top-actions">
        <el-button size="small" plain @click="loadCycles">
          <el-icon><Refresh /></el-icon>
          <span>刷新</span>
        </el-button>
      </div>
    </div>

    <el-card shadow="never" class="query-card">
      <template #header>
        <div class="card-head">
          <span class="card-title">按时间段查询周期阶段</span>
          <span class="card-sub">选择起止日期，查看该时间段内覆盖了哪些周期、各自运行到第几天</span>
        </div>
      </template>
      <div class="query-bar">
        <el-date-picker
          v-model="fromDate"
          type="date"
          value-format="YYYY-MM-DD"
          format="YYYY/MM/DD"
          placeholder="开始日期"
          :clearable="false"
          size="small"
          style="width: 140px"
        />
        <span class="range-sep">至</span>
        <el-date-picker
          v-model="toDate"
          type="date"
          value-format="YYYY-MM-DD"
          format="YYYY/MM/DD"
          placeholder="结束日期"
          :clearable="false"
          size="small"
          style="width: 140px"
        />
        <el-button type="primary" size="small" :icon="Search" @click="doQuery">查询</el-button>
        <el-radio-group v-model="activePreset" size="small" @change="applyPreset">
          <el-radio-button value="cycle">当前周期</el-radio-button>
          <el-radio-button value="5">近5日</el-radio-button>
          <el-radio-button value="10">近10日</el-radio-button>
          <el-radio-button value="20">近20日</el-radio-button>
        </el-radio-group>
        <span class="query-count">共 {{ queryResult.length }} 个周期</span>
      </div>

      <div v-if="queryResult.length > 0" class="query-results">
        <div v-for="r in queryResult" :key="r.id" class="query-result">
          <div class="qr-day">
            <span class="qr-day-num">{{ r.day_at_to }}</span>
            <span class="qr-day-unit">第 {{ r.day_at_from }} → {{ r.day_at_to }} 天</span>
          </div>
          <div class="qr-body">
            <div class="qr-row">
              <span class="qr-index">周期 {{ r.index }}</span>
              <span class="qr-range">{{ r.start_date }} ~ {{ r.end_date || '至今' }}</span>
              <el-tag v-if="r.running" type="success" effect="plain" round size="small">进行中</el-tag>
              <el-tag v-else type="info" effect="plain" round size="small">已结束</el-tag>
            </div>
            <div class="qr-row">
              <span class="qr-label">本段覆盖</span>
              <span class="qr-range">{{ r.seg_from }} ~ {{ r.seg_to }}</span>
              <span class="qr-label">共 {{ r.seg_days }} 个交易日</span>
              <span class="qr-label">；该周期全程 {{ r.cycle_total }} 个交易日</span>
            </div>
            <div class="qr-row">
              <span class="qr-label">持续性判断</span>
              <el-tag :type="convictionType(r.conviction)" effect="dark" round size="small">
                {{ r.conviction || '未判断' }}
              </el-tag>
            </div>
            <div class="qr-row">
              <span class="qr-label">底部依据</span>
              <span class="qr-basis">
                <el-tag
                  v-for="b in r.basis"
                  :key="b"
                  type="warning"
                  effect="plain"
                  size="small"
                  round
                  class="basis-tag"
                >{{ b }}</el-tag>
                <span v-if="r.basis.length === 0" class="qr-muted">未填写</span>
              </span>
            </div>
            <div v-if="r.note" class="qr-row">
              <span class="qr-label">节点备注</span>
              <span class="qr-note">{{ r.note }}</span>
            </div>
          </div>
        </div>
      </div>
      <div v-else class="query-empty">该时间段内未覆盖任何已记录的周期</div>
    </el-card>

    <el-card shadow="never" class="list-card">
      <template #header>
        <div class="card-head">
          <span class="card-title">行情周期列表</span>
          <span class="card-sub">按起爆日一个周期一行，展示行情区间、运行天数与三级位置</span>
          <span class="card-badge">{{ cycles.length }} 个周期</span>
        </div>
      </template>

      <div v-if="cycles.length === 0" class="list-empty">
        暂无周期记录。请到「复盘日志」页的大盘周期位置卡片中新建周期
      </div>

      <div class="cycle-list">
        <div
          v-for="c in cycles"
          :key="c.id"
          class="cycle-row"
          :class="{ 'is-running': !c.end_date }"
        >
          <div class="cycle-summary">
            <div class="cy-day">
              <span class="cy-day-num">{{ tradeDayNo(c.start_date, c.end_date || todayStr()) }}</span>
              <span class="cy-day-unit">天</span>
            </div>
            <div class="cy-info">
              <div class="cy-range">
                <span class="cy-start">{{ c.start_date }}</span>
                <span class="cy-sep">→</span>
                <span class="cy-end">{{ c.end_date || '至今' }}</span>
                <el-tag v-if="!c.end_date" type="success" effect="plain" round size="small">进行中</el-tag>
                <el-tag v-else type="info" effect="plain" round size="small">已结束</el-tag>
              </div>
              <div class="cy-tags">
                <el-tag :type="convictionType(c.conviction)" effect="dark" round size="small">
                  {{ c.conviction || '未判断' }}
                </el-tag>
                <el-tag
                  v-for="b in c.basis"
                  :key="b"
                  type="warning"
                  effect="plain"
                  round
                  size="small"
                  class="basis-tag"
                >{{ b }}</el-tag>
                <span v-if="c.basis.length === 0" class="cy-muted">底部依据未填</span>
              </div>
              <div v-if="c.note" class="cy-note">{{ c.note }}</div>
            </div>
          </div>
          <div v-if="c.month_note || c.week_note || c.day_note" class="level-grid">
            <div class="level-tile">
              <div class="tile-name">月线 <el-tag type="primary" size="small" round effect="plain">大周期</el-tag></div>
              <div class="tile-note">{{ c.month_note || '未记录' }}</div>
            </div>
            <div class="level-tile">
              <div class="tile-name">周线 <el-tag type="primary" size="small" round effect="plain">中周期</el-tag></div>
              <div class="tile-note">{{ c.week_note || '未记录' }}</div>
            </div>
            <div class="level-tile">
              <div class="tile-name">日线 <el-tag type="primary" size="small" round effect="plain">小周期</el-tag></div>
              <div class="tile-note">{{ c.day_note || '未记录' }}</div>
            </div>
          </div>

          <div class="day-toggle">
            <el-button link type="primary" size="small" @click="toggleDays(c)">
              <el-icon>
                <ArrowUp v-if="expanded[c.id]" />
                <ArrowDown v-else />
              </el-icon>
              <span>每日明细对比{{ dayDetails[c.id] ? `（${dayDetails[c.id].length} 天）` : '' }}</span>
            </el-button>
          </div>

          <div v-if="expanded[c.id]" v-loading="dayLoading[c.id]" class="day-table-wrap">
            <div v-if="!dayDetails[c.id] || dayDetails[c.id].length === 0" class="day-empty">
              该周期内暂无已填写的每日数据，在「复盘日志」页逐日填写大盘情绪后会出现在这里
            </div>
            <table v-else class="day-table">
              <thead>
                <tr>
                  <th class="col-day">天数</th>
                  <th>日期</th>
                  <th>沪指%</th>
                  <th>两市成交(亿)</th>
                  <th>量能变化</th>
                  <th>上涨家数</th>
                  <th>下跌家数</th>
                  <th>涨停</th>
                  <th>跌停</th>
                  <th>阶段</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(d, i) in dayDetails[c.id]" :key="d.trade_date">
                  <td class="col-day">
                    <span class="t-day-no">{{ d.day_no || i + 1 }}</span>
                  </td>
                  <td class="t-date">{{ d.trade_date }}</td>
                  <td :class="pctClass(d.sh_index)">{{ fmtNum(d.sh_index) }}</td>
                  <td>{{ fmtNum(d.turnover, 0) }}</td>
                  <td :class="pctClass(d.turnover_change)">{{ fmtNum(d.turnover_change, 0) }}</td>
                  <td>{{ fmtNum(d.up_count, 0) }}</td>
                  <td>{{ fmtNum(d.down_count, 0) }}</td>
                  <td>{{ fmtNum(d.limit_up, 0) }}</td>
                  <td>{{ fmtNum(d.limit_down, 0) }}</td>
                  <td class="t-phase">{{ d.market_phase || d.phase_note || '—' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.page-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}
.page-title-block { display: flex; flex-direction: column; gap: 4px; }
.page-title { font-size: 20px; font-weight: 700; color: var(--text); }
.page-sub { font-size: 12px; color: var(--muted); }
.top-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }

.card-head { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.card-title { font-size: 15px; font-weight: 600; color: var(--text); }
.card-sub { font-size: 12px; color: var(--muted); }
.card-badge {
  font-size: 11px; color: var(--muted);
  border: 1px solid var(--line); border-radius: 10px;
  padding: 1px 8px; background: #f5f7fd;
}

.query-card { margin-bottom: 14px; }
.query-bar { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.range-sep { font-size: 12px; color: var(--muted); }
.query-count { font-size: 12px; color: var(--muted); margin-left: auto; }

.query-results { display: flex; flex-direction: column; gap: 12px; margin-top: 14px; }

.query-result {
  display: flex;
  gap: 20px;
  align-items: stretch;
  padding: 14px 18px;
  border: 1px solid #dbe4ff;
  border-radius: 12px;
  background: linear-gradient(135deg, #f2f6ff 0%, #fbfdff 100%);
}
.qr-day {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  min-width: 112px; padding-right: 18px; border-right: 1px dashed #cdd9f5;
}
.qr-day-num {
  font-size: 46px; font-weight: 800; line-height: 1;
  color: #2563eb;
  font-variant-numeric: tabular-nums;
  text-shadow: 0 2px 10px rgba(37, 99, 235, .22);
}
.qr-day-unit { font-size: 12px; color: #4b6bb8; margin-top: 4px; letter-spacing: 1px; }
.qr-body { display: flex; flex-direction: column; gap: 8px; justify-content: center; flex: 1; }
.qr-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.qr-index {
  font-size: 11px; color: #2563eb; font-weight: 600;
  border: 1px solid #bcd0ff; border-radius: 8px; padding: 1px 8px;
  background: #eef3ff;
}
.qr-label { font-size: 12px; color: var(--muted); }
.qr-range { font-size: 13px; color: var(--text); font-variant-numeric: tabular-nums; }
.qr-basis { display: flex; gap: 6px; flex-wrap: wrap; }
.qr-muted { font-size: 12px; color: var(--muted); }
.qr-note { font-size: 12px; color: var(--text); }
.query-empty { margin-top: 12px; font-size: 12px; color: var(--muted); }

.list-card { margin-bottom: 8px; }
.list-empty { font-size: 12px; color: var(--muted); padding: 10px 4px; }
.cycle-list { display: flex; flex-direction: column; gap: 12px; }

.cycle-row {
  border: 1px solid var(--line);
  border-radius: 12px;
  background: #fcfdff;
  transition: .15s;
  overflow: hidden;
}
.cycle-row:hover { border-color: #bcd0ff; background: #fff; }
.cycle-row.is-running { box-shadow: inset 3px 0 0 0 #22c55e; }
.cycle-row.is-editing { border-color: #8fb0ff; background: #fff; }

.cycle-summary {
  display: flex; align-items: center; gap: 16px;
  padding: 12px 16px;
}
.cy-day {
  display: flex; align-items: baseline; gap: 3px;
  min-width: 82px; justify-content: center;
  padding: 6px 12px; border-radius: 10px;
  background: #eef3ff;
}
.cy-day-num {
  font-size: 28px; font-weight: 800; line-height: 1;
  color: #2563eb;
  font-variant-numeric: tabular-nums;
}
.cy-day-unit { font-size: 12px; color: #4b6bb8; }

.cy-info { flex: 1; display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.cy-range { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.cy-start { font-size: 14px; font-weight: 600; color: var(--text); font-variant-numeric: tabular-nums; }
.cy-sep { color: var(--muted); }
.cy-end { font-size: 13px; color: var(--text); font-variant-numeric: tabular-nums; }
.cy-tags { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.cy-muted { font-size: 12px; color: var(--muted); }
.cy-note { font-size: 12px; color: var(--muted); }
.cy-newtip { font-size: 13px; font-weight: 600; color: #2563eb; }
.cy-actions { display: flex; align-items: center; gap: 4px; }

.basis-tag { max-width: 200px; }

.level-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; padding: 0 16px 12px; }
.level-tile {
  border: 1px solid var(--line); border-radius: 10px;
  background: #fff; padding: 8px 12px;
}
.tile-name { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 600; color: var(--text); }
.tile-note { margin-top: 6px; font-size: 12px; color: var(--muted); }

.day-toggle { padding: 0 16px 10px; }
.day-table-wrap { padding: 0 16px 14px; }
.day-empty { font-size: 12px; color: var(--muted); padding: 6px 0; }
.day-table {
  width: 100%; border-collapse: collapse; font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.day-table th, .day-table td {
  padding: 7px 8px; text-align: right; white-space: nowrap;
  border-bottom: 1px solid var(--line);
}
.day-table th {
  font-weight: 600; color: var(--muted); background: #f5f7fd;
  text-align: right;
}
.day-table th:first-child, .day-table th:nth-child(2),
.day-table td:first-child, .day-table td:nth-child(2) { text-align: left; }
.day-table tbody tr:last-child td { border-bottom: none; }
.day-table tbody tr:hover td { background: #fafbff; }
.day-table .col-day { width: 52px; text-align: center; }
.day-table th.col-day, .day-table td.col-day { text-align: center; }
.t-day-no {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 26px; height: 22px; padding: 0 6px;
  border-radius: 999px; background: #eef3ff; color: #2563eb; font-weight: 700;
}
.t-date { color: var(--text); }
.t-phase { text-align: left !important; max-width: 200px; white-space: normal; color: var(--muted); }
.up { color: #e23a3a; font-weight: 600; }
.down { color: #159a52; font-weight: 600; }

.cycle-editor {
  padding: 14px 16px 16px;
  border-top: 1px dashed var(--line);
  background: #f8faff;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.ed-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.ed-field { display: flex; flex-direction: column; gap: 6px; }
.ed-field label { font-size: 12px; color: var(--muted); }
.ed-actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 2px; }

@media (width <= 900px) {
  .query-result { flex-direction: column; }
  .qr-day { border-right: none; border-bottom: 1px dashed #cdd9f5; padding: 0 0 12px; min-width: 0; }
  .ed-grid { grid-template-columns: 1fr; }
  .cycle-summary { flex-wrap: wrap; }
}
</style>