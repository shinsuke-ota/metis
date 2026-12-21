<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';

const props = defineProps({ client: { type: Object, required: true } });
const data = ref({boards: [], results: {}});
const selected = ref([]);
const pending = ref(false);
const error = ref('');
let stop;
const targets = computed(() => data.value.boards.filter(board =>
  data.value.connected && board.ready && selected.value.includes(board.id)
  && !['sending', 'queued', 'running'].includes(data.value.results[board.id]?.state)));
const labels = {sending: '送信中', queued: '受付済み', running: '初期化中',
  succeeded: '完了', failed: '失敗', unconfirmed: '未確認'};

async function initialize() {
  const devices = targets.value.map(board => board.id);
  if (!devices.length || pending.value ||
      !window.confirm(`次の Str-HRTDC をリセットして初期化しますか？\n${devices.join('\n')}`)) return;
  pending.value = true;
  error.value = '';
  try {
    await props.client.request('initialize', {devices});
    selected.value = [];
  } catch (cause) {
    error.value = cause.message;
  } finally {
    pending.value = false;
  }
}
onMounted(() => {
  stop = props.client.subscribe('initialization', value => {
    data.value = value.connected ? value : {...data.value, connected: false};
  });
});
onUnmounted(() => stop?.());
</script>

<template>
  <section>
    <h2>AMANEQ 全体初期化</h2>
    <p v-if="!data.connected">接続待ち</p>
    <p v-else-if="!data.boards.length">AMANEQ 未登録</p>
    <ul v-else>
      <li v-for="board in data.boards" :key="board.id">
        <label>
          <input v-model="selected" type="checkbox" :value="board.id"
                 :disabled="pending || !data.connected || !board.ready ||
                   ['sending', 'queued', 'running'].includes(data.results[board.id]?.state)">
          {{ board.id }} <small v-if="board.host">{{ board.host }}</small>
        </label>
        <span v-if="!data.connected || !board.connected"> · 切断</span>
        <span v-else-if="data.results[board.id]" role="status">
          · {{ labels[data.results[board.id].state] }} {{ data.results[board.id].error }}
          <small v-for="(result, slot) in data.results[board.id].slots" :key="slot">
            · {{ slot }} DDR {{ result.ddr ? 'OK' : '失敗' }} / LUT {{ result.lut ? 'OK' : '失敗' }}
          </small>
        </span>
        <span v-else-if="!board.ready"> · 対象外</span>
      </li>
    </ul>
    <button type="button" :disabled="pending || !targets.length" @click="initialize">
      {{ targets.length ? `${targets.length}台を初期化` : '初期化' }}
    </button>
    <p v-if="error" role="alert">{{ error }}</p>
  </section>
</template>
