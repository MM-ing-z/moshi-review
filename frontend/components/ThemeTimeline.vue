<script setup>
import { computed } from 'vue';

const props = defineProps({
  theme: { type: Object, required: true },
});

const nodes = computed(() => [
  { label: '起始', date: props.theme.start_date },
  { label: '爆发', date: props.theme.breakout_date },
  { label: '顶点', date: props.theme.peak_date },
  { label: '衰退', date: props.theme.fade_date },
]);

const days = computed(() => {
  const s = props.theme.start_date;
  if (!s) return 0;
  const a = new Date(`${s}T00:00:00`);
  const b = new Date();
  return Math.max(0, Math.round((b - a) / 86400000));
});
</script>

<template>
  <div class="timeline">
    <div v-for="(n, i) in nodes" :key="n.label" class="node-wrap">
      <div class="node" :class="{ filled: !!n.date }">
        <span class="dot" />
        <span class="lbl">{{ n.label }}</span>
        <span class="d">{{ n.date || '未定' }}</span>
      </div>
      <span v-if="i < nodes.length - 1" class="seg" />
    </div>
    <div class="runtime">已运行 {{ days }} 天 · 强度 {{ theme.strength || 0 }}/10</div>
  </div>
</template>

<style scoped>
.timeline { display: flex; align-items: flex-start; gap: 0; margin-top: 12px; flex-wrap: wrap; }
.node-wrap { display: flex; align-items: flex-start; flex: 1; min-width: 88px; }
.node { display: flex; flex-direction: column; align-items: center; gap: 3px; min-width: 72px; }
.dot {
  width: 11px; height: 11px;
  border-radius: 50%;
  background: #cfd7e6;
  box-shadow: 0 0 0 3px #eef2f9;
}
.node.filled .dot { background: var(--brand); box-shadow: 0 0 0 3px rgb(59 110 246 / 18%); }
.lbl { font-size: 12px; color: var(--muted); }
.d { font-size: 11.5px; color: var(--muted); white-space: nowrap; }
.node.filled .d { color: var(--brand); font-weight: 600; }
.seg { flex: 1; height: 2px; background: var(--line); margin-top: 5px; min-width: 12px; }
.runtime {
  font-size: 12px;
  color: var(--muted);
  background: #f2f5fb;
  border-radius: 6px;
  padding: 3px 9px;
  margin-left: auto;
  white-space: nowrap;
  align-self: center;
}
</style>