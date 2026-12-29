<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import panelStyles from './scalers.css?inline';

const props = defineProps({ client: { type: Object, required: true } });
const data = ref({});
const host = ref('');
const mezzanine = ref('up');
const scalerInterval = ref(null);
const scalerScale = ref('linear');
const scalerLimit = ref(null);
const tab = ref('Scalers');
const slot = ref('all');
const maskDraft = ref(new Map());
const hexDrafts = ref({});
const error = ref('');
const sync = ref('');
const pending = ref(false);
let stop;
let loaded = false;

const channels = computed(() => data.value.channels ?? []);
const source = computed(() => channels.value.filter(channel => slot.value === 'all' || channel.slot === slot.value));
function channelGroups(items) {
  const columns = new Map();
  for (const channel of items) {
    const first = Math.floor(channel.channel / 32) * 32;
    if (!columns.has(first)) columns.set(first, []);
    columns.get(first).push(channel);
  }
  return [...columns].map(([first, rows]) => ({
    first, rows, label: {up: 'Upper', low: 'Lower'}[rows[0].slot],
  }));
}
const groups = computed(() => channelGroups(source.value));
const maskGroups = computed(() => channelGroups(channels.value));
const masks = computed(() => online.value && Array.isArray(data.value.masked_channels)
  ? new Set(data.value.masked_channels) : null);
const maskChanges = computed(() => masks.value ? [...maskDraft.value].filter(
  ([channel, masked]) => masks.value.has(channel) !== masked) : []);
const unsaved = computed(() => new Set(data.value.unsaved_channels ?? []));
function save(numbers, saved) {
  const left = new Set(unsaved.value);
  for (const channel of numbers) saved ? left.delete(channel) : left.add(channel);
  request('set_unsaved_channels', {channels: [...left]});
}
const maximum = computed(() => Math.max(0, ...channels.value.map(({rate}) => rate ?? 0)));
const barLimit = computed(() => Number.isFinite(scalerLimit.value) && scalerLimit.value > 0
  ? scalerLimit.value : maximum.value);

function barWidth(rate, limit, scale) {
  if (!(rate > 0 && limit > 0)) return '0%';
  const capped = Math.min(rate, limit);
  const fraction = scale === 'log' ? Math.log1p(capped) / Math.log1p(limit) : capped / limit;
  return `${100 * fraction}%`;
}
const total = computed(() => channels.value.length > 0 && channels.value.every(({rate}) => rate != null)
  ? channels.value.reduce((sum, {rate}) => sum + rate, 0) : null);
const job = computed(() => data.value.initialization);
const busy = computed(() => pending.value || ['queued', 'running'].includes(job.value?.state));
const online = computed(() => data.value.connected && data.value.online);
const number = new Intl.NumberFormat('ja-JP', {maximumFractionDigits: 1});
const rateLabel = (value) => value == null ? '—' : `${number.format(value)} Hz`;
const tabs = ['Scalers', 'TDC Settings', 'Synchronization', 'Diagnostics'];

async function request(operation, parameters) {
  pending.value = true;
  error.value = '';
  try {
    const result = await props.client.request(operation, parameters);
    if (operation === 'configure') {
      maskDraft.value.clear();
      hexDrafts.value = {};
      sync.value = '';
      slot.value = 'all';
    }
    if (operation === 'initialize' && data.value.initialization?.id !== result.id) {
      data.value = {...data.value, initialization: result};
    }
    if (operation === 'set_unsaved_channels') {
      data.value = {...data.value, unsaved_channels: result.unsaved_channels};
    }
    if (operation === 'set_scaler_interval') {
      data.value = {...data.value, scaler_interval: result.scaler_interval};
      scalerInterval.value = null;
    }
    if (operation === 'read_sync') sync.value = result.report;
    if (operation === 'set_hbf_state') data.value = {...data.value, hbf_state: result.hbf_state};
    if (result && 'tdc_registers' in result) data.value = {...data.value, tdc_registers: result.tdc_registers};
    if (Array.isArray(result.masked_channels)) {
      data.value = {...data.value, masked_channels: result.masked_channels};
      if (operation === 'apply_mask') {
        for (const [channel, masked] of maskDraft.value) {
          if (result.masked_channels.includes(channel) === masked) maskDraft.value.delete(channel);
        }
      }
    }
  } catch (cause) {
    error.value = cause.message;
    if (operation === 'apply_mask') data.value = {...data.value, masked_channels: null};
  } finally {
    pending.value = false;
  }
}
function maskHex(group) {
  if (!masks.value) return '未取得';
  const word = group.rows.reduce((value, {channel}) =>
    masks.value.has(channel) ? value + 2 ** (channel - group.first) : value, 0);
  return `0x${word.toString(16).toUpperCase().padStart(8, '0')}`;
}
function parseHex(text = '') {
  const value = text.trim();
  return /^(?:0x)?[0-9a-f]{1,8}$/i.test(value) ? Number.parseInt(value, 16) : null;
}
function stagedMask(channel) {
  return maskDraft.value.get(channel) ?? masks.value?.has(channel);
}
function isMaskPending(channel) {
  return masks.value != null && stagedMask(channel) !== masks.value.has(channel);
}
function stageMask(channel, masked) {
  if (masked === masks.value.has(channel)) maskDraft.value.delete(channel);
  else maskDraft.value.set(channel, masked);
}
function stageHex(group) {
  const word = parseHex(hexDrafts.value[group.first]);
  if (word == null || !masks.value || busy.value) return;
  for (const {channel} of group.rows) {
    stageMask(channel, Boolean(word & (1 << (channel - group.first))));
  }
  delete hexDrafts.value[group.first];
}
function applyMasks() {
  const mask = [], unmask = [];
  for (const [channel, masked] of maskChanges.value) {
    (masked ? mask : unmask).push(channel);
  }
  if (!busy.value && mask.length + unmask.length) request('apply_mask', {mask, unmask});
}
function openTab(name) {
  tab.value = name;
  if (name === 'TDC Settings' && online.value && !busy.value) {
    request('read_mask').then(() => request('read_tdc_registers'));
  }
}
const registerDrafts = ref({});
function registerValue(name) {
  const values = Object.values(data.value.tdc_registers?.[name] ?? {});
  return values.length && values.every(value => value === values[0]) ? values[0] : null;
}
function draftValue(name) {
  return registerDrafts.value[name] ?? registerValue(name) ?? 0;
}
function canEdit(spec) {
  return spec.write_only ? online.value : Boolean(data.value.tdc_registers);
}
function setDraft(name, value) {
  registerDrafts.value = {...registerDrafts.value, [name]: value};
}
function validDraft(name, spec) {
  const value = draftValue(name);
  return Number.isInteger(value) && value >= 0 && value <= spec.max;
}
function toggleBit(name, bit) {
  registerDrafts.value = {...registerDrafts.value, [name]: draftValue(name) ^ bit};
}
async function writeRegister(name) {
  await request('write_tdc_register', {name, value: draftValue(name)});
  if (!error.value) {
    const drafts = {...registerDrafts.value};
    delete drafts[name];
    registerDrafts.value = drafts;
  }
}
function initialize() {
  if (window.confirm(`${data.value.host} の本体とメザニンをリセットして初期化しますか？`)) {
    request('initialize');
  }
}
onMounted(() => {
  stop = props.client.subscribe('amaneq', value => {
    if (!value.connected) {
      data.value = {...data.value, connected: false};
      return;
    }
    if (!loaded) {
      host.value = value.host ?? '';
      mezzanine.value = value.mezzanine ?? 'up';
      loaded = true;
    }
    data.value = value;
    if (slot.value !== 'all' && !channels.value.some(channel => channel.slot === slot.value)) {
      slot.value = 'all';
    }
  });
});
onUnmounted(() => stop?.());
</script>

<template>
  <article class="amaneq">
    <component :is="'style'">{{ panelStyles }}</component>
    <header class="amaneq-header">
      <h2>AMANEQ</h2>
      <p>{{ data.firmware ?? (data.firmware_id == null ? 'FW 未取得' : '未対応 FW') }}
      {{ data.version }} · {{ data.host || '未設定' }} · {{ online ? 'RBCP 応答あり' : '未接続・読出し異常' }}</p>
    </header>
    <nav aria-label="AMANEQ" class="amaneq-tabs">
      <button v-for="name in tabs" :key="name" type="button" :aria-pressed="tab === name" @click="openTab(name)">{{ name }}</button>
    </nav>
    <p v-if="error || data.error" role="alert">{{ error || data.error }}</p>

    <section v-if="tab === 'Scalers'">
      <div class="amaneq-scaler-summary">
        <h3>フリーラン入力レート</h3>
        <span>全入力合計 <b>{{ online ? rateLabel(total) : '—' }}</b></span>
        <label>表示
          <select v-model="scalerScale">
            <option value="linear">線形</option>
            <option value="log">対数</option>
          </select>
        </label>
        <label>上限 (Hz)
          <input v-model.number="scalerLimit" type="number" min="0" step="any"
                 :placeholder="maximum > 0 ? String(maximum.toPrecision(4)) : '自動'"
                 title="空欄または 0 で自動" class="amaneq-rate-limit">
        </label>
        <form @submit.prevent="request('set_scaler_interval', {seconds: scalerInterval})">
          <label>更新周期 (秒)
            <input type="number" min="1" max="60" step="any" required
                   :value="scalerInterval ?? data.scaler_interval ?? 1"
                   @input="scalerInterval = $event.target.valueAsNumber"
                   style="width:4.5em" :disabled="busy || !data.connected">
          </label>
          <button type="submit" :disabled="busy || !data.connected || !(scalerInterval >= 1 && scalerInterval <= 60)">設定</button>
        </form>
        <label v-if="data.firmware === 'Str-HRTDC' && groups.length !== 0">
          メザニン
          <select v-model="slot">
            <option value="all">全スロット</option>
            <option v-if="channels.some(c => c.slot === 'up')" value="up">Upper</option>
            <option v-if="channels.some(c => c.slot === 'low')" value="low">Lower</option>
          </select>
        </label>
      </div>
      <p v-if="!online || !groups.length">スケーラーデータを待っています。</p>
      <p v-else-if="total == null" role="status">
        {{ Object.values(data.scaler_frames ?? {}).some(sample => sample.delta === 0)
          ? 'ハートビートフレーム番号の更新待ち' : '次のラッチからレートを計算します' }}
      </p>
      <div v-if="online && groups.length" class="amaneq-scaler-grid">
        <table v-for="group in groups" :key="group.first" class="amaneq-scaler">
          <caption>CH {{ group.first }}–{{ group.first + 31 }} <span v-if="group.label">· {{ group.label }}</span></caption>
          <thead>
            <tr><th scope="col">CH</th><th scope="col">積算値</th><th scope="col">レート (Hz)</th></tr>
          </thead>
          <tbody>
            <tr v-for="channel in group.rows" :key="channel.channel"
                :style="{'--rate-width': barWidth(channel.rate, barLimit, scalerScale)}"
                :data-over-limit="channel.rate > barLimit">
              <th scope="row">{{ channel.channel }}</th>
              <td>{{ number.format(channel.count) }}</td>
              <td>
                <span v-if="channel.rate > barLimit" title="表示上限を超過" aria-label="表示上限を超過">▸ </span>{{ channel.rate == null ? '—' : number.format(channel.rate) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <details v-if="channels.length">
        <summary>監視履歴に保存するチャンネル（{{ channels.filter(c => !unsaved.has(c.channel)).length }} / {{ channels.length }}）</summary>
        <p class="amaneq-mask-note">OFF にすると、そのチャンネルの積算値とレートを監視履歴に保存しません。OFF の間の値は、あとから見られません。この画面の表示と TDC マスクは変わりません。計算値、グラフ、チャンネルの呼び名で使うチャンネルは ON のままにしてください。</p>
        <div class="amaneq-mask-groups">
          <fieldset v-for="group in maskGroups" :key="group.first">
            <legend>CH {{ group.first }}–{{ group.first + 31 }} {{ group.label ?? '' }}</legend>
            <div class="amaneq-mask-actions">
              <button type="button" :disabled="busy || !data.connected" @click="save(group.rows.map(c => c.channel), true)">すべて ON</button>
              <button type="button" :disabled="busy || !data.connected" @click="save(group.rows.map(c => c.channel), false)">すべて OFF</button>
            </div>
            <div class="amaneq-mask-channels">
              <div v-for="c in group.rows" :key="c.channel" class="amaneq-mask-channel">
                <span>{{ c.channel }}</span>
                <button type="button" role="switch" class="amaneq-mask-switch"
                        :aria-label="`CH ${c.channel} を監視履歴に保存`" :aria-checked="!unsaved.has(c.channel)"
                        :disabled="busy || !data.connected" @click="save([c.channel], unsaved.has(c.channel))">
                </button>
              </div>
            </div>
          </fieldset>
        </div>
      </details>
    </section>

    <section v-else-if="tab === 'TDC Settings'">
      <div class="amaneq-mask-actions">
        <h3>TDC マスク</h3>
        <button type="button" :disabled="busy || !online" @click="request('read_mask')">再読出し</button>
        <button class="amaneq-mask-apply" type="button" :disabled="busy || !maskChanges.length"
                @click="applyMasks">適用<span v-if="maskChanges.length"> ({{ maskChanges.length }})</span></button>
        <span v-if="!masks" role="status">未取得</span>
        <span v-else class="amaneq-mask-note">ON＝TDC 出力有効</span>
      </div>
      <div class="amaneq-mask-groups">
        <fieldset v-for="group in maskGroups" :key="group.first">
          <legend>CH {{ group.first }}–{{ group.first + 31 }} {{ group.label ?? '' }}</legend>
          <div class="amaneq-mask-actions">現在値 <code>{{ maskHex(group) }}</code></div>
          <form class="amaneq-mask-actions" @submit.prevent="stageHex(group)">
            <label>HEX <input title="最下位ビットが先頭 CH。1 は無効、0 は有効" v-model="hexDrafts[group.first]" type="text" size="10" maxlength="10" placeholder="0x00000000" autocomplete="off" spellcheck="false" :disabled="busy"></label>
            <button type="submit" :disabled="busy || !masks || parseHex(hexDrafts[group.first]) == null">確定</button>
            <span v-if="hexDrafts[group.first]?.trim()" role="status">{{ parseHex(hexDrafts[group.first]) == null ? 'HEX は最大8桁' : '' }}</span>
          </form>
          <div class="amaneq-mask-channels">
            <div v-for="c in group.rows" :key="c.channel" class="amaneq-mask-channel">
              <span>{{ c.channel }}</span>
              <button type="button" role="switch" class="amaneq-mask-switch"
                      :aria-label="`CH ${c.channel} TDC 出力`"
                      :aria-checked="stagedMask(c.channel) === false"
                      :aria-description="!masks ? '未取得' : isMaskPending(c.channel) ? '未適用' : undefined"
                      :data-pending="isMaskPending(c.channel)" :data-known="masks != null"
                      :disabled="busy || !masks"
                      @click="stageMask(c.channel, !stagedMask(c.channel))">
              </button>
            </div>
          </div>
        </fieldset>
      </div>
      <div v-if="Object.keys(data.tdc_register_specs ?? {}).length" class="amaneq-registers">
        <div class="amaneq-mask-actions">
          <h3>TDC 制御レジスタ</h3>
          <button type="button" :disabled="busy || !online" @click="request('read_tdc_registers')">再読出し</button>
        </div>
        <fieldset v-for="(spec, name) in data.tdc_register_specs" :key="name">
          <legend>{{ spec.label }} · 0x{{ spec.address.toString(16).toUpperCase() }}</legend>
          <div class="amaneq-mask-actions">現在値
            <code v-for="(value, slot) in data.tdc_registers?.[name] ?? {}" :key="slot">{{ slot }}: 0x{{ value.toString(16) }} ({{ value }})</code>
            <span v-if="!data.tdc_registers?.[name]" role="status">{{ spec.write_only ? '未書き込み' : '未取得' }}</span>
          </div>
          <template v-if="spec.bits">
            <label v-for="bit in spec.bits" :key="bit.name" style="display:block">
              <input type="checkbox" :checked="(draftValue(name) & bit.bit) !== 0" :disabled="busy || !canEdit(spec)"
                     @change="toggleBit(name, bit.bit)"> {{ bit.label }} (bit {{ Math.log2(bit.bit) }})
            </label>
          </template>
          <select v-else-if="spec.choices" :value="draftValue(name)" :disabled="busy || !canEdit(spec)"
                  @change="setDraft(name, Number($event.target.value))">
            <option v-for="choice in spec.choices" :key="choice.value" :value="choice.value">{{ choice.label }}</option>
          </select>
          <label v-else>値（0〜{{ spec.max }}）
            <input type="number" min="0" :max="spec.max" step="1" :value="draftValue(name)" style="width:8em"
                   :disabled="busy || !canEdit(spec)" @input="setDraft(name, $event.target.valueAsNumber)">
          </label>
          <span v-if="spec.write_only" class="amaneq-mask-note"> 書き込み専用のため、表示は METIS が最後に書いた値です。</span>
          <button type="button" :disabled="busy || !canEdit(spec) || !validDraft(name, spec) || (!spec.write_only && draftValue(name) === registerValue(name))"
                  @click="writeRegister(name)">書き込む（0x{{ (draftValue(name) || 0).toString(16) }}）</button>
        </fieldset>
      </div>
    </section>

    <section v-else-if="tab === 'Synchronization'" data-tab="sync">
      <h3>Heartbeat frame</h3>
      <p>状態 <b>{{ data.hbf_state == null ? '未取得' : data.hbf_state ? 'ON（DAQ running）' : 'OFF（idle）' }}</b>
        <button type="button" :disabled="busy || !data.connected || !data.host" @click="request('set_hbf_state', {on: true})">ON</button>
        <button type="button" :disabled="busy || !data.connected || !data.host" @click="request('set_hbf_state', {on: false})">OFF</button>
      </p>
      <p class="amaneq-mask-note">クロック網の root（MikumariClock-Root など）で切り替えると下流に伝わります。スタンドアロンのボードは常に ON です。</p>
      <h3>MIKUMARI リンク</h3>
      <button type="button" :disabled="busy || !online" @click="request('read_sync')">同期状態を読み出す</button>
      <pre v-if="sync" style="white-space:pre-wrap">{{ sync }}</pre>
    </section>

    <section v-else>
      <h3>FPGA の温度と電源電圧</h3>
      <p v-if="!data.xadc" role="status">未取得（10 秒ごとに読みます）</p>
      <table v-else class="amaneq-xadc">
        <thead><tr><th>FPGA</th><th>温度</th><th>VCCINT</th><th>VCCAUX</th><th>警報</th></tr></thead>
        <tbody>
          <tr v-for="(values, target) in data.xadc" :key="target">
            <th scope="row">{{ {base: '本体', up: 'メザニン Upper', low: 'メザニン Lower'}[target] ?? target }}</th>
            <td>{{ values.temperature?.toFixed(1) }} °C</td>
            <td>{{ values.vccint == null ? '—' : values.vccint.toFixed(3) + ' V' }}</td>
            <td>{{ values.vccaux == null ? '—' : values.vccaux.toFixed(3) + ' V' }}</td>
            <td>{{ values.alarms.length ? values.alarms.join(', ') : 'なし' }}</td>
          </tr>
        </tbody>
      </table>
      <h3>接続設定</h3>
      <form @submit.prevent="request('configure',{host,mezzanine})">
        <label>ボード IPv4 <input v-model.trim="host" placeholder="192.168.10.10"></label>
        <label v-if="data.firmware == null || data.firmware === 'Str-HRTDC'">HRTDC メザニン
          <select v-model="mezzanine"><option value="up">Upper</option><option value="low">Lower</option><option value="both">両方</option></select>
        </label>
        <button type="submit" :disabled="busy || !data.connected">適用</button>
      </form>
      <template v-if="data.firmware === 'Str-HRTDC'">
        <h3>HRTDC 初期化</h3>
        <button type="button" :disabled="busy || !online" @click="initialize">リセットして初期化</button>
        <p v-if="job" role="status">{{ job.state }} {{ job.error }}</p>
        <ul v-if="job?.slots">
          <li v-for="(result, name) in job.slots" :key="name">{{ name }} · DDR {{ result.ddr ? 'OK' : '失敗' }} · LUT {{ result.lut ? 'OK' : '失敗' }}</li>
        </ul>
      </template>
    </section>
  </article>
</template>
