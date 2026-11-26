<script setup>
import { computed } from 'vue';

const props = defineProps({
  modelValue: { type: Object, required: true },
  meta: { type: Object, required: true },
});
const emit = defineEmits(['update:modelValue']);

const form = computed(() => props.modelValue);

function set(key, val) {
  emit('update:modelValue', { ...props.modelValue, [key]: val });
}

const positionNum = computed(() => {
  const n = parseFloat(form.value.total_position);
  return Number.isFinite(n) ? Math.min(100, Math.max(0, n)) : 0;
});

const positionColor = computed(() => {
  const n = positionNum.value;
  if (n >= 80) return '#f56c6c';
  if (n >= 50) return '#e6a23c';
  if (n > 0) return '#409eff';
  return '#909399';
});
</script>

<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-head">
        <span class="card-title">持仓与仓位</span>
        <span class="card-sub">仓位决定心态，持仓理由决定能否拿住</span>
      </div>
    </template>

    <el-form label-position="top">
      <div class="grid">
        <el-form-item label="当前总仓位 %">
          <el-input
            :model-value="form.total_position" placeholder="如：60"
            @update:model-value="set('total_position', $event)"
          />
        </el-form-item>
        <el-form-item label="可用资金">
          <el-input
            :model-value="form.available_cash" placeholder="如：40000"
            @update:model-value="set('available_cash', $event)"
          />
        </el-form-item>
        <el-form-item label="仓位水位">
          <div class="pos-bar">
            <el-progress
              :percentage="positionNum" :color="positionColor" :stroke-width="14"
              :show-text="false" style="flex: 1"
            />
            <span class="pos-text">{{ positionNum }}%</span>
          </div>
        </el-form-item>
      </div>

      <el-form-item label="持仓明细（每行：名称 | 成本 | 持有理由 | 卖出条件）">
        <el-input
          :model-value="form.holdings" type="textarea" :rows="8"
          placeholder="如：&#10;某科技 | 25.30 | 主线龙头，趋势未破 | 跌破5日线或炸板"
          @update:model-value="set('holdings', $event)"
        />
      </el-form-item>
    </el-form>
  </el-card>
</template>

<style scoped>
.card-head { display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.card-title { font-size: 15px; font-weight: 600; }
.card-sub { font-size: 12.5px; color: var(--muted); }
.grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0 16px; }
.pos-bar { display: flex; align-items: center; gap: 10px; width: 100%; padding-top: 6px; }
.pos-text { flex: none; font-size: 13px; font-weight: 600; color: var(--el-text-color-primary); }

@media (width <= 900px) {
  .grid { grid-template-columns: 1fr; }
}
</style>