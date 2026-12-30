// Arranging the summary pages: a draft of /api/summary/layout edited beside its live preview.
// The choices of each card (channels, columns, ...) come from the server, so no device types here.
import { h, ref } from 'vue';

const WIDTHS = [[1, '標準'], [2, '2 倍'], [3, '全幅']];
const copy = value => JSON.parse(JSON.stringify(value));

async function failure(response) {
  const detail = (await response.json().catch(() => null))?.detail;
  const text = Array.isArray(detail) ? detail[0]?.msg?.replace(/^Value error, /, '') : detail;
  return text || `HTTP ${response.status}`;
}

export function createEditor({data, refresh, saved}) {
  const active = ref(false);
  const message = ref('');
  const busy = ref(false);
  const draft = ref(null);
  const pageIndex = ref(0);
  const selected = ref(null);
  const over = ref(null);
  const readings = ref([]);  // what a graph can show, by device
  const picking = ref('');  // the device whose readings are offered
  let original = '';
  let dragged = null;

  const page = () => draft.value.pages[pageIndex.value];
  const layout = () => page().cards ?? data.value.layout ?? [];
  const dirty = () => active.value && JSON.stringify(draft.value) !== original;
  window.addEventListener('beforeunload', event => { if (dirty()) event.preventDefault(); });

  function changed() { message.value = ''; refresh(); }
  function editCards(change) {
    // An automatic page becomes an arranged one with the cards it shows now.
    page().cards ??= copy(data.value.layout ?? []);
    change(page().cards);
    changed();
  }
  const editCard = change => editCards(cards => change(cards[selected.value]));
  function move(from, to) {
    if (from === to || to < 0 || to >= layout().length) return;
    editCards(cards => cards.splice(to, 0, ...cards.splice(from, 1)));
    selected.value = to;
  }
  function openPage(index) {
    pageIndex.value = index;
    selected.value = null;
    data.value = {...data.value, cards: [], layout: null, fields: []};
    refresh();
  }

  async function start() {
    message.value = '';
    busy.value = true;
    try {
      const response = await fetch('/api/summary/layout');
      if (!response.ok) throw new Error(await failure(response));
      draft.value = await response.json();
      original = JSON.stringify(draft.value);
      readings.value = await fetch('/api/readings?channels=true').then(r => r.ok ? r.json() : []);
      active.value = true;
      openPage(Math.max(0, draft.value.pages.findIndex(item => item.id === data.value.page.id)));
    } catch (error) { message.value = `編集を始められません：${error.message}`; }
    finally { busy.value = false; }
  }
  function leave() {
    active.value = false;
    draft.value = null;
    message.value = '';
    refresh();
  }
  function cancel() {
    if (!dirty() || confirm('保存していない変更を捨てますか？')) leave();
  }
  async function save() {
    busy.value = true;
    try {
      const operator = localStorage.getItem('metis-operator');
      const response = await fetch('/api/summary/layout', {method: 'PUT', body: JSON.stringify(draft.value),
        headers: {'Content-Type': 'application/json', ...(operator && {'X-Metis-Operator': encodeURIComponent(operator)})}});
      if (!response.ok) throw new Error(await failure(response));
      saved(page().id);
      leave();
    } catch (error) { message.value = `保存できません：${error.message}`; }
    finally { busy.value = false; }
  }

  function addPage() {
    let number = draft.value.pages.length + 1;
    while (draft.value.pages.some(item => item.id === `page-${number}`)) number += 1;
    draft.value.pages.push({id: `page-${number}`, name: `ページ ${number}`, cards: []});
    openPage(draft.value.pages.length - 1);
  }
  function removePage() {
    if (!confirm(`ページ「${page().name}」を削除しますか？（保存するまでは取り消せます）`)) return;
    draft.value.pages.splice(pageIndex.value, 1);
    openPage(Math.max(0, pageIndex.value - 1));
  }

  const button = (text, onClick, attrs = {}) => h('button', {type: 'button', onClick, ...attrs}, text);
  const input = (label, value, onInput, attrs = {}) => h('label', {class: 'field'}, [h('span', label),
    h('input', {value, onInput: event => onInput(event.target.value), ...attrs})]);
  const tick = (label, checked, onChange, type = 'checkbox', attrs = {}) => h('label', [
    h('input', {type, checked, onChange: event => onChange(event.target.checked), ...attrs}), label]);

  const deviceName = id => id === 'channel' ? 'チャンネル対応の呼び名' : id;
  function seriesField(item, picked) {
    const names = new Map(readings.value.flatMap(device => device.readings.map(reading =>
      [`${device.device_id}/${reading.key}`, device.device_id === 'channel' ? reading.label : `${device.device_id} ${reading.label}`])));
    const device = readings.value.find(other => other.device_id === picking.value) ?? readings.value[0];
    const set = value => editCard(target => { target.options[item.key] = value; });
    return h('fieldset', [h('legend', `${item.label}（${picked.length} 個、24 個まで）`),
      ...picked.map(id => h('div', {class: 'picked', key: id}, [h('span', names.get(id) ?? id),
        button('外す', () => set(picked.filter(other => other !== id)), {'aria-label': `${names.get(id) ?? id} を外す`})])),
      readings.value.length ? h('select', {'aria-label': '機器', value: device.device_id, onChange: event => { picking.value = event.target.value; }},
        readings.value.map(other => h('option', {value: other.device_id}, deviceName(other.device_id)))) : h('p', {class: 'sub'}, 'グラフにできる値がありません'),
      device ? h('select', {'aria-label': '値を追加', value: '', disabled: picked.length >= 24, onChange: event => {
        const key = event.target.value;
        event.target.value = '';
        if (key) set([...picked, `${device.device_id}/${key}`]);
      }}, [h('option', {value: ''}, '値を選んで追加'), ...device.readings.filter(r => !picked.includes(`${device.device_id}/${r.key}`))
        .map(r => h('option', {value: r.key}, `${r.label}${r.unit ? `（${r.unit}）` : ''}`))]) : null,
      h('p', {class: 'sub'}, '監視履歴を保存しているノードでは、過去の値もすぐに出ます。保存していないノードでは、カードを保存したときから記録します。')]);
  }

  function field(item, card) {
    const value = card.options[item.key];
    if (item.type === 'series') return seriesField(item, value ?? []);
    if (item.type === 'select') {
      return h('label', {class: 'field'}, [h('span', item.label), h('select', {value: value ?? item.choices[0].value,
        onChange: event => editCard(target => { target.options[item.key] = item.choices[event.target.selectedIndex].value; })},
      item.choices.map(choice => h('option', {value: choice.value}, choice.label)))]);
    }
    if (item.type === 'number') {
      return input(item.label, value ?? '', text => editCard(target => {
        const number = Math.min(item.max, Math.max(0, parseInt(text, 10)));
        if (Number.isNaN(number)) delete target.options[item.key];
        else target.options[item.key] = number;
      }), {type: 'number', min: 0, max: item.max, placeholder: item.placeholder});
    }
    if (item.type === 'limits') {
      const ends = ['min', 'max'].map(end => `${end}:${item.key}`);
      const [low, high] = ends.map(key => card.options[key] ?? '');
      return h('fieldset', [h('legend', item.label), h('div', {class: 'row ends'}, ends.map((key, i) =>
        input(['最小', '最大'][i], card.options[key] ?? '', text => editCard(target => {
          if (text === '') delete target.options[key];
          else target.options[key] = text;
        }), {type: 'number', step: 'any', placeholder: '自動'}))),
      low !== '' && high !== '' && Number(low) >= Number(high)
        ? h('p', {role: 'alert'}, '最大は最小より大きくしてください。このままでは自動になります。') : null]);
    }
    const hidden = value ?? [];  // the unticked ones are stored, so that new ones appear by themselves
    return item.choices.length ? h('fieldset', [h('legend', item.label), h('div', {class: 'choices'},
      item.choices.map(choice => tick(choice.label, !hidden.includes(choice.value), on => editCard(target => {
        const rest = hidden.filter(other => other !== choice.value);
        target.options[item.key] = on ? rest : [...rest, choice.value];
      }))))]) : null;
  }

  function devices(card) {
    const source = data.value.sources?.find(item => item.source === card.source);
    const known = [...new Set([...(source?.devices ?? []), ...(card.devices ?? [])])];
    if (!known.length) return null;
    return h('fieldset', [h('legend', '載せる機器'), h('div', {class: 'choices'}, [
      tick('この種類の全機器（増えた機器も載せる）', card.devices === null,
        on => editCard(target => { target.devices = on ? null : known; })),
      ...(card.devices === null ? [] : known.map(id => tick(id, card.devices.includes(id), on => editCard(target => {
        target.devices = known.filter(other => (other === id ? on : card.devices.includes(other)));
      })))),
    ])]);
  }

  function cardPanel() {
    const card = layout()[selected.value];
    if (!card) return [h('p', {class: 'sub'}, 'カードを選ぶと、ここで設定できます。ドラッグで並べ替えられます。')];
    const drawn = data.value.cards.find(item => item.index === selected.value);
    const source = data.value.sources?.find(item => item.source === card.source);
    return [
      h('h2', 'カードの設定'),
      input('表示名', card.title, text => editCard(target => { target.title = text; }),
        {maxlength: 60, placeholder: source?.title ?? card.source}),
      h('fieldset', [h('legend', '幅'), h('div', {class: 'row'}, WIDTHS.map(([width, label]) =>
        button(label, () => editCard(target => { target.width = width; }), {'aria-pressed': (drawn?.width ?? 1) === width})))]),
      h('div', {class: 'row'}, [
        button('← 前へ', () => move(selected.value, selected.value - 1), {disabled: selected.value === 0}),
        button('後ろへ →', () => move(selected.value, selected.value + 1), {disabled: selected.value === layout().length - 1})]),
      devices(card),
      ...(data.value.fields?.[selected.value] ?? []).map(item => field(item, card)),
      button('このカードを外す', () => {
        editCards(cards => cards.splice(selected.value, 1));
        selected.value = null;
      }, {class: 'danger'}),
    ];
  }

  function panel() {
    return h('aside', {class: 'panel', 'aria-label': '編集'}, [
      h('h2', 'ページ'),
      h('div', {class: 'row'}, [...draft.value.pages.map((item, index) =>
        button(item.name || '（名前なし）', () => openPage(index), {'aria-pressed': index === pageIndex.value})),
      button('＋ 追加', addPage)]),
      input('ページ名', page().name, text => { page().name = text; message.value = ''; }, {maxlength: 40}),
      input('URL（/summary/ の後ろ）', page().id, text => { page().id = text.trim(); message.value = ''; },
        {maxlength: 40, autocapitalize: 'none', spellcheck: false}),
      h('div', {class: 'row'}, [
        page().cards ? button('自動の並びに戻す', () => { page().cards = null; selected.value = null; changed(); }) : null,
        draft.value.pages.length > 1 ? button('ページを削除', removePage, {class: 'danger'}) : null]),
      h('p', {class: 'sub'}, page().cards ? '並びを決めたページです。' : '自動の並びです。機器の種類が増えるとカードも増えます。カードを変えると、並びが固定されます。'),
      h('label', {class: 'field'}, [h('span', 'カードを追加'), h('select', {value: '', onChange: event => {
        const source = event.target.value;
        event.target.value = '';
        if (!source) return;
        editCards(cards => cards.push({source, devices: null, title: '', width: null, options: {}}));
        selected.value = layout().length - 1;
      }}, [h('option', {value: ''}, '種類を選ぶ'), ...(data.value.sources ?? []).map(item =>
        h('option', {value: item.source}, item.title))])]),
      h('hr'),
      ...cardPanel(),
    ]);
  }

  return {
    active, busy, message, panel,
    preview: () => active.value ? {cards: page().cards} : null,
    buttons: () => active.value
      ? [button('取り消す', cancel, {disabled: busy.value}), button('保存する', save, {class: 'primary', disabled: busy.value})]
      : button('編集', start, {disabled: busy.value}),
    cardAttrs: ({index}) => ({
      class: ['card', {over: over.value === index}], draggable: true, tabindex: 0,
      'data-selected': index === selected.value, 'aria-current': index === selected.value || undefined,
      onClickCapture: event => { event.preventDefault(); selected.value = index; },
      onKeydown: event => {
        if (event.target === event.currentTarget && [' ', 'Enter'].includes(event.key)) {
          event.preventDefault();
          selected.value = index;
        }
      },
      onDragstart: event => { dragged = index; event.dataTransfer.setData('text/plain', String(index)); },
      onDragover: event => { if (dragged !== null) { event.preventDefault(); over.value = index; } },
      onDrop: event => { event.preventDefault(); if (dragged !== null) move(dragged, index); },
      onDragend: () => { dragged = null; over.value = null; },
    }),
  };
}
