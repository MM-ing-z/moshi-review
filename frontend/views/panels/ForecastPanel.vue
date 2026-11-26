<script setup>
import { computed } from 'vue';

const props = defineProps({
  modelValue: { type: Object, required: true },
  meta: { type: Object, required: true },
  prevPlan: { type: Object, default: null },
});
const emit = defineEmits(['update:modelValue']);

const form = computed(() => props.modelValue);

function set(key, val) {
  emit('update:modelValue', { ...props.modelValue, [key]: val });
}

const planRows = computed(() => {
  const p = props.prevPlan;
  if (!p) return [];
  return [
    { label: '指数预判', value: p.next_index_view },
    { label: '重点方向', value: p.next_focus },
    { label: '买入条件', value: p.next_buy_rule },
    { label: '放弃条件', value: p.next_abandon_rule },
    { label: '风险点', value: p.next_risk },
    { label: '仓位计划', value: p.next_position_plan },
  ].filter((r) => r.value);
});

const verdictTag = computed(() => ({
  对: 'success',
  部分对: 'warning',
  错: 'danger',
}[form.value.verdict] || 'info'));

function applyPrevPlan() {
  const p = props.prevPlan;
  if (!p) return;
  const text = [
    `【昨日指数预判】${p.next_index_view || '—'}`,
    `【重点方向】${p.next_focus || '—'}`,
    `【买入条件】${p.next_buy_rule || '—'}`,
    `【放弃条件】${p.next_abandon_rule || '—'}`,
    `【风险点】${p.next_risk || '—'}`,
    `【仓位计划】${p.next_position_plan || '—'}`,
  ].join('\n');
  set('prev_forecast', text);
}
</script>

<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-head">
        <span class="card-title">预判验证</span>
        <span class="card-sub">复盘闭环核心：昨日怎么预判，今日怎么走，错了为什么错</span>
      </div>
    </template>

    <div v-if="planRows.length" class="prev-plan">
      <div class="prev-head">
        <span class="prev-title">昨日预案</span>
        <el-button size="small" type="primary" plain @click="applyPrevPlan">
          带入为预判
        </el-button>
      </div>
      <div class="prev-body">
        <div v-for="r in planRows" :key="r.label" class="prev-row">
          <span class="prev-label">{{ r.label }}</span>
          <span class="prev-value">{{ r.value }}</span>
        </div>
      </div>
    </div>

    <el-form label-position="top">
      <el-form-item label="昨日预判（今日开盘前的判断）">
        <el-input
          :model-value="form.prev_forecast" type="textarea" :rows="4"
          placeholder="昨日对今日走势、题材、个股的判断"
          @update:model-value="set('prev_forecast', $event)"
        />
      </el-form-item>
      <el-form-item label="今日实际走势">
        <el-input
          :model-value="form.today_actual" type="textarea" :rows="4"
          placeholder="今日实际发生了什么，与预判的差异在哪里"
          @update:model-value="set('today_actual', $event)"
        />
      </el-form-item>
      <div class="grid">
        <el-form-item label="判定">
          <el-radio-group
            :model-value="form.verdict"
            @update:model-value="set('verdict', $event)"
          >
            <el-radio-button v-for="v in meta.verdicts" :key="v" :value="v">
              {{ v }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="错因反思（可自由填写）">
          <el-select
            :model-value="form.error_reason" filterable allow-create
            default-first-option clearable placeholder="如：时机错" style="width: 100%"
            @update:model-value="set('error_reason', $event || '')"
          >
            <el-option v-for="r in meta.error_reasons" :key="r" :label="r" :value="r" />
          </el-select>
        </el-form-item>
        <el-form-item label="判定结果">
          <el-tag :type="verdictTag" effect="dark" round>{{ form.verdict || '未判定' }}</el-tag>
        </el-form-item>
      </div>
    </el-form>

    <el-divider content-position="left">
      <span class="divider-title">明日预案（明日复盘会自动带入此处）</span>
    </el-divider>

    <el-form label-position="top">
      <el-row :gutter="16">
        <el-col :xs="24" :md="12">
          <el-form-item label="明日指数预判">
            <el-input
              :model-value="form.next_index_view" type="textarea" :rows="3"
              placeholder="如：缩量反弹，指数有望修复"
              @update:model-value="set('next_index_view', $event)"
            />
          </el-form-item>
          <el-form-item label="明日重点标的 / 题材">
            <el-input
              :model-value="form.next_focus" type="textarea" :rows="3"
              placeholder="重点关注哪些题材、个股"
              @update:model-value="set('next_focus', $event)"
            />
          </el-form-item>
          <el-form-item label="买入条件">
            <el-input
              :model-value="form.next_buy_rule" type="textarea" :rows="3"
              placeholder="满足什么条件才买"
              @update:model-value="set('next_buy_rule', $event)"
            />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :md="12">
          <el-form-item label="放弃条件">
            <el-input
              :model-value="form.next_abandon_rule" type="textarea" :rows="3"
              placeholder="出现什么情况就不做"
              @update:model-value="set('next_abandon_rule', $event)"
            />
          </el-form-item>
          <el-form-item label="主要风险点">
            <el-input
              :model-value="form.next_risk" type="textarea" :rows="3"
              placeholder="明日可能的主要风险"
              @update:model-value="set('next_risk', $event)"
            />
          </el-form-item>
          <el-form-item label="仓位计划">
            <el-input
              :model-value="form.next_position_plan" type="textarea" :rows="3"
              placeholder="如：轻仓试错，仓位不超过三成"
              @update:model-value="set('next_position_plan', $event)"
            />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>
  </el-card>
</template>

<style scoped>
.card-head { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.card-title { font-size: 15px; font-weight: 600; }
.card-sub { font-size: 12.5px; color: var(--muted); }
.grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0 16px; }
.divider-title { font-size: 13px; color: var(--muted); }
.prev-plan {
  margin-bottom: 16px;
  padding: 12px 14px;
  border: 1px dashed var(--el-border-color);
  border-radius: 8px;
  background: var(--el-fill-color-lighter);
}
.prev-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.prev-title { font-size: 13px; font-weight: 600; color: var(--el-text-color-primary); }
.prev-body { display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px 20px; }
.prev-row { display: flex; gap: 8px; font-size: 12.5px; }
.prev-label { flex: none; color: var(--muted); }
.prev-value { color: var(--el-text-color-regular); }

@media (width <= 900px) {
  .grid { grid-template-columns: 1fr; }
  .prev-body { grid-template-columns: 1fr; }
}
</style>