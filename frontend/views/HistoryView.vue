<script setup>
import { computed, onMounted, ref, watch } from 'vue';
import { api, weekdayCN } from '../api.js';
import { buildSpine } from '../utils/themeSpine.js';
import { ENV_COLOR, LIFECYCLE_COLOR } from '../constants/theme.js';

const history = ref([]);
const themes = ref([]);
const loading = ref(false);
const rangeDays = ref(30);
const picked = ref('');

async function load() {
  loading.value = true;
  try {
    const [h, t] = await Promise.all([
      api.get(`/api/history?limit=${rangeDays.value}`),
      api.get('/api/themes'),
    ]);
    history.value = h || [];
    themes.value = t || [];
    if (!picked.value && history.value.length) picked.value = history.value[0].trade_date;
  } finally {
    loading.value = false;
  }
}

watch(rangeDays, () => {
  picked.value = '';
  load();
});

onMounted(load);

const days = computed(() =>
  [...history.value].sort((a, b) => (a.trade_date < b.trade_date ? -1 : 1))
);

function hasMarket(d) {
  const keys = ['sh_index', 'cyb_index', 'turnover', 'limit_up', 'up_count'];
  return keys.some((k) => Number(d[k]) !== 0);
}

const validDays = computed(() => days.value.filter(hasMarket));

const maxAbsIndex = computed(() => {
  const vals = validDays.value.flatMap((d) => [
    Math.abs(Number(d.sh_index) || 0),
    Math.abs(Number(d.cyb_index) || 0),
  ]);
  return Math.max(1, ...vals);
});

function envOf(d) {
  const up = Number(d.sh_index);
  const lv = Number(d.limit_up);
  const ld = Number(d.limit_down);
  if (lv && ld && lv < ld) return '退潮环境';
  if (up > 0.8 && lv >= 40) return '主升环境';
  if (up < -0.8) return '冰点环境';
  return '震荡环境';
}

function barWidth(v, base) {
  const abs = Math.abs(Number(v) || 0);
  return `${Math.min(100, (abs / base) * 100)}%`;
}

const pickedDay = computed(
  () => history.value.find((d) => d.trade_date === picked.value) || null
);

const pickedReview = computed(() => pickedDay.value?.review || null);

function rIndex(v) {
  const n = Number(v);
  if (Number.isNaN(n)) return '—';
  return `${n > 0 ? '+' : ''}${n}%`;
}

function turnoverText(v) {
  const n = Number(v);
  if (!n) return '—';
  return `${(n / 10000).toFixed(2)} 万亿`;
}

function parseSegments(raw) {
  if (!raw) return [];
  try {
    const arr = JSON.parse(raw);
    return Array.isArray(arr) ? arr : [];
  } catch {
    return [];
  }
}

function openSegment(raw) {
  const segs = parseSegments(raw);
  return segs.find((s) => !s.to) || null;
}

function themeEnvColor(t) {
  return ENV_COLOR[t.market_env] || '#cbd5e1';
}

function themeLifeColor(t) {
  return LIFECYCLE_COLOR[t.lifecycle] || '#94a3b8';
}

const activeThemes = computed(() =>
  themes.value
    .filter((t) => t.vitality !== '已完结' && t.lifecycle !== '已完结')
    .slice()
    .sort((a, b) => (a.start_date < b.start_date ? -1 : 1))
);

const endedThemes = computed(() =>
  themes.value.filter((t) => t.vitality === '已完结' || t.lifecycle === '已完结')
);

const knownSectors = computed(() => {
  const lead = {};
  const lag = {};
  const splitSectors = (s) => (s || '').split(/[、,，;；\s]+/).filter(Boolean);
  validDays.value.forEach((d) => {
    splitSectors(d.leading_sectors).forEach((n) => { lead[n] = (lead[n] || 0) + 1; });
    splitSectors(d.lagging_sectors).forEach((n) => { lag[n] = (lag[n] || 0) + 1; });
  });
  const all = new Set([...Object.keys(lead), ...Object.keys(lag)]);
  return [...all]
    .map((n) => ({ name: n, lead: lead[n] || 0, lag: lag[n] || 0 }))
    .sort((a, b) => (b.lead + b.lag) - (a.lead + a.lag))
    .slice(0, 12);
});

const maxLead = computed(() => Math.max(1, ...knownSectors.value.map((s) => s.lead)));
const maxLag = computed(() => Math.max(1, ...knownSectors.value.map((s) => s.lag)));

const trendLevels = computed(() => {
  const d = pickedDay.value;
  if (!d) return [];
  return ['month', 'week', 'day'].map((lv) => ({
    key: lv,
    label: { month: '月线', week: '周线', day: '日线' }[lv],
    seg: openSegment(d[`trend_${lv}_segments`]),
  }));
});
</script>

<template>
  <div v-loading="loading" class="history">
    <div class="page-top">
      <span class="page-title">历史复盘</span>
      <span class="page-tip">把过去每一天的大盘、题材、复盘结论摊开看，规律才看得见</span>
      <div class="range-box">
        <span class="range-label">回看天数</span>
        <el-radio-group v-model="rangeDays" size="small">
          <el-radio-button :value="10">近 10 天</el-radio-button>
          <el-radio-button :value="30">近 30 天</el-radio-button>
          <el-radio-button :value="90">近 90 天</el-radio-button>
        </el-radio-group>
      </div>
    </div>

    <el-empty
      v-if="!days.length"
      description="还没有历史数据，先去复盘日志里录入几天再看"
      :image-size="80"
    />

    <template v-else>
      <el-card shadow="never" class="section-card">
        <template #header>
          <div class="sec-head">
            <span class="sec-title">大盘时间轴</span>
            <span class="sec-sub">共 {{ validDays.length }} 个交易日 · 红涨绿跌 · 柱高代表涨跌幅</span>
            <div class="sec-legend">
              <span v-for="(c, e) in ENV_COLOR" :key="e" class="lg-item">
                <span class="lg-dot" :style="{ background: c }"></span>{{ e }}
              </span>
            </div>
          </div>
        </template>

        <div v-if="!validDays.length" class="empty-tip">还没有录入大盘指数数据</div>

        <div v-else class="axis-wrap">
          <div class="axis">
            <div
              v-for="d in validDays" :key="d.trade_date"
              class="axis-col" :class="{ active: d.trade_date === picked }"
              @click="picked = d.trade_date"
            >
              <div class="col-env" :style="{ background: ENV_COLOR[envOf(d)] }"></div>
              <div class="col-bars">
                <div class="bz up-zone">
                  <div
                    v-if="Number(d.sh_index) > 0" class="bar sh"
                    :style="{ height: barWidth(d.sh_index, maxAbsIndex) }"
                  ></div>
                </div>
                <div class="bz down-zone">
                  <div
                    v-if="Number(d.sh_index) < 0" class="bar dn"
                    :style="{ height: barWidth(d.sh_index, maxAbsIndex) }"
                  ></div>
                </div>
                <div class="bz up-zone">
                  <div
                    v-if="Number(d.cyb_index) > 0" class="bar cyb"
                    :style="{ height: barWidth(d.cyb_index, maxAbsIndex) }"
                  ></div>
                </div>
                <div class="bz down-zone">
                  <div
                    v-if="Number(d.cyb_index) < 0" class="bar cyb-dn"
                    :style="{ height: barWidth(d.cyb_index, maxAbsIndex) }"
                  ></div>
                </div>
              </div>
              <div class="col-date">{{ d.trade_date.slice(5) }}</div>
              <div class="col-lu">
                <span class="lu-up">↑{{ d.limit_up || 0 }}</span>
                <span class="lu-down">↓{{ d.limit_down || 0 }}</span>
              </div>
              <div v-if="d.has_review" class="col-mark">已复盘</div>
            </div>
          </div>
          <div class="axis-note">
            <span class="an-item"><span class="bar-demo sh"></span>沪指</span>
            <span class="an-item"><span class="bar-demo cyb"></span>创业板</span>
            <span class="an-item"><span class="lu-up">↑</span>涨停 / <span class="lu-down">↓</span>跌停</span>
            <span class="an-item">点击柱子查看当日详情</span>
          </div>
        </div>
      </el-card>

      <div class="two-col">
        <el-card shadow="never" class="section-card">
          <template #header>
            <div class="sec-head">
              <span class="sec-title">选中交易日 · 大盘</span>
              <span class="sec-sub">
                {{ pickedDay ? pickedDay.trade_date : '—' }}
                {{ pickedDay ? weekdayCN(pickedDay.trade_date) : '' }}
              </span>
            </div>
          </template>

          <template v-if="pickedDay">
            <div class="env-banner" :style="{ borderLeftColor: ENV_COLOR[envOf(pickedDay)] }">
              <span class="eb-tag" :style="{ background: ENV_COLOR[envOf(pickedDay)] }">
                {{ envOf(pickedDay) }}
              </span>
              <span class="eb-text">
                {{ pickedDay.market_phase || pickedDay.style || '未标注行情阶段' }}
              </span>
            </div>

            <div class="metric-grid">
              <div class="metric">
                <span class="m-label">沪指</span>
                <span class="m-val" :class="Number(pickedDay.sh_index) >= 0 ? 'up' : 'down'">
                  {{ rIndex(pickedDay.sh_index) }}
                </span>
              </div>
              <div class="metric">
                <span class="m-label">深成指</span>
                <span class="m-val" :class="Number(pickedDay.sz_index) >= 0 ? 'up' : 'down'">
                  {{ rIndex(pickedDay.sz_index) }}
                </span>
              </div>
              <div class="metric">
                <span class="m-label">创业板</span>
                <span class="m-val" :class="Number(pickedDay.cyb_index) >= 0 ? 'up' : 'down'">
                  {{ rIndex(pickedDay.cyb_index) }}
                </span>
              </div>
              <div class="metric">
                <span class="m-label">科创50</span>
                <span class="m-val" :class="Number(pickedDay.kc50_index) >= 0 ? 'up' : 'down'">
                  {{ rIndex(pickedDay.kc50_index) }}
                </span>
              </div>
              <div class="metric">
                <span class="m-label">成交额</span>
                <span class="m-val">{{ turnoverText(pickedDay.turnover) }}</span>
                <span class="m-sub" :class="Number(pickedDay.turnover_change) >= 0 ? 'up' : 'down'">
                  {{ Number(pickedDay.turnover_change) >= 0 ? '放量' : '缩量' }}
                  {{ Math.abs(Number(pickedDay.turnover_change) || 0) }} 亿
                </span>
              </div>
              <div class="metric">
                <span class="m-label">涨 / 跌家数</span>
                <span class="m-val">
                  <b class="up">{{ pickedDay.up_count || 0 }}</b> /
                  <b class="down">{{ pickedDay.down_count || 0 }}</b>
                </span>
              </div>
              <div class="metric">
                <span class="m-label">涨停 / 跌停</span>
                <span class="m-val">
                  <b class="up">{{ pickedDay.limit_up || 0 }}</b> /
                  <b class="down">{{ pickedDay.limit_down || 0 }}</b>
                </span>
              </div>
              <div class="metric">
                <span class="m-label">市场风格</span>
                <span class="m-val">{{ pickedDay.style || '—' }}</span>
              </div>
            </div>

            <div class="sector-row">
              <div class="sector-block">
                <span class="s-label up">领涨</span>
                <span class="s-val">{{ pickedDay.leading_sectors || '—' }}</span>
              </div>
              <div class="sector-block">
                <span class="s-label down">领跌</span>
                <span class="s-val">{{ pickedDay.lagging_sectors || '—' }}</span>
              </div>
            </div>

            <div class="trend-strip">
              <span class="ts-title">周期位置</span>
              <div class="ts-items">
                <div v-for="lv in trendLevels" :key="lv.key" class="ts-item">
                  <span class="ts-lv">{{ lv.label }}</span>
                  <span v-if="lv.seg" class="ts-seg">
                    {{ lv.seg.stage || '—' }}
                    <i v-if="lv.seg.from" class="ts-from">自 {{ lv.seg.from }}</i>
                  </span>
                  <span v-else class="ts-seg muted">未标注</span>
                </div>
              </div>
            </div>
          </template>
        </el-card>

        <el-card shadow="never" class="section-card">
          <template #header>
            <div class="sec-head">
              <span class="sec-title">选中交易日 · 复盘结论</span>
              <el-tag v-if="pickedReview && pickedReview.completed" size="small" type="success" round>
                已完成
              </el-tag>
              <span v-else-if="pickedDay" class="sec-sub">当日未复盘</span>
            </div>
          </template>

          <template v-if="pickedReview">
            <div class="rev-tags">
              <el-tag size="small" round>{{ pickedReview.grade }}</el-tag>
              <el-tag size="small" round effect="plain">{{ pickedReview.emotion }}</el-tag>
              <el-tag v-if="pickedReview.emotion_stage" size="small" round effect="plain">
                {{ pickedReview.emotion_stage }}
              </el-tag>
              <el-tag v-if="pickedReview.cycle_phase" size="small" round effect="plain">
                {{ pickedReview.cycle_phase }}
              </el-tag>
              <el-tag
                v-if="pickedReview.verdict" size="small" round
                :type="pickedReview.verdict === '对' ? 'success'
                  : pickedReview.verdict === '错' ? 'danger' : 'warning'"
              >
                预判{{ pickedReview.verdict }}
              </el-tag>
            </div>

            <div class="rev-body">
              <div v-if="pickedReview.move_direction" class="rev-line">
                <span class="rl-k">当日方向</span><span class="rl-v">{{ pickedReview.move_direction }}</span>
              </div>
              <div v-if="pickedReview.driver" class="rev-line">
                <span class="rl-k">核心驱动</span><span class="rl-v">{{ pickedReview.driver }}</span>
              </div>
              <div v-if="pickedReview.root_cause" class="rev-line">
                <span class="rl-k">根本原因</span><span class="rl-v">{{ pickedReview.root_cause }}</span>
              </div>
              <div v-if="pickedReview.sustainability" class="rev-line">
                <span class="rl-k">持续性</span><span class="rl-v">{{ pickedReview.sustainability }}</span>
              </div>
              <div v-if="pickedReview.leader_state" class="rev-line">
                <span class="rl-k">龙头状态</span><span class="rl-v">{{ pickedReview.leader_state }}</span>
              </div>
              <div v-if="pickedReview.lessons" class="rev-line">
                <span class="rl-k">总结教训</span><span class="rl-v">{{ pickedReview.lessons }}</span>
              </div>
              <div v-if="pickedReview.next_index_view" class="rev-line">
                <span class="rl-k">明日预判</span><span class="rl-v">{{ pickedReview.next_index_view }}</span>
              </div>
              <div v-if="!pickedReview.move_direction && !pickedReview.driver && !pickedReview.lessons" class="rev-line">
                <span class="rl-v muted">这一天复盘内容较少，可回复盘日志补充</span>
              </div>
            </div>

            <div v-if="pickedReview.max_board || pickedReview.board_count || pickedReview.broken_rate || pickedReview.limit_up_premium" class="emo-row">
              <span v-if="pickedReview.max_board" class="emo-chip">最高 {{ pickedReview.max_board }}</span>
              <span v-if="pickedReview.board_count" class="emo-chip">连板 {{ pickedReview.board_count }}</span>
              <span v-if="pickedReview.broken_rate" class="emo-chip">炸板 {{ pickedReview.broken_rate }}</span>
              <span v-if="pickedReview.limit_up_premium" class="emo-chip">溢价 {{ pickedReview.limit_up_premium }}</span>
              <span v-if="pickedReview.big_loss_count" class="emo-chip">大面 {{ pickedReview.big_loss_count }}</span>
            </div>
          </template>

          <div v-else class="empty-tip">这一天还没有复盘记录</div>
        </el-card>
      </div>

      <el-card shadow="never" class="section-card">
        <template #header>
          <div class="sec-head">
            <span class="sec-title">题材走势脉络</span>
            <span class="sec-sub">
              进行中 {{ activeThemes.length }} 条 · 已完结 {{ endedThemes.length }} 条
            </span>
          </div>
        </template>

        <div v-if="!themes.length" class="empty-tip">
          还没有题材记录，去复盘日志的「题材脉络」里录入
        </div>

        <div v-else class="theme-rows">
          <div v-for="t in activeThemes" :key="t.id" class="theme-row">
            <div class="tr-head">
              <span class="tr-name">{{ t.name }}</span>
              <el-tag size="small" round effect="dark" :color="themeEnvColor(t)" class="tr-env">
                {{ t.market_env || '未标环境' }}
              </el-tag>
              <el-tag v-if="t.lifecycle" size="small" round effect="plain">
                {{ t.lifecycle }}
              </el-tag>
              <el-tag size="small" round effect="plain">{{ t.start_date }} 起</el-tag>
              <el-tag v-if="t.market_pos" size="small" round effect="plain">{{ t.market_pos }}</el-tag>
              <el-tag
                v-if="t.vitality" size="small" round
                :type="t.vitality === '强延续' ? 'danger'
                  : t.vitality === '延续' ? 'warning' : 'info'"
              >
                {{ t.vitality }}
              </el-tag>
            </div>
            <div v-if="buildSpine(t).length" class="tr-spine">
              <span
                v-for="(p, i) in buildSpine(t)" :key="i" class="tr-seg"
                :style="{ borderTopColor: p.color, background: p.ongoing ? '#f2f7ff' : '#f7f9fc' }"
              >
                <span class="trs-name" :style="{ color: p.color }">{{ p.name || '未命名' }}</span>
                <span class="trs-days">{{ p.days }} 天</span>
                <span class="trs-range">
                  {{ p.from }}<span v-if="p.to"> → {{ p.to }}</span><span v-else> → 至今</span>
                </span>
                <span v-if="p.env" class="trs-env" :style="{ background: p.envColor }">{{ p.env }}</span>
              </span>
            </div>
            <div v-else class="tr-noseg">未设置炒作区间</div>
          </div>
          <div v-if="!activeThemes.length" class="empty-tip">当前没有进行中的题材</div>
        </div>
      </el-card>

      <el-card shadow="never" class="section-card">
        <template #header>
          <div class="sec-head">
            <span class="sec-title">板块出现频次</span>
            <span class="sec-sub">统计区间内哪些板块反复领涨、反复领跌，就是资金的去向</span>
          </div>
        </template>
        <div v-if="!knownSectors.length" class="empty-tip">还没有记录领涨领跌板块</div>
        <div v-else class="sec-rows">
          <div v-for="s in knownSectors" :key="s.name" class="sec-row">
            <span class="sr-name">{{ s.name }}</span>
            <div class="sr-bars">
              <div class="sr-bar">
                <span class="sr-fill up" :style="{ width: (s.lead / maxLead) * 100 + '%' }"></span>
                <span class="sr-cnt">领涨 {{ s.lead }} 次</span>
              </div>
              <div class="sr-bar">
                <span class="sr-fill down" :style="{ width: (s.lag / maxLag) * 100 + '%' }"></span>
                <span class="sr-cnt">领跌 {{ s.lag }} 次</span>
              </div>
            </div>
          </div>
        </div>
      </el-card>
    </template>
  </div>
</template>

<style scoped>
.history { padding: 20px 0 40px; }
.page-top { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.page-title { font-size: 20px; font-weight: 700; }
.page-tip { font-size: 12.5px; color: var(--muted); }
.range-box { margin-left: auto; display: flex; align-items: center; gap: 8px; }
.range-label { font-size: 12.5px; color: var(--muted); }

.section-card { margin-bottom: 16px; }
.sec-head { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.sec-title { font-size: 15px; font-weight: 600; }
.sec-sub { font-size: 12px; color: var(--muted); }
.sec-legend { margin-left: auto; display: flex; gap: 12px; flex-wrap: wrap; }
.lg-item { font-size: 11px; color: var(--muted); display: inline-flex; align-items: center; gap: 4px; }
.lg-dot { width: 8px; height: 8px; border-radius: 50%; }
.empty-tip { font-size: 12.5px; color: var(--muted); padding: 8px 0; }

.axis-wrap { overflow-x: auto; padding-bottom: 4px; }
.axis { display: flex; gap: 10px; align-items: flex-end; min-height: 180px; }
.axis-col {
  display: flex; flex-direction: column; align-items: center; gap: 4px;
  cursor: pointer; padding: 4px 5px; border-radius: 6px; transition: background .15s;
}
.axis-col.active { background: #eef4ff; }
.col-env { width: 100%; height: 3px; border-radius: 2px; }
.col-bars { display: flex; gap: 3px; height: 96px; align-items: stretch; }
.bz { width: 9px; display: flex; flex-direction: column; }
.up-zone { justify-content: flex-end; }
.down-zone { justify-content: flex-start; }
.bar { border-radius: 2px; width: 100%; }
.bar.sh { background: #f56c6c; }
.bar.cyb { background: #f9a825; }
.bar.dn { background: #22c55e; }
.bar.cyb-dn { background: #4ade80; }
.col-date { font-size: 10.5px; color: #64748b; font-variant-numeric: tabular-nums; white-space: nowrap; }
.col-lu { font-size: 9.5px; display: flex; gap: 2px; white-space: nowrap; }
.lu-up { color: #e0413c; }
.lu-down { color: #16a34a; }
.col-mark { font-size: 9px; color: #8ba3c7; }
.axis-note { display: flex; gap: 16px; margin-top: 10px; font-size: 11px; color: var(--muted); flex-wrap: wrap; }
.an-item { display: inline-flex; align-items: center; gap: 4px; }
.bar-demo { width: 9px; height: 9px; border-radius: 2px; display: inline-block; }
.bar-demo.sh { background: #f56c6c; }
.bar-demo.cyb { background: #f9a825; }

.two-col { display: grid; grid-template-columns: 1.15fr 1fr; gap: 16px; }
@media (width <= 1100px) {
  .two-col { grid-template-columns: 1fr; }
}
.env-banner {
  border-left: 4px solid #cbd5e1; background: #f8fafd;
  padding: 8px 12px; border-radius: 6px; display: flex; align-items: center; gap: 10px;
  margin-bottom: 12px;
}
.eb-tag { font-size: 11.5px; color: #fff; padding: 2px 8px; border-radius: 10px; }
.eb-text { font-size: 12.5px; color: #475569; }

.metric-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px 14px; }
.metric { display: flex; flex-direction: column; gap: 2px; }
.m-label { font-size: 11px; color: var(--muted); }
.m-val { font-size: 15px; font-weight: 600; font-variant-numeric: tabular-nums; }
.m-sub { font-size: 10.5px; }
.up { color: #e0413c; }
.down { color: #16a34a; }

.sector-row { display: flex; gap: 20px; margin-top: 14px; flex-wrap: wrap; }
.sector-block { display: flex; align-items: center; gap: 8px; }
.s-label { font-size: 11.5px; padding: 1px 7px; border-radius: 9px; color: #fff; }
.s-label.up { background: #f56c6c; }
.s-label.down { background: #22c55e; }
.s-val { font-size: 12.5px; color: #334155; }

.trend-strip { margin-top: 14px; border-top: 1px dashed var(--line); padding-top: 10px; }
.ts-title { font-size: 11.5px; color: var(--muted); }
.ts-items { display: flex; gap: 18px; margin-top: 6px; flex-wrap: wrap; }
.ts-item { display: flex; align-items: baseline; gap: 6px; }
.ts-lv { font-size: 11.5px; color: var(--muted); }
.ts-seg { font-size: 12.5px; color: #334155; }
.ts-from { font-style: normal; font-size: 10.5px; color: #94a3b8; margin-left: 4px; }
.ts-seg.muted { color: var(--muted); }

.rev-tags { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.rev-body { display: flex; flex-direction: column; gap: 7px; }
.rev-line { display: flex; gap: 10px; font-size: 12.5px; line-height: 1.5; }
.rl-k { flex: none; width: 62px; color: var(--muted); }
.rl-v { color: #334155; }
.rl-v.muted { color: var(--muted); }
.emo-row { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 12px; }
.emo-chip { font-size: 11px; color: #475569; background: #f1f5f9; padding: 2px 8px; border-radius: 9px; }

.theme-rows { display: flex; flex-direction: column; gap: 14px; }
.theme-row {
  border: 1px solid var(--line); border-radius: 8px; padding: 10px 12px; background: #fcfdff;
}
.tr-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.tr-name { font-size: 14px; font-weight: 600; }
.tr-env { color: #fff; border: none; }
.tr-spine { display: flex; gap: 4px; margin-top: 10px; flex-wrap: wrap; }
.tr-seg {
  border-top: 3px solid #cbd5e1; border-radius: 6px; padding: 6px 9px;
  display: flex; flex-direction: column; gap: 2px; min-width: 92px;
}
.trs-name { font-size: 12px; font-weight: 600; }
.trs-days { font-size: 10.5px; color: var(--muted); }
.trs-range { font-size: 10px; color: #94a3b8; font-variant-numeric: tabular-nums; }
.trs-env { align-self: flex-start; font-size: 10px; color: #fff; padding: 1px 6px; border-radius: 8px; }
.tr-noseg { font-size: 11.5px; color: var(--muted); margin-top: 8px; }

.sec-rows { display: flex; flex-direction: column; gap: 8px; }
.sec-row { display: grid; grid-template-columns: 110px 1fr; align-items: center; gap: 12px; }
.sr-name { font-size: 12.5px; }
.sr-bars { display: flex; flex-direction: column; gap: 3px; }
.sr-bar { position: relative; height: 13px; background: #f1f5f9; border-radius: 7px; }
.sr-fill { position: absolute; inset: 0 auto 0 0; border-radius: 7px; opacity: .35; }
.sr-fill.up { background: #f56c6c; }
.sr-fill.down { background: #22c55e; }
.sr-cnt { position: absolute; right: 6px; top: 0; font-size: 10px; color: #475569; line-height: 13px; }
</style>