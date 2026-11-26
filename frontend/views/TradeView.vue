<script setup>
import { onMounted, reactive, ref, watch } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Plus } from '@element-plus/icons-vue';
import { api, today, weekdayCN } from '../api.js';

const props = defineProps({
  refreshKey: { type: Number, default: 0 },
});

const rows = ref([]);
const loading = ref(false);
const submitting = ref(false);
const filterCode = ref('');

const form = reactive(emptyTrade());
const dateWeekday = ref(weekdayCN(today()));

function emptyTrade() {
  return {
    trade_date: today(),
    code: '',
    name: '',
    side: '买入',
    price: null,
    quantity: null,
    status: '持仓中',
    pnl: null,
    pnl_pct: null,
    follow_plan: true,
    reason: '',
    deviation: '',
  };
}

watch(() => form.trade_date, (v) => {
  dateWeekday.value = weekdayCN(v);
});

async function load() {
  loading.value = true;
  try {
    const url = filterCode.value
      ? `/api/trades?code=${encodeURIComponent(filterCode.value)}`
      : '/api/trades';
    rows.value = (await api.get(url)) || [];
  } finally {
    loading.value = false;
  }
}

async function addTrade() {
  if (!form.trade_date || !form.code.trim()) {
    ElMessage.warning('交易日与代码必填');
    return;
  }
  submitting.value = true;
  try {
    const res = await api.post('/api/trades', {
      ...form,
      code: form.code.trim(),
      price: form.price ?? 0,
      quantity: form.quantity ?? 0,
      pnl: form.pnl ?? 0,
      pnl_pct: form.pnl_pct ?? 0,
    });
    if (res.error) {
      ElMessage.error(res.error);
      return;
    }
    ElMessage.success('已新增交易记录');
    Object.assign(form, emptyTrade());
    dateWeekday.value = weekdayCN(form.trade_date);
    load();
  } finally {
    submitting.value = false;
  }
}

async function removeTrade(t) {
  try {
    await ElMessageBox.confirm(`确认删除 ${t.code} ${t.name} 这笔记录？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    });
  } catch {
    return;
  }
  await api.del(`/api/trades/${t.id}`);
  load();
}

function pnlClass(v) {
  const n = Number(v);
  if (n > 0) return 'pnl-pos';
  if (n < 0) return 'pnl-neg';
  return '';
}

watch(() => props.refreshKey, load);
onMounted(load);
</script>

<template>
  <el-card shadow="never" class="form-card">
    <template #header>
      <span class="card-title">新增交易记录</span>
    </template>

    <el-form label-position="top">
      <div class="grid">
        <el-form-item label="交易日">
          <div class="date-with-week">
            <el-date-picker
              v-model="form.trade_date" type="date" value-format="YYYY-MM-DD"
              format="YYYY/MM/DD" :clearable="false" style="flex: 1"
            />
            <el-tag type="primary" effect="plain" round>{{ dateWeekday }}</el-tag>
          </div>
        </el-form-item>
        <el-form-item label="代码">
          <el-input v-model="form.code" placeholder="600519" />
        </el-form-item>
        <el-form-item label="名称">
          <el-input v-model="form.name" placeholder="贵州茅台" />
        </el-form-item>
        <el-form-item label="方向">
          <el-select v-model="form.side" style="width: 100%">
            <el-option label="买入" value="买入" />
            <el-option label="卖出" value="卖出" />
          </el-select>
        </el-form-item>

        <el-form-item label="价格">
          <el-input-number
            v-model="form.price" :precision="2" :step="0.1" controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="数量">
          <el-input-number v-model="form.quantity" :min="0" :step="100" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status" style="width: 100%">
            <el-option label="持仓中" value="持仓中" />
            <el-option label="已平仓" value="已平仓" />
            <el-option label="已止损" value="已止损" />
            <el-option label="已止盈" value="已止盈" />
          </el-select>
        </el-form-item>
        <el-form-item label="盈亏">
          <el-input-number v-model="form.pnl" :precision="2" controls-position="right" style="width: 100%" />
        </el-form-item>

        <el-form-item label="盈亏 %">
          <el-input-number v-model="form.pnl_pct" :precision="2" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="严格守纪">
          <div class="switch-line">
            <el-switch v-model="form.follow_plan" active-text="是" inactive-text="否" />
          </div>
        </el-form-item>
      </div>

      <el-row :gutter="16">
        <el-col :xs="24" :md="12">
          <el-form-item label="操作理由">
            <el-input v-model="form.reason" type="textarea" :rows="2" />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :md="12">
          <el-form-item label="偏差">
            <el-input v-model="form.deviation" type="textarea" :rows="2" />
          </el-form-item>
        </el-col>
      </el-row>

      <div class="form-actions">
        <el-button type="primary" size="large" :loading="submitting" @click="addTrade">
          <el-icon><Plus /></el-icon>
          新增交易记录
        </el-button>
      </div>
    </el-form>
  </el-card>

  <el-card shadow="never">
    <template #header>
      <div class="card-head">
        <span class="card-title">交易列表</span>
        <div class="filter-bar">
          <el-input
            v-model="filterCode" placeholder="按代码筛选" clearable style="width: 170px"
            @keyup.enter="load"
          />
          <el-button @click="load">筛选</el-button>
          <el-button @click="filterCode = ''; load()">清空</el-button>
        </div>
      </div>
    </template>

    <el-table v-loading="loading" :data="rows" stripe style="width: 100%">
      <el-table-column prop="trade_date" label="日期" width="120" />
      <el-table-column prop="code" label="代码" width="100" />
      <el-table-column prop="name" label="名称" min-width="110" />
      <el-table-column prop="side" label="方向" width="80" />
      <el-table-column prop="price" label="价格" width="90" />
      <el-table-column prop="quantity" label="数量" width="90" />
      <el-table-column prop="status" label="状态" width="100" />
      <el-table-column label="盈亏" width="100">
        <template #default="{ row }">
          <span :class="pnlClass(row.pnl)">{{ row.pnl }}</span>
        </template>
      </el-table-column>
      <el-table-column label="盈亏%" width="95">
        <template #default="{ row }">
          <span :class="pnlClass(row.pnl_pct)">{{ row.pnl_pct }}</span>
        </template>
      </el-table-column>
      <el-table-column label="守纪" width="80">
        <template #default="{ row }">
          <el-tag :type="row.follow_plan ? 'success' : 'danger'" size="small" round>
            {{ row.follow_plan ? '是' : '否' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="90" fixed="right">
        <template #default="{ row }">
          <el-button type="danger" link size="small" @click="removeTrade(row)">删除</el-button>
        </template>
      </el-table-column>
      <template #empty>
        <el-empty description="暂无交易记录" :image-size="70" />
      </template>
    </el-table>
  </el-card>
</template>

<style scoped>
.card-title { font-size: 15px; font-weight: 600; }
.form-card { margin-bottom: 16px; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0 16px; }
.date-with-week { display: flex; align-items: center; gap: 8px; width: 100%; }
.switch-line { display: flex; align-items: center; height: 32px; }
.form-actions { display: flex; justify-content: flex-end; }
.card-head { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; }
.filter-bar { display: flex; align-items: center; gap: 8px; }
.pnl-pos { color: var(--red); font-weight: 600; }
.pnl-neg { color: var(--green); font-weight: 600; }

@media (width <= 900px) {
  .grid { grid-template-columns: 1fr; }
}
</style>