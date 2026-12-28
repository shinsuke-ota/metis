import { ref as d, onMounted as E, onUnmounted as L, openBlock as o, createElementBlock as r, createBlock as T, resolveDynamicComponent as V, withCtx as q, createTextVNode as k, toDisplayString as s, unref as I, createElementVNode as e, createCommentVNode as p, Fragment as P, renderList as A, withDirectives as M, vModelText as U, defineComponent as F, h as Q } from "vue";
const G = ".process-panel{--line:#b9c8d4;--muted:#566b7b;--run:#1e7a46;--error:#b3261e;border:1px solid var(--line);border-radius:.6rem;padding:.8rem 1rem;background:#f5f8fb;color:#152532;display:grid;gap:.8rem}.process-panel h2,.process-panel p{margin:0}.process-panel table{border-collapse:collapse;width:100%;font-size:.9rem}.process-panel th,.process-panel td{text-align:left;padding:.3rem .45rem;border-bottom:1px solid #e3eaf0;vertical-align:top}.process-panel code{font-size:.85rem;word-break:break-all}.process-panel button{padding:.3rem .65rem;border-radius:.35rem;border:1px solid var(--line);background:#e6edf3;color:#152532;cursor:pointer}.process-panel strong{font-size:1rem}.process-panel button:disabled{opacity:.5;cursor:default}.process-panel .state{display:inline-block;padding:.1rem .5rem;border-radius:1rem;color:#fff;background:#7b8792;font-size:.85rem}.process-panel .state[data-state=running]{background:var(--run)}.process-panel .state[data-state=crashed]{background:var(--error)}.process-panel .error{color:var(--error)}.process-panel .note{color:var(--muted);font-size:.88rem}.process-panel textarea{width:100%;box-sizing:border-box;font-family:ui-monospace,monospace;font-size:.85rem}.process-panel pre{max-height:20rem;overflow:auto;background:#0f1b24;color:#d8e6ef;padding:.6rem;border-radius:.4rem;font-size:.8rem;white-space:pre-wrap}.process-panel .row{display:flex;gap:.5rem;flex-wrap:wrap;align-items:center}", H = { class: "process-panel" }, K = {
  class: "row",
  style: { "justify-content": "space-between" }
}, R = { class: "row" }, W = ["disabled"], X = ["disabled"], Y = ["disabled"], Z = {
  key: 0,
  class: "error"
}, ee = {
  key: 1,
  role: "status"
}, te = {
  key: 2,
  class: "error",
  role: "alert"
}, ne = ["data-state"], le = { key: 0 }, se = { class: "row" }, oe = ["disabled", "onClick"], ae = ["disabled", "onClick"], re = ["disabled", "onClick"], ue = { key: 0 }, de = { key: 3 }, ie = { class: "row" }, ce = ["disabled"], pe = { key: 4 }, be = { class: "note" }, ve = { class: "row" }, fe = ["disabled"], me = { class: "note" }, ge = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(h) {
    const w = h, i = d(!1), c = d({ processes: [], allowed_dirs: [] }), a = d(!1), g = d(""), f = d(""), _ = d(!1), b = d(""), m = d(""), x = d("");
    let C;
    async function v(t, n, l) {
      a.value = !0, g.value = "", f.value = "";
      try {
        const u = await w.client.request(t, n);
        return g.value = l ? l(u) : "", u;
      } catch (u) {
        return f.value = u.message, null;
      } finally {
        a.value = !1;
      }
    }
    function $(t) {
      return t.stopping ? "stopping" : t.running ? "running" : t.unexpected_exit ? "crashed" : "stopped";
    }
    const z = { stopping: "停止中…", running: "実行中", crashed: "異常終了", stopped: "停止" };
    function D() {
      b.value = JSON.stringify(c.value.processes.map(({ name: t, label: n, command: l, cwd: u, env: y }) => ({ name: t, label: n, command: l, cwd: u, env: y })), null, 2), _.value = !0;
    }
    async function O() {
      let t;
      try {
        t = JSON.parse(b.value);
      } catch (n) {
        f.value = `JSON の誤り: ${n.message}`;
        return;
      }
      await v("configure", { processes: t }, () => "一覧を保存しました。") && (_.value = !1);
    }
    function J() {
      let t = [];
      try {
        t = JSON.parse(b.value || "[]");
      } catch {
        return;
      }
      const n = c.value.allowed_dirs[0] ?? "/opt/nestdaq/bin";
      t.push({ name: `Sampler-${t.length}`, label: "", command: [`${n}/start_device.sh`, "Sampler"], cwd: "" }), b.value = JSON.stringify(t, null, 2);
    }
    function j(t) {
      confirm(`${t.name}（PID ${t.pid}）を停止しますか？`) && v("stop", { name: t.name }, () => `${t.name} に停止を指示しました。`);
    }
    function B() {
      confirm("実行中のプロセスをすべて停止しますか？") && v("stop_all", {}, () => "停止を指示しました。");
    }
    async function N(t) {
      m.value = t;
      const n = await v("tail", { name: t, lines: 200 });
      x.value = n ? n.text || "（出力なし）" : "";
    }
    function S(t) {
      return t ? new Date(t).toLocaleString() : "";
    }
    return E(() => {
      C = w.client.subscribe("processes", (t) => {
        i.value = !!t.connected, "processes" in t && (c.value = t);
      });
    }), L(() => C?.()), (t, n) => (o(), r("article", H, [
      (o(), T(V("style"), null, {
        default: q(() => [
          k(s(I(G)), 1)
        ]),
        _: 1
      })),
      e("header", K, [
        n[5] || (n[5] = e("h2", null, "プロセス管理", -1)),
        e("div", R, [
          e("button", {
            type: "button",
            disabled: !i.value || a.value,
            onClick: n[0] || (n[0] = (l) => v("start_all", {}, () => "停止中のプロセスを起動しました。"))
          }, "すべて起動", 8, W),
          e("button", {
            type: "button",
            disabled: !i.value || a.value,
            onClick: B
          }, "すべて停止", 8, X),
          e("button", {
            type: "button",
            disabled: !i.value || a.value,
            onClick: D
          }, "一覧を編集", 8, Y)
        ])
      ]),
      i.value ? p("", !0) : (o(), r("p", Z, "ノードに接続していません。")),
      g.value ? (o(), r("p", ee, s(g.value), 1)) : p("", !0),
      f.value ? (o(), r("p", te, s(f.value), 1)) : p("", !0),
      e("table", null, [
        n[9] || (n[9] = e("thead", null, [
          e("tr", null, [
            e("th", null, "名前"),
            e("th", null, "状態"),
            e("th", null, "PID"),
            e("th", null, "コマンド"),
            e("th", null, "開始 / 終了"),
            e("th")
          ])
        ], -1)),
        e("tbody", null, [
          (o(!0), r(P, null, A(c.value.processes, (l) => (o(), r("tr", {
            key: l.name
          }, [
            e("td", null, [
              k(s(l.name), 1),
              n[6] || (n[6] = e("br", null, null, -1)),
              e("small", null, s(l.label), 1)
            ]),
            e("td", null, [
              e("span", {
                class: "state",
                "data-state": $(l)
              }, s(z[$(l)]), 9, ne),
              l.adopted ? (o(), r("small", le, [...n[7] || (n[7] = [
                e("br", null, null, -1),
                k("（再起動前から実行中）", -1)
              ])])) : p("", !0)
            ]),
            e("td", null, s(l.pid ?? ""), 1),
            e("td", null, [
              e("code", null, s(l.command.join(" ")), 1)
            ]),
            e("td", null, [
              e("small", null, s(l.running ? S(l.started_at) : l.exited_at ? `${S(l.exited_at)} exit ${l.exit_code ?? "?"}` : ""), 1)
            ]),
            e("td", null, [
              e("div", se, [
                e("button", {
                  type: "button",
                  disabled: !i.value || a.value || l.running,
                  onClick: (u) => v("start", { name: l.name }, (y) => `${y.name} を起動しました（PID ${y.pid}）。`)
                }, "起動", 8, oe),
                e("button", {
                  type: "button",
                  disabled: !i.value || a.value || !l.running || l.stopping,
                  onClick: (u) => j(l)
                }, "停止", 8, ae),
                e("button", {
                  type: "button",
                  disabled: !i.value || a.value,
                  onClick: (u) => N(l.name)
                }, "出力", 8, re)
              ])
            ])
          ]))), 128)),
          c.value.processes.length ? p("", !0) : (o(), r("tr", ue, [...n[8] || (n[8] = [
            e("td", { colspan: "6" }, "登録されたプロセスはありません。", -1)
          ])]))
        ])
      ]),
      m.value ? (o(), r("div", de, [
        e("div", ie, [
          e("strong", null, s(m.value) + " の出力（末尾 200 行）", 1),
          e("button", {
            type: "button",
            disabled: a.value,
            onClick: n[1] || (n[1] = (l) => N(m.value))
          }, "更新", 8, ce),
          e("button", {
            type: "button",
            onClick: n[2] || (n[2] = (l) => m.value = "")
          }, "閉じる")
        ]),
        e("pre", null, s(x.value), 1)
      ])) : p("", !0),
      _.value ? (o(), r("div", pe, [
        e("p", be, "name（英数字）、command（実行ファイルの絶対パスと引数の配列）、cwd（任意）、label（任意）、env（任意の環境変数）を並べた JSON です。 実行できるのは " + s(c.value.allowed_dirs.length ? c.value.allowed_dirs.join(", ") : "（未設定：このノードの /setup で「プログラムを実行できるディレクトリ」を設定してください）") + " の中のファイルだけです。", 1),
        M(e("textarea", {
          "onUpdate:modelValue": n[3] || (n[3] = (l) => b.value = l),
          rows: "12",
          spellcheck: "false"
        }, null, 512), [
          [U, b.value]
        ]),
        e("div", ve, [
          e("button", {
            type: "button",
            disabled: a.value,
            onClick: O
          }, "保存", 8, fe),
          e("button", {
            type: "button",
            onClick: J
          }, "NestDAQ デバイスの例を追加"),
          e("button", {
            type: "button",
            onClick: n[4] || (n[4] = (l) => _.value = !1)
          }, "取り消し")
        ])
      ])) : p("", !0),
      e("p", me, "出力は " + s(c.value.log_dir) + " に保存されます。ノードを再起動してもプロセスは止まらず、再起動後に引き継ぎます。", 1)
    ]));
  }
};
function ye(h) {
  return F({
    setup() {
      return () => Q(ge, { client: h });
    }
  });
}
export {
  ye as mount
};
