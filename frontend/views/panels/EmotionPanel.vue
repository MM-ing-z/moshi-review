<script setup>
import { computed, ref, watch } from 'vue';
import { ElMessage } from 'element-plus';
import { MagicStick, Plus } from '@element-plus/icons-vue';

const props = defineProps({
  modelValue: { type: Object, required: true },
  meta: { type: Object, required: true },
  rawText: { type: String, default: '' },
});
const emit = defineEmits(['update:modelValue']);

const form = computed(() => props.modelValue);
const tiers = ref([]);

function set(key, val) {
  emit('update:modelValue', { ...props.modelValue, [key]: val });
}

function newTier(height = '') {
  return { height: String(height), stocks: [], input: '' };
}

function parseLadder(raw) {
  if (!raw) return [newTier(7), newTier(5), newTier(3), newTier(2)];
  try {
    const arr = JSON.parse(raw);
    if (Array.isArray(arr)) {
      return arr.map((t) => ({
        height: String(t.height ?? ''),
        from: t.from ? String(t.from) : '',
        stocks: Array.isArray(t.stocks) ? t.stocks.map(String) : [],
        input: '',
      }));
    }
  } catch {
    const lines = raw.split('\n').filter(Boolean);
    return lines.map((line) => {
      const [h, rest] = line.split('|');
      const stocks = (rest || '').split(/[、,，]/).map((s) => s.trim()).filter(Boolean);
      return {
        height: (h || '').replace('板', '').trim(),
        stocks,
        input: '',
      };
    });
  }
}

function serializeLadder(list) {
  const clean = list
    .filter((t) => t.stocks.length)
    .map((t) => (isPromoteTier(t)
      ? { height: String(t.height).trim(), from: t.from, stocks: t.stocks }
      : { height: String(t.height).trim(), stocks: t.stocks }));
  return clean.length ? JSON.stringify(clean) : '';
}

function isPromoteTier(t) {
  return t && typeof t.from === 'string' && t.from.trim() !== '' && t.from !== t.height;
}

const NUM = '(?:\\d{1,2}|[一二三四五六七八九十]{1,2})';

function hasPromoteFormat(text) {
  const headRe = new RegExp(`^(?:${NUM})\\s*进\\s*(?:${NUM})(?:\\s*=\\s*[\\d.]+\\s*%)?$`);
  const lines = text.split(/\r?\n/).map((s) => s.replace(/\u3000/g, ' ').trim());
  let heads = 0;
  let stockLike = 0;
  for (const line of lines) {
    if (!line) continue;
    if (headRe.test(line)) { heads += 1; continue; }
    const name = line.replace(/[（(].*$/, '').trim();
    if (name.length >= 2 && name.length <= 8) stockLike += 1;
  }
  return heads > 0 && stockLike > 0;
}

function extractPromoteLadder(text) {
  const rawLines = text.split(/\r?\n/).map((s) => s.replace(/\u3000/g, ' ').trim());
  const tiersMap = new Map();
  let cur = null;
  const addTo = (toNum, fromStr, name) => {
    if (!tiersMap.has(toNum)) tiersMap.set(toNum, { to: String(toNum), from: fromStr, stocks: [] });
    const bucket = tiersMap.get(toNum);
    if (!bucket.from && fromStr) bucket.from = fromStr;
    if (name && !bucket.stocks.includes(name)) bucket.stocks.push(name);
  };
  const headRe = new RegExp(`^(${NUM})\\s*进\\s*(${NUM})(?:\\s*=\\s*(?:[\\d.]+\\s*%|\\S.*))?$`);
  const stockWithTailRe = new RegExp(`^([\\u4e00-\\u9fa5A-Za-z0-9*]{2,5})\\s*[（(][^（）()]*[）)]\\s*(${NUM})\\s*进\\s*(${NUM})$`);
  const stockOnlyRe = new RegExp(`^([\\u4e00-\\u9fa5A-Za-z0-9*]{2,5})\\s*[（(][^（）()]*[）)]?$`);
  for (const line of rawLines) {
    if (!line) continue;
    if (line.includes('市频道') || /^[-—=*]+$/.test(line)) continue;
    if (/^[\d.]+\s*\/\s*[\d.]+\s*=\s*[\d.]+\s*%$/.test(line)) continue;
    const head = headRe.exec(line);
    if (head) {
      const to = cnToNum(head[2]);
      cur = to && to >= 2 ? { to: String(to), from: `${head[1]}进${head[2]}` } : null;
      if (cur) addTo(cur.to, cur.from, null);
      continue;
    }
    const withTail = stockWithTailRe.exec(line);
    if (withTail) {
      const to = cnToNum(withTail[3]);
      const name = cleanName(withTail[1]);
      if (to && to >= 2 && name && name.length >= 2 && !NAME_STOP.test(name)) {
        addTo(String(to), `${withTail[2]}进${withTail[3]}`, name);
      }
      cur = to && to >= 2 ? { to: String(to), from: `${withTail[2]}进${withTail[3]}` } : null;
      continue;
    }
    if (!cur) continue;
    const stockOnly = stockOnlyRe.exec(line);
    const name = cleanName(stockOnly ? stockOnly[1] : line);
    if (!name || name.length < 2 || name.length > 5) continue;
    if (NAME_STOP.test(name)) continue;
    addTo(cur.to, '', name);
  }
  return [...tiersMap.values()]
    .filter((b) => b.stocks.length)
    .map((b) => ({ height: String(b.to), from: b.from, stocks: [...b.stocks] }));
}

function syncUp() {
  set('board_ladder', serializeLadder(tiers.value));
}

const CN_NUM = {
  一: 1, 二: 2, 三: 3, 四: 4, 五: 5, 六: 6, 七: 7, 八: 8, 九: 9, 十: 10,
  十一: 11, 十二: 12, 十三: 13, 十四: 14, 十五: 15,
};

function cnToNum(s) {
  if (!s) return null;
  if (/^\d+$/.test(s)) return Number(s);
  return CN_NUM[s] || null;
}

function parseBoardCount(text) {
  const res = {};
  const re = /(?:(\d+|[一二三四五六七八九十]+)\s*(?:只|家|股))\s*(?:均)?\s*(?:为|是)?\s*(?:(\d+|[一二三四五六七八九十]+)\s*(?:连板|板)|(N连板|首板|一字板))/g;
  let m;
  while ((m = re.exec(text)) !== null) {
    const cnt = cnToNum(m[1]);
    const h = cnToNum(m[2]);
    if (h && h >= 2 && cnt) res[h] = cnt;
  }
  return res;
}

const NAME_STOP = /^(多只|个股|多股|等多股|全市场|板块|概念|个股方面|高位股|人气风向标|短线情绪|此外|不过|其中|今日|共|仅|上一交易日|晋级率超|同样)$/;

const PREFIX_CUT = /^[，,、；。\s]+/;
const NAME_TAIL_CUT = /(放量|缩量|平量|加速|尾盘|盘中|早盘|午后|同样|再度|亦|均|涨停|跌停|炸板|反包|晋级|走出|录得|斩获|连收|实现|再创|逼近|持续|近期|反复|异动|人气风向标|人气股|人气|高位股|高位|低开|高开|一字|换手|首板|未能|准|强势|拉升|冲高|回落|天|日|只|股|家|板|等)$/;

function cleanName(raw) {
  const origin = String(raw || '').replace(/[\s\u3000]+/g, '').replace(PREFIX_CUT, '').trim();
  let n = origin;
  for (let i = 0; i < 8; i += 1) {
    const after = n.replace(NAME_TAIL_CUT, '');
    if (after === n) break;
    n = after;
  }
  n = n.replace(/[0-9]+$/g, '').replace(/^[0-9]+/g, '').replace(PREFIX_CUT, '').trim();
  if (origin.length >= 3 && n.length <= 2 && origin.length <= 5) {
    const keep = origin.replace(/[0-9]+$/g, '').replace(/^[0-9]+/g, '').trim();
    if (keep.length >= 2) return keep;
  }
  return n;
}

function extractLadder(text) {
  const text2 = text.replace(/[【】“”"]/g, ' ');
  const tierMap = new Map();
  const claimed = new Set();
  const claimedRange = [];
  const isInClaimed = (start) => claimedRange.some(([s, e]) => start >= s && start < e);
  const sentenceEnd = (from) => {
    const rest = text2.slice(from);
    const hit = rest.search(/[，。；！？\n]/);
    return hit === -1 ? text2.length : from + hit;
  };
  const push = (name, h, start) => {
    if (!h || h < 2) return;
    const n = cleanName(name);
    if (!n || n.length < 2 || n.length > 5) return;
    if (NAME_STOP.test(n)) return;
    if (!/^[\u4e00-\u9fa5A-Za-z0-9*]+$/.test(n)) return;
    if (claimed.has(n)) return;
    if (typeof start === 'number') {
      if (isInClaimed(start)) return;
      claimedRange.push([start, sentenceEnd(start)]);
    }
    if (!tierMap.has(h)) tierMap.set(h, []);
    tierMap.get(h).push(n);
    claimed.add(n);
  };

  const patterns = [
    { re: /([\u4e00-\u9fa5A-Za-z0-9*]{2,8})(?:放量|缩量|平量)?(?:加速)?(?:走出了一波|走出一波|走出)(\d+|[一二三四五六七八九十]+)天(\d+|[一二三四五六七八九十]+)板/g, group: 3 },
    { re: /([\u4e00-\u9fa5A-Za-z0-9*]{2,8})(?:放量|缩量|平量)?(?:加速)?(?:涨停)?(?:晋级|录得|斩获|连收|实现)(\d+|[一二三四五六七八九十]+)连板/g, group: 2 },
    { re: /([\u4e00-\u9fa5A-Za-z0-9*]{2,8})(?:放量|缩量|平量)?(?:加速)?(?:(\d+|[一二三四五六七八九十]+)天)(\d+|[一二三四五六七八九十]+)板(?=[，,、；。\s（(]|$)/g, group: 3 },
    { re: /([\u4e00-\u9fa5A-Za-z0-9*]{2,8})(?:放量|缩量|平量)?(?:加速)?(?:晋级|录得|斩获|连收|实现)?(\d+|[一二三四五六七八九十]+)板(?=[，,、；。\s（(]|$)/g, group: 2 },
    { re: /([\u4e00-\u9fa5A-Za-z0-9*]{2,8})(?:放量|缩量|平量)?(?:加速)?(?:晋级|录得|斩获|连收|实现)?(\d+|[一二三四五六七八九十]+)连板/g, group: 2 },
  ];

  for (const { re, group } of patterns) {
    for (const m of text2.matchAll(re)) {
      push(m[1], cnToNum(m[group]), m.index);
    }
  }

  for (const m of text2.matchAll(/([\u4e00-\u9fa5A-Za-z0-9*]{2,8})(?:涨停)?反包/g)) {
    const seg = text2.slice(m.index, m.index + 40);
    const hm = seg.match(/(\d+|[一二三四五六七八九十]+)天?(\d+|[一二三四五六七八九十]+)板/);
    if (hm) push(m[1], cnToNum(hm[2]), m.index);
  }

  return [...tierMap.entries()]
    .filter(([, stocks]) => stocks.length)
    .sort((a, b) => b[0] - a[0])
    .map(([h, stocks]) => ({ height: String(h), stocks, input: '' }));
}

function extractBrokenStocks(text) {
  const out = [];
  const re = /([\u4e00-\u9fa5A-Za-z0-9*]{2,10})(?:(?:同样|再度|均|也|亦)?(?:尾盘|盘中|早盘|午后)?)?(?:炸板)/g;
  for (const m of text.matchAll(re)) {
    const n = cleanName(m[1]);
    if (NAME_STOP.test(n) || n.length < 2 || n.length > 5) continue;
    if (!/^[\u4e00-\u9fa5A-Za-z0-9*]+$/.test(n)) continue;
    if (!out.includes(n)) out.push(n);
  }
  return out;
}

function extractLeaders(text, patch) {
  const states = props.meta.leader_states || [];
  const force = [
    [/断板|未晋级|炸板未回封/, '断板'],
    [/炸板|封不住|天地板/, '炸板'],
    [/加速|一字|秒板|缩量板/, '加速'],
    [/回封|晋级成功|换手板/, '回封成功'],
  ];
  const stateHit = force.find(([re]) => re.test(text));
  if (stateHit) {
    const st = states.find((s) => s.includes(stateHit[1])) || stateHit[1];
    patch.leader_state = st;
  }

  const stages = props.meta.emotion_stages || [];
  const stageRules = [
    [/冰点|极度恐慌|跌停潮|无一涨停/, ['冰点']],
    [/退潮|全面退潮|亏钱效应/, ['退潮']],
    [/修复|回暖|企稳|反弹/, ['修复']],
    [/分歧|分化|轮动/, ['分歧']],
    [/加速|亢奋|高潮|普涨/, ['加速', '亢奋']],
    [/发酵|启动|接力/, ['发酵', '启动']],
  ];
  for (const [re, cands] of stageRules) {
    if (re.test(text)) {
      const hit = stages.find((s) => cands.some((c) => s.includes(c)));
      if (hit) {
        patch.emotion_stage = hit;
        break;
      }
    }
  }
}

function extractLimitDown(text) {
  const out = [];
  const phrases = text
    .split(/[\n。；;]/)
    .filter((line) => /跌停/.test(line))
    .flatMap((line) => {
      const parts = [];
      for (const m of line.matchAll(/([\u4e00-\u9fa5A-Za-z0-9*、，,]{2,20})[（(]?跌停/g)) {
        parts.push(m[1]);
      }
      return parts;
    });
  for (const phrase of phrases) {
    for (const piece of phrase.split(/[、，,]/)) {
      const raw = piece.trim().replace(/^[0-9]+\s*(?:只|股|家)?\s*(?:个股)?\s*(?:也|均)?/, '');
      if (/^[0-9]/.test(raw)) continue;
      const name = cleanName(raw);
      if (!name || name.length < 2 || name.length > 5) continue;
      if (NAME_STOP.test(name)) continue;
      if (/(另有|还有|余下|其余|共有|合计|累计|超|多只|个股|家|只|股|方面|其中|包括|今天|收盘|今日)$/.test(name)) continue;
      if (!/^[\u4e00-\u9fa5A-Za-z0-9*]+$/.test(name)) continue;
      if (!out.includes(name)) out.push(name);
    }
  }
  return out;
}

function extract() {
  const text = (props.rawText || '').trim();
  if (!text) {
    ElMessage.warning('请先到大盘情绪页粘贴收评原文');
    return;
  }
  const patch = {};
  const notes = [];
  const setIf = (key, v) => {
    if (v !== null && v !== undefined && v !== '') patch[key] = v;
  };

  if (hasPromoteFormat(text)) {
    const promoteLadder = extractPromoteLadder(text);
    if (promoteLadder.length) {
      tiers.value = promoteLadder.map((t) => ({ height: t.height, from: t.from, stocks: [...t.stocks], input: '' }));
      patch.board_ladder = serializeLadder(tiers.value);
      notes.push(`晋级梯队 ${promoteLadder.length} 层`);
      emit('update:modelValue', { ...props.modelValue, ...patch });
      ElMessage.success(`提取完成：${notes.join('，')}，请核对补充`);
      return;
    }
  }

  const ladderCounts = parseBoardCount(text);
  const ladderSum0 = Object.values(ladderCounts).reduce((a, b) => a + b, 0);

  let m = text.match(/连板股总数\s*(\d+)\s*只/);
  if (m) setIf('board_count', `${m[1]}家`);
  else {
    m = text.match(/(\d+)\s*(?:只|家|股)?\s*(?:个股)?(?:连板)/);
    if (m) setIf('board_count', `${m[1]}家`);
    else if (ladderSum0) patch.board_count = `${ladderSum0}家`;
  }

  m = text.match(/最高(?:连板|板)?\s*(?:高度)?\s*(?:为|达|是)?\s*(\d+|[一二三四五六七八九十]+)\s*(?:连板|板)/);
  if (m) {
    const h = cnToNum(m[1]);
    if (h) setIf('max_board', `${h}板`);
  } else {
    const lad0 = extractLadder(text);
    if (lad0.length) {
      const top = Number(lad0[0].height);
      if (top) patch.max_board = `${top}板`;
    }
  }

  m = text.match(/晋级率\s*(?:超)?\s*([\d.]+)\s*%/);
  if (m) notes.push(`晋级率 ${m[1]}%`);

  m = text.match(/共\s*(\d+)\s*(?:只|股|家)?\s*(?:个股)?(?:涨停)/);
  if (m) notes.push(`涨停 ${m[1]} 只`);

  m = text.match(/仅?\s*(\d+)\s*(?:只|股|家)?\s*(?:个股)?(?:跌停)/);
  if (m) notes.push(`跌停 ${m[1]} 只`);

  m = text.match(/炸板率\s*(?:为|约|达)?\s*([\d.]+)\s*%/);
  if (m) setIf('broken_rate', m[1]);
  else {
    const broken = extractBrokenStocks(text);
    const lu = text.match(/共\s*(\d+)\s*(?:只|股|家)?\s*(?:个股)?涨停/);
    if (broken.length && lu) {
      const rate = (broken.length / (broken.length + Number(lu[1])) * 100).toFixed(1);
      patch.broken_rate = rate;
      notes.push(`炸板率按 ${broken.length}炸 / ${lu[1]}涨停 推算`);
    } else if (broken.length) {
      notes.push(`炸板 ${broken.length} 只`);
    }
  }

  m = text.match(/(?:昨日)?涨停(?:股)?(?:今日|次日)?(?:溢价|表现|反馈)\s*(?:为|约|达|平均)?\s*([+\-－+]?[\d.]+)\s*%/);
  if (m) {
    const v = m[1].replace('－', '-').replace('+', '');
    setIf('limit_up_premium', Number(v) > 0 ? `+${v}` : v);
  }

  m = text.match(/(?:跌幅超(?:过)?\s*7%|大面)\s*(?:的)?\s*(\d+)\s*(?:只|家|股)/);
  if (m) setIf('big_loss_count', `${m[1]}家`);
  else {
    m = text.match(/(\d+)\s*(?:只|家|股)[^。；\n]{0,8}(?:大面|跌幅超(?:过)?\s*7%)/);
    if (m) setIf('big_loss_count', `${m[1]}家`);
  }

  const ladder = extractLadder(text);
  if (ladder.length) {
    tiers.value = ladder.map((t) => ({ ...t }));
    patch.board_ladder = serializeLadder(tiers.value);
    notes.push(`梯队 ${ladder.length} 层`);
  }

  extractLeaders(text, patch);

  const ldNames = extractLimitDown(text);
  if (ldNames.length) {
    const exist = (form.value.limit_down_board || '').trim();
    const lines = ldNames.map((n) => `${n} | `).join('\n');
    patch.limit_down_board = exist ? `${exist}\n${lines}` : lines;
    notes.push(`跌停 ${ldNames.length} 只`);
  }

  emit('update:modelValue', { ...props.modelValue, ...patch });
  if (notes.length) ElMessage.success(`提取完成：${notes.join('，')}，请核对补充`);
  else ElMessage.success('提取完成，请核对并补充缺失项');
}

function addStock(i) {
  const t = tiers.value[i];
  const name = (t.input || '').trim();
  if (!name) return;
  if (!t.stocks.includes(name)) t.stocks.push(name);
  t.input = '';
  syncUp();
}

function removeStock(i, j) {
  tiers.value[i].stocks.splice(j, 1);
  syncUp();
}

function addTier(height = '') {
  const last = tiers.value[tiers.value.length - 1];
  const next = last && Number(last.height) > 1 ? Number(last.height) - 1 : '';
  tiers.value.push(newTier(next || ''));
}

function removeTier(i) {
  tiers.value.splice(i, 1);
  syncUp();
}

const inited = ref(false);
watch(
  () => form.value.board_ladder,
  (raw) => {
    if (!inited.value) {
      tiers.value = parseLadder(raw);
      inited.value = true;
    }
  },
  { immediate: true },
);
</script>

<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-head">
        <span class="card-title">情绪温度</span>
        <span class="card-sub">用量化指标定位周期位置，判断当前处在发酵、加速还是退潮</span>
        <el-button
          type="primary"
          plain
          size="small"
          class="head-btn"
          @click="extract"
        >
          <el-icon><MagicStick /></el-icon>
          从原文提取
        </el-button>
      </div>
    </template>

    <el-form label-position="top">
      <el-divider content-position="left">
        <span class="divider-title">量化指标</span>
      </el-divider>
      <div class="grid">
        <el-form-item label="最高连板高度">
          <el-input
            :model-value="form.max_board" placeholder="如：7板"
            @update:model-value="set('max_board', $event)"
          />
        </el-form-item>
        <el-form-item label="连板家数（2板及以上）">
          <el-input
            :model-value="form.board_count" placeholder="如：32家"
            @update:model-value="set('board_count', $event)"
          />
        </el-form-item>
        <el-form-item label="炸板率 %">
          <el-input
            :model-value="form.broken_rate" placeholder="如：35"
            @update:model-value="set('broken_rate', $event)"
          />
        </el-form-item>
        <el-form-item label="昨日涨停今日表现 %">
          <el-input
            :model-value="form.limit_up_premium" placeholder="如：+2.8"
            @update:model-value="set('limit_up_premium', $event)"
          />
        </el-form-item>
        <el-form-item label="大面家数（跌幅 > 7%）">
          <el-input
            :model-value="form.big_loss_count" placeholder="如：18家"
            @update:model-value="set('big_loss_count', $event)"
          />
        </el-form-item>
        <el-form-item label="龙头状态（可自由填写）">
          <el-select
            :model-value="form.leader_state" filterable allow-create
            default-first-option clearable placeholder="如：加速成功" style="width: 100%"
            @update:model-value="set('leader_state', $event || '')"
          >
            <el-option v-for="s in meta.leader_states" :key="s" :label="s" :value="s" />
          </el-select>
        </el-form-item>
        <el-form-item label="情绪阶段（可自由填写）">
          <el-select
            :model-value="form.emotion_stage" filterable allow-create
            default-first-option clearable placeholder="如：加速" style="width: 100%"
            @update:model-value="set('emotion_stage', $event || '')"
          >
            <el-option v-for="s in meta.emotion_stages" :key="s" :label="s" :value="s" />
          </el-select>
        </el-form-item>
      </div>

      <el-divider content-position="left">
        <span class="divider-title">连板梯队（按板数分层，从高到低叠加，逐层记录个股）</span>
      </el-divider>
      <p class="field-tip">
        高标梯队结构一目了然：龙头是否独苗、中军是否断层、跟风是否成建制，一眼可见。
      </p>

      <div class="ladder">
        <div
          v-for="(tier, i) in tiers" :key="i"
          class="tier" :class="{ 'tier-empty': !tier.stocks.length }"
        >
          <div class="tier-label">
            <el-input
              v-model="tier.height" size="small" class="height-input"
              placeholder="板数" @change="syncUp"
            />
            <span class="tier-unit">板</span>
            <el-input
              v-model="tier.from" size="small" class="from-input"
              placeholder="几进几（可空）"
            />
            <span class="tier-count">{{ tier.stocks.length }} 只</span>
          </div>
          <div class="tier-body">
            <el-tag
              v-for="(s, j) in tier.stocks" :key="j"
              closable size="small" effect="light" class="stock-tag"
              @close="removeStock(i, j)"
            >
              {{ s }}
            </el-tag>
            <el-input
              v-model="tier.input" size="small" class="stock-input"
              placeholder="输入个股名，回车添加"
              @keyup.enter="addStock(i)"
              @blur="addStock(i)"
            />
          </div>
          <el-button
            link type="danger" size="small" class="tier-del"
            @click="removeTier(i)"
          >
            删除层
          </el-button>
        </div>

        <div class="ladder-actions">
          <el-button size="small" @click="addTier()">
            <el-icon><Plus /></el-icon>
            添加一层
          </el-button>
          <span class="ladder-note">从最高板往下逐层添加，可留空层跳过</span>
        </div>
      </div>

      <el-divider content-position="left">
        <span class="divider-title">跌停板（跌停是情绪的另一面，跌停潮往往意味着风险释放）</span>
      </el-divider>
      <el-form-item label="跌停明细（每行：名称 | 跌停原因）">
        <el-input
          :model-value="form.limit_down_board" type="textarea" :rows="4"
          placeholder="如：&#10;某某股份 | 业绩暴雷&#10;某某科技 | 高位补跌"
          @update:model-value="set('limit_down_board', $event)"
        />
      </el-form-item>
    </el-form>
  </el-card>
</template>

<style scoped>
.card-head { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.card-title { font-size: 15px; font-weight: 600; }
.card-sub { font-size: 12.5px; color: var(--muted); }
.head-btn { margin-left: auto; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0 16px; }
.divider-title { font-size: 13px; color: var(--muted); }
.field-tip { font-size: 12.5px; color: var(--muted); margin: 0 0 10px; }

.ladder { display: flex; flex-direction: column; gap: 8px; }
.tier {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-left: 3px solid var(--el-color-primary);
  border-radius: 6px;
  background: var(--el-fill-color-blank);
  transition: background 0.2s;
}
.tier-empty { border-left-color: var(--el-border-color); opacity: 0.75; }
.tier-label {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
  width: 262px;
}
.height-input { width: 56px; }
.height-input :deep(.el-input__inner) { text-align: center; padding: 0 4px; }
.from-input { width: 92px; }
.from-input :deep(.el-input__inner) { text-align: center; padding: 0 4px; }
.tier-unit { font-size: 12.5px; color: var(--muted); }
.tier-count {
  margin-left: 6px;
  font-size: 12px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.tier-body {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  flex: 1;
  min-width: 0;
}
.stock-tag { font-size: 12.5px; }
.stock-input { width: 150px; }
.tier-del { flex-shrink: 0; }
.ladder-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 4px;
}
.ladder-note { font-size: 12px; color: var(--muted); }

@media (width <= 900px) {
  .grid { grid-template-columns: 1fr; }
  .tier { flex-wrap: wrap; }
  .tier-label { width: auto; }
  .tier-body { flex-basis: 100%; }
  .stock-input { width: 100%; }
}
</style>