import { h, onMounted, onUnmounted, ref, watch } from 'vue';

function example(schema = {}) {
  if (schema.examples?.length) return schema.examples[0];
  if ('default' in schema) return schema.default;
  if (schema.enum?.length) return schema.enum[0];
  switch ([schema.type].flat()[0]) {
    case 'object': {
      const keys = [...(schema.required ?? [])];
      for (const key of Object.keys(schema.properties ?? {})) {
        if (keys.length >= (schema.minProperties ?? 0)) break;
        if (!keys.includes(key)) keys.push(key);
      }
      return Object.fromEntries(keys.map(key => [key, example(schema.properties?.[key])]));
    }
    case 'array':
      return Array.from({length: schema.minItems ?? 0}, () => example(schema.items));
    case 'number':
    case 'integer':
      return schema.minimum ?? Math.min(0, schema.maximum ?? 0);
    case 'boolean':
      return false;
    case 'null':
      return null;
    default:
      return schema.format === 'date-time' ? '2026-01-01T00:00:00+09:00' : '<値>';
  }
}

function constraints(schema) {
  const limits = [];
  if (schema.enum) limits.push(schema.enum.join(' / '));
  if (schema.minimum != null) limits.push(`最小 ${schema.minimum}`);
  if (schema.maximum != null) limits.push(`最大 ${schema.maximum}`);
  if (schema.minItems != null) limits.push(`${schema.minItems}件以上`);
  if (schema.maxItems != null) limits.push(`${schema.maxItems}件以下`);
  if (schema.maxLength != null) limits.push(`${schema.maxLength}文字以下`);
  if (schema.pattern) limits.push(schema.pattern);
  if (schema.format) limits.push(schema.format);
  if (schema.uniqueItems) limits.push('重複不可');
  if (schema.items) {
    limits.push([`要素: ${schema.items.type ?? '任意'}`, constraints(schema.items)].filter(Boolean).join(' · '));
  }
  return limits.join(' · ');
}

export default {
  props: ['device'],
  emits: ['close'],
  setup(props, {emit}) {
    const dialog = ref(null);
    const operations = ref(null);
    const loading = ref(true);
    const error = ref('');
    const copyStatus = ref('');
    const retry = ref(0);

    function dismissOnEscape(event) {
      if (event.key === 'Escape' && !event.defaultPrevented) {
        event.preventDefault();
        emit('close');
      }
    }
    onMounted(() => {
      document.addEventListener('keydown', dismissOnEscape);
      if (matchMedia('(max-width: 600px)').matches) dialog.value.showModal();
      else dialog.value.show();
    });
    onUnmounted(() => document.removeEventListener('keydown', dismissOnEscape));
    watch([() => props.device.id, () => props.device.operations_url, retry],
      async ([deviceId, url], _, cleanup) => {
        const controller = new AbortController();
        cleanup(() => controller.abort());
        operations.value = null;
        copyStatus.value = '';
        error.value = '';
        loading.value = true;
        try {
          const response = await fetch(url ?? `/api/devices/${encodeURIComponent(deviceId)}/operations`,
            {signal: controller.signal, cache: 'no-store'});
          if (!response.ok) throw new Error(`HTTP ${response.status}`);
          const result = await response.json();
          if (!controller.signal.aborted) operations.value = result.operations;
        } catch (cause) {
          if (!controller.signal.aborted) error.value = cause.message;
        } finally {
          if (!controller.signal.aborted) loading.value = false;
        }
      }, {immediate: true});

    async function copy(event, json) {
      const field = event.currentTarget.parentElement.querySelector('textarea');
      try {
        await navigator.clipboard.writeText(json);
        copyStatus.value = 'JSON をコピーしました';
      } catch {
        field.focus();
        field.select();
        copyStatus.value = '選択した JSON をコピーしてください';
      }
    }

    function row(name, operation) {
      const schema = operation.parameters;
      const required = schema.required ?? [];
      const properties = Object.entries(schema.properties ?? {});
      const json = JSON.stringify({operation: name, parameters: example(schema)}, null, 2);
      return [
        h('tr', {key: name}, [
          h('th', {scope: 'row'}, h('code', name)),
          h('td', operation.description),
          h('td', required.length ? required.join(', ') : '—'),
        ]),
        h('tr', {key: `${name}-detail`, class: 'operation-detail'}, [
          h('td', {colspan: 3}, h('details', [
            h('summary', {'aria-label': `${name} の引数と JSON`}, '引数と JSON'),
            properties.length ? h('table', {class: 'operation-parameters'}, [
              h('thead', h('tr', ['引数', '型', '条件'].map(label => h('th', {scope: 'col'}, label)))),
              h('tbody', properties.map(([key, value]) => h('tr', {key}, [
                h('th', {scope: 'row'}, h('code', key)),
                h('td', [value.type ?? '任意'].flat().join(' / ')),
                h('td', [required.includes(key) ? '必須' : '任意', constraints(value)].filter(Boolean).join(' · ')),
              ]))),
            ]) : null,
            h('p', 'リクエスト JSON 例'),
            h('div', {class: 'operation-copy'}, [
              h('textarea', {readonly: true, rows: Math.min(12, json.split('\n').length),
                'aria-label': `${name} のリクエスト JSON 例`, value: json}),
              h('button', {type: 'button', onClick: event => copy(event, json)}, 'JSON をコピー'),
            ]),
          ])),
        ]),
      ];
    }

    return () => h('dialog', {
      ref: dialog, id: 'operation-reference', class: 'operation-reference',
      'aria-labelledby': 'operation-reference-title',
      onCancel: event => { event.preventDefault(); emit('close'); },
    }, [
      h('header', [
        h('h2', {id: 'operation-reference-title'}, '操作一覧'),
        h('button', {type: 'button', onClick: () => emit('close')}, '閉じる'),
        h('p', [props.device.plugin.title ?? props.device.plugin.plugin_id, ' · ', h('code', props.device.id)]),
      ]),
      h('div', {class: 'operation-body'}, [
        loading.value ? h('p', {role: 'status'}, '読み込み中…')
          : error.value ? h('div', [h('p', {role: 'alert'}, `取得できませんでした (${error.value})`),
            h('button', {type: 'button', onClick: () => retry.value++}, '再試行')])
          : operations.value == null ? h('p', 'このプラグインには操作定義がありません。')
          : !Object.keys(operations.value).length ? h('p', '登録された操作はありません。')
          : h('table', {class: 'operation-table', key: props.device.id}, [
            h('thead', h('tr', ['操作名', '説明', '必須引数'].map(label => h('th', {scope: 'col'}, label)))),
            h('tbody', Object.entries(operations.value).flatMap(([name, operation]) => row(name, operation))),
          ]),
      ]),
      h('p', {class: 'operation-status', role: 'status'}, copyStatus.value),
    ]);
  },
};
