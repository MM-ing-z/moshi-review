<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Plus } from '@element-plus/icons-vue';
import { api, today, weekdayCN } from '../../api.js';
import ThemeTimeline from '../../components/ThemeTimeline.vue';
import ThemeSpine from '../../components/ThemeSpine.vue';
import StockRoleBoard from '../../components/StockRoleBoard.vue';

const props = defineProps({
  meta: { type: Object, required: true },
  refreshKey: { type: Number, default: 0 },
});

const themes = ref([]);
const loading = ref(false);
const submitting = ref(false);
const showForm = ref(false);

const VITALITY_COLOR = {
  '强延续': 'danger',
  '延续': 'warning',
  '分歧': 'primary',
  '走弱': 'info',
  '已完结': 'info',
};

const VITALITY_DESC = {
  '强延续': '龙头继续加速，梯队完整，量能放大，赚钱效应扩散',
  '延续': '龙头晋级，梯队尚存，题材仍在主升节奏中',
  '分歧': '龙头断板或炸板，跟风分化，等待次日分歧转一致',
  '走弱': '龙头走弱，梯队断层，量能萎缩，仅剩个别补涨',
  '已完结': '龙头倒下，跟风同步退潮，题材正式走完',
};

const DIMENSIONS = [
  { key: 'leader_height', label: '龙头高度', hint: '高度是否继续拔高，是题材生命线', field: 'leader_height', placeholder: '如：7板 / 断板' },
  { key: 'ladder', label: '梯队建制', hint: '有无 2板/3板 接力，断层即危机', field: 'ladder_health', optionKey: 'ladder_health' },
  { key: 'volume', label: '量能趋势', hint: '放量上攻为强，缩量滞涨为弱', field: 'volume_trend', optionKey: 'volume_trend' },
  { key: 'divergence', label: '分歧转一致', hint: '分歧日能否被重新拉回，是最强信号', field: 'divergence', optionKey: 'divergence' },
  { key: 'rotate', label: '新题材衔接', hint: '是否有新脉络抢走资金', field: 'relation', optionKey: 'theme_relations' },
  { key: 'effect', label: '赚钱效应', hint: '后排是否敢追，补涨能否被激活', field: 'strength', slider: true },
];

const form = reactive(emptyTheme());
const startWeekday = ref(weekdayCN(today()));
const drafts = ref([]);
const marketCtx = ref([]);
const phaseOpen = ref([]);

function emptyTheme() {
  return {
    name: '', start_date: today(), scale: '中', drive: '中', stage: '爆发期',
    trend: '', relation: '', cycle_id: '', strength: 0,
    breakout_date: '', peak_date: '', fade_date: '', note: '',
    stocks: '', vitality: '', leader_height: '', ladder_health: '',
    volume_trend: '', divergence: '', vitality_note: '',
    lifecycle: '', run_days: '', phases: '',
    market_pos: '', linkage_note: '',
    market_env: '', env_impact: '',
  };
}

watch(() => form.start_date, (v) => { startWeekday.value = weekdayCN(v); });

function dayDiff(from, to) {
  if (!from) return 0;
  const a = new Date(`${from}T00:00:00`);
  const b = to ? new Date(`${to}T00:00:00`) : new Date(`${today()}T00:00:00`);
  if (Number.isNaN(a.getTime()) || Number.isNaN(b.getTime())) return 0;
  return Math.max(0, Math.round((b - a) / 86400000) + 1);
}

const formRunDays = computed(() => form.run_days || dayDiff(form.start_date));

function themeRunDays(t) {
  if (t.run_days) return t.run_days;
  if (t.lifecycle === '已完结' && t.fade_date) return dayDiff(t.start_date, t.fade_date);
  return dayDiff(t.start_date);
}

function isFinished(t) {
  return t.lifecycle === '已完结' || t.vitality === '已完结';
}

function phaseList(t) {
  if (!t.phases) return [];
  try {
    const arr = JSON.parse(t.phases);
    return Array.isArray(arr) ? arr : [];
  } catch {
    return [];
  }
}

function phaseSpan(p) {
  if (!p.from) return '';
  return p.to ? `${p.from} → ${p.to}` : `${p.from} 至今（进行中）`;
}

function addPhase(t) {
  const arr = phaseList(t);
  arr.push({ name: t.lifecycle || '', from: today(), to: '', note: '',
             env: t.market_env || '' });
  patchTheme(t, { phases: JSON.stringify(arr) }, '已新增一段炒作区间');
}

function updatePhase(t, idx, patch) {
  const arr = phaseList(t).map((p, i) => (i === idx ? { ...p, ...patch } : p));
  patchTheme(t, { phases: JSON.stringify(arr) }, '区间已更新');
}

function removePhase(t, idx) {
  const arr = phaseList(t).filter((_, i) => i !== idx);
  patchTheme(t, { phases: arr.length ? JSON.stringify(arr) : '' }, '已删除该区间');
}

function openPhases(t) {
  const name = 'phases-' + t.id;
  if (!phaseOpen.value.includes(name)) phaseOpen.value = [...phaseOpen.value, name];
}

function positionOf(t) {
  const n = (t.name || '').trim();
  if (!n) return '—';
  for (const d of marketCtx.value) {
    if (!d.leading_sectors && !d.lagging_sectors) continue;
    const lead = (d.leading_sectors || '').includes(n);
    const lag = (d.lagging_sectors || '').includes(n);
    const up = Number(d.sh_index) >= 0;
    if (lead && up) return '领涨主线';
    if (lead && !up) return '逆势独立';
    if (lag) return '退潮补跌';
    if (up) return '共振跟随';
    return '滞后补涨';
  }
  return '—';
}

function boardCue(d) {
  const up = Number(d.sh_index);
  const lv = Number(d.limit_up);
  const ld = Number(d.limit_down);
  if (lv && ld && lv < ld) return '退潮';
  if (up > 0.8 && lv >= 40) return '强';
  if (up < -0.8) return '弱';
  return '震荡';
}

const envToday = computed(() => marketCtx.value[0] || null);

function suggestEnv(d) {
  if (!d) return '';
  const cue = boardCue(d);
  if (cue === '退潮') return '退潮环境';
  if (cue === '强') return '主升环境';
  if (cue === '弱') return '冰点环境';
  return '震荡环境';
}

const envSuggested = computed(() => suggestEnv(envToday.value));

const envAligned = computed(() => {
  if (!form.market_env || !envSuggested.value) return null;
  return form.market_env === envSuggested.value;
});

function applyEnvSuggestion() {
  if (!envSuggested.value) return;
  form.market_env = envSuggested.value;
  form.env_impact = (meta.market_env_impact || {})[envSuggested.value] || '';
}

function emptyPhase() {
  return { name: '', from: today(), to: '', note: '', env: '' };
}

const formPhases = ref([emptyPhase()]);

function addFormPhase() {
  formPhases.value.push(emptyPhase());
}

function removeFormPhase(i) {
  formPhases.value = formPhases.value.filter((_, idx) => idx !== i);
  if (!formPhases.value.length) formPhases.value = [emptyPhase()];
}

function syncFormPhases() {
  form.phases = formPhases.value.filter((p) => p.name || p.from).length
    ? JSON.stringify(formPhases.value.filter((p) => p.name || p.from))
    : '';
}

async function load() {
  loading.value = true;
  try {
    themes.value = (await api.get('/api/themes')) || [];
  } finally {
    loading.value = false;
  }
}

const ENV_ORDER = ['主升环境', '震荡环境', '退潮环境', '冰点环境'];
const ENV_SWATCH = { '主升环境': '#ef4444', '震荡环境': '#eab308', '退潮环境': '#22c55e', '冰点环境': '#3b82f6' };
const ALIVE_VITALITY = ['强延续', '延续', '分歧'];

const envOverview = computed(() => {
  const groups = {};
  ENV_ORDER.forEach((e) => { groups[e] = { env: e, total: 0, alive: 0, ended: 0, themes: [] }; });
  themes.value.forEach((t) => {
    const env = t.market_env;
    if (!env || !groups[env]) return;
    const g = groups[env];
    g.total += 1;
    g.themes.push(t.name);
    const ended = t.vitality === '已完结' || t.lifecycle === '已完结';
    if (ended) g.ended += 1;
    if (ALIVE_VITALITY.includes(t.vitality)) g.alive += 1;
  });
  return ENV_ORDER.map((e) => {
    const g = groups[e];
    const judged = g.alive + g.ended;
    const rate = judged ? Math.round((g.alive / judged) * 100) : null;
    return { ...g, judged, rate, color: ENV_SWATCH[e] };
  });
});

const envChart = computed(() =>
  envOverview.value.filter((g) => g.rate !== null)
);

const envOverall = computed(() => {
  const sum = envOverview.value.reduce(
    (a, g) => ({ judged: a.judged + g.judged, alive: a.alive + g.alive }),
    { judged: 0, alive: 0 }
  );
  return sum.judged ? Math.round((sum.alive / sum.judged) * 100) : null;
});

async function loadMarket() {
  marketCtx.value = (await api.get('/api/market-context')) || [];
}

async function submitTheme(payload, tip) {
  const res = await api.post('/api/themes', payload);
  if (res.error) {
    ElMessage.error(res.error);
    return false;
  }
  ElMessage.success(tip);
  return true;
}

function themePayload(t, overrides = {}) {
  const env = t.market_env || '';
  const impact = t.env_impact || (meta.market_env_impact || {})[env] || '';
  return {
    id: t.id, name: t.name, start_date: t.start_date || '', scale: t.scale,
    drive: t.drive, stage: t.stage, note: t.note || '',
    breakout_date: t.breakout_date || '', peak_date: t.peak_date || '',
    fade_date: t.fade_date || '', trend: t.trend || '', relation: t.relation || '',
    cycle_id: t.cycle_id || '', strength: t.strength || 0,
    stocks: t.stocks || '', vitality: t.vitality || '',
    leader_height: t.leader_height || '', ladder_health: t.ladder_health || '',
    volume_trend: t.volume_trend || '', divergence: t.divergence || '',
    vitality_note: t.vitality_note || '',
    lifecycle: t.lifecycle || '', run_days: t.run_days || 0,
    phases: t.phases || '', market_pos: t.market_pos || '',
    linkage_note: t.linkage_note || '',
    market_env: t.market_env || '', env_impact: impact,
    ...overrides,
  };
}

function queueDraft() {
  if (!form.name.trim()) {
    ElMessage.warning('题材名称必填');
    return;
  }
  if (drafts.value.some((d) => d.name === form.name.trim())) {
    ElMessage.warning(`「${form.name.trim()}」已在待保存列表里`);
    return;
  }
  syncFormPhases();
  form.run_days = formRunDays.value;
  drafts.value.push({ ...form, name: form.name.trim(), uid: Date.now() + Math.random() });
  Object.assign(form, emptyTheme());
  formPhases.value = [emptyPhase()];
  startWeekday.value = weekdayCN(form.start_date);
  ElMessage.success(`已暂存「${drafts.value[drafts.value.length - 1].name}」，可继续录入下一条`);
}

function removeDraft(uid) {
  drafts.value = drafts.value.filter((d) => d.uid !== uid);
}

function setDraftBoard(uid, stocks) {
  const d = drafts.value.find((x) => x.uid === uid);
  if (d) d.stocks = stocks;
}

async function commitDrafts() {
  if (!drafts.value.length) {
    ElMessage.warning('还没有暂存的题材');
    return;
  }
  submitting.value = true;
  try {
    const failed = [];
    for (const d of drafts.value) {
      const res = await api.post('/api/themes', { ...themePayload(d), id: undefined });
      if (res.error) failed.push(`${d.name}：${res.error}`);
    }
    if (failed.length) {
      ElMessage.error(`部分题材保存失败：${failed.join('；')}`);
    }
    if (drafts.value.length - failed.length > 0) {
      ElMessage.success(`已保存 ${drafts.value.length - failed.length} 条题材`);
    }
    drafts.value = drafts.value.filter((d) => failed.some((f) => f.startsWith(d.name)));
    load();
  } finally {
    submitting.value = false;
  }
}

async function addTheme() {
  if (!form.name.trim()) {
    ElMessage.warning('题材名称必填');
    return;
  }
  submitting.value = true;
  try {
    syncFormPhases();
    const ok = await submitTheme(
      { ...themePayload(form), id: undefined, strength: form.strength || 0 },
      `已新增题材「${form.name}」`
    );
    if (!ok) return;
    Object.assign(form, emptyTheme());
    formPhases.value = [emptyPhase()];
    startWeekday.value = weekdayCN(form.start_date);
    load();
  } finally {
    submitting.value = false;
  }
}

async function patchTheme(t, overrides, tip) {
  const ok = await submitTheme(themePayload(t, overrides), tip);
  if (ok) load();
}

async function changeStage(t, stage) {
  await patchTheme(t, { stage }, `「${t.name}」阶段更新为 ${stage}`);
}

async function changeVitality(t, vitality) {
  await patchTheme(t, { vitality }, `「${t.name}」延续性判断为 ${vitality}`);
}

async function saveBoard(t, stocks) {
  if ((t.stocks || '') === (stocks || '')) return;
  await patchTheme(t, { stocks }, `「${t.name}」个股梯队已保存`);
}

async function removeTheme(t) {
  try {
    await ElMessageBox.confirm(`确认删除题材「${t.name}」？`, '删除确认', {
      type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消',
    });
  } catch {
    return;
  }
  await api.del(`/api/themes/${t.id}`);
  ElMessage.success('已删除');
  load();
}

function leaderOf(t) {
  if (!t.stocks) return null;
  try {
    const arr = JSON.parse(t.stocks);
    return arr.find((s) => s.role === '龙头') || null;
  } catch {
    return null;
  }
}

function roleSummary(t) {
  if (!t.stocks) return [];
  try {
    const arr = JSON.parse(t.stocks);
    const counts = {};
    for (const s of arr) counts[s.role] = (counts[s.role] || 0) + 1;
    return Object.entries(counts).map(([role, n]) => ({ role, n }));
  } catch {
    return [];
  }
}

watch(() => props.refreshKey, () => { load(); loadMarket(); });
onMounted(() => { load(); loadMarket(); });
</script>

<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-head">
        <span class="card-title">题材脉络跟踪</span>
        <div class="head-right">
          <el-tag v-if="drafts.length" type="warning" effect="dark" round>
            待保存 {{ drafts.length }} 条
          </el-tag>
          <el-button type="primary" plain @click="showForm = !showForm">
            {{ showForm ? '收起录入' : '录入题材' }}
          </el-button>
        </div>
      </div>
    </template>

    <p class="hint">每个题材是一条独立脉络：看龙头、看梯队、看延续性，从起爆到走完全程盯住。</p>

    <div v-show="showForm" class="form-wrap">
      <el-form label-position="top" class="theme-form">
        <div class="env-gate">
          <div class="env-gate-head">
            <span class="env-gate-title">先判断大盘环境</span>
            <span class="env-gate-tip">
              {{ meta.market_env_impact && form.market_env ? meta.market_env_impact[form.market_env] : '题材不是独立存在的，先定环境，再定题材强弱' }}
            </span>
          </div>
          <div class="env-gate-body">
            <el-radio-group v-model="form.market_env" size="small">
              <el-radio-button v-for="e in meta.market_env" :key="e" :value="e">{{ e }}</el-radio-button>
            </el-radio-group>
            <div class="env-read" v-if="envToday">
              <span class="env-date">{{ envToday.trade_date }}</span>
              <span class="env-chip">沪指 {{ envToday.sh_index }}%</span>
              <span class="env-chip">涨停 {{ envToday.limit_up }} / 跌停 {{ envToday.limit_down }}</span>
              <span class="env-chip" v-if="envToday.max_board">最高 {{ envToday.max_board }} 板</span>
              <span class="env-chip" v-if="envToday.emotion_stage">情绪 {{ envToday.emotion_stage }}</span>
              <span class="env-chip" v-if="envToday.limit_up_premium">昨涨停溢价 {{ envToday.limit_up_premium }}%</span>
              <span class="env-cue">当日 {{ boardCue(envToday) }}</span>
              <el-button
                v-if="envSuggested && form.market_env !== envSuggested"
                size="small" type="primary" link @click="applyEnvSuggestion"
              >
                采用建议：{{ envSuggested }}
              </el-button>
              <el-tag
                v-else-if="envSuggested" size="small" effect="plain"
                :type="envAligned ? 'success' : 'info'" round
              >
                与环境一致
              </el-tag>
            </div>
          </div>
        </div>

        <div class="grid">
          <el-form-item label="题材名称">
            <el-input v-model="form.name" placeholder="如：固态电池" />
          </el-form-item>
          <el-form-item label="起始日期（爆发点）">
            <div class="date-with-week">
              <el-date-picker
                v-model="form.start_date" type="date" value-format="YYYY-MM-DD"
                format="YYYY/MM/DD" :clearable="false" style="flex: 1"
              />
              <el-tag type="primary" effect="plain" round>{{ startWeekday }}</el-tag>
            </div>
          </el-form-item>
          <el-form-item label="规模">
            <el-select v-model="form.scale" style="width: 100%">
              <el-option v-for="s in meta.theme_scales" :key="s" :label="s" :value="s" />
            </el-select>
          </el-form-item>
          <el-form-item label="带动性">
            <el-select v-model="form.drive" style="width: 100%">
              <el-option v-for="d in meta.theme_drives" :key="d" :label="d" :value="d" />
            </el-select>
          </el-form-item>

          <el-form-item label="当前阶段">
            <el-select v-model="form.stage" style="width: 100%">
              <el-option v-for="s in meta.theme_stages" :key="s" :label="s" :value="s" />
            </el-select>
          </el-form-item>
          <el-form-item label="自身强弱">
            <el-select v-model="form.trend" clearable style="width: 100%" placeholder="选择强弱变化">
              <el-option v-for="t in meta.theme_trends" :key="t" :label="t" :value="t" />
            </el-select>
          </el-form-item>
          <el-form-item label="与其他题材关系">
            <el-select v-model="form.relation" clearable style="width: 100%" placeholder="选择关系">
              <el-option v-for="r in meta.theme_relations" :key="r" :label="r" :value="r" />
            </el-select>
          </el-form-item>
          <el-form-item label="跟踪强度（0-10）">
            <el-slider v-model="form.strength" :max="10" show-input />
          </el-form-item>
        </div>

        <el-divider content-position="left">
          <span class="divider-title">题材内个股梯队</span>
        </el-divider>

        <StockRoleBoard
          v-model="form.stocks"
          :roles="meta.stock_roles"
          :criteria="meta.leader_criteria"
        />

        <div class="grid gap-top">
          <el-form-item label="爆发点日期">
            <el-date-picker
              v-model="form.breakout_date" type="date" value-format="YYYY-MM-DD"
              format="YYYY/MM/DD" style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="顶点日期（可留空）">
            <el-date-picker
              v-model="form.peak_date" type="date" value-format="YYYY-MM-DD"
              format="YYYY/MM/DD" style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="衰退起始日期（走完再填）">
            <el-date-picker
              v-model="form.fade_date" type="date" value-format="YYYY-MM-DD"
              format="YYYY/MM/DD" style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="所属炒作大周期">
            <el-input v-model="form.cycle_id" placeholder="如：2026-11 固态电池周期" />
          </el-form-item>
        </div>

        <el-divider content-position="left">
          <span class="divider-title">生命周期与运行天数</span>
        </el-divider>

        <div class="grid">
          <el-form-item label="生命周期阶段">
            <el-select v-model="form.lifecycle" clearable style="width: 100%" placeholder="进行中照实填">
              <el-option v-for="o in meta.theme_lifecycle" :key="o" :label="o" :value="o" />
            </el-select>
          </el-form-item>
          <el-form-item label="已运行天数">
            <div class="days-read">
              <el-tag type="primary" effect="dark" round>{{ formRunDays }} 天</el-tag>
              <span class="days-tip">{{ form.fade_date ? '算至衰退日' : '算至今日，进行中' }}</span>
            </div>
          </el-form-item>
          <el-form-item label="在大盘中的位置">
            <el-select v-model="form.market_pos" clearable style="width: 100%" placeholder="选择位置">
              <el-option v-for="o in meta.theme_market_pos" :key="o" :label="o" :value="o" />
            </el-select>
          </el-form-item>
          <el-form-item label="与大盘共振说明">
            <el-input v-model="form.linkage_note" placeholder="大盘强它更强 / 大盘弱它抗跌" />
          </el-form-item>
        </div>

        <el-divider content-position="left">
          <span class="divider-title">炒作区间（分歧后可再启动，可多段）</span>
        </el-divider>

        <div class="phases">
          <div v-for="(p, i) in formPhases" :key="i" class="phase-row">
            <el-select v-model="p.name" size="small" style="width: 120px" placeholder="阶段">
              <el-option v-for="o in meta.theme_lifecycle" :key="o" :label="o" :value="o" />
            </el-select>
            <el-date-picker
              v-model="p.from" size="small" type="date" value-format="YYYY-MM-DD"
              format="YYYY/MM/DD" style="width: 140px" placeholder="起始"
            />
            <span class="phase-dash">→</span>
            <el-date-picker
              v-model="p.to" size="small" type="date" value-format="YYYY-MM-DD"
              format="YYYY/MM/DD" style="width: 140px" placeholder="至今"
            />
            <el-input v-model="p.note" size="small" style="flex: 1" placeholder="这一段发生了什么" />
            <el-select v-model="p.env" size="small" style="width: 112px" placeholder="当时环境">
              <el-option v-for="o in meta.market_env" :key="o" :label="o" :value="o" />
            </el-select>
            <el-button size="small" type="danger" link @click="removeFormPhase(i)">删除</el-button>
          </div>
          <el-button size="small" type="primary" plain @click="addFormPhase">+ 再加一段</el-button>
        </div>

        <div class="grid">
          <el-form-item label="龙头高度">
            <el-input v-model="form.leader_height" placeholder="如：7板 / 断板" />
          </el-form-item>
          <el-form-item label="梯队建制">
            <el-select v-model="form.ladder_health" clearable style="width: 100%">
              <el-option v-for="o in meta.ladder_health" :key="o" :label="o" :value="o" />
            </el-select>
          </el-form-item>
          <el-form-item label="量能趋势">
            <el-select v-model="form.volume_trend" clearable style="width: 100%">
              <el-option v-for="o in meta.volume_trend" :key="o" :label="o" :value="o" />
            </el-select>
          </el-form-item>
          <el-form-item label="分歧转一致">
            <el-select v-model="form.divergence" clearable style="width: 100%">
              <el-option v-for="o in meta.divergence" :key="o" :label="o" :value="o" />
            </el-select>
          </el-form-item>
          <el-form-item label="综合延续性">
            <el-select v-model="form.vitality" clearable style="width: 100%">
              <el-option v-for="v in meta.theme_vitality" :key="v" :label="v" :value="v" />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item label="备注 / 催化">
          <el-input v-model="form.note" type="textarea" :rows="2" placeholder="题材逻辑、催化事件" />
        </el-form-item>

        <el-form-item label="延续性判断说明">
          <el-input
            v-model="form.vitality_note" type="textarea" :rows="2"
            placeholder="如：龙头 7 板晋级，梯队 5/3/2 完整，放量，暂判延续"
          />
        </el-form-item>

        <div class="form-actions">
          <el-button size="large" @click="addTheme">
            直接保存并关闭
          </el-button>
          <el-button size="large" type="primary" plain @click="queueDraft">
            <el-icon><Plus /></el-icon>
            暂存，继续录入下一条
          </el-button>
        </div>
      </el-form>

      <div v-if="drafts.length" class="drafts">
        <div class="drafts-head">
          <span class="drafts-title">待保存题材（{{ drafts.length }}）</span>
          <span class="drafts-tip">确认无误后一次性入库，同一天可一次录多条脉络</span>
        </div>
        <div v-for="d in drafts" :key="d.uid" class="draft-item">
          <div class="d-head">
            <span class="d-name">{{ d.name }}</span>
            <el-tag v-if="d.vitality" :type="VITALITY_COLOR[d.vitality]" size="small" round effect="dark">
              {{ d.vitality }}
            </el-tag>
            <el-tag size="small" round effect="plain">{{ d.start_date }}</el-tag>
            <el-tag size="small" round effect="plain">规模 {{ d.scale }}</el-tag>
            <el-tag size="small" round effect="plain">带动性 {{ d.drive }}</el-tag>
            <el-tag size="small" round effect="plain">{{ d.stage }}</el-tag>
            <el-tag v-if="d.leader_height" size="small" round effect="plain">
              龙头 {{ d.leader_height }}
            </el-tag>
            <el-button type="danger" link size="small" class="d-del" @click="removeDraft(d.uid)">
              移除
            </el-button>
          </div>
          <div class="d-board">
            <span class="d-board-lbl">个股梯队</span>
            <StockRoleBoard
              :model-value="d.stocks"
              :roles="meta.stock_roles"
              :criteria="meta.leader_criteria"
              @update:model-value="setDraftBoard(d.uid, $event)"
            />
          </div>
        </div>
        <div class="drafts-actions">
          <el-button :disabled="submitting" @click="drafts = []">清空</el-button>
          <el-button type="primary" :loading="submitting" @click="commitDrafts">
            保存全部（{{ drafts.length }} 条）
          </el-button>
        </div>
      </div>
    </div>

    <div class="env-overview">
      <div class="eo-head">
        <span class="eo-title">大盘环境 × 题材延续率</span>
        <span class="eo-tip">
          同一批题材，在不同大盘环境下的存活率对比 —— 这就是可复用的规律
        </span>
        <span v-if="envOverall !== null" class="eo-overall">
          整体延续率 <b>{{ envOverall }}%</b>
        </span>
      </div>

      <div v-if="!envChart.length" class="eo-empty">
        还没有已判断延续性的题材，先给题材标上当前大盘环境与延续性判断
      </div>

      <div v-else class="eo-body">
        <div v-for="g in envChart" :key="g.env" class="eo-row">
          <span class="eo-env" :style="{ background: g.color }">{{ g.env }}</span>
          <div class="eo-bar">
            <div
              class="eo-fill" :style="{ width: (g.rate || 0) + '%', background: g.color }"
            ></div>
            <span class="eo-pct" :style="{ color: g.color }">{{ g.rate }}%</span>
          </div>
          <span class="eo-count">
            延续 {{ g.alive }} / 完结 {{ g.ended }}
            <i v-if="g.total">· 共 {{ g.total }} 个题材</i>
          </span>
          <span class="eo-names">{{ g.themes.join('、') }}</span>
        </div>
      </div>

      <div v-if="envOverview.some((g) => !g.total)" class="eo-legend">
        <span v-for="g in envOverview.filter((x) => !x.total)" :key="g.env" class="eo-legend-item">
          <span class="eo-dot" :style="{ background: g.color }"></span>{{ g.env }} 暂无题材
        </span>
      </div>
    </div>

    <div v-loading="loading">
      <el-empty
        v-if="!themes.length"
        description="暂无跟踪的题材，记录一条新脉络的开始吧"
        :image-size="80"
      />
      <div v-else class="theme-list">
        <div v-for="t in themes" :key="t.id" class="theme-item">
          <div class="t-head">
            <span class="t-name">{{ t.name }}</span>
            <el-tag v-if="t.vitality" :type="VITALITY_COLOR[t.vitality]" effect="dark" size="small" round>
              {{ t.vitality }}
            </el-tag>
            <el-tag :type="t.scale === '大' ? 'warning' : 'info'" size="small" round effect="plain">
              规模 {{ t.scale }}
            </el-tag>
            <el-tag size="small" round effect="plain">带动性 {{ t.drive }}</el-tag>
            <el-tag size="small" round effect="plain">{{ t.trend || '未标强弱' }}</el-tag>
            <el-tag size="small" round effect="plain">{{ t.relation || '未标关系' }}</el-tag>
            <el-tag v-if="t.cycle_id" size="small" round effect="plain">{{ t.cycle_id }}</el-tag>
            <el-tag v-if="t.lifecycle" size="small" round effect="dark">{{ t.lifecycle }}</el-tag>
            <el-tag size="small" round effect="plain">
              {{ themeRunDays(t) }} 天{{ isFinished(t) ? '' : '·进行中' }}
            </el-tag>
            <el-tag v-if="t.market_env" size="small" round effect="plain" class="env-tag">
              {{ t.market_env }}
            </el-tag>
            <el-tag v-if="t.market_pos" size="small" round effect="plain">{{ t.market_pos }}</el-tag>

            <div class="t-head-right">
              <el-select
                :model-value="t.stage" size="small" style="width: 108px"
                @update:model-value="changeStage(t, $event)"
              >
                <el-option v-for="s in meta.theme_stages" :key="s" :label="s" :value="s" />
              </el-select>
              <el-button type="danger" link size="small" @click="removeTheme(t)">删除</el-button>
            </div>
          </div>

          <div v-if="t.vitality" class="vitality-line">
            <span class="vl-label">当前判断</span>
            <span class="vl-text">{{ VITALITY_DESC[t.vitality] }}</span>
          </div>

          <ThemeSpine :theme="t" @pick="openPhases(t)" />

          <el-collapse v-model="phaseOpen" class="phase-collapse">
            <el-collapse-item :name="'phases-' + t.id">
              <template #title>
                <span class="collapse-title">编辑炒作区间（{{ phaseList(t).length }} 段）</span>
              </template>
              <div v-for="(p, i) in phaseList(t)" :key="i" class="phase-row">
                <span class="phase-idx">{{ i + 1 }}</span>
                <el-select
                  :model-value="p.name" size="small" style="width: 120px" placeholder="阶段" clearable
                  @update:model-value="updatePhase(t, i, { name: $event })"
                >
                  <el-option v-for="o in meta.theme_lifecycle" :key="o" :label="o" :value="o" />
                </el-select>
                <el-date-picker
                  :model-value="p.from" size="small" type="date" value-format="YYYY-MM-DD"
                  format="YYYY/MM/DD" style="width: 140px" placeholder="起始"
                  @update:model-value="updatePhase(t, i, { from: $event })"
                />
                <span class="phase-dash">→</span>
                <el-date-picker
                  :model-value="p.to" size="small" type="date" value-format="YYYY-MM-DD"
                  format="YYYY/MM/DD" style="width: 140px" placeholder="至今"
                  @update:model-value="updatePhase(t, i, { to: $event })"
                />
                <el-select
                  :model-value="p.env" size="small" style="width: 112px" placeholder="当时环境" clearable
                  @update:model-value="updatePhase(t, i, { env: $event })"
                >
                  <el-option v-for="o in meta.market_env" :key="o" :label="o" :value="o" />
                </el-select>
                <el-input
                  :model-value="p.note" size="small" style="flex: 1" placeholder="这一段发生了什么"
                  @change="updatePhase(t, i, { note: $event })"
                />
                <el-button size="small" type="danger" link @click="removePhase(t, i)">删除</el-button>
              </div>
              <div class="phase-add">
                <el-button size="small" type="primary" plain @click="addPhase(t)">+ 再加一段</el-button>
                <span v-if="phaseList(t).length" class="phase-span">
                  {{ phaseSpan(phaseList(t)[0]) }}
                </span>
              </div>
            </el-collapse-item>
          </el-collapse>

          <div class="t-body">
            <div class="t-left">
              <ThemeTimeline :theme="t" />
            </div>
            <div class="t-right">
              <div class="dim-line">
                <span class="dim-k">梯队</span>
                <span class="dim-v">{{ t.ladder_health || '—' }}</span>
              </div>
              <div class="dim-line">
                <span class="dim-k">量能</span>
                <span class="dim-v">{{ t.volume_trend || '—' }}</span>
              </div>
              <div class="dim-line">
                <span class="dim-k">分歧</span>
                <span class="dim-v">{{ t.divergence || '—' }}</span>
              </div>
              <div class="dim-line">
                <span class="dim-k">效应</span>
                <span class="dim-v">{{ t.strength || 0 }}/10</span>
              </div>
            </div>
          </div>

          <div class="role-bar">
            <div v-if="leaderOf(t)" class="leader-box">
              <span class="lb-tag">龙头</span>
              <span class="lb-name">{{ leaderOf(t).name }}</span>
              <span v-if="leaderOf(t).board" class="lb-board">{{ leaderOf(t).board }}板</span>
              <span v-if="t.leader_height" class="lb-height">当前高度 {{ t.leader_height }}</span>
            </div>
            <div v-else class="leader-box empty">
              <span class="lb-tag">龙头</span>
              <span class="lb-none">未录入</span>
            </div>
            <div class="role-tags">
              <el-tag v-for="r in roleSummary(t)" :key="r.role" size="small" effect="plain" round>
                {{ r.role }} {{ r.n }}
              </el-tag>
              <span v-if="!roleSummary(t).length" class="gap-tip">尚未录入个股梯队</span>
            </div>
          </div>

          <el-collapse class="role-collapse">
            <el-collapse-item title="展开编辑个股梯队" name="roles">
              <StockRoleBoard
                :model-value="t.stocks || ''"
                :roles="meta.stock_roles"
                :criteria="meta.leader_criteria"
                @update:model-value="saveBoard(t, $event)"
              />
            </el-collapse-item>
          </el-collapse>

          <el-divider content-position="left">
            <span class="divider-title">延续性六维度</span>
          </el-divider>
          <div class="dim-grid">
            <div v-for="d in DIMENSIONS" :key="d.key" class="dim-card">
              <div class="dim-head">
                <span class="dim-label">{{ d.label }}</span>
                <span class="dim-hint">{{ d.hint }}</span>
              </div>
              <div class="dim-value">
                <el-select
                  v-if="d.optionKey"
                  :model-value="t[d.field]" size="small" clearable style="width: 100%"
                  placeholder="未填"
                  @update:model-value="patchTheme(t, { [d.field]: $event }, '已更新' + d.label)"
                >
                  <el-option v-for="o in (meta[d.optionKey] || [])" :key="o" :label="o" :value="o" />
                </el-select>
                <el-slider
                  v-else-if="d.slider"
                  :model-value="t[d.field] || 0" :max="10" size="small"
                  @update:model-value="patchTheme(t, { [d.field]: $event }, '已更新' + d.label)"
                />
                <el-input
                  v-else
                  :model-value="t[d.field] || ''" size="small" :placeholder="d.placeholder"
                  @change="patchTheme(t, { [d.field]: $event }, '已更新' + d.label)"
                />
              </div>
            </div>
          </div>

          <div class="vitality-pick">
            <span class="vp-label">综合延续性判断</span>
            <el-radio-group
              :model-value="t.vitality" size="small"
              @update:model-value="changeVitality(t, $event)"
            >
              <el-radio-button v-for="v in meta.theme_vitality" :key="v" :value="v">
                {{ v }}
              </el-radio-button>
            </el-radio-group>
          </div>

          <div v-if="t.vitality_note" class="t-note">{{ t.vitality_note }}</div>
          <div v-if="t.note" class="t-note">备注：{{ t.note }}</div>
        </div>
      </div>
    </div>
  </el-card>
</template>

<style scoped>
.card-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.card-title { font-size: 15px; font-weight: 600; }
.head-right { display: flex; align-items: center; gap: 10px; }
.hint { color: var(--muted); font-size: 12.5px; margin: 0 0 14px; }

.form-wrap { padding-bottom: 8px; border-bottom: 1px dashed var(--line); margin-bottom: 14px; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0 16px; }
.gap-top { margin-top: 12px; }
.date-with-week { display: flex; align-items: center; gap: 8px; width: 100%; }
.divider-title { font-size: 13px; color: var(--muted); }
.form-actions { display: flex; justify-content: flex-end; gap: 10px; }
.env-tag { border-color: #b9dcff; color: #2a7fd4; background: #f2f8ff; }

.env-gate {
  margin-bottom: 16px;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-left: 3px solid #409eff;
  border-radius: 8px;
  background: #f7fafe;
}
.env-gate-head { display: flex; align-items: baseline; gap: 10px; margin-bottom: 10px; }
.env-gate-title { font-size: 13px; font-weight: 600; color: #303133; }
.env-gate-tip { font-size: 12px; color: var(--muted); }
.env-gate-body { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.env-read { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.env-date { font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }
.env-chip {
  font-size: 11.5px;
  padding: 2px 8px;
  border-radius: 10px;
  background: #eef2f7;
  color: #5b6675;
  font-variant-numeric: tabular-nums;
}
.env-cue { font-size: 11.5px; padding: 2px 8px; border-radius: 10px; background: #fff3e0; color: #b26a00; }

.days-read { display: flex; align-items: center; gap: 8px; }
.days-tip { font-size: 12px; color: var(--muted); }
.phases { display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px; }
.phase-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.phase-dash { color: var(--muted); font-size: 12px; }
.phase-idx {
  width: 18px; height: 18px; flex: none;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 10.5px; color: #fff; background: #93b4f7; border-radius: 50%;
}
.phase-add { display: flex; align-items: center; gap: 12px; margin-top: 8px; }
.phase-span { font-size: 11.5px; color: var(--muted); }
.phase-collapse { margin-top: 2px; }
.phase-collapse :deep(.el-collapse-item__header) { font-size: 12.5px; color: var(--muted); height: 34px; }
.collapse-title { font-size: 12.5px; color: var(--muted); }

.drafts {
  margin-top: 14px;
  border: 1px solid #ffe0b2;
  border-radius: 10px;
  padding: 12px 14px;
  background: #fffbf5;
}
.drafts-head { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
.drafts-title { font-size: 13.5px; font-weight: 600; color: #d46b08; }
.drafts-tip { font-size: 12px; color: var(--muted); }
.draft-item {
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 10px 12px;
  background: #fff;
  margin-bottom: 10px;
}
.d-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.d-name { font-size: 14px; font-weight: 600; color: var(--brand); }
.d-del { margin-left: auto; }
.d-board { margin-top: 10px; }
.d-board-lbl { display: block; font-size: 12px; color: var(--muted); margin-bottom: 6px; }
.drafts-actions { display: flex; justify-content: flex-end; gap: 10px; }

.theme-list { display: flex; flex-direction: column; gap: 14px; }
.env-overview {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 12px 14px;
  background: #f8fafd;
  margin-bottom: 16px;
}
.eo-head { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
.eo-title { font-size: 13.5px; font-weight: 600; }
.eo-tip { font-size: 12px; color: var(--muted); }
.eo-overall { font-size: 12px; color: var(--muted); margin-left: auto; }
.eo-overall b { font-size: 15px; color: #303133; font-variant-numeric: tabular-nums; }
.eo-empty { font-size: 12px; color: var(--muted); padding: 6px 0; }
.eo-body { display: flex; flex-direction: column; gap: 9px; }
.eo-row { display: grid; grid-template-columns: 84px 1fr 200px; align-items: center; gap: 12px; }
.eo-env {
  font-size: 11.5px; color: #fff; text-align: center;
  padding: 2px 8px; border-radius: 10px; white-space: nowrap;
}
.eo-bar {
  position: relative; height: 16px; border-radius: 8px;
  background: #eef2f7; display: flex; align-items: center; overflow: hidden;
}
.eo-fill { height: 100%; border-radius: 8px; transition: width .3s; opacity: .28; }
.eo-pct {
  position: absolute; right: 8px; font-size: 11.5px; font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.eo-count { font-size: 11.5px; color: #475569; font-variant-numeric: tabular-nums; }
.eo-count i { color: var(--muted); font-style: normal; }
.eo-names {
  grid-column: 2 / 4; font-size: 11px; color: var(--muted);
  margin-top: -4px; line-height: 1.4;
}
.eo-legend { display: flex; gap: 14px; flex-wrap: wrap; margin-top: 10px; }
.eo-legend-item { font-size: 11px; color: var(--muted); display: inline-flex; align-items: center; gap: 4px; }
.eo-dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.theme-item {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 14px 16px;
  background: #fcfdff;
  transition: .15s;
}
.theme-item:hover { border-color: #bcd0ff; box-shadow: 0 3px 12px rgb(59 110 246 / 8%); }
.t-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.t-name { font-size: 15px; font-weight: 600; color: var(--brand); margin-right: 4px; }
.t-head-right { margin-left: auto; display: flex; align-items: center; gap: 10px; }

.vitality-line {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  padding: 6px 10px;
  border-radius: 6px;
  background: #f6f9ff;
  font-size: 12.5px;
}
.vl-label { color: var(--brand); font-weight: 600; }
.vl-text { color: #4b5675; }

.t-body { display: flex; gap: 14px; align-items: flex-start; }
.t-left { flex: 1; min-width: 0; }
.t-right {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 4px 16px;
  min-width: 210px;
  padding: 6px 10px;
  border-radius: 7px;
  background: #f6f9ff;
  margin-top: 12px;
}
.dim-line { display: flex; align-items: center; gap: 6px; font-size: 12px; }
.dim-k { color: var(--muted); }
.dim-v { color: #303b52; font-weight: 600; }

.role-bar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-top: 10px; }
.leader-box {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px;
  border-radius: 7px;
  background: linear-gradient(90deg, #fff2f0, #fff8f6);
  border: 1px solid #ffccc7;
}
.leader-box.empty { background: #f6f8fc; border-color: var(--line); }
.lb-tag { font-size: 11.5px; color: #cf1322; font-weight: 600; }
.lb-name { font-size: 13.5px; font-weight: 700; color: #cf1322; }
.lb-board { font-size: 12px; color: #d4380d; font-weight: 600; }
.lb-height { font-size: 11.5px; color: #a8071a; opacity: .85; }
.lb-none { font-size: 12.5px; color: var(--muted); }

.role-tags { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.gap-tip { font-size: 12px; color: var(--muted); }
.role-collapse { margin-top: 8px; }
.role-collapse :deep(.el-collapse-item__header) { font-size: 12.5px; color: var(--muted); height: 34px; }

.dim-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.dim-card {
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 8px 10px;
  background: #fcfdff;
}
.dim-head { display: flex; flex-direction: column; gap: 2px; margin-bottom: 6px; }
.dim-label { font-size: 12.5px; font-weight: 600; color: #303b52; }
.dim-hint { font-size: 11.5px; color: var(--muted); line-height: 1.35; }

.vitality-pick { display: flex; align-items: center; gap: 12px; margin-top: 12px; flex-wrap: wrap; }
.vp-label { font-size: 12.5px; font-weight: 600; color: #303b52; }

.t-note {
  margin-top: 10px;
  font-size: 12.5px;
  color: var(--muted);
  background: #f4f7fd;
  border-radius: 6px;
  padding: 6px 10px;
}

@media (width <= 1100px) {
  .grid { grid-template-columns: repeat(2, 1fr); }
  .dim-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (width <= 900px) {
  .grid { grid-template-columns: 1fr; }
  .dim-grid { grid-template-columns: 1fr; }
  .t-body { flex-direction: column; }
  .t-right { width: 100%; }
}
</style>