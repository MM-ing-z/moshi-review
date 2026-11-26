<script setup>
import { computed, ref, watch } from 'vue';
import { Plus } from '@element-plus/icons-vue';

const props = defineProps({
  modelValue: { type: String, default: '' },
  roles: { type: Array, required: true },
  criteria: { type: Array, default: () => [] },
});
const emit = defineEmits(['update:modelValue']);

const ROLE_DESC = {
    '龙头': '身位最高、率先启动、带动性最强，板块的灵魂',
    '中军': '成交额最大、趋势稳，板块的压舱石与承接主力',
    '前锋': '启动最早、打头阵，往往先于龙头异动',
    '跟风': '跟随龙头涨跌，龙头死则同步退潮',
    '独狼': '不跟随板块节奏，有自身独立逻辑',
    '补涨': '板块后期才启动的滞涨品种',
};
const ROLE_COLOR = {
    '龙头': 'danger',
    '中军': 'warning',
    '前锋': 'success',
    '跟风': 'info',
    '独狼': 'primary',
    '补涨': 'info',
};
const ROLE_ORDER = computed(() => (props.roles && props.roles.length
  ? props.roles
  : ['龙头', '中军', '前锋', '跟风', '独狼', '补涨']));

const stocks = ref([]);
const draft = ref({ name: '', role: '龙头', board: '', mark: [] });

function parse(raw) {
    if (!raw) return [];
    try {
        const arr = JSON.parse(raw);
        if (!Array.isArray(arr)) return [];
        return arr.map((s) => ({
            name: String(s.name || ''),
            role: String(s.role || '跟风'),
            board: String(s.board || ''),
            mark: Array.isArray(s.mark) ? s.mark : [],
        }));
    } catch {
        return [];
    }
}

function sync() {
    emit('update:modelValue', serialize(stocks.value));
}

function add() {
    const name = draft.value.name.trim();
    if (!name) return;
    stocks.value.push({
        name,
        role: draft.value.role,
        board: draft.value.board.trim(),
        mark: [...draft.value.mark],
    });
    draft.value.name = '';
    draft.value.board = '';
    draft.value.mark = [];
    sync();
}

function remove(i) {
    stocks.value.splice(i, 1);
    sync();
}

function setRole(s, role) {
    s.role = role;
    sync();
}

const grouped = computed(() => {
    const g = {};
    for (const r of ROLE_ORDER.value) g[r] = [];
    for (const s of stocks.value) {
        if (!g[s.role]) g[s.role] = [];
        g[s.role].push(s);
    }
    return g;
});

const leader = computed(() => stocks.value.find((s) => s.role === '龙头') || null);

const initing = ref(false);
watch(
    () => props.modelValue,
    (raw, old) => {
        if (initing.value) return;
        const sameAsLocal = raw === serialize(stocks.value);
        if (sameAsLocal) return;
        stocks.value = parse(raw);
    },
    { immediate: true },
);

function serialize(list) {
    const clean = list
        .filter((s) => s.name.trim())
        .map((s) => ({ name: s.name.trim(), role: s.role, board: String(s.board).trim(), mark: s.mark }));
    return clean.length ? JSON.stringify(clean) : '';
}
</script>

<template>
  <div class="stock-roles">
    <div v-if="leader" class="leader-banner">
      <span class="lb-tag">当前龙头</span>
      <span class="lb-name">{{ leader.name }}</span>
      <el-tag v-if="leader.board" size="small" type="danger" effect="dark">{{ leader.board }}板</el-tag>
      <span class="lb-hint">龙头是题材的灵魂，它的生死决定题材的生死</span>
    </div>

    <div class="role-groups">
      <div
        v-for="role in ROLE_ORDER" :key="role"
        class="role-group" :class="{ empty: !grouped[role] || !grouped[role].length }"
      >
        <div class="rg-head">
          <el-tag :type="ROLE_COLOR[role]" size="small" effect="dark" round>{{ role }}</el-tag>
          <span class="rg-desc">{{ ROLE_DESC[role] }}</span>
          <span class="rg-count">{{ (grouped[role] || []).length }}</span>
        </div>
        <div class="rg-body">
          <div v-for="(s, i) in (grouped[role] || [])" :key="role + s.name + i" class="s-chip">
            <span class="s-name">{{ s.name }}</span>
            <span v-if="s.board" class="s-board">{{ s.board }}板</span>
            <span v-for="m in s.mark" :key="m" class="s-mark">{{ m }}</span>
            <span class="s-del" @click="remove(stocks.indexOf(s))">×</span>
          </div>
          <span v-if="!(grouped[role] || []).length" class="rg-empty">暂无</span>
        </div>
      </div>
    </div>

    <div class="add-row">
      <el-input v-model="draft.name" size="small" placeholder="个股名" class="a-name" />
      <el-select v-model="draft.role" size="small" class="a-role">
        <el-option v-for="r in ROLE_ORDER" :key="r" :label="r" :value="r" />
      </el-select>
      <el-input v-model="draft.board" size="small" placeholder="板数" class="a-board" />
      <el-select
        v-model="draft.mark" size="small" multiple collapse-tags
        placeholder="龙头判定依据" class="a-mark"
      >
        <el-option v-for="c in criteria" :key="c" :label="c" :value="c" />
      </el-select>
      <el-button size="small" type="primary" plain @click="add">
        <el-icon><Plus /></el-icon>
        添加
      </el-button>
    </div>
    <p class="add-tip">
      龙头判定看：身位最高、率先启动、分歧日率先回封、抗跌最强、带动性最强。
      中军看成交额与市值，跟风看跟随性，独狼看独立性。
    </p>
  </div>
</template>

<style scoped>
.stock-roles { display: flex; flex-direction: column; gap: 10px; }

.leader-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 8px;
  background: linear-gradient(90deg, #fff2f0, #fff7f5);
  border: 1px solid #ffccc7;
}
.lb-tag { font-size: 12px; color: #cf1322; font-weight: 600; }
.lb-name { font-size: 14px; font-weight: 700; color: #cf1322; }
.lb-hint { font-size: 12px; color: #a8071a; opacity: 0.8; margin-left: auto; }

.role-groups { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.role-group {
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 8px 10px;
  background: #fcfdff;
}
.role-group.empty { opacity: 0.6; }
.rg-head { display: flex; align-items: center; gap: 6px; margin-bottom: 6px; }
.rg-desc { font-size: 11.5px; color: var(--muted); flex: 1; line-height: 1.35; }
.rg-count { font-size: 11.5px; color: var(--muted); font-variant-numeric: tabular-nums; }
.rg-body { display: flex; flex-wrap: wrap; gap: 5px; min-height: 24px; }
.rg-empty { font-size: 12px; color: var(--muted); }
.s-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 6px;
  border-radius: 5px;
  background: #eef3ff;
  font-size: 12.5px;
}
.s-name { font-weight: 600; color: var(--brand); }
.s-board { font-size: 11.5px; color: #d4380d; }
.s-mark { font-size: 11px; color: #08979c; }
.s-del { cursor: pointer; color: #bbb; margin-left: 2px; }
.s-del:hover { color: #f5222d; }

.add-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.a-name { width: 120px; }
.a-role { width: 90px; }
.a-board { width: 68px; }
.a-mark { flex: 1; min-width: 160px; }
.add-tip { font-size: 12px; color: var(--muted); margin: 0; }

@media (width <= 1100px) {
  .role-groups { grid-template-columns: repeat(2, 1fr); }
}
</style>