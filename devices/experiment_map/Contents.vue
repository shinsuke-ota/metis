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
    ...(starts.value && { valid_from: new Date(starts.value).toISOString() }),
  });
  if (!saved) return;
  data.value = saved;
  message.value = '対応を登録しました。';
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
      <label>開始日時（現地時刻、空欄可） <input v-model="starts" type="datetime-local"></label>
      <button :disabled="busy || !device || !item">登録</button>
    </form>
    <p>「まとめて」の項目を選ぶと、その下の値をすべて指します（例：<code>amaneq/channels/35</code> はレートとカウント）。</p>
    <p>開始を空欄にすると、初めての呼び名は記録の最初から、別の項目への付け替えは今からになります。同じ項目をもう一度登録すると、開始を早められます。</p>
    <p v-if="message" role="status">{{ message }}</p>
    <div style="overflow-x:auto">
      <table v-if="data.assignments.length">
        <thead><tr><th>実験</th><th>論理チャンネル</th><th>機器</th><th>項目</th><th>開始</th><th>終了</th></tr></thead>
        <tbody>
          <tr v-for="row in data.assignments" :key="JSON.stringify([row.experiment_id,row.logical_channel,row.valid_from])">
            <td>{{ row.experiment_id }}</td><td>{{ row.logical_channel }}</td>
            <td>{{ row.device_id }}</td><td>{{ row.item }}</td>
            <td>{{ local(row.valid_from) }}</td><td>{{ local(row.valid_until) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
