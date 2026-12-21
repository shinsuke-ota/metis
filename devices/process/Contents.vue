<script setup>
import { onMounted, onUnmounted, ref } from 'vue';
import panelStyles from './process.css?inline';

const props = defineProps({ client: { type: Object, required: true } });
const connected = ref(false);
const data = ref({ processes: [], allowed_dirs: [] });
const busy = ref(false);
const message = ref('');
const failure = ref('');
const editing = ref(false);
const draft = ref('');
const logName = ref('');
const logText = ref('');
let unsubscribe;

async function run(operation, parameters, done) {
  busy.value = true;
  message.value = '';
  failure.value = '';
  try {
    const result = await props.client.request(operation, parameters);
    message.value = done ? done(result) : '';
    return result;
  } catch (cause) {
    failure.value = cause.message;
    return null;
  } finally {
    busy.value = false;
  }
}

function state(item) {
  if (item.stopping) return 'stopping';
  if (item.running) return 'running';
  return item.unexpected_exit ? 'crashed' : 'stopped';
}
const stateLabel = { stopping: '停止中…', running: '実行中', crashed: '異常終了', stopped: '停止' };

function startEdit() {
  draft.value = JSON.stringify(data.value.processes.map(({ name, label, command, cwd, env }) => ({ name, label, command, cwd, env })), null, 2);
  editing.value = true;
}

async function saveEdit() {
  let processes;
  try { processes = JSON.parse(draft.value); } catch (cause) { failure.value = `JSON の誤り: ${cause.message}`; return; }
  if (await run('configure', { processes }, () => '一覧を保存しました。')) editing.value = false;
}

function addTemplate() {
  let list = [];
  try { list = JSON.parse(draft.value || '[]'); } catch { return; }
  const dir = data.value.allowed_dirs[0] ?? '/opt/nestdaq/bin';
  list.push({ name: `Sampler-${list.length}`, label: '', command: [`${dir}/start_device.sh`, 'Sampler'], cwd: '' });
  draft.value = JSON.stringify(list, null, 2);
}

function stop(item) {
  if (!confirm(`${item.name}（PID ${item.pid}）を停止しますか？`)) return;
  run('stop', { name: item.name }, () => `${item.name} に停止を指示しました。`);
}

function stopAll() {
  if (confirm('実行中のプロセスをすべて停止しますか？')) run('stop_all', {}, () => '停止を指示しました。');
}

async function showLog(name) {
  logName.value = name;
  const result = await run('tail', { name, lines: 200 });
  logText.value = result ? (result.text || '（出力なし）') : '';
}

function time(value) {
  return value ? new Date(value).toLocaleString() : '';
}

onMounted(() => {
  unsubscribe = props.client.subscribe('processes', payload => {
    connected.value = Boolean(payload.connected);
    if ('processes' in payload) data.value = payload;
  });
});
onUnmounted(() => unsubscribe?.());
</script>

<template>
  <article class="process-panel">
    <component :is="'style'">{{ panelStyles }}</component>
    <header class="row" style="justify-content:space-between">
      <h2>プロセス管理</h2>
      <div class="row">
        <button type="button" :disabled="!connected || busy" @click="run('start_all', {}, () => '停止中のプロセスを起動しました。')">すべて起動</button>
        <button type="button" :disabled="!connected || busy" @click="stopAll">すべて停止</button>
        <button type="button" :disabled="!connected || busy" @click="startEdit">一覧を編集</button>
      </div>
    </header>
    <p v-if="!connected" class="error">ノードに接続していません。</p>
    <p v-if="message" role="status">{{ message }}</p>
    <p v-if="failure" class="error" role="alert">{{ failure }}</p>
    <table>
      <thead><tr><th>名前</th><th>状態</th><th>PID</th><th>コマンド</th><th>開始 / 終了</th><th></th></tr></thead>
      <tbody>
        <tr v-for="item in data.processes" :key="item.name">
          <td>{{ item.name }}<br><small>{{ item.label }}</small></td>
          <td><span class="state" :data-state="state(item)">{{ stateLabel[state(item)] }}</span>
            <small v-if="item.adopted"><br>（再起動前から実行中）</small></td>
          <td>{{ item.pid ?? '' }}</td>
          <td><code>{{ item.command.join(' ') }}</code></td>
          <td><small>{{ item.running ? time(item.started_at) : (item.exited_at ? `${time(item.exited_at)} exit ${item.exit_code ?? '?'}` : '') }}</small></td>
          <td><div class="row">
            <button type="button" :disabled="!connected || busy || item.running" @click="run('start', { name: item.name }, r => `${r.name} を起動しました（PID ${r.pid}）。`)">起動</button>
            <button type="button" :disabled="!connected || busy || !item.running || item.stopping" @click="stop(item)">停止</button>
            <button type="button" :disabled="!connected || busy" @click="showLog(item.name)">出力</button>
          </div></td>
        </tr>
        <tr v-if="!data.processes.length"><td colspan="6">登録されたプロセスはありません。</td></tr>
      </tbody>
    </table>
    <div v-if="logName">
      <div class="row"><strong>{{ logName }} の出力（末尾 200 行）</strong>
        <button type="button" :disabled="busy" @click="showLog(logName)">更新</button>
        <button type="button" @click="logName = ''">閉じる</button></div>
      <pre>{{ logText }}</pre>
    </div>
    <div v-if="editing">
      <p class="note">name（英数字）、command（実行ファイルの絶対パスと引数の配列）、cwd（任意）、label（任意）、env（任意の環境変数）を並べた JSON です。
        実行できるのは {{ data.allowed_dirs.length ? data.allowed_dirs.join(', ') : '（未設定：このホストの METIS_PROCESS_ALLOWED_DIRS を設定してください）' }} の中のファイルだけです。</p>
      <textarea v-model="draft" rows="12" spellcheck="false"></textarea>
      <div class="row">
        <button type="button" :disabled="busy" @click="saveEdit">保存</button>
        <button type="button" @click="addTemplate">NestDAQ デバイスの例を追加</button>
        <button type="button" @click="editing = false">取り消し</button>
      </div>
    </div>
    <p class="note">出力は {{ data.log_dir }} に保存されます。ノードを再起動してもプロセスは止まらず、再起動後に引き継ぎます。</p>
  </article>
</template>
