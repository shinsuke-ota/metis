// Draws /api/summary. Knows block types (facts, table, tiles, graph, text) but no device types:
// what a card says is decided in devices/<name>/summary.py. Arranging pages is in summary-edit.js.
import { createApp, h, onUnmounted, ref } from 'vue';
import { createEditor } from './summary-edit.js';
import { Graph } from './summary-graph.js';

const NAMES = {critical: '異常', warning: '注意', unknown: '不明', healthy: '正常', undefined: '状態なし'};
const ICONS = {
  healthy: () => [h('circle', {cx: 8, cy: 8, r: 6, fill: '#0aac23'})],
  warning: () => [h('path', {d: 'M8 1.5 15 14.5H1z', fill: '#fbb315'}),
    h('path', {d: 'M8 6v4M8 11.6v1.4', stroke: '#172d3a', 'stroke-width': 1.6})],
  critical: () => [h('rect', {x: 1.5, y: 1.5, width: 13, height: 13, rx: 2, fill: '#dc3c3d'}),
    h('path', {d: 'M5 5l6 6M11 5l-6 6', stroke: '#fff', 'stroke-width': 1.8})],
  ramping: () => [h('path', {d: 'M2 13 13 2M6 2h7v7', fill: 'none', stroke: '#a15418', 'stroke-width': 2.2})],
  off: () => [h('circle', {cx: 8, cy: 8, r: 5.2, fill: 'none', stroke: '#5d6b75', 'stroke-width': 2})],
  unknown: () => [h('circle', {cx: 8, cy: 8, r: 5.6, fill: 'none', stroke: '#5d6b75', 'stroke-width': 2, 'stroke-dasharray': '3 2.2'})],
};
const icon = (state, size = 16) => h('svg', {width: size, height: size, viewBox: '0 0 16 16', 'aria-hidden': 'true'},
  (ICONS[state] ?? ICONS.off)());
const stateMark = (state, text) => h('span', {class: 'state'}, [icon(state), text ?? NAMES[state] ?? state]);
const deviceUrl = id => `/?device=${encodeURIComponent(id)}`;

function clock(seconds) {
  const s = Math.max(0, Math.floor(seconds));
  return [Math.floor(s / 3600), Math.floor(s % 3600 / 60), s % 60].map(n => String(n).padStart(2, '0')).join(':');
}
function ago(seconds, exact) {
  const s = Math.max(0, seconds);
  const [n, unit] = s < 60 ? [s, '秒'] : s < 3600 ? [s / 60, '分'] : s < 86400 ? [s / 3600, '時間'] : [s / 86400, '日'];
  return `${Math.floor(n)} ${unit}${exact ? '前' : '以上前'}から`;
}

function cell(value) {
  if (Array.isArray(value)) return value.map(cell);
  if (value?.badge) return h('span', {class: 'badge', 'data-state': value.badge}, value.text);
  if (value?.state) return stateMark(value.state, value.text);
  return value;
}
const drawGraph = (block, compact = false) => h(Graph, {series: block.series, span: block.span, limits: block.limits, compact});
const blocks = {
  graph: block => drawGraph(block),
  text: block => h('p', {class: 'sub'}, block.text),
  facts: (block, now) => h('div', {class: 'facts'}, block.items.map(item => h('dl', {'data-size': item.size}, [
    h('dt', item.label),
    h('dd', item.since ? clock(now - item.since) : item.until ? clock(item.until - now) : cell(item.value)),
  ]))),
  table: block => h('div', {class: 'scroll'}, h('table', [
    h('thead', h('tr', block.columns.map(c => h('th', {scope: 'col', class: {right: c.right}}, c.label)))),
    h('tbody', block.rows.map(row => h('tr', {class: {stale: row.stale}}, row.cells.map((value, i) =>
      h(i ? 'td' : 'th', {scope: i ? undefined : 'row', class: {right: block.columns[i]?.right}},
        !i && row.device_id ? h('a', {href: deviceUrl(row.device_id), title: row.device_id}, value) : cell(value)))))),
  ])),
  tiles: block => h('div', {class: 'tiles'}, block.items.map(tile =>
    h('div', {class: ['tile', {stale: tile.stale}], 'data-state': tile.status?.state}, [
      h('div', [h('b', tile.title), tile.status ? cell(tile.status) : null]),
      h('span', {class: 'value'}, [tile.value, ' ', h('small', tile.unit)]),
      h('div', {class: 'sub'}, tile.notes.map(note => h('span', note))),
      tile.graph ? drawGraph(tile.graph, true) : null,
    ]))),
};
const drawCard = (card, now, attrs = {}) => h('section', {class: 'card', 'data-width': card.width, ...attrs}, [
  h('header', [h('h2', card.title), card.blocks.some(b => b.rows?.some(r => r.device_id)) || !card.device_id
    ? h('span', {class: 'sub'}, card.subtitle)
    : h('a', {class: 'sub', href: deviceUrl(card.device_id)}, card.subtitle), card.state ? stateMark(card.state) : null]),
  ...card.blocks.map(block => blocks[block.type]?.(block, now)),
]);

function overview(data, now) {
  const shown = ['critical', 'warning', 'unknown', 'healthy', ...(data.counts.undefined ? ['undefined'] : [])];
  return h('section', {class: 'overview'}, [
    h('div', {class: 'counts'}, [
      h('h2', ['機器の状態 ', h('span', {class: 'sub'}, `全 ${data.total} 台`)]),
      h('ul', shown.map(state => h('li', [icon(state, 22), NAMES[state], h('b', data.counts[state])]))),
    ]),
    h('div', {class: 'problems'}, [
      h('h2', '確認が必要なもの'),
      data.problems.length ? h('ul', data.problems.map(p => h('li', [
        stateMark(p.state), h('span', {class: 'source'}, p.source), h('span', {class: 'text'}, p.text),
        h('span', {class: 'sub'}, ago(now - p.since, p.exact)),
        p.device_id ? h('a', {href: deviceUrl(p.device_id)}, '機器の画面を開く') : null,
      ]))) : h('p', {class: 'none'}, data.total ? 'ありません' : 'デバイスの接続を待っています…'),
    ]),
  ]);
}

const pageUrl = id => `/summary/${encodeURIComponent(id)}`;

createApp({
  setup() {
    const pageId = ref(decodeURIComponent(location.pathname.split('/')[2] ?? ''));
    const data = ref(null);
    const missing = ref(false);
    const received = ref(Date.now());
    const tick = ref(Date.now());
    let timer;
    let latest = 0;
    let stopped = false;
    async function refresh() {
      clearTimeout(timer);
      const request = ++latest;
      const draft = editor.preview();
      try {
        const response = await fetch(draft ? '/api/summary/preview' : `/api/summary?page=${encodeURIComponent(pageId.value)}`, {
          signal: AbortSignal.timeout(5000),
          ...(draft && {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(draft)}),
        });
        if (request !== latest) return;  // the draft changed meanwhile: a newer request is under way
        missing.value = !draft && response.status === 404;
        if (missing.value) received.value = Date.now();
        else {
          if (!response.ok) throw new Error(response.status);
          const body = await response.json();
          if (request !== latest) return;
          data.value = draft ? {...data.value, ...body} : body;
          received.value = Date.now();
          if (!draft) document.title = `${body.page.name} - Metis サマリー`;
        }
      } catch (error) {
        if (request !== latest) return;
        console.error('Summary unavailable', error);
      }
      tick.value = Date.now();
      if (!stopped) timer = setTimeout(refresh, 1000);
    }
    const editor = createEditor({data, refresh, saved(id) {
      pageId.value = id;
      history.replaceState(null, '', pageUrl(id));
    }});
    refresh();
    onUnmounted(() => { stopped = true; clearTimeout(timer); });
    return () => {
      const offline = tick.value - received.value > 4000;
      // Ages use the node's clock, which may differ from this computer's.
      const now = data.value?.now;
      const editing = editor.active.value;
      const cards = data.value?.cards.map(card => drawCard(card, now, editing ? editor.cardAttrs(card) : {}));
      const main = data.value && !missing.value ? h('main', {'data-offline': offline}, [overview(data.value, now),
        cards.length ? h('div', {class: 'cards'}, cards)
          : h('p', editing ? '右の「カードを追加」から、載せるものを選んでください。' : 'このページにはまだカードがありません。')]) : null;
      return [
        h('header', {class: 'top'}, [h('h1', 'Metis サマリー'),
          editing ? h('span', '編集中') : [
            data.value ? h('nav', {'aria-label': 'サマリーのページ'}, data.value.pages.map(page => h('a', {
              href: pageUrl(page.id), 'aria-current': !missing.value && page.id === data.value.page.id ? 'page' : undefined,
            }, page.name))) : null,
            h('a', {href: '/'}, '機器の画面')],
          h('time', new Date(tick.value).toLocaleTimeString('ja-JP')),
          data.value && !missing.value ? editor.buttons() : null]),
        offline ? h('p', {class: 'offline', role: 'alert'},
          `METIS と通信できません。下の値は ${new Date(received.value).toLocaleTimeString('ja-JP')} のものです`) : null,
        editor.message.value ? h('p', {class: 'notice', role: 'alert'}, editor.message.value) : null,
        missing.value ? h('main', h('p', ['このページはありません。', h('a', {href: '/summary'}, '最初のページを開く')])) : null,
        // Nothing may change while a save is under way: it would be lost when the draft is dropped.
        editing ? h('div', {class: 'editing', inert: editor.busy.value}, [main, editor.panel()]) : main,
      ];
    };
  },
}).mount('#app');
