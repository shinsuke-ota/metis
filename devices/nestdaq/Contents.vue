<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import panelStyles from './nestdaq.css?inline';

const props = defineProps({ client: { type: Object, required: true } });
const data = ref({});
const connected = ref(false);
const busy = ref(false);
const message = ref('');
const failure = ref('');
const runDraft = ref('');
const selectedService = ref('');
const manualCommand = ref('CONNECT');
const manualService = ref('all');
const settingsDialog = ref(null);
const settings = ref({});
const endpointDraft = ref(blankEndpoint());
const linkDraft = ref({ from_service: '', from_channel: '', to_service: '', to_channel: '' });
const commentDraft = ref('');
const hookDrafts = ref({});
const hookNames = { pre_start: '開始前 (pre-start)', post_start: '開始後 (post-start)', pre_stop: '停止前 (pre-stop)', post_stop: '停止後 (post-stop)' };
const snapshotDraft = ref(null);
const snapshotContent = ref('');
const jobNames = { start_run: 'ラン開始', stop_run: 'ラン停止', run_hook: 'スクリプト実行', auto_run_change: 'auto run（ラン切り替え）', reset_to_idle: 'IDLE に戻す' };
const autoRunMinutes = ref('');
const hbfDraft = ref(null);
const nowSec = ref(Date.now() / 1000);
let unsubscribe;
let clock;

function blankEndpoint() {
  return { service: '', channel: '', type: 'push', method: 'bind', address: '', transport: '', extra: '' };
}

const online = computed(() => connected.value && Boolean(data.value.online));
const services = computed(() => data.value.services ?? []);
const job = computed(() => data.value.job);
const jobRunning = computed(() => job.value?.status === 'running');
const anyRunning = computed(() => services.value.some(s => (s.counts?.RUNNING ?? 0) > 0));
const topology = computed(() => data.value.topology ?? { endpoints: [], links: [] });
const serviceNames = computed(() => {
  const names = new Set(services.value.map(s => s.service));
  for (const e of topology.value.endpoints) names.add(e.service);
  for (const l of topology.value.links) { names.add(l.from_service); names.add(l.to_service); }
  return [...names].sort();
});
const runElapsed = computed(() => {
  const started = Number(data.value.run_start_unix_time);
  return anyRunning.value && started > 0 ? Math.max(0, Math.floor(nowSec.value - started)) : null;
});
function duration(seconds) {
  if (seconds == null) return '–';
  const h = Math.floor(seconds / 3600), m = Math.floor(seconds % 3600 / 60), s = seconds % 60;
  return [h && `${h}時間`, m && `${m}分`, (s || !(h || m)) && `${s}秒`].filter(Boolean).join('');
}
function setAutoRun(enabled) {
  const parameters = { auto_run_enabled: enabled };
  if (autoRunMinutes.value !== '') parameters.auto_run_seconds = Math.round(Number(autoRunMinutes.value) * 60);
  run('configure', parameters, r => r.auto_run_enabled
    ? `auto run を有効にしました（${duration(r.auto_run_seconds)}ごと）。` : 'auto run を止めました。')
    .then(result => { if (result) autoRunMinutes.value = ''; });
}
function saveHbf() {
  run('configure', { hbf_devices: hbfDraft.value.split(',').map(item => item.trim()).filter(Boolean) },
    () => 'heartbeat frame を切り替える機器を保存しました。')
    .then(result => { if (result) hbfDraft.value = null; });
}
const parameterDraft = ref({ name: '', field: '', value: '' });
const parameterEdits = ref({});
const parameterTargets = computed(() => {
  const names = new Set();
  for (const s of services.value) { names.add(s.service); for (const i of s.instances) names.add(i.instance); }
  for (const p of data.value.parameters ?? []) if (p.type === 'hash') names.add(p.name);
  return [...names].sort();
});
function affected(name) {
  return services.value.flatMap(s => s.instances.filter(i => s.service === name || i.instance === name));
}
// When a parameter change is actually used: the process takes it in at once through the keyspace
// notification, but most devices read their properties only in InitTask.
function reflection(name) {
  if (data.value.parameter_notifications === false) return { level: 'warn', text: 'keyspace 通知が無効のため、プロセスを再起動するまで取り込まれません' };
  const states = new Set(affected(name).map(i => i.state));
  if (!states.size) return { level: 'info', text: '該当プロセスなし（次に起動したときに読み込みます）' };
  if (states.has('READY') || states.has('RUNNING')) {
    return data.value.stop_to_idle
      ? { level: 'info', text: '今のランを停止した後、次のラン開始（INIT TASK）から' }
      : { level: 'warn', text: '停止後も READY のまま INIT TASK を通らないため、RESET TASK を経るまで使われません' };
  }
  return { level: 'ok', text: '次のラン開始（INIT TASK）から' };
}
function setParameter(name, field, value) {
  run('set_parameter', { name, field, value }, r => `${r.key} の ${r.field} を${r.created ? '追加' : '変更'}しました。${reflection(name).text}使われます。`)
    .then(result => {
      if (!result) return;
      delete parameterEdits.value[`${name}\u0000${field}`];
      if (name === parameterDraft.value.name && field === parameterDraft.value.field) parameterDraft.value = { name, field: '', value: '' };
    });
}
function deleteParameter(name, field) {
  if (!confirm(`parameters:${name} の ${field} を削除しますか？（プロセスに取り込み済みの値は再起動まで残ります）`)) return;
  run('delete_parameter', { name, field }, r => `${r.key} の ${r.field} を削除しました。`);
}
function enableNotifications() {
  if (!confirm('パラメータ用 Redis の notify-keyspace-events を AKE にしますか？（daq-webctl と同じ設定です）')) return;
  run('enable_keyspace_notifications', {}, r => r.notifications ? 'keyspace 通知を有効にしました。' : '設定しましたが、通知の有効を確認できません。');
}
const instanceCount = computed(() => services.value.reduce((n, s) => n + s.instances.length, 0));

function serviceState(name) {
  const entry = services.value.find(s => s.service === name);
  if (!entry || !entry.instances.length) return 'NONE';
  const states = Object.keys(entry.counts);
  return states.length === 1 ? states[0] : (states.includes('ERROR') ? 'ERROR' : 'MIXED');
}

function endpointType(service, channel) {
  return topology.value.endpoints.find(e => e.service === service && e.channel === channel)?.options?.type;
}

// Layered layout: a link points from the sending side (push/pub) to the receiving side.
const graph = computed(() => {
  const names = serviceNames.value;
  const edges = topology.value.links.map(link => {
    const sendsBack = ['pull', 'sub'].includes(endpointType(link.from_service, link.from_channel))
      && ['push', 'pub'].includes(endpointType(link.to_service, link.to_channel));
    return sendsBack
      ? { from: link.to_service, to: link.from_service, label: `${link.to_channel} → ${link.from_channel}`, link }
      : { from: link.from_service, to: link.to_service, label: `${link.from_channel} → ${link.to_channel}`, link };
  });
  const layer = Object.fromEntries(names.map(n => [n, 0]));
  for (let pass = 0; pass < names.length; pass += 1) {
    let changed = false;
    for (const e of edges) {
      if (e.from !== e.to && layer[e.to] < layer[e.from] + 1 && layer[e.from] + 1 < names.length) {
        layer[e.to] = layer[e.from] + 1;
        changed = true;
      }
    }
    if (!changed) break;
  }
  const columns = {};
  for (const n of names) (columns[layer[n]] ??= []).push(n);
  const W = 170, H = 54, GX = 110, GY = 26;
  const pos = {};
  let height = 0;
  for (const [col, members] of Object.entries(columns)) {
    members.forEach((n, i) => { pos[n] = { x: 10 + col * (W + GX), y: 10 + i * (H + GY) }; });
    height = Math.max(height, 10 + members.length * (H + GY));
  }
  const width = 20 + (Math.max(0, ...Object.keys(columns).map(Number)) + 1) * (W + GX) - GX;
  const paths = edges.map((e, index) => {
    const a = pos[e.from], b = pos[e.to];
    if (!a || !b) return null;
    const x1 = a.x + W, y1 = a.y + H / 2, x2 = b.x, y2 = b.y + H / 2;
    const backwards = x2 <= x1;
    const d = backwards
      ? `M${a.x + W / 2},${a.y + H} C${a.x + W / 2},${a.y + H + 40} ${b.x + W / 2},${b.y + H + 40} ${b.x + W / 2},${b.y + H}`
      : `M${x1},${y1} C${x1 + GX / 2},${y1} ${x2 - GX / 2},${y2} ${x2},${y2}`;
    return { key: index, d, label: e.label, lx: (x1 + x2) / 2, ly: (y1 + y2) / 2 - 4 };
  }).filter(Boolean);
  return { nodes: names.map(n => ({ name: n, ...pos[n], W, H, state: serviceState(n),
    count: services.value.find(s => s.service === n)?.instances.length ?? 0 })),
  paths, width: Math.max(width, 200), height: Math.max(height, 80) };
});

const selectedInstances = computed(() =>
  services.value.find(s => s.service === selectedService.value)?.instances ?? []);

async function run(operation, parameters = {}, done) {
  busy.value = true;
  message.value = '';
  failure.value = '';
  try {
    const result = await props.client.request(operation, parameters);
    message.value = done ? done(result) : '受け付けました。';
    return result;
  } catch (cause) {
    failure.value = cause.message;
    return null;
  } finally {
    busy.value = false;
  }
}

function startRun() {
  const parameters = {};
  if (runDraft.value !== '' && runDraft.value !== null) parameters.run_number = Number(runDraft.value);
  const label = parameters.run_number ?? data.value.run_number ?? '（未設定）';
  if (!confirm(`ラン ${label} を開始しますか？`)) return;
  run('start_run', parameters, () => 'ラン開始を受け付けました。進捗は下に表示します。');
  runDraft.value = '';
}

function stopRun() {
  if (!confirm(`ラン ${data.value.latest_run_number ?? ''} を停止しますか？`)) return;
  run('stop_run', {}, () => 'ラン停止を受け付けました。');
}

function setRunNumber() {
  const value = Number(runDraft.value);
  if (!Number.isInteger(value) || value < 0) { failure.value = 'ラン番号は 0 以上の整数です'; return; }
  run('set_run_number', { run_number: value }, r => `次のラン番号を ${r.run_number} にしました。`);
  runDraft.value = '';
}

function sendCommand() {
  const services = manualService.value === 'all' ? ['all'] : [manualService.value];
  if (!confirm(`${manualCommand.value} を ${manualService.value} に送りますか？`)) return;
  run('change_state', { command: manualCommand.value, services },
    r => `${r.command} を送りました（受信プロセス数 ${r.receivers}）。`);
}

function resetToIdle() {
  if (!confirm('READY のプロセスに RESET TASK、DEVICE READY・BOUND・INITIALIZED のプロセスに RESET DEVICE を送って IDLE に戻しますか？遷移の途中で止まっているプロセスには送りません。')) return;
  run('reset_to_idle', {}, () => '受け付けました。結果はジョブ欄に出ます。');
}

function setComment() {
  run('set_run_comment', { comment: commentDraft.value }, () => 'ランコメントを設定しました。')
    .then(result => { if (result) commentDraft.value = ''; });
}

function setHook(name, command) {
  run('set_hook', { name, command }, r => r.command ? `${hookNames[name]} を設定しました。` : `${hookNames[name]} を解除しました。`)
    .then(result => { if (result) delete hookDrafts.value[name]; });
}

function runHook(name) {
  if (!confirm(`${hookNames[name]} のスクリプトを今すぐ実行しますか？`)) return;
  run('run_hook', { name }, () => '実行を受け付けました。結果は下の操作記録に出ます。');
}

function editSnapshots() {
  snapshotDraft.value = { devices: (data.value.snapshot_devices ?? []).join(', '), dir: data.value.snapshot_dir ?? '',
    stages: [...(data.value.snapshot_stages ?? [])] };
}

async function saveSnapshots() {
  const draft = snapshotDraft.value;
  const result = await run('configure', { snapshot_devices: draft.devices.split(',').map(item => item.trim()).filter(Boolean),
    snapshot_dir: draft.dir.trim(), snapshot_stages: draft.stages }, () => 'スケーラー記録の設定を保存しました。');
  if (result) snapshotDraft.value = null;
}

async function showSnapshot(entry) {
  const parameters = { limit: 50 };
  const number = Number(entry.run_number);
  if (entry.run_number !== '' && entry.run_number !== null && Number.isInteger(number)) parameters.run_number = number;
  const result = await run('list_snapshots', parameters, () => '');
  const found = result?.snapshots.find(item => item.id === entry.id);
  snapshotContent.value = found ? JSON.stringify(found.content, null, 1) : '見つかりません';
}

const lostIp = computed(() => (data.value.without_ip ?? []).filter(name => !data.value.restoring_ip?.includes(name)));
function openSettings() {
  settings.value = { registry_url: data.value.registry_url ?? '', metrics_url: data.value.metrics_url ?? '',
    parameters_url: data.value.parameters_url ?? '',
    separator: data.value.separator ?? ':', step_timeout: data.value.step_timeout ?? 60,
    auto_increment: data.value.auto_increment ?? true, hook_timeout: data.value.hook_timeout ?? 60,
    stop_to_idle: data.value.stop_to_idle ?? true, restore_ip_seconds: data.value.restore_ip_seconds ?? 5,
    no_data_seconds: data.value.no_data_seconds ?? 10 };
  settingsDialog.value?.showModal();
}

async function saveSettings() {
  const result = await run('configure', { ...settings.value, step_timeout: Number(settings.value.step_timeout), hook_timeout: Number(settings.value.hook_timeout),
    restore_ip_seconds: Number(settings.value.restore_ip_seconds), no_data_seconds: Number(settings.value.no_data_seconds) },
    () => '接続設定を保存しました。');
  if (result) settingsDialog.value?.close();
}

function editEndpoint(endpoint) {
  const { type = '', method = '', address = '', transport = '', ...rest } = endpoint.options;
  endpointDraft.value = { service: endpoint.service, channel: endpoint.channel, type, method, address, transport,
    extra: Object.entries(rest).map(([k, v]) => `${k}=${v}`).join(' ') };
}

function saveEndpoint() {
  const draft = endpointDraft.value;
  const options = { type: draft.type, method: draft.method };
  if (draft.address.trim()) options.address = draft.address.trim();
  if (draft.transport.trim()) options.transport = draft.transport.trim();
  for (const pair of draft.extra.split(/\s+/).filter(Boolean)) {
    const [key, ...value] = pair.split('=');
    options[key] = value.join('=');
  }
  run('set_endpoint', { service: draft.service.trim(), channel: draft.channel.trim(), options },
    () => `エンドポイント ${draft.service}:${draft.channel} を保存しました。次の CONNECT から有効です。`)
    .then(result => { if (result) endpointDraft.value = blankEndpoint(); });
}

function deleteEndpoint(endpoint) {
  if (!confirm(`エンドポイント ${endpoint.service}:${endpoint.channel} を削除しますか？`)) return;
  run('delete_endpoint', { service: endpoint.service, channel: endpoint.channel }, () => '削除しました。');
}

function addLink() {
  run('add_link', { ...linkDraft.value }, () => 'リンクを追加しました。次の CONNECT から有効です。')
    .then(result => { if (result) linkDraft.value = { from_service: '', from_channel: '', to_service: '', to_channel: '' }; });
}

function deleteLink(link) {
  if (!confirm(`リンク ${link.from_service}:${link.from_channel} → ${link.to_service}:${link.to_channel} を削除しますか？`)) return;
  run('delete_link', { ...link }, () => 'リンクを削除しました。');
}

function channelsOf(service) {
  return topology.value.endpoints.filter(e => e.service === service).map(e => e.channel);
}

function fixed(value, digits = 1) {
  return typeof value === 'number' ? value.toFixed(digits) : '–';
}

function time(value) {
  if (!value) return '';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

onMounted(() => {
  unsubscribe = props.client.subscribe('nestdaq', payload => {
    connected.value = Boolean(payload.connected);
    if ('online' in payload) data.value = payload;
  });
  clock = setInterval(() => { nowSec.value = Date.now() / 1000; }, 1000);
});
onUnmounted(() => { unsubscribe?.(); clearInterval(clock); });
</script>

<template>
  <article class="nestdaq">
    <component :is="'style'">{{ panelStyles }}</component>
    <header class="nestdaq-header">
      <div>
        <h2>NestDAQ <span class="nestdaq-badge" :data-state="online ? data.summary : 'NONE'">
          {{ online ? data.summary : (connected ? 'Redis 未接続' : 'ノード未接続') }}</span></h2>
        <p>{{ data.registry_url || '接続先未設定' }} · プロセス {{ instanceCount }} 個 · 更新 {{ time(data.polled_at) }}</p>
      </div>
      <button type="button" @click="openSettings">接続設定</button>
    </header>
    <p v-if="data.error" class="nestdaq-error">{{ data.error }}</p>
    <p v-if="data.metrics_error" class="nestdaq-error">{{ data.metrics_error }}</p>
    <p v-if="online && data.restoring_ip?.length" class="nestdaq-error" role="alert">
      IP アドレスが Redis から消えているプロセスがあります: {{ data.restoring_ip.join(', ') }}。{{ data.restore_ip_seconds }} 秒以内に METIS が自動で書き戻します。操作は不要です。
    </p>
    <p v-if="online && lostIp.length" class="nestdaq-error" role="alert">
      IP アドレスが Redis から消えているプロセスがあります: {{ lostIp.join(', ') }}。{{ data.restore_ip_seconds
        ? 'METIS では自動で書き戻せません（消える前の値の控えがない、またはプロセスを確かめられません）。' : '自動の書き戻しは無効です（接続設定で変更）。' }}このままでは次のランを開始できません。ランを止めたあとで、これらのプロセスを再起動してください。
    </p>
    <div v-if="online && data.no_data?.length" class="nestdaq-error" role="alert">
      RUNNING なのにデータが流れていないプロセスがあります。
      <ul><li v-for="item in data.no_data" :key="item.instance">{{ item.instance }}: {{ item.text }}。{{ time(item.since * 1000) }} から</li></ul>
    </div>
    <p v-if="message" class="nestdaq-message" role="status">{{ message }}</p>
    <p v-if="failure" class="nestdaq-error" role="alert">{{ failure }}</p>

    <section class="nestdaq-run" aria-label="ラン制御">
      <div class="numbers">
        <span>次のラン番号</span>
        <span class="big">{{ data.run_number ?? '–' }}</span>
        <span>最後に開始したラン: {{ data.latest_run_number ?? '–' }}</span>
      </div>
      <div>
        <div class="controls">
          <button type="button" class="primary" :disabled="!online || busy || jobRunning || anyRunning" @click="startRun">ラン開始</button>
          <button type="button" class="danger" :disabled="!online || busy || jobRunning || !anyRunning" @click="stopRun">ラン停止</button>
          <label>番号 <input v-model="runDraft" type="number" min="0" step="1" style="width:7rem" placeholder="次の番号"></label>
          <button type="button" :disabled="!online || busy || runDraft === ''" @click="setRunNumber">設定</button>
          <button type="button" :disabled="!online || busy" @click="run('increment_run_number', {}, r => `次のラン番号を ${r.run_number} にしました。`)">+1</button>
        </div>
        <form class="nestdaq-row" @submit.prevent="setComment">
          <span>コメント: {{ data.run_comment || '（なし）' }}</span>
          <input v-model="commentDraft" size="30" maxlength="1000" placeholder="ランコメント">
          <button type="submit" :disabled="!online || busy">設定</button>
        </form>
        <div class="nestdaq-row nestdaq-autorun" :data-enabled="data.auto_run_enabled">
          <span>auto run: <b>{{ data.auto_run_enabled ? '有効' : '無効' }}</b>
            · {{ duration(data.auto_run_seconds) }}ごとに切り替え
            · 経過 {{ duration(runElapsed) }}</span>
          <label>間隔（分） <input v-model="autoRunMinutes" type="number" min="1" max="10080" step="any" style="width:5rem"
                                 :placeholder="String((data.auto_run_seconds ?? 3600) / 60)"></label>
          <button type="button" :disabled="!online || busy || jobRunning" @click="setAutoRun(true)">{{ data.auto_run_enabled ? '間隔を変更' : '有効にする' }}</button>
          <button type="button" :disabled="!online || busy || jobRunning || !data.auto_run_enabled" @click="setAutoRun(false)">止める</button>
        </div>
        <div class="nestdaq-row">
          <span>heartbeat frame を切り替える AMANEQ: {{ data.hbf_devices?.length ? data.hbf_devices.join(', ') : '（なし）' }}</span>
          <button v-if="hbfDraft === null" type="button" :disabled="!online || busy || jobRunning" @click="hbfDraft = (data.hbf_devices ?? []).join(', ')">変更</button>
          <form v-else class="nestdaq-row" @submit.prevent="saveHbf">
            <input v-model="hbfDraft" size="30" placeholder="RCNP:clockroot">
            <button type="submit" :disabled="busy">保存</button>
            <button type="button" @click="hbfDraft = null">取り消し</button>
          </form>
        </div>
        <p v-if="data.daq_error_status" class="nestdaq-error">エラー状態（run_info:daq_error_status）: {{ data.daq_error_status }}</p>
        <p class="nestdaq-row">開始: pre-start → INIT DEVICE → BIND → CONNECT → INIT TASK → RUN{{ data.hbf_devices?.length ? ' → HBF ON' : '' }} → post-start。停止: pre-stop{{ data.hbf_devices?.length ? ' → HBF OFF' : '' }} → STOP{{ data.stop_to_idle ? ' → RESET TASK → RESET DEVICE' : '' }} → post-stop。各段階で全プロセスがそろうまで、最大 {{ data.step_timeout }} 秒待ちます。停止後に番号を 1 増やす: {{ data.auto_increment ? 'する' : 'しない' }}（接続設定で変更）。</p>
        <div v-if="job" class="nestdaq-job" :data-status="job.status" role="status">
          <strong>{{ jobNames[job.operation] ?? job.operation }}</strong>:
          {{ { running: '実行中', succeeded: '完了', failed: '失敗', cancelled: '中止' }[job.status] }}
          <span v-if="job.status === 'running'"> — {{ job.step }}</span>
          <span v-if="job.message"> — {{ job.message }}</span>
          <small> ({{ time(job.started_at) }})</small>
          <button v-if="jobRunning" type="button" :disabled="busy" @click="run('cancel_job', {}, () => '待機を中止しました。')">待機を中止</button>
        </div>
        <div v-if="!jobRunning && !anyRunning && online && data.summary !== 'IDLE' && instanceCount" class="nestdaq-row">
          <span>IDLE 以外のプロセスがあります。</span>
          <button type="button" :disabled="busy" @click="resetToIdle">IDLE に戻す</button>
        </div>
      </div>
    </section>

    <section aria-label="プロセス">
      <h3>サービスとプロセス</h3>
      <table>
        <thead><tr><th>サービス</th><th class="num">数</th><th>状態</th><th></th></tr></thead>
        <tbody>
          <tr v-for="service in services" :key="service.service">
            <td>{{ service.service }}</td>
            <td class="num">{{ service.instances.length }}</td>
            <td><span v-for="(count, state) in service.counts" :key="state" class="nestdaq-badge" :data-state="state" style="margin-right:.25rem">{{ state }} {{ count }}</span></td>
            <td><button type="button" @click="selectedService = selectedService === service.service ? '' : service.service">
              {{ selectedService === service.service ? '閉じる' : '詳細' }}</button></td>
          </tr>
          <tr v-if="!services.length"><td colspan="4">登録されているプロセスはありません。</td></tr>
        </tbody>
      </table>
      <table v-if="selectedService" style="margin-top:.6rem">
        <thead><tr><th>インスタンス</th><th>状態</th><th>ホスト</th><th class="num">CPU %</th><th class="num">RAM MiB</th>
          <th class="num">入力 msg/s</th><th class="num">出力 msg/s</th><th class="num">入力 MB/s</th><th class="num">出力 MB/s</th><th>更新</th></tr></thead>
        <tbody>
          <tr v-for="item in selectedInstances" :key="item.instance">
            <td>{{ item.instance }}</td>
            <td><span class="nestdaq-badge" :data-state="item.state">{{ item.state }}</span></td>
            <td>{{ item.host || '' }} {{ item.ip ? `(${item.ip})` : '' }}</td>
            <td class="num">{{ fixed(item.cpu) }}</td><td class="num">{{ fixed(item.ram) }}</td>
            <td class="num">{{ fixed(item.msg_in, 0) }}</td><td class="num">{{ fixed(item.msg_out, 0) }}</td>
            <td class="num">{{ fixed(item.mb_in, 3) }}</td><td class="num">{{ fixed(item.mb_out, 3) }}</td>
            <td>{{ item.updated }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section aria-label="トポロジー">
      <h3>トポロジー</h3>
      <div class="nestdaq-graph">
        <svg :width="graph.width" :height="graph.height + 40" role="img" aria-label="サービス間の接続">
          <defs><marker id="nestdaq-arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" fill="#566b7b" /></marker></defs>
          <g v-for="edge in graph.paths" :key="edge.key" class="edge">
            <path :d="edge.d" marker-end="url(#nestdaq-arrow)" />
            <text :x="edge.lx" :y="edge.ly" text-anchor="middle">{{ edge.label }}</text>
          </g>
          <g v-for="node in graph.nodes" :key="node.name" class="node" :data-state="node.state"
             :data-selected="selectedService === node.name" style="cursor:pointer" @click="selectedService = node.name">
            <rect :x="node.x" :y="node.y" :width="node.W" :height="node.H" rx="8" />
            <text :x="node.x + 10" :y="node.y + 21">{{ node.name }}</text>
            <text class="sub" :x="node.x + 10" :y="node.y + 40">{{ node.count }} プロセス · {{ node.state === 'NONE' ? '未起動' : node.state }}</text>
          </g>
        </svg>
      </div>
      <details>
        <summary>接続情報を編集（エンドポイント {{ topology.endpoints.length }}・リンク {{ topology.links.length }}）</summary>
        <p>変更は Redis の daq_service:topology に書き込まれ、各プロセスが次に CONNECT するときに使われます。</p>
        <table>
          <thead><tr><th>サービス</th><th>チャネル</th><th>type</th><th>method</th><th>address</th><th>その他</th><th></th></tr></thead>
          <tbody>
            <tr v-for="endpoint in topology.endpoints" :key="endpoint.service + ':' + endpoint.channel">
              <td>{{ endpoint.service }}</td><td>{{ endpoint.channel }}</td>
              <td>{{ endpoint.options.type }}</td><td>{{ endpoint.options.method }}</td><td>{{ endpoint.options.address }}</td>
              <td>{{ Object.entries(endpoint.options).filter(([k]) => !['type', 'method', 'address'].includes(k)).map(([k, v]) => `${k}=${v}`).join(' ') }}</td>
              <td><button type="button" :disabled="busy" @click="editEndpoint(endpoint)">編集</button>
                <button type="button" :disabled="busy" @click="deleteEndpoint(endpoint)">削除</button></td>
            </tr>
          </tbody>
        </table>
        <form class="nestdaq-row" @submit.prevent="saveEndpoint">
          <input v-model="endpointDraft.service" placeholder="サービス" required size="10">
          <input v-model="endpointDraft.channel" placeholder="チャネル" required size="8">
          <select v-model="endpointDraft.type"><option v-for="t in ['push','pull','pub','sub','req','rep','dealer','router','pair']" :key="t">{{ t }}</option></select>
          <select v-model="endpointDraft.method"><option>bind</option><option>connect</option></select>
          <input v-model="endpointDraft.address" placeholder="address（任意）" size="14">
          <input v-model="endpointDraft.transport" placeholder="transport（任意）" size="8">
          <input v-model="endpointDraft.extra" placeholder="その他 例: autoSubChannel=true" size="24">
          <button type="submit" :disabled="!online || busy">エンドポイントを保存</button>
        </form>
        <table style="margin-top:.6rem">
          <thead><tr><th>接続元</th><th>接続先</th><th></th></tr></thead>
          <tbody>
            <tr v-for="link in topology.links" :key="`${link.from_service}:${link.from_channel},${link.to_service}:${link.to_channel}`">
              <td>{{ link.from_service }}:{{ link.from_channel }}</td><td>{{ link.to_service }}:{{ link.to_channel }}</td>
              <td><button type="button" :disabled="busy" @click="deleteLink(link)">削除</button></td>
            </tr>
          </tbody>
        </table>
        <form class="nestdaq-row" @submit.prevent="addLink">
          <select v-model="linkDraft.from_service" required><option value="" disabled>接続元サービス</option><option v-for="n in serviceNames" :key="n">{{ n }}</option></select>
          <select v-model="linkDraft.from_channel" required><option value="" disabled>チャネル</option><option v-for="c in channelsOf(linkDraft.from_service)" :key="c">{{ c }}</option></select>
          →
          <select v-model="linkDraft.to_service" required><option value="" disabled>接続先サービス</option><option v-for="n in serviceNames" :key="n">{{ n }}</option></select>
          <select v-model="linkDraft.to_channel" required><option value="" disabled>チャネル</option><option v-for="c in channelsOf(linkDraft.to_service)" :key="c">{{ c }}</option></select>
          <button type="submit" :disabled="!online || busy">リンクを追加</button>
        </form>
      </details>
    </section>

    <section aria-label="デバイスパラメータ">
      <details>
        <summary>デバイスパラメータ（parameters:* · {{ (data.parameters ?? []).length }} 件）</summary>
        <p>各プロセスは起動時に Redis の parameters:&lt;サービス名&gt;（全インスタンス共通）と parameters:&lt;インスタンス ID&gt;（個別、こちらが優先）を読み込みます。
          変更は keyspace 通知ですぐプロセスに取り込まれますが、多くのデバイスは INIT TASK で値を読むため、実際に使われるのは次の INIT TASK からです。反映の時期は各行の「反映」に出します。
          Redis: {{ data.parameters_url || data.registry_url }}</p>
        <p v-if="data.parameters_error" class="nestdaq-error">{{ data.parameters_error }}</p>
        <p v-if="data.parameter_notifications === false" class="nestdaq-error">
          notify-keyspace-events が無効です。このままでは変更がプロセスの再起動まで取り込まれません。
          <button type="button" :disabled="!online || busy" @click="enableNotifications">有効にする（AKE）</button></p>
        <p v-else-if="data.parameter_notifications == null && !data.parameters_error">keyspace 通知の設定を確認できません（CONFIG が使えない Redis）。</p>
        <table v-if="(data.parameters ?? []).length">
          <thead><tr><th>対象</th><th>フィールド</th><th>値</th><th>反映</th><th></th></tr></thead>
          <tbody>
            <template v-for="entry in data.parameters" :key="entry.key">
              <tr v-if="entry.type !== 'hash'">
                <td>{{ entry.name }}</td><td colspan="4">{{ entry.type }} 型のキーです（この画面では編集できません）{{ entry.value != null ? ': ' + entry.value : '' }}</td>
              </tr>
              <tr v-for="(value, field) in entry.fields" v-else :key="entry.key + field">
                <td>{{ entry.name }}</td><td><code>{{ field }}</code></td>
                <td><input :value="parameterEdits[entry.name + '\u0000' + field] ?? value" size="18"
                           @input="parameterEdits[entry.name + '\u0000' + field] = $event.target.value"></td>
                <td :data-level="reflection(entry.name).level" style="white-space:normal;font-size:.85em">{{ reflection(entry.name).text }}</td>
                <td><button type="button" :disabled="!online || busy || (parameterEdits[entry.name + '\u0000' + field] ?? value) === value"
                            @click="setParameter(entry.name, field, parameterEdits[entry.name + '\u0000' + field])">変更</button>
                  <button type="button" :disabled="!online || busy" @click="deleteParameter(entry.name, field)">削除</button></td>
              </tr>
            </template>
          </tbody>
        </table>
        <form class="nestdaq-row" @submit.prevent="setParameter(parameterDraft.name, parameterDraft.field, parameterDraft.value)">
          <input v-model.trim="parameterDraft.name" list="nestdaq-parameter-targets" placeholder="サービス名 / インスタンス ID" size="22" required>
          <datalist id="nestdaq-parameter-targets"><option v-for="n in parameterTargets" :key="n" :value="n"></option></datalist>
          <input v-model.trim="parameterDraft.field" placeholder="フィールド" size="14" required>
          <input v-model="parameterDraft.value" placeholder="値" size="18">
          <button type="submit" :disabled="!online || busy || !parameterDraft.name || !parameterDraft.field">追加・変更</button>
          <span v-if="parameterDraft.name" style="font-size:.85em">反映: {{ reflection(parameterDraft.name).text }}</span>
        </form>
      </details>
    </section>

    <section aria-label="開始・停止の前後に実行するスクリプト">
      <details>
        <summary>開始・停止の前後に実行するスクリプト</summary>
        <p>設定は Redis の run_info:*_script に保存され、以前の metis_vue と共通です。実行ファイルは絶対パスで書き、引数を続けられます（シェルは通しません）。
          実行できるのは {{ data.allowed_dirs?.length ? data.allowed_dirs.join(', ') : '（未設定：このプラグインを担当するノードの /setup で「プログラムを実行できるディレクトリ」を設定してください）' }} の中のファイルだけです。
          環境変数 METIS_HOOK、METIS_RUN_NUMBER、NESTDAQ_REGISTRY_URL を渡します。制限時間は {{ data.hook_timeout }} 秒です。pre-start が失敗すると開始を中止し、その他の失敗は報告して続けます。</p>
        <table>
          <tbody>
            <tr v-for="(label, name) in hookNames" :key="name">
              <th>{{ label }}</th>
              <td style="white-space:normal"><code>{{ data.hooks?.[name] || '（なし）' }}</code></td>
              <td><input :value="hookDrafts[name] ?? data.hooks?.[name] ?? ''" size="28" placeholder="/path/to/script.sh 引数"
                         @input="hookDrafts[name] = $event.target.value"></td>
              <td style="white-space:normal"><button type="button" :disabled="!online || busy" @click="setHook(name, hookDrafts[name] ?? data.hooks?.[name] ?? '')">設定</button>
                <button type="button" :disabled="!online || busy || !data.hooks?.[name]" @click="setHook(name, '')">解除</button>
                <button type="button" :disabled="!online || busy || jobRunning || !data.hooks?.[name]" @click="runHook(name)">今すぐ実行</button></td>
            </tr>
          </tbody>
        </table>
      </details>
    </section>

    <section aria-label="開始・停止時のスケーラー記録">
      <details>
        <summary>開始・停止時のスケーラー記録（{{ data.snapshot_devices?.length ? data.snapshot_devices.join(', ') : '未設定' }}）</summary>
        <p>設定したデバイス（AMANEQ など）のスケーラーを、各段階で読み直して記録します。旧 metis_fastapi の /scaler/read/data と同じ形式で、ノードの記録に残し、保存先を指定すれば
          scaler.txt.run&lt;番号&gt;.&lt;段階&gt;.&lt;日時&gt; のファイルにも書きます。記録に失敗しても開始・停止は続けます。</p>
        <p>段階: {{ (data.snapshot_stages ?? []).join(', ') || 'なし' }} · 保存先: {{ data.snapshot_dir || '（ファイルは書かない）' }}</p>
        <div class="nestdaq-row">
          <button type="button" :disabled="!online || busy" @click="editSnapshots">設定を変更</button>
          <button type="button" :disabled="!connected || busy || !data.snapshot_devices?.length" @click="run('take_snapshot', {}, r => r.error || '記録しました。')">今すぐ記録</button>
        </div>
        <form v-if="snapshotDraft" @submit.prevent="saveSnapshots">
          <label>デバイス ID（カンマ区切り） <input v-model="snapshotDraft.devices" size="40" placeholder="Akeno:amaneq"></label><br>
          <label>ファイルの保存先 <input v-model="snapshotDraft.dir" size="40" placeholder="/home/polarize/data/scrdata"></label><br>
          <span>段階:</span>
          <label v-for="(label, name) in hookNames" :key="name" style="margin-right:.6rem">
            <input v-model="snapshotDraft.stages" type="checkbox" :value="name"> {{ label }}</label>
          <div class="nestdaq-row"><button type="submit" :disabled="busy">保存</button>
            <button type="button" @click="snapshotDraft = null">取り消し</button></div>
        </form>
        <table v-if="data.recent_snapshots?.length">
          <thead><tr><th>時刻</th><th>ラン</th><th>段階</th><th>結果</th><th>ファイル</th><th></th></tr></thead>
          <tbody>
            <tr v-for="entry in data.recent_snapshots" :key="entry.id">
              <td>{{ time(entry.at) }}</td><td>{{ entry.run_number }}</td><td>{{ entry.stage }}</td>
              <td style="white-space:normal">{{ entry.status === 0 ? 'OK' : entry.message }}</td>
              <td style="white-space:normal"><code>{{ entry.file }}</code></td>
              <td><button type="button" :disabled="busy" @click="showSnapshot(entry)">内容</button></td>
            </tr>
          </tbody>
        </table>
        <pre v-if="snapshotContent" style="max-height:16rem;overflow:auto;font-size:.8rem">{{ snapshotContent }}</pre>
      </details>
    </section>

    <section aria-label="個別コマンド">
      <details>
        <summary>状態遷移コマンドを個別に送る</summary>
        <form class="nestdaq-row" @submit.prevent="sendCommand">
          <select v-model="manualCommand"><option v-for="c in data.commands ?? []" :key="c">{{ c }}</option></select>
          <select v-model="manualService"><option value="all">all</option><option v-for="s in services" :key="s.service">{{ s.service }}</option></select>
          <button type="submit" :disabled="!online || busy || jobRunning">送信</button>
        </form>
        <p>END はプロセスを終了させます。待機はしないので、結果は上の状態表で確認してください。</p>
      </details>
    </section>

    <section aria-label="操作の記録">
      <h3>このプラグインが行った操作</h3>
      <div class="events">
        <table>
          <tbody>
            <tr v-for="(event, index) in data.events ?? []" :key="index" :data-outcome="event.outcome">
              <td>{{ time(event.at) }}</td><td>{{ event.action }}</td><td>{{ event.outcome }}</td><td>{{ event.detail }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>誰が操作したかを含む全記録は、このページを開いたノードの <a href="/api/operation-log" target="_blank">操作ログ</a> にあります。</p>
    </section>

    <dialog ref="settingsDialog" aria-label="NestDAQ 接続設定">
      <form @submit.prevent="saveSettings">
        <label>daq_service の Redis<input v-model="settings.registry_url" required placeholder="redis://127.0.0.1:6379/0"></label>
        <label>メトリクスの Redis（空欄で読まない）<input v-model="settings.metrics_url" placeholder="redis://127.0.0.1:6379/1"></label>
        <label>パラメータの Redis（start_device.sh の --parameter-config-uri と同じ URL。nestdaq の既定は DB 2。空欄だと上の daq_service の Redis をそのまま読みます）<input v-model="settings.parameters_url" placeholder="redis://127.0.0.1:6379/2"></label>
        <label>区切り文字<input v-model="settings.separator" maxlength="3" size="3"></label>
        <label>各段階の待ち時間（秒）<input v-model="settings.step_timeout" type="number" min="1" max="3600"></label>
        <label style="display:flex;gap:.4rem;align-items:center"><input v-model="settings.auto_increment" type="checkbox"> 停止後にラン番号を 1 増やす</label>
        <label style="display:flex;gap:.4rem;align-items:center"><input v-model="settings.stop_to_idle" type="checkbox"> 停止時に RESET TASK・RESET DEVICE まで進める（IDLE にする）</label>
        <label>消えた IP アドレスを確かめて書き戻す間隔（秒、0 で書き戻さない）<input v-model="settings.restore_ip_seconds" type="number" min="0" max="300" required></label>
        <label>RUNNING なのにデータが流れないとき、知らせるまでの時間（秒、3 以上。0 で知らせない）<input v-model="settings.no_data_seconds" type="number" min="0" max="3600" required></label>
        <label>スクリプトの制限時間（秒）<input v-model="settings.hook_timeout" type="number" min="1" max="3600"></label>
        <div class="nestdaq-row">
          <button type="submit" class="primary" :disabled="busy">保存</button>
          <button type="button" @click="settingsDialog.close()">閉じる</button>
        </div>
      </form>
    </dialog>
  </article>
</template>
