<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import panelStyles from './calculated_values.css?inline';

const props = defineProps({ client: { type: Object, required: true } });
const items = ref(null);
const ownId = ref('');
const form = ref(null);
const beam = ref(null);
const devices = ref([]);
const picking = ref('');
const tried = ref(null);
const message = ref('');
const error = ref('');
const busy = ref(false);
let stop;

const isNew = computed(() => form.value && !items.value.some(item => item.id === form.value.id));
const byPlugin = plugin => devices.value.filter(device => device.plugin_id === plugin);
const picked = computed(() => devices.value.find(device => device.device_id === picking.value));

async function loadDevices() {
  try {
    const response = await fetch('/api/readings');
    devices.value = response.ok ? await response.json() : [];
  } catch { devices.value = []; }
}
async function run(operation, parameters, done) {
  busy.value = true;
  message.value = '';
  error.value = '';
  try {
    const result = await props.client.request(operation, parameters);
    message.value = done;
    return result ?? true;
  } catch (cause) {
    error.value = cause.message;
    return null;
  } finally { busy.value = false; }
}
function open(item) {
  loadDevices();
  beam.value = null;
  tried.value = null;
  const { id = '', label = '', unit = '', expr = '', integral = false, while_expr = '', reset_expr = '' } = item ?? {};
  form.value = { id, label, unit, expr, integral, while_expr, reset_expr, existing: Boolean(item) };
}
async function openBeam() {
  await loadDevices();
  form.value = null;
  const boards = byPlugin('amaneq');
  beam.value = { device_id: boards[0]?.device_id ?? '', range: [6, 7, 8, 9], rate: 35, nestdaq: byPlugin('nestdaq')[0]?.device_id ?? '' };
}
async function saveBeam() {
  const value = beam.value;
  if (items.value.some(item => ['beam_range', 'beam_current', 'beam_charge'].includes(item.id))
    && !confirm('登録済みのビーム電流、レンジ、積算電荷の式を置き換えますか？')) return;
  if (await run('add_beam_current', { device_id: value.device_id, range_channels: value.range.map(Number),
    rate_channel: Number(value.rate), nestdaq: value.nestdaq }, 'ビーム電流、レンジ、積算電荷を登録しました。')) beam.value = null;
}
async function save() {
  const { existing, ...value } = form.value;
  if (!existing && !isNew.value) { error.value = 'この ID は使われています'; return; }
  if (await run('save_value', value, '保存しました。')) form.value = null;
}
async function tryFormula() {
  tried.value = await run('try_formula', { expr: form.value.expr }, '');
}
function remove(item) {
  if (confirm(`「${item.label}」を削除しますか？${item.integral ? '積算した値も消えます。' : ''}`)) run('delete_value', { id: item.id }, '削除しました。');
}
function reset(item) {
  if (confirm(`「${item.label}」を 0 から数え直しますか？今の値は「前回」に残ります。`)) run('reset_integral', { id: item.id }, '0 から数え直しています。');
}
function insert(key) {
  if (!key) return;
  const [name, ...args] = key.split(':');
  if (picking.value === ownId.value) {  // values from here refer to each other by name
    form.value.expr = `${form.value.expr} ${args[0]}`.trim();
    return;
  }
  const list = [picking.value, ...args].map(arg => /^(0|[1-9]\d*)$/.test(arg) ? arg : `'${arg.replace(/[\\']/g, '\\$&')}'`);
  form.value.expr = `${form.value.expr} ${name}(${list.join(', ')})`.trim();
}
const time = iso => new Date(iso).toLocaleString('ja-JP');
onMounted(() => { stop = props.client.subscribe('values', value => {
  if (!Array.isArray(value.items)) return;
  items.value = value.items;
  ownId.value = value.device_id;
}); });
onUnmounted(() => stop?.());
</script>

<template>
  <article class="clock summary calculated">
    <component :is="'style'">{{ panelStyles }}</component>
    <h2>計算値</h2>
    <p>機器の値から式で計算します。計算できないときは 0 ではなく「—」と理由を表示します。</p>
    <p v-if="!items">読み込み中です。</p>
    <template v-else>
      <table>
        <thead><tr><th>表示名</th><th>値</th><th>式</th><th></th></tr></thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td>{{ item.label }}<br><small>{{ item.id }}</small></td>
            <td class="value">{{ item.text }}
              <small v-if="item.error"><br>{{ item.error }}</small>
              <small v-if="item.integral"><br>{{ time(item.since) }} から<template v-if="!item.counting && !item.error">（停止中）</template><template v-if="item.missing_seconds">、欠測 {{ item.missing_seconds }} 秒</template></small>
              <small v-if="item.previous"><br>前回 {{ item.previous.text }}（{{ time(item.previous.until) }} まで）</small></td>
            <td><code>{{ item.expr }}</code><small v-if="item.integral"> を時間で積算</small>
              <small v-if="item.while_expr"><br>積算する条件 <code>{{ item.while_expr }}</code></small>
              <small v-if="item.reset_expr"><br>変わると 0 に戻す <code>{{ item.reset_expr }}</code></small></td>
            <td class="actions"><button type="button" :disabled="busy" @click="open(item)">編集</button>
              <button v-if="item.integral" type="button" :disabled="busy" @click="reset(item)">0 に戻す</button>
              <button type="button" :disabled="busy" @click="remove(item)">削除</button></td>
          </tr>
          <tr v-if="!items.length"><td colspan="4">まだありません。</td></tr>
        </tbody>
      </table>
      <p><button type="button" :disabled="busy" @click="open(null)">計算値を追加</button>
        <button type="button" :disabled="busy" @click="openBeam">ビーム電流（BIC1000C）を追加</button></p>
      <p v-if="message">{{ message }}</p>
      <p v-if="error" role="alert">{{ error }}</p>

      <form v-if="beam" @submit.prevent="saveBeam">
        <h3>ビーム電流（BIC1000C）</h3>
        <p>電流は「CI Rate（kHz）× レンジ」です。レンジ、電流、積算電荷の3つを登録します。</p>
        <label>信号を数えている AMANEQ
          <select v-model="beam.device_id" required><option v-for="d in byPlugin('amaneq')" :key="d.device_id">{{ d.device_id }}</option></select></label>
        <label v-for="(_, bit) in beam.range" :key="bit">レンジ信号 {{ bit }} の ch
          <input v-model="beam.range[bit]" type="number" min="0" max="127" required></label>
        <label>CI Rate の ch（下メザニンの ch 0 は 32）<input v-model="beam.rate" type="number" min="0" max="127" required></label>
        <label>電荷の積算
          <select v-model="beam.nestdaq"><option value="">いつも積算する</option>
            <option v-for="d in byPlugin('nestdaq')" :key="d.device_id" :value="d.device_id">{{ d.device_id }} の RUNNING 中だけ、ランごとに数え直す</option></select></label>
        <p><button type="submit" :disabled="busy || !beam.device_id">登録</button> <button type="button" @click="beam = null">閉じる</button></p>
      </form>

      <form v-if="form" @submit.prevent="save">
        <h3>{{ form.existing ? '計算値を編集' : '計算値を追加' }}</h3>
        <label>ID（英小文字・数字・_。ほかの式でも使う名前）<input v-model="form.id" required pattern="[a-z][a-z0-9_]*" maxlength="40" :disabled="form.existing" autocapitalize="none"></label>
        <label>表示名 <input v-model="form.label" maxlength="60"></label>
        <label>単位 <input v-model="form.unit" maxlength="20"></label>
        <label>式 <textarea v-model="form.expr" rows="3" required maxlength="2000" spellcheck="false" @input="tried = null"></textarea></label>
        <div class="insert">
          <label>機器の値を式に入れる
            <select v-model="picking"><option value="">機器を選ぶ</option><option v-for="d in devices" :key="d.device_id">{{ d.device_id }}</option></select></label>
          <label v-if="picked">値
            <select value="" @change="insert($event.target.value); $event.target.value = ''"><option value="">値を選ぶ</option>
              <option v-for="r in picked.readings.filter(r => picking !== ownId || r.key !== `value:${form.id}`)" :key="r.key" :value="r.key">{{ r.label }}{{ r.unit ? `（${r.unit}）` : '' }}</option></select></label>
        </div>
        <p><button type="button" :disabled="busy || !form.expr" @click="tryFormula">今の値で計算してみる</button>
          <output v-if="tried"> {{ tried.value ?? `計算できません：${tried.error}` }}</output></p>
        <p><small>使えるもの：+ - * / %、かっこ、比較（&gt; &gt;= &lt; &lt;= == !=）、and or not、ビット演算（&amp; | ^ &lt;&lt; &gt;&gt;）、min max abs、
          pick(番号, 0番の値, 1番の値, …)、ほかの計算値の ID。比較の結果は 1 か 0 です。</small></p>
        <label class="tick"><input v-model="form.integral" type="checkbox"> 時間で積算する（単位は「式の単位 × 秒」。nA なら nC）</label>
        <template v-if="form.integral">
          <label>積算する条件の式（空ならいつも。例：running('ノード:機器')）<input v-model="form.while_expr" maxlength="2000" spellcheck="false"></label>
          <label>変わると 0 に戻す式（例：run_number('ノード:機器')）<input v-model="form.reset_expr" maxlength="2000" spellcheck="false"></label>
        </template>
        <p><button type="submit" :disabled="busy">保存</button> <button type="button" @click="form = null">閉じる</button></p>
      </form>
    </template>
  </article>
</template>
