import { ref as v, computed as D, onMounted as N, onUnmounted as w, openBlock as n, createElementBlock as l, createElementVNode as p, Fragment as f, renderList as k, withDirectives as A, vModelCheckbox as E, createTextVNode as C, toDisplayString as u, createCommentVNode as h, defineComponent as M, h as V } from "vue";
const b = { key: 0 }, z = { key: 1 }, O = { key: 2 }, T = ["value", "disabled"], U = { key: 0 }, j = { key: 0 }, B = {
  key: 1,
  role: "status"
}, K = { key: 2 }, L = ["disabled"], Q = {
  key: 3,
  role: "alert"
}, R = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(_) {
    const m = _, e = v({ boards: [], results: {} }), a = v([]), o = v(!1), c = v("");
    let y;
    const d = D(() => e.value.boards.filter((s) => e.value.connected && s.ready && a.value.includes(s.id) && !["sending", "queued", "running"].includes(e.value.results[s.id]?.state))), q = {
      sending: "送信中",
      queued: "受付済み",
      running: "初期化中",
      succeeded: "完了",
      failed: "失敗",
      unconfirmed: "未確認"
    };
    async function x() {
      const s = d.value.map((i) => i.id);
      if (!(!s.length || o.value || !window.confirm(`次の Str-HRTDC をリセットして初期化しますか？
${s.join(`
`)}`))) {
        o.value = !0, c.value = "";
        try {
          await m.client.request("initialize", { devices: s }), a.value = [];
        } catch (i) {
          c.value = i.message;
        } finally {
          o.value = !1;
        }
      }
    }
    return N(() => {
      y = m.client.subscribe("initialization", (s) => {
        e.value = s.connected ? s : { ...e.value, connected: !1 };
      });
    }), w(() => y?.()), (s, i) => (n(), l("section", null, [
      i[1] || (i[1] = p("h2", null, "AMANEQ 全体初期化", -1)),
      e.value.connected ? e.value.boards.length ? (n(), l("ul", O, [
        (n(!0), l(f, null, k(e.value.boards, (t) => (n(), l("li", {
          key: t.id
        }, [
          p("label", null, [
            A(p("input", {
              "onUpdate:modelValue": i[0] || (i[0] = (r) => a.value = r),
              type: "checkbox",
              value: t.id,
              disabled: o.value || !e.value.connected || !t.ready || ["sending", "queued", "running"].includes(e.value.results[t.id]?.state)
            }, null, 8, T), [
              [E, a.value]
            ]),
            C(" " + u(t.id) + " ", 1),
            t.host ? (n(), l("small", U, u(t.host), 1)) : h("", !0)
          ]),
          !e.value.connected || !t.connected ? (n(), l("span", j, " · 切断")) : e.value.results[t.id] ? (n(), l("span", B, [
            C(" · " + u(q[e.value.results[t.id].state]) + " " + u(e.value.results[t.id].error) + " ", 1),
            (n(!0), l(f, null, k(e.value.results[t.id].slots, (r, g) => (n(), l("small", { key: g }, " · " + u(g) + " DDR " + u(r.ddr ? "OK" : "失敗") + " / LUT " + u(r.lut ? "OK" : "失敗"), 1))), 128))
          ])) : t.ready ? h("", !0) : (n(), l("span", K, " · 対象外"))
        ]))), 128))
      ])) : (n(), l("p", z, "AMANEQ 未登録")) : (n(), l("p", b, "接続待ち")),
      p("button", {
        type: "button",
        disabled: o.value || !d.value.length,
        onClick: x
      }, u(d.value.length ? `${d.value.length}台を初期化` : "初期化"), 9, L),
      c.value ? (n(), l("p", Q, u(c.value), 1)) : h("", !0)
    ]));
  }
};
function $(_) {
  return M({
    setup() {
      return () => V(R, { client: _ });
    }
  });
}
export {
  $ as mount
};
