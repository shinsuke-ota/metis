// A graph block: readings over time from /api/trends, one plot for each unit. It follows the latest
// values, or shows a time chosen here, which is not saved and changes nothing for others.
import { computed, defineComponent, h, onMounted, onUnmounted, ref, watch } from 'vue';

const COLORS = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
const PREFIXES = ['p', 'n', 'µ', 'm', '', 'k', 'M', 'G'];
const LEFT = 58, RIGHT = 8, TOP = 8;
const SPANS = [[600, '10 分'], [3600, '1 時間'], [21600, '6 時間'], [86400, '24 時間'], [604800, '7 日']];
const SHORTEST = 10, LONGEST = 366 * 86400;  // seconds that can be chosen

// The factor and the unit that keep the largest number short, as engineering() does on the node.
function scaleFor(unit, largest) {
  const match = /^([pnuµμmkMG]?)(A|C|V|W|Hz)$/.exec(unit);
  if (!match || !largest) return {factor: 1, unit};
  const from = PREFIXES.indexOf(match[1].replace(/[uμ]/, 'µ'));
  const to = Math.min(PREFIXES.length - 1, Math.max(0, from + Math.floor(Math.log10(largest) / 3 + 1e-12)));
  return {factor: 1000 ** (from - to), unit: PREFIXES[to] + match[2]};
}
function ticks(low, high, count) {
  const raw = (high - low) / count;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map(n => n * power).find(n => n >= raw * 0.999);
  const found = [];
  for (let i = Math.ceil(low / step - 1e-9); i * step <= high + step * 1e-9; i++) found.push(i * step + 0);  // + 0 turns -0 into 0
  return {found, digits: Math.min(8, Math.max(0, -Math.floor(Math.log10(step) + 1e-9)))};
}
function timeTicks(start, end, count) {
  const steps = [1, 2, 5, 10, 30, 60, 120, 300, 600, 1800, 3600, 7200, 14400, 21600, 43200, 86400, 172800, 604800, 1209600, 2592000, 5184000];
  const step = steps.find(s => (end - start) / s <= count) ?? steps.at(-1);
  const zone = new Date(end * 1000).getTimezoneOffset() * 60;
  const found = [];
  for (let t = Math.ceil((start - zone) / step) * step + zone; t <= end; t += step) found.push(t);
  return found;
}
const clock = (t, span) => new Date(t * 1000).toLocaleString('ja-JP', span > 86400 ? {month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit'}
  : span > 600 ? {hour: '2-digit', minute: '2-digit'} : {hour: '2-digit', minute: '2-digit', second: '2-digit'});
// The value of a datetime-local field, in the time zone of this computer.
const field = t => new Date((t - new Date(t * 1000).getTimezoneOffset() * 60) * 1000).toISOString().slice(0, 19);
const moment = t => new Date(t * 1000).toLocaleString('ja-JP');
const number = (value, digits) => value.toLocaleString('en-US', {minimumFractionDigits: digits, maximumFractionDigits: digits});

export const Graph = defineComponent({
  props: {series: Array, span: Number, compact: Boolean},
  setup(props) {
    const root = ref(null);
    const width = ref(400);
    const data = ref(null);
    const failed = ref(false);
    const hover = ref(null);
    const following = ref(props.span);  // seconds up to now
    const chosen = ref(null);  // {start, end} in seconds, instead of that
    const form = ref(null);  // the fields for it while they are open
    const drag = ref(null);  // {index, from, to} while a time is being picked with the pointer
    let timer, observer, stopped = false, latest = 0;
    const names = computed(() => props.series.map(s => s.id).join('\n'));
    const range = computed(() => chosen.value ? `${chosen.value.start} ${chosen.value.end}` : `${following.value}`);

    async function load() {
      clearTimeout(timer);
      const request = ++latest, wanted = range.value;
      const time = chosen.value ? [['start', chosen.value.start], ['end', chosen.value.end]] : [['span', following.value]];
      try {
        const query = new URLSearchParams([...time, ...props.series.map(s => ['series', s.id])]);
        const response = await fetch(`/api/trends?${query}`, {signal: AbortSignal.timeout(30000)});
        if (!response.ok) throw new Error(response.status);
        const body = await response.json();
        if (request !== latest) return;
        data.value = {...body, range: wanted};
        failed.value = false;
      } catch (error) {
        if (request !== latest) return;
        failed.value = true;
        if (data.value?.range !== wanted) data.value = null;  // not under the name of another time
        console.error('Trends unavailable', error);
      }
      // While older values are still being read, the next request goes on with them.
      if (stopped) return;
      // A time that is over does not change; one that ends about now still gets its last values.
      if (chosen.value && !failed.value && chosen.value.end < Date.now() / 1000 - 90) return;
      timer = setTimeout(load, chosen.value ? 30000 : data.value?.complete === false && !failed.value ? 500 : Math.min(30000, Math.max(2000, following.value * 1000 / 360)));
    }
    watch(names, () => { data.value = null; load(); });
    watch(range, load);  // the lines so far stay until the new ones are there
    watch(() => props.span, span => { following.value = span; });

    function choose(start, end) {
      const span = Math.min(LONGEST, Math.max(SHORTEST, end - start));
      const last = Math.min((start + end + span) / 2, Date.now() / 1000);  // nothing to see in the future
      chosen.value = {start: Math.round(last - span), end: Math.round(last)};
      hover.value = null;
      if (form.value) openForm();
    }
    function follow(span) {
      following.value = span;
      chosen.value = form.value = hover.value = null;
    }
    // What is shown now, also while it follows the latest values.
    const shown = () => chosen.value ?? {start: Date.now() / 1000 - following.value, end: Date.now() / 1000};
    function openForm() {
      const {start, end} = shown();
      form.value = {start: field(start), end: field(end), error: ''};
    }
    function submit(event) {
      event.preventDefault();
      const start = new Date(form.value.start) / 1000;
      const end = form.value.end ? new Date(form.value.end) / 1000 : Date.now() / 1000;
      const error = !Number.isFinite(start) || !Number.isFinite(end) ? '開始の日時を入れてください'
        : start >= Date.now() / 1000 ? '開始が未来の日時です'
          : end - start < SHORTEST ? `終了は開始より ${SHORTEST} 秒以上あとにしてください`
            : end - start > LONGEST ? '期間は 366 日までです' : '';
      if (error) form.value = {...form.value, error};
      else choose(start, end);
    }
    const button = (text, onClick, attrs = {}) => h('button', {type: 'button', onClick, ...attrs}, text);
    function controls() {
      const shift = part => { const {start, end} = shown(), by = (end - start) * part; choose(start + by, end + by); };
      return h('div', {class: 'controls'}, [
        h('select', {'aria-label': '期間', value: chosen.value ? '' : following.value,
          onChange: event => { if (event.target.value) follow(Number(event.target.value)); }}, [
          chosen.value ? h('option', {value: ''}, '選んだ期間') : null,
          ...SPANS.map(([span, label]) => h('option', {value: span}, `最新の ${label}`))]),
        button('◀', () => shift(-0.5), {'aria-label': '前へ', title: '前へ'}),
        button('▶', () => shift(0.5), {'aria-label': '次へ', title: '次へ', disabled: !chosen.value}),
        button('広げる', () => { const {start, end} = shown(), half = (end - start) / 2; choose(start - half, end + half); }),
        button('日時を指定', () => { if (form.value) form.value = null; else openForm(); }, {'aria-expanded': !!form.value}),
        chosen.value ? button('最新に戻す', () => follow(props.span)) : null,
        chosen.value ? h('span', {class: 'sub'}, `${moment(chosen.value.start)} 〜 ${moment(chosen.value.end)}`)
          : h('span', {class: 'sub'}, 'グラフを横になぞると、その部分を拡大します'),
        form.value ? h('form', {onSubmit: submit}, [
          ...[['start', '開始'], ['end', '終了']].map(([name, label]) => h('label', [label, ' ', h('input', {
            type: 'datetime-local', step: 1, value: form.value[name],
            onInput: event => { form.value = {...form.value, [name]: event.target.value, error: ''}; }})])),
          h('button', {class: 'primary'}, '表示'),
          form.value.error ? h('span', {role: 'alert'}, form.value.error) : null]) : null]);
    }
    onMounted(() => {
      load();
      observer = new ResizeObserver(([entry]) => { width.value = Math.max(120, entry.contentRect.width); });
      observer.observe(root.value);
    });
    onUnmounted(() => { stopped = true; clearTimeout(timer); observer?.disconnect(); });

    function plot(list, unit, index) {
      const height = props.compact ? 64 : 190;
      const bottom = props.compact ? 6 : 24;
      const span = data.value.span, end = data.value.now, start = end - span;
      const lines = list.map((series, i) => ({...series, color: COLORS[i], points: data.value.series[series.id] ?? []}));
      const all = lines.flatMap(line => line.points).filter(Boolean);
      if (!all.length) {
        return h('p', {class: 'sub', key: index}, `${props.compact ? '' : `${list.map(s => s.label).join('、')}：`}${data.value.complete ? data.value.range.includes(' ') ? 'この期間の記録はありません' : '記録はまだありません' : '記録を読み込んでいます'}`);
      }
      let low = Math.min(...all.map(p => p[2])), high = Math.max(...all.map(p => p[3]));
      const scale = scaleFor(unit, Math.max(Math.abs(low), Math.abs(high)));
      low *= scale.factor;
      high *= scale.factor;
      if (high - low < 1e-6 * Math.abs(high)) low = high = (low + high) / 2;  // only rounding noise
      if (low >= 0 && low < high / 2) low = 0;  // small steps of a steady value stay visible, others start at 0
      const room = (high - low) * 0.06 || Math.abs(high) * 0.05 || 1;
      if (low !== 0) low -= room;
      high += room;
      const x = t => LEFT + (t - start) / span * (width.value - LEFT - RIGHT);
      const y = v => TOP + (high - v * scale.factor) / (high - low) * (height - TOP - bottom);
      const axis = ticks(low, high, props.compact ? 2 : 5);
      const path = points => {
        let pen = 'M', result = '';
        for (const point of points) {
          if (!point) { pen = 'M'; continue; }
          result += `${pen}${x(point[0]).toFixed(1)} ${y(point[1]).toFixed(1)}`;
          pen = 'L';
        }
        return result;
      };
      // Times without values, wide enough to be seen: a few seconds are less than a pixel of a long span.
      const gaps = new Map(props.compact ? [] : lines.flatMap(line => line.points.flatMap((p, i) => {
        const before = line.points[i - 1], after = line.points[i + 1];
        if (p || !before || !after) return [];
        const from = x(before[0]), size = Math.max(3, x(after[0]) - from);
        return [[`${Math.round(from)} ${Math.round(size)}`, [from, size]]];
      })));
      const single = points => points.filter((p, i) => p && !points[i - 1] && !points[i + 1]);
      const at = hover.value?.index === index ? hover.value.time : null;
      const near = at === null ? [] : lines.map(line => {
        const next = line.points.findIndex(p => p && p[0] >= at), before = line.points[next < 0 ? line.points.length - 1 : next - 1];
        if (next > 0 && !before && line.points[next][0] > at) return {...line, point: null};  // within a gap
        const point = [before, line.points[next]].reduce((best, p) => p && (!best || Math.abs(p[0] - at) < Math.abs(best[0] - at)) ? p : best, null);
        return {...line, point: point && Math.abs(point[0] - at) <= span / 50 ? point : null};
      });
      const digits = axis.digits + 1;
      const move = event => {
        const box = event.currentTarget.getBoundingClientRect();
        const t = start + (event.clientX - box.left - LEFT) / (width.value - LEFT - RIGHT) * span;
        hover.value = t >= start && t <= end ? {index, time: t} : null;
        if (drag.value) drag.value = {...drag.value, to: Math.min(end, Math.max(start, t))};
        return t;
      };
      const press = event => {
        // While the page is being edited, dragging moves the card.
        if (props.compact || event.button || event.currentTarget.closest('[draggable=true]')) return;
        const t = move(event);
        if (t < start || t > end) return;
        event.preventDefault();
        event.currentTarget.setPointerCapture(event.pointerId);
        drag.value = {index, from: t, to: t};
      };
      const release = () => {
        const picked = drag.value;
        drag.value = null;
        if (picked && Math.abs(x(picked.to) - x(picked.from)) > 6) choose(Math.min(picked.from, picked.to), Math.max(picked.from, picked.to));
      };
      const marked = drag.value?.index === index ? [x(drag.value.from), x(drag.value.to)].sort((a, b) => a - b) : null;
      const tipLeft = at === null ? 0 : x(at);
      return h('figure', {key: index}, [
        props.compact ? null : h('figcaption', [h('span', {class: 'unit'}, scale.unit),
          ...lines.map(line => h('span', {class: 'key'}, [h('i', {style: {background: line.color}}), line.label])),
          gaps.size ? h('span', {class: 'key'}, [h('i', {class: 'gap'}), '値が途切れた時間']) : null]),
        h('svg', {width: width.value, height, role: 'img', 'aria-label': `${list.map(s => s.label).join('、')} の時間変化`,
          onPointermove: move, onPointerleave: () => { hover.value = null; },
          onPointerdown: press, onPointerup: release, onPointercancel: () => { drag.value = null; }}, [
          marked ? h('rect', {class: 'marked', x: marked[0], y: TOP, width: marked[1] - marked[0], height: height - TOP - bottom}) : null,
          ...[...gaps.values()].map(([from, size]) => h('rect', {class: 'gap', x: from, y: TOP, width: size, height: height - TOP - bottom})),
          ...axis.found.map(v => h('g', [
            h('line', {class: 'grid', x1: LEFT, x2: width.value - RIGHT, y1: y(v / scale.factor), y2: y(v / scale.factor)}),
            h('text', {x: LEFT - 6, y: y(v / scale.factor) + 4, 'text-anchor': 'end'}, number(v, axis.digits))])),
          ...(props.compact ? [] : timeTicks(start, end, Math.max(2, Math.floor(width.value / 110))).map(t =>
            h('text', {x: Math.min(width.value - 24, Math.max(LEFT, x(t))), y: height - 6, 'text-anchor': 'middle'}, clock(t, span)))),
          ...lines.map(line => h('g', {stroke: line.color, fill: 'none', 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round'}, [
            h('path', {d: path(line.points)}),
            ...single(line.points).map(p => h('circle', {cx: x(p[0]), cy: y(p[1]), r: 1.5, fill: line.color, stroke: 'none'}))])),
          at === null ? null : h('line', {class: 'cursor', x1: x(at), x2: x(at), y1: TOP, y2: height - bottom}),
          ...near.filter(line => line.point).map(line => h('circle', {cx: x(line.point[0]), cy: y(line.point[1]), r: 4, fill: line.color, stroke: '#fff', 'stroke-width': 2})),
        ]),
        at === null ? null : h('div', {class: 'tip', style: tipLeft > width.value / 2 ? {right: `${width.value - tipLeft + 10}px`} : {left: `${tipLeft + 10}px`}}, [
          h('b', new Date(at * 1000).toLocaleString('ja-JP')),
          ...near.map(line => h('div', [h('i', {style: {background: line.color}}), props.compact ? null : `${line.label} `,
            line.point ? `${number(line.point[1] * scale.factor, digits)} ${scale.unit}` : '値なし']))]),
      ]);
    }

    return () => {
      const plots = [];
      for (const unit of new Set(props.series.map(s => s.unit))) {
        const list = props.series.filter(s => s.unit === unit);
        for (let i = 0; i < list.length; i += COLORS.length) plots.push([list.slice(i, i + COLORS.length), unit]);
      }
      return h('div', {class: ['graph', {compact: props.compact}], ref: root}, [
        props.compact ? null : controls(),
        data.value && data.value.range !== range.value ? h('p', {class: 'sub', role: 'status'}, '選んだ期間を読み込んでいます') : null,
        failed.value ? h('p', {class: 'sub'}, 'グラフの値を読み込めません') : null,
        data.value?.complete === false && !props.compact ? h('p', {class: 'sub'}, '監視履歴から過去の値を読み込んでいます') : null,
        ...(data.value ? plots.map(([list, unit], index) => plot(list, unit, index)) : [])]);
    };
  },
});
