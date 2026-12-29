<script setup>
import { computed, onMounted, ref, useId } from 'vue';
import panelStyles from './experiment_map.css?inline';

const props = defineProps({ client: { type: Object, required: true } });
const data = ref({ devices: [], experiments: [], channels: [] });
const choices = ref({ groups: [], items: [] });
const experiment = ref({ id: '', from: '', until: '', alone: true });
const channel = ref({ name: '', device: '', item: '', from: '' });
const editing = ref(null);  // {key, from, until} of the period being changed
const picked = ref([]);  // keys of the channels to change together
const pickedFrom = ref('');
const message = ref('');
const busy = ref(false);
const listId = useId();

const local = time => time ? new Date(time).toLocaleString() : '—';
const toIso = text => new Date(text).toISOString();
function toInput(time) {
  if (!time) return '';
  const date = new Date(time);
  return new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 19);
}
const keyOf = row => JSON.stringify([row.experiment_id ?? null, row.logical_channel ?? null, row.valid_from]);
const running = row => new Date(row.valid_from) <= Date.now() && (!row.valid_until || new Date(row.valid_until) > Date.now());
const experiments = computed(() => [...data.value.experiments].reverse());
const allPicked = computed(() => picked.value.length > 0 && picked.value.length === data.value.channels.length);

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
async function change(operation, parameters, done) {
  const saved = await request(operation, parameters);
  if (!saved) return false;
  data.value = saved;
  editing.value = null;
  picked.value = [];
  message.value = done;
  return true;
}
async function load() {
  data.value = await request('list') ?? data.value;
  picked.value = [];
}
async function choose() {
  channel.value.item = '';
  choices.value = { groups: [], items: [] };
  const wanted = channel.value.device;
  const found = await request('items', { device_id: wanted });
  if (found && wanted === channel.value.device) choices.value = found;
}
async function addExperiment() {
  const { id, from, until, alone } = experiment.value;
  if (await change('add_experiment', { experiment_id: id, alone, ...(from && { valid_from: toIso(from) }),
    ...(until && { valid_until: toIso(until) }) }, `実験 ${id} を登録しました。`)) {
    experiment.value = { id: '', from: '', until: '', alone: true };
  }
}
async function assign() {
  const { name, device, item, from } = channel.value;
  if (await change('assign', { logical_channel: name, device_id: device, item, ...(from && { valid_from: toIso(from) }) },
    `${name} の対応を登録しました。`)) {
    channel.value = { ...channel.value, name: '', item: '' };  // the next one is often of the same device
  }
}
function edit(row) {
  editing.value = { key: keyOf(row), from: toInput(row.valid_from), until: toInput(row.valid_until) };
  message.value = '';
}
function savePeriod(row) {
  const { from, until } = editing.value;
  // What was not touched stays as it is, to the millisecond.
  change(row.experiment_id ? 'change_experiment' : 'change_channels', { periods: [row],
    ...(from !== toInput(row.valid_from) && { new_valid_from: toIso(from) }),
    ...(until !== toInput(row.valid_until) && { new_valid_until: until ? toIso(until) : null }) }, '期間を変更しました。');
}
function savePicked() {
  const periods = pickedRows();
  change('change_channels', { periods, new_valid_from: toIso(pickedFrom.value) }, `${periods.length} 件の開始日時を変更しました。`);
}
function remove(rows) {
  const own = rows[0].experiment_id ? data.value.experiments : data.value.channels;
  const name = row => row.experiment_id ?? row.logical_channel;
  // What the server lets go on: whatever ended where a removed one, not ended itself, began.
  const left = own.filter(row => !rows.includes(row));
  const resumed = new Set();
  const open = rows.filter(row => !row.valid_until);
  for (const gone of open) {
    for (const row of own) {
      if (row.valid_until !== gone.valid_from || (!row.experiment_id && name(row) !== name(gone))) continue;
      if (left.includes(row)) resumed.add(row);
      else if (!open.includes(row)) open.push(row);
    }
  }
  const lines = [rows.length === 1 ? `「${name(rows[0])}」（${local(rows[0].valid_from)} から）の登録を削除しますか？`
    : `選んだ ${rows.length} 件の登録を削除しますか？\n${rows.map(name).join('、')}`,
  rows[0].experiment_id ? '記録した値は消えませんが、この実験 ID では引けなくなります。'
    : '記録した値は消えませんが、その期間の値を呼び名で引けなくなり、呼び名のグラフからも消えます。使い終わっただけなら、削除せずに「変更」で終了を入れてください。'];
  if (resumed.size) {
    lines.push(`この登録で終わっていた次のものは、また続きます：\n${[...resumed].map(row =>
      row.experiment_id ?? `${row.logical_channel}（${row.device_id} ${row.item}）`).join('\n')}`);
  }
  if (!confirm(lines.join('\n\n'))) return;
  change(rows[0].experiment_id ? 'delete_experiment' : 'delete_channels', { periods: rows },
    rows.length === 1 ? `${name(rows[0])} の登録を削除しました。` : `${rows.length} 件の登録を削除しました。`);
}
const pickedRows = () => data.value.channels.filter(row => picked.value.includes(keyOf(row)));
onMounted(load);
</script>

<template>
  <section class="names">
    <component :is="'style'">{{ panelStyles }}</component>
    <h2>実験とチャンネルの対応</h2>
    <p>実験の期間と、呼び名がどの値を指すかを、別々に登録します。実験が変わっても、配線が同じならチャンネルの登録はそのまま使えます。</p>
    <button type="button" :disabled="busy" @click="load">更新</button>
    <p role="status" class="message">{{ message }}</p>

    <h3>実験</h3>
    <form class="line" @submit.prevent="addExperiment">
      <label>実験 ID <input v-model.trim="experiment.id" required></label>
      <label>開始（空欄は現在） <input v-model="experiment.from" type="datetime-local" step="1"></label>
      <label>終了（空欄は未定） <input v-model="experiment.until" type="datetime-local" step="1"></label>
      <label><input v-model="experiment.alone" type="checkbox"> 続いている実験を、この開始で終える</label>
      <button :disabled="busy || !experiment.id">登録</button>
    </form>
    <div class="scroll">
      <table v-if="experiments.length">
        <thead><tr><th>実験 ID</th><th>開始</th><th>終了</th><th></th></tr></thead>
        <tbody>
          <tr v-for="row in experiments" :key="keyOf(row)">
            <td>{{ row.experiment_id }}<b v-if="running(row)"> 実施中</b></td>
            <td v-if="editing?.key === keyOf(row)" colspan="3">
              <form class="line" @submit.prevent="savePeriod(row)">
                <label>開始 <input v-model="editing.from" type="datetime-local" step="1" required></label>
                <label>終了（空欄は未定） <input v-model="editing.until" type="datetime-local" step="1"></label>
                <button :disabled="busy">保存</button>
                <button type="button" :disabled="busy" @click="editing = null">取り消す</button>
              </form>
            </td>
            <template v-else>
              <td>{{ local(row.valid_from) }}</td><td>{{ local(row.valid_until) }}</td>
              <td><button type="button" :disabled="busy" :aria-label="`${row.experiment_id} の期間を変更`" @click="edit(row)">変更</button>
                <button type="button" :disabled="busy" :aria-label="`${row.experiment_id} の登録を削除`" @click="remove([row])">削除</button></td>
            </template>
          </tr>
        </tbody>
      </table>
    </div>

    <h3>チャンネル対応</h3>
    <p v-if="!data.devices.length">監視履歴に値が保存されると、機器を選べます。</p>
    <form class="line" @submit.prevent="assign">
      <label>呼び名 <input v-model.trim="channel.name" required></label>
      <label>機器
        <select v-model="channel.device" required @change="choose">
          <option value="" disabled>選択</option>
          <option v-for="id in data.devices" :key="id">{{ id }}</option>
        </select>
      </label>
      <label>項目
        <input v-model.trim="channel.item" :list="listId" :disabled="!channel.device" size="40" autocomplete="off"
               placeholder="文字を入れると候補が絞られます" required>
      </label>
      <datalist :id="listId">
        <option v-for="name in choices.groups" :key="name" :value="name">まとめて</option>
        <option v-for="name in choices.items" :key="name" :value="name"></option>
      </datalist>
      <label>開始（空欄は現在） <input v-model="channel.from" type="datetime-local" step="1"></label>
      <button :disabled="busy || !channel.name || !channel.device || !channel.item">登録</button>
    </form>
    <p>「まとめて」の項目を選ぶと、その下の値をすべて指します（例：<code>amaneq/channels/35</code> はレートとカウント）。呼び名のグラフには、開始より後の値だけが出ます。</p>
    <form v-if="picked.length" class="line" @submit.prevent="savePicked">
      <b>選んだ {{ picked.length }} 件</b>
      <label>新しい開始 <input v-model="pickedFrom" type="datetime-local" step="1" required></label>
      <button :disabled="busy">まとめて変更</button>
      <button type="button" :disabled="busy" @click="remove(pickedRows())">まとめて削除</button>
    </form>
    <div class="scroll">
      <table v-if="data.channels.length">
        <thead><tr>
          <th><input type="checkbox" aria-label="すべて選ぶ" :checked="allPicked"
                     @change="picked = $event.target.checked ? data.channels.map(keyOf) : []"></th>
          <th>呼び名</th><th>機器</th><th>項目</th><th>開始</th><th>終了</th><th></th></tr></thead>
        <tbody>
          <tr v-for="row in data.channels" :key="keyOf(row)">
            <td><input v-model="picked" type="checkbox" :value="keyOf(row)" :aria-label="`${row.logical_channel} を選ぶ`"></td>
            <td>{{ row.logical_channel }}</td><td>{{ row.device_id }}</td><td>{{ row.item }}</td>
            <td v-if="editing?.key === keyOf(row)" colspan="3">
              <form class="line" @submit.prevent="savePeriod(row)">
                <label>開始 <input v-model="editing.from" type="datetime-local" step="1" required></label>
                <label>終了（空欄は未定） <input v-model="editing.until" type="datetime-local" step="1"></label>
                <button :disabled="busy">保存</button>
                <button type="button" :disabled="busy" @click="editing = null">取り消す</button>
              </form>
            </td>
            <template v-else>
              <td>{{ local(row.valid_from) }}</td><td>{{ local(row.valid_until) }}</td>
              <td><button type="button" :disabled="busy" :aria-label="`${row.logical_channel} の期間を変更`" @click="edit(row)">変更</button>
                <button type="button" :disabled="busy" :aria-label="`${row.logical_channel} の登録を削除`" @click="remove([row])">削除</button></td>
            </template>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
