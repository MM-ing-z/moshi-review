<script setup>
import { computed } from 'vue';
import { ElMessage } from 'element-plus';
import { MagicStick } from '@element-plus/icons-vue';

const props = defineProps({
  modelValue: { type: Object, required: true },
  review: { type: Object, default: null },
  meta: { type: Object, required: true },
});
const emit = defineEmits(['update:modelValue', 'update:review']);

const snap = computed(() => props.modelValue);
const form = computed(() => props.review || {});

const SNAP_ONLY = ['market_phase'];

const snapView = computed(() => {
  const v = {};
  for (const k of Object.keys(form.value)) v[k] = form.value[k];
  for (const k of SNAP_ONLY) v[k] = snap.value[k] ?? '';
  return v;
});

const DIRECTION_HINTS = ['大涨', '大跌', '震荡', '普涨', '普跌', '分化', '结构性行情'];
const SUSTAIN_HINTS = ['一日游', '波段', '趋势', '反转', '待观察'];

function set(key, val) {
  if (SNAP_ONLY.includes(key)) {
    emit('update:modelValue', { ...props.modelValue, [key]: val });
    return;
  }
  emit('update:review', { ...props.review, [key]: val });
}

function setReview(key, val) {
  emit('update:review', { ...props.review, [key]: val });
}

function parsePct(text, name) {
  const re = new RegExp(`${name}(?:指数)?(跌|涨|收涨|收跌)(?:超)?([\\d.]+)%`, 'g');
  let m;
  let last = null;
  while ((m = re.exec(text)) !== null) last = m;
  if (!last) return '';
  const v = parseFloat(last[2]);
  return last[1].includes('跌') ? -v : v;
}

function extractSectors(text) {
  const leading = new Set();
  const lagging = new Set();
  const re = /([\u4e00-\u9fa5]{1,8}?)(板块|概念|产业链|方向)/g;
  let m;
  while ((m = re.exec(text)) !== null) {
    const name = m[1];
    const after = text.slice(m.index + m[0].length, m.index + m[0].length + 25);
    if (/(逆势)?(走强|领涨|活跃|上涨|大涨|涨停|强势|拉升|表现活跃)/.test(after)) {
      if (name) leading.add(name);
    } else if (/(下挫|走弱|领跌|下跌|大跌|跌停|调整|回落|杀跌)/.test(after)) {
      if (name) lagging.add(name);
    }
  }
  return { leading: [...leading].join('、'), lagging: [...lagging].join('、') };
}

function extract() {
  const text = snapView.value.raw_text || '';
  if (!text.trim()) {
    ElMessage.warning('请先粘贴收评原文');
    return;
  }
  const patch = {};
  const setIf = (key, v) => {
    if (v !== null && v !== undefined && v !== '') patch[key] = v;
  };

  setIf('sh_index', parsePct(text, '沪指'));
  setIf('sz_index', parsePct(text, '深成指'));
  setIf('cyb_index', parsePct(text, '创业板指'));
  setIf('kc50_index', parsePct(text, '科创50'));

  let m = text.match(/成交额\s*([\d.]+)\s*万亿/);
  if (m) setIf('turnover', (parseFloat(m[1]) * 10000).toFixed(0));
  else {
    m = text.match(/成交额\s*([\d,]+)\s*亿/);
    if (m) setIf('turnover', m[1].replace(/,/g, ''));
  }

  m = text.match(/(?:较上(?:一)?个交易日)?\s*缩量\s*([\d,]+)\s*亿/);
  if (m) setIf('turnover_change', -parseInt(m[1].replace(/,/g, ''), 10));
  else {
    m = text.match(/(?:较上(?:一)?个交易日)?\s*放量\s*([\d,]+)\s*亿/);
    if (m) setIf('turnover_change', parseInt(m[1].replace(/,/g, ''), 10));
  }

  m = text.match(/(\d+)\s*只(?:个股)?(?:上涨|收涨)/);
  if (m) setIf('up_count', m[1]);
  m = text.match(/(?:超)?(\d+)\s*只(?:个股)?(?:下跌|收跌)/);
  if (m) setIf('down_count', m[1]);

  m = text.match(/(\d+)\s*(?:只|股|家)?(?:个股)?涨停/);
  if (m) setIf('limit_up', m[1]);
  m = text.match(/(\d+)\s*(?:只|股|家)?(?:个股)?跌停/);
  if (m) setIf('limit_down', m[1]);

  const styleMap = ['高开低走', '低开低走', '高开高走', '低开高走',
    '冲高回落', '探底回升', '单边下跌', '单边上涨'];
  const hit = styleMap.find((kw) => text.includes(kw));
  if (hit) setIf('style', hit);

  const sec = extractSectors(text);
  if (sec.leading) setIf('leading_sectors', sec.leading);
  if (sec.lagging) setIf('lagging_sectors', sec.lagging);

  const snapPatch = {};
  const formPatch = {};
  for (const [k, v] of Object.entries(patch)) {
    if (SNAP_ONLY.includes(k)) snapPatch[k] = v;
    else formPatch[k] = v;
  }
  if (Object.keys(snapPatch).length) {
    emit('update:modelValue', { ...props.modelValue, ...snapPatch });
  }
  emit('update:review', { ...props.review, ...formPatch });
  ElMessage.success('提取完成，请核对并补充缺失项');
}
</script>

<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-head">
        <span class="card-title">大盘情绪</span>
        <el-button type="primary" plain @click="extract">
          <el-icon><MagicStick /></el-icon>
          智能提取
        </el-button>
      </div>
    </template>

    <el-form label-position="top">
      <el-form-item label="收评原文（粘贴后点「智能提取」自动填充下方字段）">
        <el-input
          :model-value="snapView.raw_text"
          type="textarea"
          :rows="4"
          placeholder="粘贴财联社收评等内容，例如：收评：创业板指缩量跌超4% 全市场超4900只个股下跌……"
          @update:model-value="set('raw_text', $event)"
        />
      </el-form-item>

      <div class="grid">
        <el-form-item label="沪指涨跌 %" class="num-item">
          <el-input-number
            :model-value="snapView.sh_index" :precision="2" :step="0.5" controls-position="right"
            placeholder="-2.03" style="width: 100%"
            @update:model-value="set('sh_index', $event)"
          />
        </el-form-item>
        <el-form-item label="深成指涨跌 %" class="num-item">
          <el-input-number
            :model-value="snapView.sz_index" :precision="2" :step="0.5" controls-position="right"
            placeholder="-3.24" style="width: 100%"
            @update:model-value="set('sz_index', $event)"
          />
        </el-form-item>
        <el-form-item label="创业板指涨跌 %" class="num-item">
          <el-input-number
            :model-value="snapView.cyb_index" :precision="2" :step="0.5" controls-position="right"
            placeholder="-4.19" style="width: 100%"
            @update:model-value="set('cyb_index', $event)"
          />
        </el-form-item>
        <el-form-item label="科创50涨跌 %" class="num-item">
          <el-input-number
            :model-value="snapView.kc50_index" :precision="2" :step="0.5" controls-position="right"
            placeholder="-5.00" style="width: 100%"
            @update:model-value="set('kc50_index', $event)"
          />
        </el-form-item>

        <el-form-item label="两市成交额（亿）" class="num-item">
          <el-input-number
            :model-value="snapView.turnover" :precision="2" :step="100" controls-position="right"
            placeholder="13800" style="width: 100%"
            @update:model-value="set('turnover', $event)"
          />
        </el-form-item>
        <el-form-item label="较上日变化（亿，缩量为负）" class="num-item">
          <el-input-number
            :model-value="snapView.turnover_change" :precision="2" :step="100" controls-position="right"
            placeholder="-2720" style="width: 100%"
            @update:model-value="set('turnover_change', $event)"
          />
        </el-form-item>
        <el-form-item label="上涨家数" class="num-item">
          <el-input-number
            :model-value="snapView.up_count" :min="0" :step="50" controls-position="right"
            placeholder="500" style="width: 100%"
            @update:model-value="set('up_count', $event)"
          />
        </el-form-item>
        <el-form-item label="下跌家数" class="num-item">
          <el-input-number
            :model-value="snapView.down_count" :min="0" :step="50" controls-position="right"
            placeholder="4900" style="width: 100%"
            @update:model-value="set('down_count', $event)"
          />
        </el-form-item>

        <el-form-item label="涨停家数" class="num-item">
          <el-input-number
            :model-value="snapView.limit_up" :min="0" controls-position="right"
            style="width: 100%"
            @update:model-value="set('limit_up', $event)"
          />
        </el-form-item>
        <el-form-item label="跌停家数" class="num-item">
          <el-input-number
            :model-value="snapView.limit_down" :min="0" controls-position="right"
            style="width: 100%"
            @update:model-value="set('limit_down', $event)"
          />
        </el-form-item>
        <el-form-item label="市场风格（可自由填写）">
          <el-select
            :model-value="snapView.style" filterable allow-create default-first-option clearable
            placeholder="如：高开低走" style="width: 100%"
            @update:model-value="set('style', $event || '')"
          >
            <el-option v-for="s in meta.styles" :key="s" :label="s" :value="s" />
          </el-select>
        </el-form-item>
        <el-form-item label="市场阶段（可自由填写）">
          <el-select
            :model-value="snapView.market_phase" filterable allow-create default-first-option clearable
            placeholder="如：震荡市" style="width: 100%"
            @update:model-value="set('market_phase', $event || '')"
          >
            <el-option v-for="p in meta.phases" :key="p" :label="p" :value="p" />
          </el-select>
        </el-form-item>
      </div>

      <el-form-item label="领涨板块">
        <el-input
          :model-value="snapView.leading_sectors" placeholder="如：医药/抗流感、零售"
          @update:model-value="set('leading_sectors', $event)"
        />
      </el-form-item>
      <el-form-item label="领跌板块">
        <el-input
          :model-value="snapView.lagging_sectors" placeholder="如：芯片、电池"
          @update:model-value="set('lagging_sectors', $event)"
        />
      </el-form-item>
      <el-form-item label="阶段判断说明（近一段行情延续 / 当前处于什么情况）">
        <el-input
          :model-value="snapView.phase_note" type="textarea" :rows="2"
          placeholder="如：连续缩量下跌，情绪进入冰点，等待企稳信号"
          @update:model-value="set('phase_note', $event)"
        />
      </el-form-item>

      <el-divider content-position="left">
        <span class="divider-title">涨跌归因：大涨大跌必有原因，找到本质和根源才能判断持续性</span>
      </el-divider>

      <div class="grid">
        <el-form-item label="当日方向（可自由填写）">
          <el-select
            :model-value="form.move_direction" filterable allow-create
            default-first-option clearable placeholder="如：大跌" style="width: 100%"
            @update:model-value="setReview('move_direction', $event || '')"
          >
            <el-option v-for="d in DIRECTION_HINTS" :key="d" :label="d" :value="d" />
          </el-select>
        </el-form-item>
        <el-form-item label="市场周期阶段（可自由填写）">
          <el-select
            :model-value="form.cycle_phase" filterable allow-create
            default-first-option clearable placeholder="如：退潮期" style="width: 100%"
            @update:model-value="setReview('cycle_phase', $event || '')"
          >
            <el-option v-for="c in meta.cycle_phases" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="持续性判断（可自由填写）">
          <el-select
            :model-value="form.sustainability" filterable allow-create
            default-first-option clearable placeholder="如：波段" style="width: 100%"
            @update:model-value="setReview('sustainability', $event || '')"
          >
            <el-option v-for="s in SUSTAIN_HINTS" :key="s" :label="s" :value="s" />
          </el-select>
        </el-form-item>
        <el-form-item label="整体退潮">
          <el-switch
            :model-value="form.is_retreat"
            active-text="是，整体退潮"
            inactive-text="否"
            @update:model-value="setReview('is_retreat', $event)"
          />
        </el-form-item>
      </div>

      <el-form-item label="核心驱动（谁在领涨 / 领跌）">
        <el-input
          :model-value="form.driver" type="textarea" :rows="2"
          placeholder="如：高位题材集体杀跌、权重补跌"
          @update:model-value="setReview('driver', $event)"
        />
      </el-form-item>
      <el-form-item label="催化事件（消息 / 政策 / 事件）">
        <el-input
          :model-value="form.catalyst" type="textarea" :rows="2"
          placeholder="如：监管收紧、获利盘兑现"
          @update:model-value="setReview('catalyst', $event)"
        />
      </el-form-item>
      <el-form-item label="根本原因（本质是什么）">
        <el-input
          :model-value="form.root_cause" type="textarea" :rows="3"
          placeholder="如：前期涨幅过大，情绪从亢奋转向恐慌，资金开始撤离高位品种"
          @update:model-value="setReview('root_cause', $event)"
        />
      </el-form-item>
    </el-form>
  </el-card>
</template>

<style scoped>
.card-head { display: flex; align-items: center; justify-content: space-between; }
.card-title { font-size: 15px; font-weight: 600; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0 16px; }
.num-item :deep(.el-input__inner) { text-align: right; font-variant-numeric: tabular-nums; }
.divider-title { font-size: 13px; color: var(--muted); }

@media (width <= 900px) {
  .grid { grid-template-columns: 1fr; }
}
</style>