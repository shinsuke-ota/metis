// A graph block: readings over time from /api/trends, one plot for each unit.
import { computed, defineComponent, h, onMounted, onUnmounted, ref, watch } from 'vue';

const COLORS = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
const PREFIXES = ['p', 'n', 'µ', 'm', '', 'k', 'M', 'G'];
const LEFT = 58, RIGHT = 8, TOP = 8;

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
  const steps = [10, 30, 60, 120, 300, 600, 1800, 3600, 7200, 14400, 21600, 43200, 86400, 172800];
  const step = steps.find(s => (end - start) / s <= count) ?? steps.at(-1);
  const zone = new Date(end * 1000).getTimezoneOffset() * 60;
  const found = [];
  for (let t = Math.ceil((start - zone) / step) * step + zone; t <= end; t += step) found.push(t);
  return found;
}
const clock = (t, span) => new Date(t * 1000).toLocaleString('ja-JP', span > 86400 ? {month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit'}
  : span > 600 ? {hour: '2-digit', minute: '2-digit'} : {hour: '2-digit', minute: '2-digit', second: '2-digit'});
const number = (value, digits) => value.toLocaleString('en-US', {minimumFractionDigits: digits, maximumFractionDigits: digits});

export const Graph = defineComponent({
  props: {series: Array, span: Number, compact: Boolean},
  setup(props) {
    const root = ref(null);
    const width = ref(400);
    const data = ref(null);
    const failed = ref(false);
    const hover = ref(null);
    let timer, observer, stopped = false, latest = 0;
    const key = computed(() => `${props.span} ${props.series.map(s => s.id).join('\n')}`);

    async function load() {
      clearTimeout(timer);
      const request = ++latest;
      try {
        const query = new URLSearchParams([['span', props.span], ...props.series.map(s => ['series', s.id])]);
        const response = await fetch(`/api/trends?${query}`, {signal: AbortSignal.timeout(10000)});
        if (!response.ok) throw new Error(response.status);
        const body = await response.json();
        if (request !== latest) return;
        data.value = body;
        failed.value = false;
      } catch (error) {
        if (request !== latest) return;
        failed.value = true;
        console.error('Trends unavailable', error);
      }
      // While older values are still being read, the next request goes on with them.
      if (!stopped) timer = setTimeout(load, data.value?.complete === false && !failed.value ? 500 : Math.min(30000, Math.max(2000, props.span * 1000 / 360)));
    }
    watch(key, () => { data.value = null; load(); });
    onMounted(() => {
      load();
      observer = new ResizeObserver(([entry]) => { width.value = Math.max(120, entry.contentRect.width); });
      observer.observe(root.value);
    });
    onUnmounted(() => { stopped = true; clearTimeout(timer); observer?.disconnect(); });

    function plot(list, unit, index) {
      const height = props.compact ? 64 : 190;
      const bottom = props.compact ? 6 : 24;
      const end = data.value.now, start = end - props.span;
      const lines = list.map((series, i) => ({...series, color: COLORS[i], points: data.value.series[series.id] ?? []}));
      const all = lines.flatMap(line => line.points).filter(Boolean);
      if (!all.length) {
        return h('p', {class: 'sub', key: index}, `${props.compact ? '' : `${list.map(s => s.label).join('、')}：`}${data.value.complete ? '記録はまだありません' : '記録を読み込んでいます'}`);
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
      const x = t => LEFT + (t - start) / props.span * (width.value - LEFT - RIGHT);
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
      const single = points => points.filter((p, i) => p && !points[i - 1] && !points[i + 1]);
      const at = hover.value?.index === index ? hover.value.time : null;
      const near = at === null ? [] : lines.map(line => {
        const point = line.points.reduce((best, p) => p && (!best || Math.abs(p[0] - at) < Math.abs(best[0] - at)) ? p : best, null);
        return {...line, point: point && Math.abs(point[0] - at) <= Math.max(30, props.span / 50) ? point : null};
      });
      const digits = axis.digits + 1;
      const move = event => {
        const box = event.currentTarget.getBoundingClientRect();
        const t = start + (event.clientX - box.left - LEFT) / (width.value - LEFT - RIGHT) * props.span;
        hover.value = t >= start && t <= end ? {index, time: t} : null;
      };
      const tipLeft = at === null ? 0 : x(at);
      return h('figure', {key: index}, [
        props.compact ? null : h('figcaption', [h('span', {class: 'unit'}, scale.unit),
          ...lines.map(line => h('span', {class: 'key'}, [h('i', {style: {background: line.color}}), line.label]))]),
        h('svg', {width: width.value, height, role: 'img', 'aria-label': `${list.map(s => s.label).join('、')} の時間変化`,
          onPointermove: move, onPointerleave: () => { hover.value = null; }}, [
          ...axis.found.map(v => h('g', [
            h('line', {class: 'grid', x1: LEFT, x2: width.value - RIGHT, y1: y(v / scale.factor), y2: y(v / scale.factor)}),
            h('text', {x: LEFT - 6, y: y(v / scale.factor) + 4, 'text-anchor': 'end'}, number(v, axis.digits))])),
          ...(props.compact ? [] : timeTicks(start, end, Math.max(2, Math.floor(width.value / 110))).map(t =>
            h('text', {x: Math.min(width.value - 24, Math.max(LEFT, x(t))), y: height - 6, 'text-anchor': 'middle'}, clock(t, props.span)))),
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
        failed.value ? h('p', {class: 'sub'}, 'グラフの値を読み込めません') : null,
        data.value?.complete === false && !props.compact ? h('p', {class: 'sub'}, '監視履歴から過去の値を読み込んでいます') : null,
        ...(data.value ? plots.map(([list, unit], index) => plot(list, unit, index)) : [])]);
    };
  },
});
