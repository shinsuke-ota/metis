<script setup>
import { onMounted, ref, useId } from 'vue';

const props = defineProps({ client: { type: Object, required: true } });
const data = ref({ devices: [], assignments: [] });
const choices = ref({ groups: [], items: [] });
const experiment = ref('');
const logical = ref('');
const device = ref('');
const item = ref('');
const starts = ref('');
const message = ref('');
const busy = ref(false);
const listId = useId();

async function request(operation, parameters = {}) {
  busy.value = true;
  message.value = '';
  try {
    return await props.client.request(operation, parameters);
  } catch (error) {
    message.value = error.message;
    return null;
  } finally {
    busy.value = false;
  }
}
async function load() {
  data.value = await request('list') ?? data.value;
}
async function choose() {
  item.value = '';
  choices.value = { groups: [], items: [] };
  const wanted = device.value;
  const found = await request('items', { device_id: wanted });
  if (found && wanted === device.value) choices.value = found;
}
async function save() {
  const saved = await request('assign', {
    experiment_id: experiment.value, logical_channel: logical.value, device_id: device.value, item: item.value,
    valid_from: (starts.value ? new Date(starts.value) : new Date()).toISOString(),
  });
  if (!saved) return;
  data.value = saved;
  message.value = '対応を登録しました。';
}
const editing = ref('');  // the assignment whose start is being changed
const newStart = ref('');
const rowKey = row => JSON.stringify([row.experiment_id, row.logical_channel, row.valid_from]);
function editStart(row) {
  const time = new Date(row.valid_from);
  newStart.value = new Date(time - time.getTimezoneOffset() * 60000).toISOString().slice(0, 19);
  editing.value = rowKey(row);
  message.value = '';
}
async function saveStart(row) {
  const saved = await request('move_start', {
    experiment_id: row.experiment_id, logical_channel: row.logical_channel, valid_from: row.valid_from,
    new_valid_from: new Date(newStart.value).toISOString(),
  });
  if (!saved) return;
  data.value = saved;
  editing.value = '';
  message.value = '開始日時を変更しました。';
}
const local = time => time ? new Date(time).toLocaleString() : '—';
onMounted(load);
</script>

<template>
  <section>
    <h2>実験チャンネル対応</h2>
    <p>実験での呼び名が、いつからどの値を指すかを登録します。</p>
    <button type="button" :disabled="busy" @click="load">機器と対応を更新</button>
    <p v-if="!data.devices.length">監視履歴に値が保存されると、機器を選べます。</p>
    <form style="display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin-block:1rem" @submit.prevent="save">
      <label>実験 ID <input v-model.trim="experiment" required></label>
      <label>論理チャンネル <input v-model.trim="logical" required></label>
      <label>機器
        <select v-model="device" required @change="choose">
          <option value="" disabled>選択</option>
          <option v-for="id in data.devices" :key="id">{{ id }}</option>
        </select>
      </label>
      <label>項目
        <input v-model.trim="item" :list="listId" :disabled="!device" size="45" autocomplete="off"
               placeholder="文字を入れると候補が絞られます" required>
      </label>
      <datalist :id="listId">
        <option v-for="name in choices.groups" :key="name" :value="name">まとめて</option>
        <option v-for="name in choices.items" :key="name" :value="name"></option>
      </datalist>
      <label>開始日時（現地時刻、空欄は現在） <input v-model="starts" type="datetime-local"></label>
      <button :disabled="busy || !device || !item">登録</button>
    </form>
    <p>「まとめて」の項目を選ぶと、その下の値をすべて指します（例：<code>amaneq/channels/35</code> はレートとカウント）。</p>
    <p>グラフと <code>channel_log</code> には、開始日時より後の値だけが出ます。開始日時は、登録したあとも下の表で変えられます。</p>
    <p v-if="message" role="status">{{ message }}</p>
    <div style="overflow-x:auto">
      <table v-if="data.assignments.length">
        <thead><tr><th>実験</th><th>論理チャンネル</th><th>機器</th><th>項目</th><th>開始</th><th>終了</th></tr></thead>
        <tbody>
          <tr v-for="row in data.assignments" :key="rowKey(row)">
            <td>{{ row.experiment_id }}</td><td>{{ row.logical_channel }}</td>
            <td>{{ row.device_id }}</td><td>{{ row.item }}</td>
            <td v-if="editing === rowKey(row)">
              <form style="display:flex;flex-wrap:wrap;gap:.4rem" @submit.prevent="saveStart(row)">
                <input v-model="newStart" type="datetime-local" step="1" aria-label="新しい開始日時" required>
                <button :disabled="busy">保存</button>
                <button type="button" :disabled="busy" @click="editing = ''">取り消す</button>
              </form>
            </td>
            <td v-else>{{ local(row.valid_from) }}
              <button type="button" :disabled="busy" :aria-label="`${row.logical_channel} の開始を変更`" @click="editStart(row)">変更</button>
            </td>
            <td>{{ local(row.valid_until) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
