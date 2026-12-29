<script setup>
import { computed, onMounted, onUnmounted, ref, useId } from 'vue';

const props = defineProps({ client: { type: Object, required: true } });
const theme = ref('dark');
const detail = ref(false);
const settingsDialog = ref(null);
const settingsTitle = useId();
const connected = ref(false);
const online = ref(false);
const channels = ref(Array.from({ length: 4 }, (_, index) => ({ channel: index + 1 })));
const drafts = ref({});
const busy = ref(false);
const message = ref('');
const error = ref('');
const host = ref('');
const port = ref(4660);
const configuredHost = ref('');

const control = ref({ remote: null, kill: null, error: '' });
const KILL_ALL = 0x0f;

const remoteText = computed(() => ({ 0: 'OFF', 1: 'ON' })[control.value.remote] ?? '不明');
const killText = computed(() => {
  const { kill } = control.value;
  if (kill == null) return '不明';
  if (kill === 0) return '解除';
  return kill === KILL_ALL ? '全チャンネル' : `一部（0x${kill.toString(16).padStart(2, '0')}）`;
});
const canSend = computed(() => !busy.value && connected.value && Boolean(configuredHost.value));
const canWrite = computed(() => canSend.value && online.value && control.value.remote === 1);

async function run(operation, parameters, success) {
  if (busy.value || !connected.value) return false;
  busy.value = true;
  message.value = '処理中…';
  try {
    await props.client.request(operation, parameters);
    message.value = success;
    return true;
  } catch (cause) {
    message.value = cause.message;
    return false;
  } finally {
    busy.value = false;
  }
}
const configure = () => run('configure', { host: host.value, port: Number(port.value) }, '接続設定を保存しました。');
const turnOff = channel => run('off', { channel }, `CH ${channel} の設定電圧をゼロにしたことを確認しました。`);

const rowName = row => row.label ? `CH ${row.channel}（${row.label}）` : `CH ${row.channel}`;
const draftKey = (row, field) => `${row.channel}:${field}`;
const draft = (row, field) => drafts.value[draftKey(row, field)] ?? row[field] ?? '';
const edit = (row, field, event) => { drafts.value[draftKey(row, field)] = event.target.value; };
const edited = (row, field) => draftKey(row, field) in drafts.value;
const discard = (row, ...fields) => fields.forEach(field => delete drafts.value[draftKey(row, field)]);

async function saveLabel(row) {
  if (await run('set_label', { channel: row.channel, label: String(draft(row, 'label')) }, '表示名を保存しました。')) {
    discard(row, 'label');
  }
}
async function saveLimits(row) {
  const limit = field => draft(row, field) === '' ? null : Number(draft(row, field));
  if (await run('set_limits', { channel: row.channel, voltage_max: limit('voltage_max'), current_max: limit('current_max') },
    `${rowName(row)} の許容値を保存しました。`)) discard(row, 'voltage_max', 'current_max');
}
// field: the reading that is changed
const writes = {
  set_voltage: ['set_voltage', '設定電圧', ' V'],
  current_limit: ['set_current_limit', '電流上限', ' µA'],
  ramp: ['set_ramp', 'ランプ', ''],
};
async function write(row, field) {
  if (draft(row, field) === '') return;
  const [operation, label, unit] = writes[field];
  const value = Number(draft(row, field));
  if (field === 'set_voltage' && value > (row.set_voltage ?? 0) && !window.confirm(
    `${rowName(row)} の設定電圧を ${row.set_voltage ?? '不明'} V から ${value} V に上げますか？\n` +
    `電流上限 ${row.current_limit ?? '不明'} µA、ランプ ${row.ramp ?? '不明'}`)) return;
  if (await run(operation, { channel: row.channel, value },
    `${rowName(row)} の${label}を ${value}${unit} にし、読み戻して確認しました。`)) discard(row, field);
}

const setpoints = () => channels.value.map(row => `${rowName(row)}：${row.set_voltage ?? '不明'} V`).join('\n');
function setRemote(value) {
  const question = value
    ? `リモート操作を ON にしますか？\n現在の設定電圧\n${setpoints()}`
    : `リモート操作を OFF にしますか？\n出力中の電圧がどうなるかは、実機で確かめてください。\n${setpoints()}`;
  if (window.confirm(question)) run('set_remote', { value }, `リモート操作を ${value ? 'ON' : 'OFF'} にしました。`);
}
const kill = () => run('kill', {}, '全チャンネルを KILL しました。');
function releaseKill() {
  if (window.confirm(`KILL を解除しますか？\n設定電圧が 0 V でないチャンネルは電圧が上がります。\n${setpoints()}`)) {
    run('release_kill', {}, 'KILL を解除しました。');
  }
}
let unsubscribe;

onMounted(() => {
  theme.value = localStorage.getItem('metis-hv-theme') === 'light' ? 'light' : 'dark';
  unsubscribe = props.client.subscribe('rph034', payload => {
    connected.value = Boolean(payload.connected);
    if ('host' in payload) {
      configuredHost.value = payload.host;
      error.value = payload.error || '';
      if (!settingsDialog.value?.open) {
        host.value = payload.host;
        port.value = payload.port;
      }
    }
    online.value = connected.value && Boolean(payload.online);
    control.value = {
      remote: online.value ? payload.remote : null, kill: online.value ? payload.kill : null,
      error: payload.control_error || '',
    };
    if (Array.isArray(payload.channels)) channels.value = payload.channels;
  });
});
onUnmounted(() => unsubscribe?.());

function toggleTheme() {
  theme.value = theme.value === 'dark' ? 'light' : 'dark';
  localStorage.setItem('metis-hv-theme', theme.value);
}
</script>

<template>
  <section class="rph-panel hv-panel" :data-theme="theme">
    <header class="hv-toolbar">
      <h2>RPH-034</h2>
      <div class="hv-actions">
        <button type="button" @click="toggleTheme">{{ theme === 'dark' ? 'ライト' : 'ダーク' }}</button>
        <button type="button" aria-label="接続設定" title="接続設定" @click="settingsDialog?.showModal()">⚙</button>
      </div>
    </header>
    <p class="hv-status" :data-online="online" role="status">
      {{ !connected ? 'Metis ノード未接続' : online ? 'RBCP 読み出し中' : error || '電源との通信未設定' }}
    </p>
    <p v-if="online && control.error" class="hv-status" role="status">{{ control.error }}</p>
    <div class="rph-control" role="group" aria-label="全チャンネルの操作">
      <span>リモート操作 <strong>{{ remoteText }}</strong></span>
      <button type="button" :disabled="!canSend || !online || control.remote === 1" @click="setRemote(true)">ON にする</button>
      <button type="button" :disabled="!canSend || control.remote === 0" @click="setRemote(false)">OFF にする</button>
      <span class="rph-kill-state" :data-kill="control.kill > 0">KILL <strong>{{ killText }}</strong></span>
      <button type="button" class="rph-kill" :disabled="!canSend" @click="kill">全チャンネル KILL</button>
      <button type="button" :disabled="!canWrite || !control.kill" @click="releaseKill">KILL 解除</button>
    </div>
    <div class="rph-mode">
      <span :class="{ 'rph-active': !detail }">モニター</span>
      <button type="button" role="switch" aria-label="詳細モード" :aria-checked="detail"
        @click="detail = !detail"><span aria-hidden="true"></span></button>
      <span :class="{ 'rph-active': detail }">詳細</span>
    </div>
    <div class="rph-scroll" tabindex="0" role="region" aria-label="RPH-034 チャンネル">
      <table>
        <thead>
          <tr v-if="detail"><th scope="col">チャンネル</th><th scope="col">表示名</th>
            <th scope="col">許容値（上限）</th><th scope="col">ランプ</th><th scope="col">出力</th></tr>
          <tr v-else><th scope="col">表示名</th><th scope="col">電圧設定（V）</th>
            <th scope="col">電圧実測（V）</th><th scope="col">電流上限（µA）</th>
            <th scope="col">電流実測（µA）</th><th scope="col">出力</th><th scope="col">操作</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in channels" :key="row.channel" :data-state="!online || row.output == null ? 'unknown' : row.output ? 'on' : 'off'">
            <template v-if="detail">
              <th scope="row">CH {{ row.channel }}</th>
              <td>
                <form @submit.prevent="saveLabel(row)">
                  <input :value="draft(row, 'label')"
                    :aria-label="'CH ' + row.channel + ' の表示名'" placeholder="表示名"
                    maxlength="100" :disabled="busy || !connected"
                    @input="edit(row, 'label', $event)">
                  <button :disabled="busy || !connected">保存</button>
                </form>
              </td>
              <td>
                <form @submit.prevent="saveLimits(row)">
                  <label>電圧 <input class="rph-value" type="number" min="0" max="3000" step="1" placeholder="未設定"
                    :value="draft(row, 'voltage_max')" :disabled="busy || !connected"
                    @input="edit(row, 'voltage_max', $event)"> V</label>
                  <label>電流 <input class="rph-value" type="number" min="0" max="2000" step="1" placeholder="未設定"
                    :value="draft(row, 'current_max')" :disabled="busy || !connected"
                    @input="edit(row, 'current_max', $event)"> µA</label>
                  <button :disabled="busy || !connected">保存</button>
                </form>
              </td>
              <td>
                <form @submit.prevent="write(row, 'ramp')">
                  <input class="rph-value" type="number" min="1" max="255" step="1"
                    title="単位は未確認です" :aria-label="'CH ' + row.channel + ' のランプ'" :value="draft(row, 'ramp')" :disabled="!canWrite"
                    @input="edit(row, 'ramp', $event)">
                  <button :disabled="!canWrite || !edited(row, 'ramp')">設定</button>
                </form>
              </td>
              <td>{{ row.output == null ? '不明' : row.output ? 'ON' : 'OFF' }}</td>
            </template>
            <template v-else>
              <th scope="row" :title="row.label">{{ row.label || 'CH ' + row.channel }}</th>
              <td>
                <form @submit.prevent="write(row, 'set_voltage')">
                  <span class="rph-number rph-present">{{ row.set_voltage ?? '—' }}</span>
                  <input class="rph-value" type="number" min="0" :max="row.voltage_max ?? 3000" step="1"
                    :aria-label="'CH ' + row.channel + ' の設定電圧'" :value="edited(row, 'set_voltage') ? draft(row, 'set_voltage') : ''"
                    :placeholder="row.voltage_max == null ? '未設定' : '0〜' + row.voltage_max"
                    :disabled="!canWrite || row.voltage_max == null" @input="edit(row, 'set_voltage', $event)">
                  <button :disabled="!canWrite || !edited(row, 'set_voltage')">設定</button>
                </form>
              </td>
              <td class="rph-number rph-measured">{{ row.voltage ?? '—' }}</td>
              <td>
                <form @submit.prevent="write(row, 'current_limit')">
                  <span class="rph-number rph-present">{{ row.current_limit ?? '—' }}</span>
                  <input class="rph-value" type="number" min="0" :max="row.current_max ?? 2000" step="1"
                    :aria-label="'CH ' + row.channel + ' の電流上限'" :value="edited(row, 'current_limit') ? draft(row, 'current_limit') : ''"
                    :placeholder="row.current_max == null ? '未設定' : '0〜' + row.current_max"
                    :disabled="!canWrite || row.current_max == null" @input="edit(row, 'current_limit', $event)">
                  <button :disabled="!canWrite || !edited(row, 'current_limit')">設定</button>
                </form>
              </td>
              <td class="rph-number rph-measured">{{ row.current ?? '—' }}</td>
              <td>{{ row.output == null ? '不明' : row.output ? 'ON' : 'OFF' }}</td>
              <td><button type="button" :disabled="!canSend" @click="turnOff(row.channel)">
                0 V にする
              </button></td>
            </template>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-if="!detail && channels.some(row => row.voltage_max == null || row.current_max == null)">
      許容値が未設定のチャンネルは設定できません。「詳細」で保存してください。</p>
    <p v-if="message" role="status">{{ message }}</p>
    <dialog ref="settingsDialog" class="hv-settings" :aria-labelledby="settingsTitle">
      <header class="hv-toolbar">
        <h3 :id="settingsTitle">接続設定</h3>
        <form method="dialog"><button>閉じる</button></form>
      </header>
      <form class="hv-settings-form" @submit.prevent="configure">
        <label>RBCP IPv4 アドレス <input v-model.trim="host" placeholder="未設定"></label>
        <label>UDP ポート <input v-model.number="port" type="number" min="1" max="65535" required></label>
        <button :disabled="busy || !connected">接続設定を保存</button>
      </form>
      <p v-if="message" role="status">{{ message }}</p>
    </dialog>
  </section>
</template>
