<script setup>
import zhCn from 'element-plus/es/locale/lang/zh-cn';
import dayjs from 'dayjs';
import 'dayjs/locale/zh-cn';
import { onMounted, reactive, ref } from 'vue';
import { api } from './api.js';
import ReviewView from './views/ReviewView.vue';
import CycleView from './views/CycleView.vue';
import HistoryView from './views/HistoryView.vue';
import TradeView from './views/TradeView.vue';

dayjs.locale('zh-cn');

const activeTab = ref('review');
const meta = reactive({
  emotions: [],
  grades: [],
  styles: [],
  phases: [],
  trends: [],
  theme_scales: [],
  theme_drives: [],
  theme_stages: [],
  theme_trends: [],
  cycle_phases: [],
  theme_relations: [],
  loaded: false,
});

const tradeRefresh = ref(0);

function onTabChange(name) {
  if (name === 'trades') tradeRefresh.value += 1;
}

async function loadMeta() {
  const m = await api.get('/api/meta');
  Object.assign(meta, m, { loaded: true });
}

onMounted(loadMeta);

defineExpose({ meta });
</script>

<template>
  <el-config-provider :locale="zhCn">
    <el-container class="app-shell">
    <el-header height="60px" class="app-header">
      <div class="header-inner">
        <div class="brand">
          <span class="brand-mark">模</span>
          <span class="brand-name">我的交易模式系统</span>
        </div>
        <el-tabs v-model="activeTab" class="nav-tabs" @tab-change="onTabChange">
          <el-tab-pane label="复盘日志" name="review" />
          <el-tab-pane label="周期分析" name="cycle" />
          <el-tab-pane label="历史复盘" name="history" />
          <el-tab-pane label="交易记录" name="trades" />
        </el-tabs>
      </div>
    </el-header>

    <el-main class="app-main">
      <div class="page">
        <ReviewView
          v-if="meta.loaded && activeTab === 'review'"
          :meta="meta"
        />
        <CycleView
          v-if="meta.loaded && activeTab === 'cycle'"
          :meta="meta"
        />
        <HistoryView
          v-if="meta.loaded && activeTab === 'history'"
          :meta="meta"
        />
        <TradeView
          v-if="meta.loaded && activeTab === 'trades'"
          :refresh-key="tradeRefresh"
        />
      </div>
    </el-main>
    </el-container>
  </el-config-provider>
</template>

<style scoped>
.app-shell { min-height: 100vh; }

.app-header {
  background: #fff;
  border-bottom: 1px solid var(--line);
  box-shadow: 0 1px 6px rgb(27 35 51 / 5%);
  position: sticky;
  top: 0;
  z-index: 100;
  padding: 0;
}
.header-inner {
  max-width: 1680px;
  height: 100%;
  margin: 0 auto;
  padding: 0 32px;
  display: flex;
  align-items: center;
  gap: 36px;
}
@media (width <= 1280px) {
  .header-inner { padding: 0 20px; }
}
.brand { display: flex; align-items: center; gap: 10px; white-space: nowrap; }
.brand-mark {
  width: 30px; height: 30px;
  border-radius: 9px;
  background: linear-gradient(135deg, var(--brand), #6d93ff);
  color: #fff;
  display: grid;
  place-items: center;
  font-size: 15px;
  font-weight: 700;
}
.brand-name { font-size: 16px; font-weight: 700; letter-spacing: .5px; }

.nav-tabs { flex: 1; }
.nav-tabs :deep(.el-tabs__header) { margin: 0; }
.nav-tabs :deep(.el-tabs__nav-wrap::after) { display: none; }
.nav-tabs :deep(.el-tabs__item) { font-size: 14px; height: 60px; }

.app-main { padding: 0; background: var(--bg); }
</style>