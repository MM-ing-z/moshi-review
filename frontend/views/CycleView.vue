<script setup>
import { computed, onMounted, ref, watch } from 'vue';
import { ElMessage } from 'element-plus';
import { Refresh, Select } from '@element-plus/icons-vue';
import { api, today, weekdayCN } from '../api.js';
import TrendPanel from '../components/TrendPanel.vue';

const props = defineProps({
  meta: { type: Object, required: true },
});

const tradeDate = ref(today());
const loading = ref(false);
const saving = ref(false);
const snapshot = ref(emptySnapshot());
const dirty = ref(false);

const weekday = computed(() => weekdayCN(tradeDate.value));

function emptySnapshot() {
  return {
    trade_date: '',
    trend_month_segments: '',
    trend_week_segments: '',
    trend_day_segments: '',
  };
}

function backToToday() {
  tradeDate.value = today();
}

watch(tradeDate, (v) => {
  if (v) loadTrend();
});

async function loadTrend() {
  if (!tradeDate.value) return;
  loading.value = true;
  dirty.value = false;
  try {
    const s = await api.get(`/api/snapshot?date=${tradeDate.value}`);
    const base = emptySnapshot();
    base.trade_date = tradeDate.value;
    const hasOwn = ['month', 'week', 'day'].some(
      (lv) => s && s[`trend_${lv}_segments`],
    );
    if (hasOwn) {
      for (const lv of ['month', 'week', 'day']) {
        base[`trend_${lv}_segments`] = s[`trend_${lv}_segments`] || '';
      }
    } else {
      const prev = await api.get(`/api/latest-trend?before=${tradeDate.value}`);
      for (const lv of ['month', 'week', 'day']) {
        base[`trend_${lv}_segments`] = prev?.[`trend_${lv}_segments`] || '';
      }
    }
    snapshot.value = base;
  } finally {
    loading.value = false;
  }
}

function onUpdate(val) {
  snapshot.value = val;
  dirty.value = true;
}

async function save() {
  if (!tradeDate.value) {
    ElMessage.error('请选择交易日');
    return;
  }
  saving.value = true;
  try {
    const res = await api.post('/api/snapshot', {
      trade_date: tradeDate.value,
      ...snapshot.value,
    });
    if (res.error) {
      ElMessage.error(res.error);
      return;
    }
    dirty.value = false;
    ElMessage.success('周期判断已保存');
  } finally {
    saving.value = false;
  }
}

onMounted(loadTrend);
</script>

<template>
  <div v-loading="loading">
    <div class="page-top">
      <div class="page-title-block">
        <span class="page-title">周期分析</span>
        <span class="page-sub">
          按月 / 周 / 日三级判断当前所处位置与驱动原因，保存后作为大盘周期传递到「复盘日志」与「历史复盘」
        </span>
      </div>
      <div class="top-actions">
        <el-date-picker
          v-model="tradeDate"
          type="date"
          value-format="YYYY-MM-DD"
          format="YYYY/MM/DD"
          :clearable="false"
          placeholder="所属交易日"
          style="width: 158px"
        />
        <el-tag type="primary" effect="dark" round>{{ weekday }}</el-tag>
        <el-button size="small" plain @click="backToToday">
          <el-icon><Refresh /></el-icon>
          <span>回到今天</span>
        </el-button>
      </div>
    </div>

    <TrendPanel
      :model-value="snapshot"
      :meta="meta"
      editable
      @update:model-value="onUpdate"
    />

    <div class="save-bar">
      <el-tag v-if="dirty" type="warning" effect="plain" round>有未保存的修改</el-tag>
      <el-tag v-else type="success" effect="plain" round>已同步</el-tag>
      <el-button type="primary" size="large" :loading="saving" @click="save">
        <el-icon><Select /></el-icon>
        保存周期判断
      </el-button>
    </div>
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

.save-bar {
  margin-top: 16px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
}

@media (width <= 900px) {
  .save-bar { justify-content: center; }
}
</style>