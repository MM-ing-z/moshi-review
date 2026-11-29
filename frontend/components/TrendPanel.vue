<script setup>
import { computed } from 'vue';
import { Plus, Delete } from '@element-plus/icons-vue';

const props = defineProps({
  modelValue: { type: Object, required: true },
  meta: { type: Object, required: true },
  defaults: { type: Object, default: () => ({}) },
  editable: { type: Boolean, default: true },
});
const emit = defineEmits(['update:modelValue']);

const snap = computed(() => props.modelValue);

const LEVELS = [
  { key: 'month', label: '月线', unit: '最大周期', type: 'month', ph: 'YYYY/MM' },
  { key: 'week', label: '周线', unit: '中周期', type: 'date', ph: 'YYYY/MM/DD' },
  { key: 'day', label: '日线', unit: '小周期', type: 'date', ph: 'YYYY/MM/DD' },
];

const stages = computed(() => props.meta.trend_stages || []);
const reasons = computed(() => props.meta.trend_reasons || []);

const STAGE_GROUPS = [
  { key: 'month', label: '月线 · 位置与趋势段' },
  { key: 'week', label: '周线 · 结构' },
  { key: 'day', label: '日线 · 节奏与情绪' },
];

const REASON_GROUPS = [
  { key: 'month', label: '长周期 · 宏观与流动性' },
  { key: 'week', label: '中周期 · 板块与题材轮动' },
  { key: 'day', label: '短周期 · 个股与消息' },
];

const MONTH_STAGES = [
  '低九', '低八', '低七', '低六', '低五', '低四', '低三', '低二', '低一',
  '寻底盘整', '低位筑底', '筑底完成', '底部抬高',
  '高一', '高二', '高三', '高四', '高五', '高六', '高七', '高八', '高九',
  '突破确认', '加速段', '高位钝化', '高位见顶', '顶部构筑',
  '下降初期', '下降中段', '下降末段', '衰竭段', '止跌信号',
  '上升中的调整', '回踩确认', '震荡整理',
];

const WEEK_STAGES = [
  '周线突破', '周线回踩', '周线加速', '周线破位', '周线反抽', '周线背离',
  '下降初期', '下降中段', '下降末段', '止跌信号',
  '突破确认', '回踩确认', '震荡整理', '上升中的调整',
];

const DAY_STAGES = [
  '日内加速', '日内分歧', '日内修复', '情绪冰点', '情绪低迷',
  '情绪修复', '情绪亢奋', '情绪退潮',
  '量能放大', '量能萎缩', '技术面突破', '技术面破位',
];

const MONTH_REASONS = [
  '货币宽松', '货币收紧', '降息预期', '加息预期',
  '经济复苏', '经济见顶', '经济衰退', '通胀压力', '通缩压力',
  '汇率波动', '人民币贬值', '人民币升值',
  '外资流入', '外资流出', '增量资金入场', '存量博弈',
  '注册制改革', '监管收紧', '救市政策', '国家队护盘',
  '估值修复', '估值泡沫', '盈利周期见底', '盈利周期见顶',
  '重大政策利好', '重大政策利空', '行业景气反转', '产业升级',
  '地缘冲突', '国际关系变化', '美股走弱', '美股走强',
];

const WEEK_REASONS = [
  '新题材出现', '旧题材退潮', '主线切换', '板块轮动', '风格切换',
  '题材接力', '高低切换', '主线发酵', '主线退潮',
  '板块补涨', '板块分化', '资金分流', '资金回流',
  '资金流入', '资金撤离', '获利回吐',
];

const DAY_REASONS = [
  '龙头带动', '龙头断板', '龙头炸板', '龙头加速',
  '业绩预期', '业绩暴雷', '消息面利好', '消息面利空',
  '突发事件', '政策利好', '政策收紧',
  '获利回吐', '恐慌抛售', '抄底资金', '机构调仓',
  '技术面突破', '技术面破位', '量能放大', '量能萎缩',
  '外围市场', '资金流入', '资金撤离',
];

function stageOptionsFor(key) {
  const base = { month: MONTH_STAGES, week: WEEK_STAGES, day: DAY_STAGES }[key] || [];
  const extra = stages.value.filter((s) => !base.includes(s));
  return [
    { label: STAGE_GROUPS.find((g) => g.key === key)?.label || '常用', options: base },
    { label: '其他补充', options: extra },
  ].filter((g) => g.options.length);
}

function reasonOptionsFor(key) {
  const base = { month: MONTH_REASONS, week: WEEK_REASONS, day: DAY_REASONS }[key] || [];
  const extra = reasons.value.filter((r) => !base.includes(r));
  return [
    { label: REASON_GROUPS.find((g) => g.key === key)?.label || '常用', options: base },
    { label: '其他补充', options: extra },
  ].filter((g) => g.options.length);
}

function get(field) {
  return snap.value[`trend_${field}`] || '';
}

function set(field, val) {
  emit('update:modelValue', { ...props.modelValue, [`trend_${field}`]: val });
}

function domains(key) {
  const raw = snap.value[`trend_${key}_segments`];
  if (!raw) return [];
  try {
    const arr = JSON.parse(raw);
    return Array.isArray(arr) ? arr : [];
  } catch {
    return [];
  }
}

function segments(key) {
  const segs = domains(key).slice();
  if (segs.length === 0) {
    const legacyStage = get(`${key}_stage`);
    const legacyFrom = get(`${key}_from`);
    if (legacyStage || legacyFrom) {
      segs.push({ from: legacyFrom || '', to: '', stage: legacyStage || '', reason: '' });
    }
  }
  return segs;
}

function saveSegments(key, arr) {
  set(`${key}_segments`, arr.length ? JSON.stringify(arr) : '');
}

function addSegment(key) {
  const arr = domains(key).slice();
  arr.push({ from: '', to: '', stage: '', reason: '' });
  saveSegments(key, arr);
}

function removeSegment(key, idx) {
  const arr = domains(key).slice();
  arr.splice(idx, 1);
  saveSegments(key, arr);
}

function updateSegment(key, idx, field, val) {
  const arr = domains(key).slice();
  arr[idx] = { ...arr[idx], [field]: val || '' };
  saveSegments(key, arr);
}

const UP_WORDS = [
  '上升', '加速', '突破', '回踩确认', '亢奋', '修复', '走高', '反弹',
  '筑底完成', '底部抬高', '止跌', '见底', '周线突破', '周线回踩', '周线加速',
  '日内加速', '情绪修复', '突破确认',
];
const DOWN_WORDS = [
  '下降', '衰竭', '破位', '退潮', '冰点', '低迷', '高位钝化', '高位见顶',
  '顶部构筑', '寻底盘整', '低位筑底', '周线破位', '周线反抽', '周线背离',
  '日内分歧', '恐慌',
];

function directionOf(stage) {
  if (!stage) return '';
  const ld = stage.match(/^低([一二三四五六七八九])$/);
  if (ld) {
    const n = '一二三四五六七八九'.indexOf(ld[1]) + 1;
    return n >= 5 ? '下降趋势' : '横盘震荡';
  }
  const hd = stage.match(/^高([一二三四五六七八九])$/);
  if (hd) {
    const n = '一二三四五六七八九'.indexOf(hd[1]) + 1;
    return n >= 6 ? '下降趋势' : '上升趋势';
  }
  if (DOWN_WORDS.some((w) => stage.includes(w))) return '下降趋势';
  if (UP_WORDS.some((w) => stage.includes(w))) return '上升趋势';
  return '横盘震荡';
}

function currentOf(key) {
  const segs = segments(key);
  if (!segs.length) return { dir: '', stage: '', duration: '' };
  const last = segs[segs.length - 1];
  return {
    dir: directionOf(last.stage),
    stage: last.stage || '',
    duration: durationOf(key, last),
  };
}

function tagType(dir) {
  if (dir === '上升趋势') return 'danger';
  if (dir === '下降趋势') return 'success';
  return 'info';
}

function arrow(dir) {
  if (dir === '上升趋势') return '↑';
  if (dir === '下降趋势') return '↓';
  return '→';
}

function segOpen(seg) {
  return !seg.to;
}

function rangeText(seg) {
  const from = seg.from || '未填';
  const to = seg.to || '至今';
  return `${from} ~ ${to}`;
}

function parseDate(s) {
  if (!s) return null;
  const d = new Date(`${s}T00:00:00`);
  return Number.isNaN(d.getTime()) ? null : d;
}

function isWeekend(d) {
  const w = d.getDay();
  return w === 0 || w === 6;
}

function tradeDaysBetween(from, to) {
  const a = parseDate(from);
  if (!a) return 0;
  const b = parseDate(to) || parseDate(todayStr());
  if (!b) return 0;
  if (b < a) return 0;
  let n = 0;
  const cur = new Date(a.getTime());
  while (cur <= b) {
    if (!isWeekend(cur)) n += 1;
    cur.setDate(cur.getDate() + 1);
  }
  return n;
}

function todayStr() {
  const d = new Date();
  const p = (v) => String(v).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function dayDiff(from, to) {
  if (!from) return 0;
  return tradeDaysBetween(from, to);
}

function monthDiff(from, to) {
  if (!from) return 0;
  const m = /^(\d{4})-(\d{1,2})/.exec(from);
  if (!m) return 0;
  const y1 = Number(m[1]);
  const mo1 = Number(m[2]);
  let y2 = new Date().getFullYear();
  let mo2 = new Date().getMonth() + 1;
  const t = to ? /^(\d{4})-(\d{1,2})/.exec(to) : null;
  if (t) {
    y2 = Number(t[1]);
    mo2 = Number(t[2]);
  }
  return Math.max(0, (y2 - y1) * 12 + (mo2 - mo1));
}

function durationOf(key, seg) {
  if (!seg || !seg.from) return '';
  if (key === 'month') {
    const n = monthDiff(seg.from, seg.to);
    return n > 0 ? `${n} 个月` : '不足 1 个月';
  }
  if (key === 'week') {
    const d = dayDiff(seg.from, seg.to);
    const w = Math.floor((d - 1) / 5);
    return w > 0 ? `${w} 周` : `${d} 天`;
  }
  const d = dayDiff(seg.from, seg.to);
  return `${d} 天`;
}
</script>

<template>
  <el-card shadow="never" class="trend-card">
    <template #header>
      <div class="card-head">
        <span class="card-title">大盘周期位置</span>
        <span class="card-sub">
          <template v-if="editable">
            按月 / 周 / 日记录运行区间；每段记起止时间、阶段与原因，「当前」由最后一段自动汇总
          </template>
          <template v-else>
            当前月 / 周 / 日所处位置与驱动原因（只读），如需修改请到「周期分析」页
          </template>
        </span>
        <span v-if="!editable" class="card-badge">只读摘要</span>
      </div>
    </template>

    <div class="level-list">
      <div v-for="lv in LEVELS" :key="lv.key" class="level-block">
        <div class="level-head">
          <div class="level-label">
            <span class="lv-name">{{ lv.label }}</span>
            <el-tag type="primary" size="small" round effect="plain">{{ lv.unit }}</el-tag>
          </div>

          <div class="level-badge">
            <template v-if="currentOf(lv.key).stage || currentOf(lv.key).dir">
              <el-tag
                v-if="currentOf(lv.key).dir"
                :type="tagType(currentOf(lv.key).dir)"
                effect="dark"
                round
                size="small"
              >
                {{ arrow(currentOf(lv.key).dir) }} {{ currentOf(lv.key).dir }}
              </el-tag>
              <el-tag v-if="currentOf(lv.key).stage" type="warning" effect="plain" round size="small">
                {{ currentOf(lv.key).stage }}
              </el-tag>
              <el-tag
                v-if="currentOf(lv.key).duration"
                type="info"
                effect="plain"
                round
                size="small"
              >
                已持续 {{ currentOf(lv.key).duration }}
              </el-tag>
            </template>
            <el-tag v-else type="info" effect="plain" round size="small">未判断</el-tag>
          </div>

          <el-button
            v-if="editable"
            link
            type="primary"
            size="small"
            :icon="Plus"
            @click="addSegment(lv.key)"
          >
            新增一段
          </el-button>
        </div>

        <div class="seg-area">
          <div v-if="segments(lv.key).length === 0" class="seg-empty">
            <template v-if="editable">
              暂无区间记录。点「新增一段」记录如「上升段 / 调整段」的起止时间、阶段与原因
            </template>
            <template v-else>
              尚未记录{{ lv.label }}周期判断
            </template>
          </div>

          <div
            v-for="(seg, idx) in segments(lv.key)"
            :key="idx"
            class="seg-row"
          >
            <span class="seg-index">{{ idx + 1 }}</span>

            <template v-if="editable">
              <el-date-picker
                :model-value="seg.from"
                :type="lv.type"
                :format="lv.ph"
                :value-format="lv.type === 'month' ? 'YYYY-MM' : 'YYYY-MM-DD'"
                placeholder="起"
                size="small"
                style="width: 138px"
                @update:model-value="updateSegment(lv.key, idx, 'from', $event)"
              />
              <span class="seg-dash">~</span>
              <el-date-picker
                :model-value="seg.to"
                :type="lv.type"
                :format="lv.ph"
                :value-format="lv.type === 'month' ? 'YYYY-MM' : 'YYYY-MM-DD'"
                placeholder="止（空=进行中）"
                size="small"
                style="width: 158px"
                @update:model-value="updateSegment(lv.key, idx, 'to', $event)"
              />
              <el-select
                :model-value="seg.stage"
                size="small"
                filterable
                allow-create
                default-first-option
                clearable
                placeholder="阶段（低几 / 趋势段 / 情绪）"
                style="width: 200px"
                @update:model-value="updateSegment(lv.key, idx, 'stage', $event)"
              >
                <el-option-group
                  v-for="g in stageOptionsFor(lv.key)"
                  :key="g.label"
                  :label="g.label"
                >
                  <el-option v-for="s in g.options" :key="s" :label="s" :value="s" />
                </el-option-group>
              </el-select>
              <el-select
                :model-value="seg.reason"
                size="small"
                filterable
                allow-create
                default-first-option
                clearable
                placeholder="驱动原因（宏观 / 轮动 / 个股）"
                style="flex: 1; min-width: 200px"
                @update:model-value="updateSegment(lv.key, idx, 'reason', $event)"
              >
                <el-option-group
                  v-for="g in reasonOptionsFor(lv.key)"
                  :key="g.label"
                  :label="g.label"
                >
                  <el-option v-for="r in g.options" :key="r" :label="r" :value="r" />
                </el-option-group>
              </el-select>
              <el-tag v-if="segOpen(seg)" type="success" size="small" effect="plain" round>进行中</el-tag>
              <span v-if="durationOf(lv.key, seg)" class="seg-duration">
                {{ durationOf(lv.key, seg) }}
              </span>
              <el-button
                link
                type="danger"
                size="small"
                :icon="Delete"
                @click="removeSegment(lv.key, idx)"
              />
            </template>

            <template v-else>
              <span class="ro-range">{{ rangeText(seg) }}</span>
              <span v-if="durationOf(lv.key, seg)" class="ro-duration">
                {{ durationOf(lv.key, seg) }}
              </span>
              <el-tag
                v-if="seg.stage"
                :type="tagType(directionOf(seg.stage))"
                effect="plain"
                size="small"
                round
              >
                {{ arrow(directionOf(seg.stage)) }} {{ seg.stage }}
              </el-tag>
              <span v-else class="ro-muted">阶段未填</span>
              <span class="ro-reason">
                <span class="ro-reason-label">驱动</span>
                {{ seg.reason || '未填' }}
              </span>
              <el-tag v-if="segOpen(seg)" type="success" size="small" effect="plain" round>进行中</el-tag>
            </template>
          </div>
        </div>
      </div>
    </div>
  </el-card>
</template>

<style scoped>
.card-head { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.card-title { font-size: 15px; font-weight: 600; color: var(--text); }
.card-sub { font-size: 12px; color: var(--muted); }
.card-badge {
  font-size: 11px; color: var(--muted);
  border: 1px solid var(--line); border-radius: 10px;
  padding: 1px 8px; background: #f5f7fd;
}

.ro-range { font-size: 12px; color: var(--text); font-variant-numeric: tabular-nums; }
.ro-duration {
  font-size: 11px; color: #d97706;
  background: #fff7e6; border-radius: 8px; padding: 1px 8px;
  font-variant-numeric: tabular-nums;
}
.seg-duration { font-size: 11px; color: #d97706; white-space: nowrap; }
.ro-muted { font-size: 12px; color: var(--muted); }
.ro-reason { font-size: 12px; color: var(--text); display: flex; align-items: center; gap: 6px; }
.ro-reason-label {
  font-size: 11px; color: var(--muted);
  border: 1px solid var(--line); border-radius: 6px; padding: 0 6px;
}

.level-list { display: flex; flex-direction: column; gap: 12px; }

.level-block {
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #fcfdff;
  padding: 10px 14px 12px;
  transition: .15s;
}
.level-block:hover { border-color: #bcd0ff; background: #fff; }

.level-head {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.level-label { display: flex; align-items: center; gap: 8px; white-space: nowrap; min-width: 112px; }
.lv-name { font-size: 14px; font-weight: 600; color: var(--text); white-space: nowrap; }

.level-badge { margin-left: auto; display: flex; align-items: center; gap: 8px; }

.seg-area { margin-top: 10px; padding-top: 8px; border-top: 1px dashed var(--line); }
.seg-empty { font-size: 12px; color: var(--muted); padding: 6px 0 2px; }

.seg-row { display: flex; align-items: center; gap: 8px; margin-top: 8px; flex-wrap: wrap; }
.seg-index {
  width: 20px; height: 20px; line-height: 20px; text-align: center;
  font-size: 11px; color: var(--muted); border-radius: 50%;
  background: #eef2fb; flex: none;
}
.seg-dash { color: var(--muted); font-size: 12px; }

@media (width <= 1200px) {
  .level-badge { margin-left: 0; }
}
</style>