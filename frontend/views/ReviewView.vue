<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import { ElMessage } from 'element-plus';
import { Refresh, Select } from '@element-plus/icons-vue';
import { api, today, weekdayCN } from '../api.js';
import TrendPanel from '../components/TrendPanel.vue';
import MarketPanel from './panels/MarketPanel.vue';
import EmotionPanel from './panels/EmotionPanel.vue';
import ForecastPanel from './panels/ForecastPanel.vue';
import PositionPanel from './panels/PositionPanel.vue';
import ThemePanel from './panels/ThemePanel.vue';
import TradeReviewPanel from './panels/TradeReviewPanel.vue';

defineProps({
  meta: { type: Object, required: true },
});

const tradeDate = ref(today());
const activeSub = ref('market');
const completed = ref(false);
const loading = ref(false);
const saving = ref(false);
const dirty = ref(false);
const lastSavedAt = ref('');

const nowDate = ref(new Date());
const todayStr = computed(() => fmtDate(nowDate.value));
let clockTimer = null;

function fmtDate(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

const nowText = computed(() => {
  const d = nowDate.value;
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  const ss = String(d.getSeconds()).padStart(2, '0');
  return `${fmtDate(d)} ${weekdayCN(fmtDate(d))} ${hh}:${mm}:${ss}`;
});

function syncAllDates() {
  tradeDate.value = todayStr.value;
}

const form = ref(emptyForm());
const snapshot = ref(emptySnapshot());
const prevPlan = ref(null);

function emptyForm() {
  return {
    market_context: '',
    plan: '',
    execution: '',
    deviation: '',
    emotion: '冷静',
    grade: 'B 良好',
    lessons: '',
    sh_index: '',
    sz_index: '',
    cyb_index: '',
    kc50_index: '',
    turnover: '',
    turnover_change: '',
    up_count: '',
    down_count: '',
    limit_up: '',
    limit_down: '',
    style: '',
    leading_sectors: '',
    lagging_sectors: '',
    phase_note: '',
    raw_text: '',
    move_direction: '',
    driver: '',
    catalyst: '',
    root_cause: '',
    sustainability: '',
    cycle_phase: '',
    is_retreat: false,
    max_board: '',
    board_count: '',
    broken_rate: '',
    limit_up_premium: '',
    leader_state: '',
    emotion_stage: '',
    big_loss_count: '',
    prev_forecast: '',
    today_actual: '',
    verdict: '',
    error_reason: '',
    next_index_view: '',
    next_focus: '',
    next_buy_rule: '',
    next_abandon_rule: '',
    next_risk: '',
    next_position_plan: '',
    total_position: '',
    available_cash: '',
    holdings: '',
  };
}

function emptySnapshot() {
  return {
    sh_index: '',
    sz_index: '',
    cyb_index: '',
    kc50_index: '',
    turnover: '',
    turnover_change: '',
    up_count: '',
    down_count: '',
    limit_up: '',
    limit_down: '',
    style: '',
    market_phase: '',
    trend_month: '',
    trend_week: '',
    trend_day: '',
    trend_month_from: '',
    trend_month_note: '',
    trend_week_from: '',
    trend_week_note: '',
    trend_day_from: '',
    trend_day_note: '',
    trend_month_stage: '',
    trend_week_stage: '',
    trend_day_stage: '',
    trend_month_segments: '',
    trend_week_segments: '',
    trend_day_segments: '',
    leading_sectors: '',
    lagging_sectors: '',
    phase_note: '',
    raw_text: '',
  };
}

const weekday = ref(weekdayCN(tradeDate.value));

watch(tradeDate, (v) => {
  weekday.value = weekdayCN(v);
  loadReview();
});

async function loadReview() {
  if (!tradeDate.value) return;
  loading.value = true;
  try {
    const [r, s] = await Promise.all([
      api.get(`/api/review?date=${tradeDate.value}`),
      api.get(`/api/snapshot?date=${tradeDate.value}`),
    ]);
    form.value = Object.assign(emptyForm(), r || {});
    completed.value = !!r?.completed;
    const prev = await api.get(`/api/prev-review?before=${tradeDate.value}`);
    prevPlan.value = prev && prev.trade_date ? prev : null;

    const snap = emptySnapshot();
    if (s && s.trade_date) {
      for (const k of Object.keys(snap)) {
        snap[k] = s[k] ?? '';
      }
    }
    const hasTrend = ['month', 'week', 'day'].some((lv) => snap[`trend_${lv}_segments`]);
    if (!s?.trade_date && !hasTrend) {
      const prevTrend = await api.get(`/api/latest-trend?before=${tradeDate.value}`);
      for (const lv of ['month', 'week', 'day']) {
        const seg = prevTrend?.[`trend_${lv}_segments`];
        if (seg) snap[`trend_${lv}_segments`] = seg;
      }
    }
    snapshot.value = snap;
  } catch (err) {
    ElMessage.error(`加载 ${tradeDate.value} 复盘失败：${err.message || err}`);
  } finally {
    loading.value = false;
  }
}

async function saveSnapshot() {
  const res = await api.post('/api/snapshot', {
    trade_date: tradeDate.value,
    market_phase: snapshot.value.market_phase || '',
    trend_month: snapshot.value.trend_month || '',
    trend_week: snapshot.value.trend_week || '',
    trend_day: snapshot.value.trend_day || '',
    trend_month_from: snapshot.value.trend_month_from || '',
    trend_week_from: snapshot.value.trend_week_from || '',
    trend_day_from: snapshot.value.trend_day_from || '',
    trend_month_note: snapshot.value.trend_month_note || '',
    trend_week_note: snapshot.value.trend_week_note || '',
    trend_day_note: snapshot.value.trend_day_note || '',
    trend_month_stage: snapshot.value.trend_month_stage || '',
    trend_week_stage: snapshot.value.trend_week_stage || '',
    trend_day_stage: snapshot.value.trend_day_stage || '',
    trend_month_segments: snapshot.value.trend_month_segments || '',
    trend_week_segments: snapshot.value.trend_week_segments || '',
    trend_day_segments: snapshot.value.trend_day_segments || '',
  });
  if (res.error) throw new Error(res.error);
}

async function saveReview() {
  if (!tradeDate.value) {
    ElMessage.error('请选择交易日');
    return;
  }
  saving.value = true;
  try {
    const res = await api.post('/api/reviews', {
      trade_date: tradeDate.value,
      ...form.value,
      completed: true,
    });
    if (res.error) {
      ElMessage.error(res.error);
      return;
    }
    await saveSnapshot();
    completed.value = true;
    dirty.value = false;
    lastSavedAt.value = hhmmNow();
    ElMessage.success(res.updated ? '已更新复盘' : '已保存复盘');
  } catch (err) {
    ElMessage.error(`保存失败：${err.message || err}`);
  } finally {
    saving.value = false;
  }
}

function hhmmNow() {
  const d = new Date();
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  return `${hh}:${mm}`;
}

watch(
  [form, snapshot],
  () => {
    if (loading.value) return;
    dirty.value = true;
  },
  { deep: true },
);

watch(tradeDate, () => {
  dirty.value = false;
  lastSavedAt.value = '';
  completed.value = false;
  if (tradeDate.value) loadReview();
});

onMounted(() => {
  clockTimer = setInterval(() => {
    nowDate.value = new Date();
  }, 1000);
  loadReview();
});

onUnmounted(() => {
  if (clockTimer) clearInterval(clockTimer);
});
</script>

<template>
  <div v-loading="loading">
    <div class="page-top">
      <span class="page-title">复盘日志</span>
      <div class="now-box">
        <span class="now-label">当前时间</span>
        <span class="now-value">{{ nowText }}</span>
        <el-button size="small" type="primary" plain @click="syncAllDates">
          <el-icon><Refresh /></el-icon>
          <span>回到今天</span>
        </el-button>
      </div>
    </div>

    <el-card shadow="never" class="date-card">
      <div class="date-bar">
        <span class="date-caption">交易日</span>
        <el-date-picker
          v-model="tradeDate"
          type="date"
          value-format="YYYY-MM-DD"
          format="YYYY/MM/DD"
          placeholder="选择交易日"
          :clearable="false"
          style="width: 168px"
        />
        <el-tag type="primary" effect="dark" round class="weekday-tag">{{ weekday }}</el-tag>
        <el-divider direction="vertical" />
        <span class="tip-text">复盘按维度分步记录，保存后统一落库到该交易日</span>
      </div>
    </el-card>

    <TrendPanel v-model="snapshot" :meta="meta" :editable="false" />

    <el-card shadow="never" class="content-card">
      <template #header>
        <div class="content-head">
          <span class="content-title">复盘分析</span>
          <span class="content-sub">
            依据上方月 / 周 / 日周期位置，逐维度填写当日复盘
          </span>
        </div>
      </template>
      <el-tabs v-model="activeSub" class="sub-tabs">
        <el-tab-pane label="大盘情绪" name="market">
          <MarketPanel v-model="snapshot" v-model:review="form" :meta="meta" />
        </el-tab-pane>
        <el-tab-pane label="情绪温度" name="emotion">
          <EmotionPanel v-model="form" :meta="meta" :raw-text="snapshot.raw_text" />
        </el-tab-pane>
        <el-tab-pane label="预判验证" name="forecast">
          <ForecastPanel v-model="form" :meta="meta" :prev-plan="prevPlan" />
        </el-tab-pane>
        <el-tab-pane label="题材脉络" name="theme">
          <ThemePanel :meta="meta" :refresh-key="0" />
        </el-tab-pane>
        <el-tab-pane label="持仓仓位" name="position">
          <PositionPanel v-model="form" :meta="meta" />
        </el-tab-pane>
        <el-tab-pane label="交易复盘" name="trade">
          <TradeReviewPanel v-model="form" :meta="meta" />
        </el-tab-pane>
      </el-tabs>

      <div class="save-bar">
        <span class="save-hint">
          <el-tag v-if="dirty" type="warning" effect="plain" round size="small">有未保存的修改</el-tag>
          <el-tag v-else-if="lastSavedAt" type="success" effect="plain" round size="small">
            {{ lastSavedAt }} 已同步
          </el-tag>
          <el-tag v-else type="info" effect="plain" round size="small">未保存</el-tag>
          <span class="save-tip">可随时补填、反复保存覆盖</span>
        </span>
        <el-button type="primary" size="large" :loading="saving" @click="saveReview">
          <el-icon><Select /></el-icon>
          {{ completed ? '更新复盘' : '保存复盘' }}
        </el-button>
      </div>
    </el-card>

  </div>
</template>

<style scoped>
.date-card { margin-bottom: 16px; }
.date-bar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.date-caption { color: var(--muted); font-size: 13px; }
.weekday-tag { font-weight: 600; letter-spacing: 1px; }
.tip-text { color: var(--muted); font-size: 12.5px; }

.page-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 14px;
}
.page-title { font-size: 18px; font-weight: 700; color: var(--text); }

.now-box {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 12px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #f6f9ff;
}
.now-label { font-size: 12.5px; color: var(--muted); }
.now-value {
  font-size: 13px;
  font-weight: 600;
  color: var(--brand);
  font-variant-numeric: tabular-nums;
  letter-spacing: .3px;
}

.sub-tabs :deep(.el-tabs__item) { font-size: 14px; }
.content-head { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.content-title { font-size: 15px; font-weight: 600; color: var(--text); }
.content-sub { font-size: 12px; color: var(--muted); }
.content-card { margin-bottom: 26px; }
.content-card :deep(.el-card__body) { padding-bottom: 8px; }
.sub-tabs :deep(.el-card) { border: none; box-shadow: none; }
.sub-tabs :deep(.el-card__body) { padding: 0; }

.save-bar {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  margin-top: 4px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.save-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-right: auto;
}
.save-tip { font-size: 12px; color: var(--muted); }
</style>
