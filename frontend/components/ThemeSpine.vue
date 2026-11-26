<script setup>
import { computed } from 'vue';
import { buildSpine, totalDays } from '../utils/themeSpine.js';

const props = defineProps({
  theme: { type: Object, required: true },
});
const emit = defineEmits(['pick']);

const spine = computed(() => buildSpine(props.theme));
const days = computed(() => totalDays(spine.value));

const cells = computed(() => {
  const list = spine.value;
  if (!list.length) return [];
  const max = Math.max(...list.map((p) => p.days), 1);
  return list.map((p) => ({
    ...p,
    flex: Math.max(p.days, 1) / max,
  }));
});

const startLabel = computed(() => (spine.value.length ? spine.value[0].from : '—'));
</script>

<template>
  <div class="spine">
    <div class="spine-head">
      <span class="spine-title">走势脉络</span>
      <span class="spine-meta">
        起爆 {{ startLabel }} · 共 {{ days }} 天 · {{ spine.length }} 段
      </span>
      <span class="spine-hint">点击任意一段可直接编辑</span>
    </div>

    <div v-if="!spine.length" class="spine-empty">尚未设置起始日期，无法生成脉络</div>

    <div v-else class="spine-track">
      <div
        v-for="(p, i) in cells" :key="i"
        class="spine-cell"
        :style="{ flexGrow: p.flex, borderTopColor: p.color }"
        :class="{ ongoing: p.ongoing }"
        @click="emit('pick')"
      >
        <div class="cell-name" :style="{ color: p.color }">
          {{ p.name || '未命名' }}
        </div>
        <div class="cell-days">{{ p.days }} 天</div>
        <div class="cell-range">
          {{ p.from }}<span v-if="p.to"> → {{ p.to }}</span><span v-else class="ongoing-tip"> → 至今</span>
        </div>
        <div v-if="p.env" class="cell-env" :style="{ background: p.envColor }">{{ p.env }}</div>
        <div v-if="p.note" class="cell-note">{{ p.note }}</div>
      </div>
    </div>

    <div v-if="spine.length" class="spine-axis">
      <span v-for="(p, i) in cells" :key="i" class="axis-dot">
        <span class="dot" :style="{ background: p.color }"></span>
        <span class="axis-date">{{ p.from }}</span>
      </span>
      <span class="axis-tail">至今</span>
    </div>
  </div>
</template>

<style scoped>
.spine { margin: 10px 0 14px; }
.spine-head { display: flex; align-items: baseline; gap: 10px; margin-bottom: 8px; }
.spine-title { font-size: 13px; font-weight: 600; color: var(--text, #303133); }
.spine-meta { font-size: 11.5px; color: var(--muted); font-variant-numeric: tabular-nums; }
.spine-hint { font-size: 10.5px; color: #93b4f7; margin-left: auto; }
.spine-empty { font-size: 12px; color: var(--muted); padding: 10px 0; }

.spine-track { display: flex; gap: 4px; align-items: stretch; }
.spine-cell {
  min-width: 86px;
  padding: 8px 10px;
  border-radius: 6px;
  border-top: 3px solid #cbd5e1;
  background: #f7f9fc;
  display: flex;
  flex-direction: column;
  gap: 3px;
  cursor: pointer;
  transition: box-shadow .15s, transform .15s;
}
.spine-cell:hover { box-shadow: 0 2px 8px rgba(64, 158, 255, .16); transform: translateY(-1px); }
.spine-cell.ongoing { background: #f2f7ff; }
.cell-name { font-size: 12.5px; font-weight: 600; }
.cell-days { font-size: 11px; color: var(--muted); font-variant-numeric: tabular-nums; }
.cell-range { font-size: 10.5px; color: #94a3b8; font-variant-numeric: tabular-nums; }
.ongoing-tip { color: #409eff; }
.cell-env {
  align-self: flex-start;
  font-size: 10.5px;
  color: #fff;
  padding: 1px 6px;
  border-radius: 8px;
  margin-top: 2px;
}
.cell-note { font-size: 10.5px; color: #64748b; line-height: 1.4; }

.spine-axis { display: flex; align-items: center; gap: 0; margin-top: 6px; padding-left: 4px; }
.axis-dot { flex: 1; display: flex; align-items: center; gap: 4px; }
.dot { width: 5px; height: 5px; border-radius: 50%; flex: none; }
.axis-date { font-size: 10px; color: #94a3b8; font-variant-numeric: tabular-nums; }
.axis-tail { font-size: 10px; color: #409eff; flex: none; }
</style>