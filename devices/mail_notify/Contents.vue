<script setup>
import { onMounted, onUnmounted, ref } from 'vue';
import panelStyles from './mail_notify.css?inline';

const props = defineProps({ client: { type: Object, required: true } });
const state = ref(null);
const form = ref(null);
const editing = ref(false);
const message = ref('');
const error = ref('');
const busy = ref(false);
let stop;

function toForm(value) {
  return {
    enabled: value.enabled, smtp_host: value.smtp_host, smtp_port: value.smtp_port, security: value.security,
    username: value.username, password: '', sender: value.sender, recipients: (value.recipients || []).join('\n'),
    cooldown_sec: value.cooldown_sec, delay_sec: value.delay_sec, watch: (value.watch || []).join('\n'),
    notify_recovery: value.notify_recovery, subject_prefix: value.subject_prefix,
  };
}
function lines(text) {
  return text.split(/[\s,;]+/).map(item => item.trim()).filter(Boolean);
}
function edit() {
  form.value = toForm(state.value);
  editing.value = true;
  error.value = '';
}
function useRcnpRelay() {
  Object.assign(form.value, { smtp_host: '172.16.6.31', smtp_port: 25, security: 'none', username: '', password: '' });
}
function useGoogle() {
  Object.assign(form.value, { smtp_host: 'smtp.gmail.com', smtp_port: 587, security: 'starttls' });
}
async function save() {
  busy.value = true;
  try {
    const value = { ...form.value, smtp_port: Number(form.value.smtp_port), cooldown_sec: Number(form.value.cooldown_sec),
      delay_sec: Number(form.value.delay_sec), recipients: lines(form.value.recipients), watch: lines(form.value.watch) };
    if (!value.password) delete value.password;
    await props.client.request('configure', value);
    editing.value = false;
    message.value = '保存しました。';
    error.value = '';
  } catch (cause) {
    error.value = `保存できません: ${cause.message}`;
  } finally {
    busy.value = false;
  }
}
async function test() {
  busy.value = true;
  message.value = '';
  try {
    const result = await props.client.request('send_test', {});
    message.value = `テストメールを ${result.sent_to.length} 件の宛先に送りました。届いたか確認してください。`;
    error.value = '';
  } catch (cause) {
    error.value = `送れませんでした: ${cause.message}`;
  } finally {
    busy.value = false;
  }
}
const KIND = { disconnected: '接続断', critical: 'CRITICAL', unknown: 'UNKNOWN', test: 'テスト', recovered: '復旧' };
function kindLabel(kind) {
  if (kind.startsWith('job:')) return `ジョブ失敗（${kind.slice(4)}）`;
  return kind.split('/').map(item => KIND[item] || item).join('・');
}
function time(iso) {
  return iso ? new Date(iso).toLocaleString() : '—';
}
onMounted(() => {
  stop = props.client.subscribe('notify', value => { state.value = value; });
});
onUnmounted(() => stop?.());
</script>

<template>
  <article class="clock summary mail-notify">
    <component :is="'style'">{{ panelStyles }}</component>
    <h2>Mail Notify</h2>
    <p v-if="!state">読み込み中です。</p>
    <template v-else>
      <p>
        <strong :data-state="state.enabled ? 'healthy' : 'unknown'">{{ state.enabled ? '通知は有効です' : '通知は無効です' }}</strong>
        <span v-if="state.smtp_host">　{{ state.smtp_host }}:{{ state.smtp_port }}（{{ state.security }}{{ state.username ? '・認証あり' : '' }}）</span>
      </p>
      <p>ジョブの失敗、デバイスの CRITICAL / UNKNOWN、接続断が {{ state.delay_sec }} 秒続いたときに送ります。
        同じデバイスの同じ種類は {{ state.cooldown_sec }} 秒に 1 回までです。
        監視対象: {{ state.watch.length ? state.watch.join(', ') : 'このノードから見えるすべてのデバイス' }}</p>
      <p v-if="state.last_error" role="alert" data-state="warning">最後の送信に失敗しました: {{ state.last_error }}（自動では再送しません）</p>
      <p>
        <button type="button" @click="edit" :disabled="busy">設定</button>
        <button type="button" @click="test" :disabled="busy || !state.smtp_host">テストメールを送る</button>
      </p>
      <p v-if="message">{{ message }}</p>
      <p v-if="error" role="alert">{{ error }}</p>

      <form v-if="editing" @submit.prevent="save" class="settings">
        <label><input type="checkbox" v-model="form.enabled"> 通知を送る</label>
        <p>
          <button type="button" @click="useRcnpRelay">RCNP の所内リレー（smtp1:25）</button>
          <button type="button" @click="useGoogle">Google（587・アプリパスワード）</button>
        </p>
        <label>SMTP サーバー <input v-model="form.smtp_host" required></label>
        <label>ポート <input v-model="form.smtp_port" type="number" min="1" max="65535" required></label>
        <label>暗号化
          <select v-model="form.security">
            <option value="none">なし</option>
            <option value="starttls">STARTTLS</option>
            <option value="ssl">SSL/TLS</option>
          </select>
        </label>
        <label>ユーザー名（空なら認証なし） <input v-model="form.username" autocomplete="off"></label>
        <label>パスワード <input v-model="form.password" type="password" autocomplete="new-password"
          :placeholder="state.password_set ? '保存済み（空欄のままなら変更しません）' : ''"></label>
        <label>差出人 <input v-model="form.sender" type="email" required></label>
        <label>宛先（1 行に 1 アドレス） <textarea v-model="form.recipients" rows="3" required></textarea></label>
        <label>通知までの継続時間（秒） <input v-model="form.delay_sec" type="number" min="0" max="3600"></label>
        <label>同じ通知の間隔（秒） <input v-model="form.cooldown_sec" type="number" min="0" max="86400"></label>
        <label>監視対象（1 行に 1 つ。node、node:instance、node:* など。空ならすべて） <textarea v-model="form.watch" rows="3"></textarea></label>
        <label><input type="checkbox" v-model="form.notify_recovery"> 復旧したときも知らせる</label>
        <label>件名の先頭 <input v-model="form.subject_prefix"></label>
        <p><button type="submit" :disabled="busy">保存</button> <button type="button" @click="editing = false">閉じる</button></p>
        <p><small>RCNP の所内リレーは、送信元ホストがファイアウォールで許可されている必要があります。このノードのホストが許可されていなければ、計算機室に依頼してください。</small></p>
      </form>

      <h3>いま続いている異常</h3>
      <table>
        <thead><tr><th>デバイス</th><th>種類</th><th>発生</th><th>内容</th><th>通知</th></tr></thead>
        <tbody>
          <tr v-for="item in state.problems" :key="item.device_id + item.kind">
            <td>{{ item.device_id }}</td><td>{{ kindLabel(item.kind) }}</td><td>{{ time(item.since) }}</td>
            <td>{{ item.detail }}</td><td>{{ item.notified ? '済み' : '待機中' }}</td>
          </tr>
          <tr v-if="!state.problems.length"><td colspan="5">ありません。</td></tr>
        </tbody>
      </table>

      <h3>最近の通知</h3>
      <table>
        <thead><tr><th>時刻</th><th>デバイス</th><th>種類</th><th>件名</th><th>結果</th></tr></thead>
        <tbody>
          <tr v-for="item in state.history" :key="item.at + item.subject + item.kind">
            <td>{{ time(item.at) }}</td><td>{{ item.device_id || '—' }}</td><td>{{ kindLabel(item.kind) }}</td>
            <td>{{ item.subject || '—' }}</td><td>{{ item.outcome }}</td>
          </tr>
          <tr v-if="!state.history.length"><td colspan="5">まだありません。</td></tr>
        </tbody>
      </table>
    </template>
  </article>
</template>
