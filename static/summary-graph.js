// A graph block: readings over time from /api/trends, one plot for each unit. It follows the latest
// values, or shows a time chosen here. That and vertical axes set here are not saved and change nothing for others.
import { computed, defineComponent, h, onMounted, onUnmounted, ref, useId, watch } from 'vue';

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
  // Counted, because adding 1 to the huge multiples of a range next to rounding noise changes nothing.
  const first = Math.ceil(low / step - 1e-9);
  for (let i = 0; i <= count + 1 && (first + i) * step <= high + step * 1e-9; i++) found.push((first + i) * step + 0);  // + 0 turns -0 into 0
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

// The ends of the vertical axis for values from low to high, where limits holds the fixed ends.
function axisRange(low, high, [least, most]) {
  const free = least === null && most === null;
  if (free && high - low < 1e-6 * Math.abs(high)) low = high = (low + high) / 2;  // only rounding noise
  if (most !== null) high = most;
  if (least !== null) low = least;
  else if (low >= 0 && low < high / 2) low = 0;  // small steps of a steady value stay visible, others start at 0
  // All values may lie beyond the only fixed end.
  if (low >= high && least !== null) high = low + (Math.abs(low) || 1);
  if (low >= high && most !== null) low = high > 0 ? 0 : high - (Math.abs(high) || 1);
  const room = (high - low) * 0.06 || Math.abs(high) * 0.05 || 1;
  return [least === null && low !== 0 ? low - room : low, most === null ? high + room : high];
}

// The range of the usual values: without the outermost 2 % of each line, unless they are close by.
function usualRange(lines) {
  let low = Infinity, high = -Infinity;
  for (const {points} of lines) {
    const means = points.filter(Boolean).map(p => p[1]).sort((a, b) => a - b);
    if (!means.length) continue;
    const cut = Math.ceil((means.length - 1) * 0.02);
    low = Math.min(low, means[Math.min(cut, means.length >> 1)]);
    high = Math.max(high, means[Math.max(means.length - 1 - cut, means.length >> 1)]);
  }
  const near = Math.max(high - low, 0.1 * Math.max(Math.abs(low), Math.abs(high)));
  const close = lines.flatMap(line => line.points).filter(p => p && p[2] >= low - near && p[3] <= high + near);
  return axisRange(close.reduce((least, p) => Math.min(least, p[2]), low), close.reduce((most, p) => Math.max(most, p[3]), high), [null, null]);
}
// Ends as short numbers, to about a pixel.
function rounded(low, high) {
  const step = 10 ** Math.floor(Math.log10((high - low) / 200));
  return [low, high].map(value => Number((Math.round(value / step) * step).toPrecision(12)));
}

export const Graph = defineComponent({
  props: {series: Array, span: Number, limits: Object, compact: Boolean},
  setup(props) {
    const root = ref(null);
    const width = ref(400);
    const data = ref(null);
    const failed = ref(false);
    const hover = ref(null);
    const following = ref(props.span);  // seconds up to now
    const chosen = ref(null);  // {start, end} in seconds, instead of that
    const form = ref(null);  // the fields for it while they are open
    // {index, along, x0, y0, from, to, y} while the pointer draws over a plot: along 'x' picks a time
    // (from, to), along 'y' a range of values (pixels y0 to y), and null is not decided yet.
    const drag = ref(null);
    const limits = ref({});  // unit -> [min, max] set here instead of those of the card; null is automatic
    const clip = useId();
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

    watch(() => JSON.stringify(props.limits), () => { limits.value = {}; });

    const limitsOf = unit => limits.value[unit] ?? props.limits?.[unit] ?? [null, null];
    function setLimits(unit, ends) {
      const {[unit]: _, ...others} = limits.value;
      limits.value = ends ? {...others, [unit]: ends} : others;
    }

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
          : h('span', {class: 'sub'}, 'なぞった部分を拡大します。横で時間、縦で値（タッチでは左の目盛りを縦に）'),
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
      const fixed = props.compact ? [null, null] : limitsOf(unit);
      const ends = axisRange(all.reduce((least, p) => Math.min(least, p[2]), Infinity), all.reduce((most, p) => Math.max(most, p[3]), -Infinity), fixed);
      let [low, high] = ends;
      const scale = scaleFor(unit, Math.max(Math.abs(low), Math.abs(high)));
      low *= scale.factor;
      high *= scale.factor;
      const x = t => LEFT + (t - start) / span * (width.value - LEFT - RIGHT);
      // Far beyond a fixed end the exact place does not matter, and browsers fail to draw huge coordinates.
      const y = v => Math.min(1e5, Math.max(-1e5, TOP + (high - v * scale.factor) / (high - low) * (height - TOP - bottom)));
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
      // Times with values beyond a fixed end, marked at that end so that they are never just missing.
      const beyond = (fixed[0] === null && fixed[1] === null ? [] : [[TOP - 4, p => p[3] > ends[1]], [height - bottom, p => p[2] < ends[0]]]).flatMap(([top, outside]) => {
        const found = [];
        for (const at of lines.flatMap(line => line.points.filter(p => p && outside(p)).map(p => x(p[0]))).sort((a, b) => a - b)) {
          const last = found.at(-1);
          if (last && at - 2 <= last.to + 1) last.to = at + 2;
          else found.push({from: at - 2, to: at + 2});
        }
        return found.map(({from, to}) => h('rect', {class: 'beyond', x: from, y: top, width: to - from, height: 4}));
      });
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
        if (drag.value) {
          const {x0, y0} = drag.value, y1 = event.clientY - box.top, across = Math.abs(event.clientX - box.left - x0), down = Math.abs(y1 - y0);
          drag.value = {...drag.value, to: Math.min(end, Math.max(start, t)), y: Math.min(height - bottom, Math.max(TOP, y1)),
            along: drag.value.along ?? (Math.max(across, down) > 6 ? across >= down ? 'x' : 'y' : null)};
        }
        return t;
      };
      const press = event => {
        // While the page is being edited, dragging moves the card.
        if (props.compact || event.button || event.currentTarget.closest('[draggable=true]')) return;
        const t = move(event);
        const onAxis = event.currentTarget.classList.contains('axis');
        if (!onAxis && (t < start || t > end)) return;
        const box = event.currentTarget.getBoundingClientRect();
        const y0 = Math.min(height - bottom, Math.max(TOP, event.clientY - box.top));
        event.preventDefault();
        event.currentTarget.setPointerCapture(event.pointerId);
        drag.value = {index, along: onAxis ? 'y' : null, x0: event.clientX - box.left, y0, y: y0, from: t, to: t};
      };
      const release = () => {
        const picked = drag.value;
        drag.value = null;
        if (picked?.along === 'x' && Math.abs(x(picked.to) - x(picked.from)) > 6) choose(Math.min(picked.from, picked.to), Math.max(picked.from, picked.to));
        if (picked?.along === 'y' && Math.abs(picked.y - picked.y0) > 6) {
          // Drawn to the edge of the plot, the end stays exactly where it is.
          const value = at => at <= TOP + 4 ? ends[1] : at >= height - bottom - 4 ? ends[0] : ends[1] - (at - TOP) / (height - TOP - bottom) * (ends[1] - ends[0]);
          zoomTo(value(Math.max(picked.y, picked.y0)), value(Math.min(picked.y, picked.y0)));
        }
      };
      // As narrow as numbers can still be told apart.
      const zoomTo = (from, to) => { if (to - from > 1e-9 * Math.max(Math.abs(from), Math.abs(to))) setLimits(unit, rounded(from, to)); };
      const along = drag.value?.index === index ? drag.value.along : null;
      const [x1, x2] = along === 'x' ? [x(drag.value.from), x(drag.value.to)].sort((a, b) => a - b) : [LEFT, width.value - RIGHT];
      const [y1, y2] = along === 'y' ? [drag.value.y0, drag.value.y].sort((a, b) => a - b) : [TOP, height - bottom];
      const pointer = {onPointermove: move, onPointerleave: () => { hover.value = null; },
        onPointerdown: press, onPointerup: release, onPointercancel: () => { drag.value = null; }};
      const usual = props.compact ? null : usualRange(lines);
      const isFixed = fixed.some(end => end !== null);
      const tipLeft = at === null ? 0 : x(at);
      // The line is the mean of a while; a mark may come from an extreme that the mean does not show.
      const within = p => p[1] >= ends[0] && p[1] <= ends[1];
      const extreme = p => [[p[3] > ends[1] && p[3] !== p[1], '最大', p[3]], [p[2] < ends[0] && p[2] !== p[1], '最小', p[2]]]
        .filter(([beyond]) => beyond).map(([, name, value]) => `（${name} ${number(value * scale.factor, digits)}）`).join('');
      return h('figure', {key: index}, [
        props.compact ? null : h('figcaption', [h('span', {class: 'unit'}, scale.unit),
          ...lines.map(line => h('span', {class: 'key'}, [h('i', {style: {background: line.color}}), line.label])),
          gaps.size ? h('span', {class: 'key'}, [h('i', {class: 'gap'}), '値が途切れた時間']) : null,
          beyond.length ? h('span', {class: 'key'}, [h('i', {class: 'beyond'}), '縦軸の範囲を超えた値']) : null,
          h('span', {class: 'vertical'}, [
            usual[1] - usual[0] < (ends[1] - ends[0]) / 3 ? button('外れ値を除く', () => zoomTo(...usual), {title: 'ふだんの値が見える縦軸にする'}) : null,
            isFixed ? button('縦に広げる', () => { const half = (ends[1] - ends[0]) / 2; zoomTo(ends[0] >= 0 ? Math.max(0, ends[0] - half) : ends[0] - half, ends[1] + half); }) : null,
            isFixed ? button('縦軸を自動に戻す', () => setLimits(unit, [null, null])) : null,
            limits.value[unit] && props.limits?.[unit] ? button('縦軸をカードの設定に戻す', () => setLimits(unit, null)) : null])]),
        h('div', {class: 'plot'}, [h('svg', {width: width.value, height, role: 'img', 'aria-label': `${list.map(s => s.label).join('、')} の時間変化`,
          ...pointer}, [
          h('clipPath', {id: `${clip}-${index}`}, h('rect', {x: 0, y: TOP - 1, width: width.value, height: height - TOP - bottom + 2})),
          along ? h('rect', {class: 'marked', x: x1, y: y1, width: x2 - x1, height: y2 - y1}) : null,
          ...[...gaps.values()].map(([from, size]) => h('rect', {class: 'gap', x: from, y: TOP, width: size, height: height - TOP - bottom})),
          ...axis.found.map(v => h('g', [
            h('line', {class: 'grid', x1: LEFT, x2: width.value - RIGHT, y1: y(v / scale.factor), y2: y(v / scale.factor)}),
            h('text', {x: LEFT - 6, y: y(v / scale.factor) + 4, 'text-anchor': 'end'}, number(v, axis.digits))])),
          ...(props.compact ? [] : timeTicks(start, end, Math.max(2, Math.floor(width.value / 110))).map(t =>
            h('text', {x: Math.min(width.value - 24, Math.max(LEFT, x(t))), y: height - 6, 'text-anchor': 'middle'}, clock(t, span)))),
          h('g', {'clip-path': `url(#${clip}-${index})`}, lines.map(line => h('g', {stroke: line.color, fill: 'none', 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round'}, [
            h('path', {d: path(line.points)}),
            ...single(line.points).map(p => h('circle', {cx: x(p[0]), cy: y(p[1]), r: 1.5, fill: line.color, stroke: 'none'}))]))),
          ...beyond,
          at === null ? null : h('line', {class: 'cursor', x1: x(at), x2: x(at), y1: TOP, y2: height - bottom}),
          ...near.filter(line => line.point && within(line.point)).map(line => h('circle', {cx: x(line.point[0]), cy: y(line.point[1]), r: 4, fill: line.color, stroke: '#fff', 'stroke-width': 2})),
        ]),
        // Over the numbers of the axis; there a finger draws a range instead of scrolling the page.
        props.compact ? null : h('div', {class: 'axis', title: '縦になぞると、その範囲を拡大します', style: {width: `${LEFT}px`}, ...pointer})]),
        at === null ? null : h('div', {class: 'tip', style: tipLeft > width.value / 2 ? {right: `${width.value - tipLeft + 10}px`} : {left: `${tipLeft + 10}px`}}, [
          h('b', new Date(at * 1000).toLocaleString('ja-JP')),
          ...near.map(line => h('div', [h('i', {style: {background: line.color}}), props.compact ? null : `${line.label} `,
            line.point ? `${number(line.point[1] * scale.factor, digits)} ${scale.unit}${extreme(line.point)}` : '値なし']))]),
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
