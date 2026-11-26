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
</script>

<template>
  <el-card shadow="never">
    <template #header>
      <span class="card-title">交易复盘</span>
    </template>

    <el-row :gutter="18">
      <el-col :xs="24" :md="12">
        <el-form label-position="top">
          <el-form-item label="大盘 / 板块环境">
            <el-input
              :model-value="form.market_context" type="textarea" :rows="4"
              @update:model-value="set('market_context', $event)"
            />
          </el-form-item>
          <el-form-item label="当日计划">
            <el-input
              :model-value="form.plan" type="textarea" :rows="4"
              @update:model-value="set('plan', $event)"
            />
          </el-form-item>
          <el-form-item label="实际执行">
            <el-input
              :model-value="form.execution" type="textarea" :rows="4"
              @update:model-value="set('execution', $event)"
            />
          </el-form-item>
          <el-form-item label="执行偏差">
            <el-input
              :model-value="form.deviation" type="textarea" :rows="3"
              @update:model-value="set('deviation', $event)"
            />
          </el-form-item>
        </el-form>
      </el-col>

      <el-col :xs="24" :md="12">
        <el-form label-position="top">
          <div class="grid2">
            <el-form-item label="情绪状态">
              <el-select
                :model-value="form.emotion" filterable allow-create default-first-option
                style="width: 100%"
                @update:model-value="set('emotion', $event)"
              >
                <el-option v-for="e in meta.emotions" :key="e" :label="e" :value="e" />
              </el-select>
            </el-form-item>
            <el-form-item label="执行评级">
              <el-select
                :model-value="form.grade" filterable allow-create default-first-option
                style="width: 100%"
                @update:model-value="set('grade', $event)"
              >
                <el-option v-for="g in meta.grades" :key="g" :label="g" :value="g" />
              </el-select>
            </el-form-item>
          </div>
          <el-form-item label="总结与改进">
            <el-input
              :model-value="form.lessons" type="textarea" :rows="14"
              placeholder="今天做对了什么、下次要改什么"
              @update:model-value="set('lessons', $event)"
            />
          </el-form-item>
        </el-form>
      </el-col>
    </el-row>
  </el-card>
</template>

<style scoped>
.card-title { font-size: 15px; font-weight: 600; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; }

@media (width <= 900px) {
  .grid2 { grid-template-columns: 1fr; }
}
</style>