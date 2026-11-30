<script setup>
import { computed, onMounted, ref, watch } from 'vue';
import { ElMessage } from 'element-plus';
import { Edit, Check, Close, Plus } from '@element-plus/icons-vue';
import { api } from '../api.js';
import { parseBasis, serializeBasis, todayStr, convictionType } from '../utils/cycle.js';

const props = defineProps({
  date: { type: String, default: '' },
  meta: { type: Object, required: true },
});

const cycle = ref(null);
const loading = ref(false);
const saving = ref(false);
const fetchedDate = ref('');

const editing = ref(false);
const draft = ref(null);
const dayProgress = ref(null);

const basisOptions = computed(() => props.meta.cycle_basis || []);
const convictionOptions = computed(
  () => props.meta.cycle_convictions || ['安心持股', '谨慎观察', '准备减仓', '已结束'],
);

const targetDate = computed(() => props.date || todayStr());

function emptyDraft(start) {
  return {
    id: null,
    start_date: start || todayStr(),
    end_date: '',
    basis: [],
    conviction: '安心持股',
    note: '',
    month_note: '',
    week_note: '',
    day_note: '',
  };
}

async function loadCycle() {
  const d = targetDate.value;
  if (!d) return;
  loading.value = true;
  try {
    const res = await api.get(`/api/cycle-at?date=${d}`);
    if (!res || res.error || !res.id) {
      cycle.value = null;
      dayProgress.value = null;
    } else {
      cycle.value = { ...res, basis: parseBasis(res.basis) };
      const days = await api.get(
        `/api/cycle-days?start=${res.start_date}&end=${res.end_date || todayStr()}`,
      );
      const list = (days && days.days) || [];
      dayProgress.value = {
        recorded: list.length,
        lastDate: list.length ? list[list.length - 1].trade_date : '',
        filledToday: list.some((x) => x.trade_date === d),
      };
    }
    fetchedDate.value = d;
  } finally {
    loading.value = false;
  }
}

function beginEdit() {
  if (cycle.value) {
    draft.value = {
      ...cycle.value,
      basis: Array.isArray(cycle.value.basis) ? cycle.value.basis.slice() : [],
    };
  } else {
    draft.value = emptyDraft(fetchedDate.value || targetDate.value);
  }
  editing.value = true;
}

function cancelEdit() {
  editing.value = false;
  draft.value = null;
}

async function saveDraft() {
  if (!draft.value || !draft.value.start_date) {
    ElMessage.error('请选择起爆日期');
    return;
  }
  saving.value = true;
  try {
    const res = await api.post('/api/cycles', {
      ...draft.value,
      basis: serializeBasis(draft.value.basis),
    });
    if (res.error) {
      ElMessage.error(res.error);
      return;
    }
    ElMessage.success(draft.value.id ? '已更新周期' : '已新建周期');
    editing.value = false;
    draft.value = null;
    await loadCycle();
  } finally {
    saving.value = false;
  }
}

watch(targetDate, () => {
  editing.value = false;
  draft.value = null;
  loadCycle();
});

onMounted(loadCycle);

function levelsOf(c) {
  if (!c) return [];
  return [
    { key: 'month', label: '月线', unit: '大周期', note: c.month_note },
    { key: 'week', label: '周线', unit: '中周期', note: c.week_note },
    { key: 'day', label: '日线', unit: '小周期', note: c.day_note },
  ];
}
</script>

<template>
  <el-card v-loading="loading" shadow="never" class="cycle-card">
    <template #header>
      <div class="card-head">
        <span class="card-title">大盘周期位置</span>
        <span class="card-sub">
          <template v-if="cycle">当前行情周期与运行进度，可直接修改</template>
          <template v-else>尚未记录行情周期，可在此新建</template>
        </span>
        <div class="head-actions">
          <el-button
            v-if="!editing && cycle"
            type="primary"
            plain
            size="small"
            :icon="Edit"
            @click="beginEdit"
          >修改</el-button>
          <el-button
            v-if="!editing && !cycle"
            type="primary"
            size="small"
            :icon="Plus"
            @click="beginEdit"
          >新建周期</el-button>
        </div>
      </div>
    </template>

    <div v-if="!editing && cycle" class="overview">
      <div class="ov-day">
        <span class="ov-day-num">{{ cycle.day_no }}</span>
        <span class="ov-day-unit">运行第几天</span>
      </div>
      <div class="ov-body">
        <div class="ov-range">
          <span class="ov-start">{{ cycle.start_date }}</span>
          <span class="ov-sep">→</span>
          <span class="ov-end">{{ cycle.end_date || '至今' }}</span>
          <el-tag v-if="!cycle.end_date" type="success" effect="plain" round size="small">进行中</el-tag>
          <el-tag v-else type="info" effect="plain" round size="small">已结束</el-tag>
          <el-tag :type="convictionType(cycle.conviction)" effect="dark" round size="small">
            {{ cycle.conviction || '未判断' }}
          </el-tag>
          <el-tag type="info" effect="plain" round size="small">本轮总 {{ cycle.total_days }} 个交易日</el-tag>
        </div>
        <div v-if="cycle.basis.length" class="ov-basis">
          <span class="ov-basis-label">底部依据</span>
          <el-tag
            v-for="b in cycle.basis"
            :key="b"
            type="warning"
            effect="plain"
            round
            size="small"
            class="basis-tag"
          >{{ b }}</el-tag>
        </div>
        <div v-if="cycle.note" class="ov-note">{{ cycle.note }}</div>
        <div v-if="dayProgress" class="ov-progress">
          <span class="ov-progress-label">周期内每日详情</span>
          <span class="ov-progress-val">已记录 {{ dayProgress.recorded }} 天</span>
          <span v-if="dayProgress.lastDate" class="ov-progress-date">最近 {{ dayProgress.lastDate }}</span>
          <el-tag v-if="dayProgress.filledToday" type="success" effect="plain" round size="small">今日已记录</el-tag>
          <el-tag v-else type="warning" effect="plain" round size="small">今日未记录</el-tag>
        </div>
      </div>
    </div>

    <div v-if="!editing && cycle" class="level-grid">
      <div v-for="lv in levelsOf(cycle)" :key="lv.key" class="level-tile">
        <div class="tile-head">
          <span class="tile-name">{{ lv.label }}</span>
          <el-tag type="primary" size="small" round effect="plain">{{ lv.unit }}</el-tag>
        </div>
        <div class="tile-note">{{ lv.note || '未记录' }}</div>
      </div>
    </div>

    <div v-if="editing" class="cycle-editor">
      <div class="ed-grid">
        <div class="ed-field">
          <label>起爆日期</label>
          <el-date-picker
            v-model="draft.start_date"
            type="date"
            value-format="YYYY-MM-DD"
            format="YYYY/MM/DD"
            :clearable="false"
            style="width: 100%"
          />
        </div>
        <div class="ed-field">
          <label>结束日期</label>
          <el-date-picker
            v-model="draft.end_date"
            type="date"
            value-format="YYYY-MM-DD"
            format="YYYY/MM/DD"
            clearable
            placeholder="空 = 仍进行中"
            style="width: 100%"
          />
        </div>
        <div class="ed-field">
          <label>持续性判断</label>
          <el-select v-model="draft.conviction" style="width: 100%">
            <el-option v-for="o in convictionOptions" :key="o" :label="o" :value="o" />
          </el-select>
        </div>
      </div>

      <div class="ed-field">
        <label>底部结构依据</label>
        <el-select
          v-model="draft.basis"
          multiple
          filterable
          allow-create
          default-first-option
          placeholder="选择判定行情持续性的结构依据"
          style="width: 100%"
        >
          <el-option v-for="o in basisOptions" :key="o" :label="o" :value="o" />
        </el-select>
      </div>

      <div class="ed-field">
        <label>节点备注</label>
        <el-input
          v-model="draft.note"
          type="textarea"
          :rows="2"
          placeholder="记录关键节点，例如「低点出现日线底部结构，多周期共振，大概率持续」"
        />
      </div>

      <div class="ed-grid">
        <div class="ed-field">
          <label>月线位置</label>
          <el-input v-model="draft.month_note" placeholder="大周期所处位置" />
        </div>
        <div class="ed-field">
          <label>周线结构</label>
          <el-input v-model="draft.week_note" placeholder="中周期结构" />
        </div>
        <div class="ed-field">
          <label>日线节奏</label>
          <el-input v-model="draft.day_note" placeholder="小周期节奏与情绪" />
        </div>
      </div>

      <div class="ed-actions">
        <el-button size="small" :icon="Close" @click="cancelEdit">取消</el-button>
        <el-button type="primary" size="small" :icon="Check" :loading="saving" @click="saveDraft">
          保存周期
        </el-button>
      </div>
    </div>

    <div v-if="!editing && !cycle" class="no-cycle">
      {{ fetchedDate }} 未落在任何已记录的行情周期内，点击右上角「新建周期」开始记录
    </div>
  </el-card>
</template>

<style scoped>
.card-head { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.card-title { font-size: 15px; font-weight: 600; color: var(--text); }
.card-sub { font-size: 12px; color: var(--muted); }
.head-actions { margin-left: auto; display: flex; gap: 8px; }

.overview {
  display: flex; gap: 18px; align-items: center;
  padding: 14px 18px;
  border: 1px solid #dbe4ff; border-radius: 12px;
  background: linear-gradient(135deg, #f2f6ff 0%, #fbfdff 100%);
}
.ov-day {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  min-width: 112px; padding-right: 18px; border-right: 1px dashed #cdd9f5;
}
.ov-day-num {
  font-size: 46px; font-weight: 800; line-height: 1; color: #2563eb;
  font-variant-numeric: tabular-nums;
  text-shadow: 0 2px 10px rgba(37, 99, 235, .22);
}
.ov-day-unit { font-size: 12px; color: #4b6bb8; margin-top: 4px; letter-spacing: 1px; }
.ov-body { display: flex; flex-direction: column; gap: 8px; flex: 1; }
.ov-range { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.ov-start { font-size: 14px; font-weight: 600; color: var(--text); font-variant-numeric: tabular-nums; }
.ov-sep { color: var(--muted); }
.ov-end { font-size: 13px; color: var(--text); font-variant-numeric: tabular-nums; }
.ov-basis { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.ov-basis-label { font-size: 12px; color: var(--muted); }
.basis-tag { max-width: 200px; }
.ov-note { font-size: 12px; color: var(--muted); }
.ov-progress { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.ov-progress-label { font-size: 12px; color: var(--muted); }
.ov-progress-val { font-size: 12px; font-weight: 600; color: #2563eb; }
.ov-progress-date { font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }

.level-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 14px; }
.level-tile {
  border: 1px solid var(--line); border-radius: 10px;
  background: #fcfdff; padding: 10px 14px;
}
.tile-head { display: flex; align-items: center; gap: 8px; }
.tile-name { font-size: 14px; font-weight: 600; color: var(--text); }
.tile-note { margin-top: 8px; font-size: 12px; color: var(--muted); }

.cycle-editor {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 4px 2px 2px;
}
.ed-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.ed-field { display: flex; flex-direction: column; gap: 6px; }
.ed-field label { font-size: 12px; color: var(--muted); }
.ed-actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 2px; }

.no-cycle { font-size: 12px; color: var(--muted); padding: 6px 2px; }

@media (width <= 900px) {
  .overview { flex-direction: column; align-items: stretch; }
  .ov-day { border-right: none; border-bottom: 1px dashed #cdd9f5; padding: 0 0 12px; min-width: 0; }
  .level-grid { grid-template-columns: 1fr; }
  .ed-grid { grid-template-columns: 1fr; }
}
</style>