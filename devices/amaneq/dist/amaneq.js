import { ref as v, computed as c, onMounted as se, onUnmounted as re, openBlock as s, createElementBlock as r, createBlock as ie, resolveDynamicComponent as oe, withCtx as ue, createTextVNode as h, toDisplayString as i, unref as E, createElementVNode as n, Fragment as y, renderList as _, createCommentVNode as d, withDirectives as T, vModelSelect as G, normalizeStyle as de, withModifiers as Q, vModelText as W, defineComponent as me, h as ce } from "vue";
const ve = '.amaneq-header,.amaneq-tabs,.amaneq-scaler-summary{display:flex;align-items:baseline;flex-wrap:wrap;gap:.25rem .75rem}.amaneq-header h2,.amaneq-header p,.amaneq-scaler-summary h3{margin:0}.amaneq-tabs{margin-block:.5rem}.amaneq-tabs button{padding:.3rem .55rem;background:#dce7ef;color:#172d3a}.amaneq-tabs button[aria-pressed=true]{background:#145780;color:#fff}.amaneq-scaler-summary{margin-block:.5rem;font-size:.79rem;font-variant-numeric:tabular-nums}.amaneq-scaler-summary label{margin-inline-start:auto}.amaneq-scaler-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.5rem;align-items:start}.amaneq-scaler{width:100%;table-layout:fixed;border-spacing:0;color:#172d3a;background:#f9fcfe;font-size:.72rem;font-variant-numeric:tabular-nums}.amaneq-scaler caption{text-align:left;padding:.2rem .35rem;color:#f6fcff;background:#174b62;font-weight:650}.amaneq-scaler thead{background:#dce9ef}.amaneq-scaler th,.amaneq-scaler td{text-align:right;white-space:nowrap;padding:0 .32rem;line-height:1.03rem}.amaneq-scaler th:first-child{text-align:left;width:3.5ch}.amaneq-scaler tbody tr{background-image:linear-gradient(to right,#a5dce2 var(--rate-width),transparent var(--rate-width))}.amaneq-scaler tbody tr:nth-child(2n){background-color:#eaf2f7}.amaneq-scaler tbody tr:hover{outline:1px solid #145780;outline-offset:-1px}body:has(.amaneq-scaler-grid){padding-block:.75rem}main:has(.amaneq-scaler-grid)>h1{margin:0;font-size:1.2rem}main:has(.amaneq-scaler-grid)>p{margin-block:.2rem .55rem}main:has(.amaneq-scaler-grid) .device-tabs button{padding-block:.35rem}main:has(.amaneq-scaler-grid) .device-panel{padding-top:.5rem}.amaneq-mask-actions{display:flex;align-items:center;flex-wrap:wrap;gap:.3rem .55rem;margin-block:.35rem;font-size:.82rem}.amaneq-mask-actions h3,.amaneq-mask-note{margin:.3rem 0}.amaneq-mask-note{font-size:.8rem}.amaneq-mask-actions button{padding:.3rem .55rem}.amaneq-mask-actions button:disabled{opacity:.55;cursor:default}.amaneq-mask-groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,28rem),1fr));gap:.55rem}.amaneq-mask-groups fieldset{min-width:0;margin:0;padding:.35rem .5rem .5rem;border:1px solid #afc6d2;border-radius:.4rem}.amaneq-mask-groups legend{font-weight:650}.amaneq-mask-channels{display:grid;grid-template-columns:repeat(auto-fit,minmax(5rem,1fr));gap:.25rem}.amaneq-mask-channel{display:flex;align-items:center;justify-content:space-between;gap:.25rem;padding:.15rem .25rem;border-radius:.25rem;background:#f8fbfd;font-size:.75rem}.amaneq-mask-switch{position:relative;width:2rem;height:1.1rem;padding:0;border:1px solid transparent;border-radius:1rem;background:#ad582d}.amaneq-mask-switch:after{content:"";position:absolute;top:.12rem;left:.14rem;width:.72rem;height:.72rem;border-radius:50%;background:#fff}.amaneq-mask-switch[aria-checked=true]{background:#237854}.amaneq-mask-switch[aria-checked=true]:after{transform:translate(.84rem)}.amaneq-mask-switch[data-known=false]{background:#75858e;opacity:.55}.amaneq-mask-switch[data-known=false]:after{display:none}.amaneq-mask-switch[data-pending=true]{animation:amaneq-pending-switch 1.6s ease-in-out infinite}@keyframes amaneq-pending-switch{50%{opacity:.35}}@media(prefers-reduced-motion:reduce){.amaneq-mask-switch[data-pending=true]{animation:none;background-image:repeating-linear-gradient(135deg,transparent 0 3px,#ffffff65 3px 5px)}}', fe = { class: "amaneq" }, pe = { class: "amaneq-header" }, he = {
  "aria-label": "AMANEQ",
  class: "amaneq-tabs"
}, ke = ["aria-pressed", "onClick"], be = {
  key: 0,
  role: "alert"
}, ge = { key: 1 }, ye = { class: "amaneq-scaler-summary" }, qe = { key: 0 }, we = { key: 1 }, _e = {
  key: 0,
  value: "up"
}, xe = {
  key: 1,
  value: "low"
}, Ce = { key: 0 }, ze = {
  key: 1,
  class: "amaneq-scaler-grid"
}, Se = { key: 0 }, De = { scope: "row" }, He = { key: 2 }, Me = { class: "amaneq-mask-actions" }, Te = ["disabled"], Ue = ["disabled"], $e = { key: 0 }, Ae = {
  key: 0,
  role: "status"
}, Ne = {
  key: 1,
  class: "amaneq-mask-note"
}, Ve = { class: "amaneq-mask-groups" }, Re = { class: "amaneq-mask-actions" }, Ee = ["onSubmit"], Le = ["onUpdate:modelValue", "disabled"], Be = ["disabled"], Fe = {
  key: 0,
  role: "status"
}, Ie = { class: "amaneq-mask-channels" }, je = ["aria-label", "aria-checked", "aria-description", "data-pending", "data-known", "disabled", "onClick"], Oe = { key: 3 }, Pe = ["disabled"], Ke = {
  key: 0,
  style: { "white-space": "pre-wrap" }
}, Ge = { key: 4 }, Qe = ["disabled"], We = ["disabled"], Xe = {
  key: 0,
  role: "status"
}, Je = { key: 1 }, Ye = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(U) {
    const L = U, o = v({}), C = v(""), z = v("up"), x = v("Scalers"), k = v("all"), g = v(/* @__PURE__ */ new Map()), b = v({}), S = v(""), D = v(""), $ = v(!1);
    let B, F = !1;
    const f = c(() => o.value.channels ?? []), X = c(() => f.value.filter((t) => k.value === "all" || t.slot === k.value));
    function I(t) {
      const e = /* @__PURE__ */ new Map();
      for (const a of t) {
        const l = Math.floor(a.channel / 32) * 32;
        e.has(l) || e.set(l, []), e.get(l).push(a);
      }
      return [...e].map(([a, l]) => ({
        first: a,
        rows: l,
        label: { up: "Upper", low: "Lower" }[l[0].slot]
      }));
    }
    const A = c(() => I(X.value)), J = c(() => I(f.value)), u = c(() => p.value && Array.isArray(o.value.masked_channels) ? new Set(o.value.masked_channels) : null), H = c(() => u.value ? [...g.value].filter(
      ([t, e]) => u.value.has(t) !== e
    ) : []), M = c(() => Math.max(0, ...f.value.map(({ rate: t }) => t ?? 0))), Y = c(() => f.value.length > 0 && f.value.every(({ rate: t }) => t != null) ? f.value.reduce((t, { rate: e }) => t + e, 0) : null), q = c(() => o.value.initialization), m = c(() => $.value || ["queued", "running"].includes(q.value?.state)), p = c(() => o.value.connected && o.value.online), N = new Intl.NumberFormat("ja-JP", { maximumFractionDigits: 1 }), j = (t) => t == null ? "—" : `${N.format(t)} Hz`, Z = ["Scalers", "TDC Settings", "Synchronization", "Diagnostics"];
    async function w(t, e) {
      $.value = !0, S.value = "";
      try {
        const a = await L.client.request(t, e);
        if (t === "configure" && (g.value.clear(), b.value = {}, D.value = "", k.value = "all"), t === "initialize" && o.value.initialization?.id !== a.id && (o.value = { ...o.value, initialization: a }), t === "read_sync" && (D.value = a.report), Array.isArray(a.masked_channels) && (o.value = { ...o.value, masked_channels: a.masked_channels }, t === "apply_mask"))
          for (const [l, K] of g.value)
            a.masked_channels.includes(l) === K && g.value.delete(l);
      } catch (a) {
        S.value = a.message, t === "apply_mask" && (o.value = { ...o.value, masked_channels: null });
      } finally {
        $.value = !1;
      }
    }
    function ee(t) {
      return u.value ? `0x${t.rows.reduce((a, { channel: l }) => u.value.has(l) ? a + 2 ** (l - t.first) : a, 0).toString(16).toUpperCase().padStart(8, "0")}` : "未取得";
    }
    function V(t = "") {
      const e = t.trim();
      return /^(?:0x)?[0-9a-f]{1,8}$/i.test(e) ? Number.parseInt(e, 16) : null;
    }
    function R(t) {
      return g.value.get(t) ?? u.value?.has(t);
    }
    function O(t) {
      return u.value != null && R(t) !== u.value.has(t);
    }
    function P(t, e) {
      e === u.value.has(t) ? g.value.delete(t) : g.value.set(t, e);
    }
    function ae(t) {
      const e = V(b.value[t.first]);
      if (!(e == null || !u.value || m.value)) {
        for (const { channel: a } of t.rows)
          P(a, !!(e & 1 << a - t.first));
        delete b.value[t.first];
      }
    }
    function te() {
      const t = [], e = [];
      for (const [a, l] of H.value)
        (l ? t : e).push(a);
      !m.value && t.length + e.length && w("apply_mask", { mask: t, unmask: e });
    }
    function ne(t) {
      x.value = t, t === "TDC Settings" && p.value && !m.value && w("read_mask");
    }
    function le() {
      window.confirm(`${o.value.host} の本体とメザニンをリセットして初期化しますか？`) && w("initialize");
    }
    return se(() => {
      B = L.client.subscribe("amaneq", (t) => {
        if (!t.connected) {
          o.value = { ...o.value, connected: !1 };
          return;
        }
        F || (C.value = t.host ?? "", z.value = t.mezzanine ?? "up", F = !0), o.value = t, k.value !== "all" && !f.value.some((e) => e.slot === k.value) && (k.value = "all");
      });
    }), re(() => B?.()), (t, e) => (s(), r("article", fe, [
      (s(), ie(oe("style"), null, {
        default: ue(() => [
          h(i(E(ve)), 1)
        ]),
        _: 1
      })),
      n("header", pe, [
        e[6] || (e[6] = n("h2", null, "AMANEQ", -1)),
        n("p", null, i(o.value.firmware ?? (o.value.firmware_id == null ? "FW 未取得" : "未対応 FW")) + " " + i(o.value.version) + " · " + i(o.value.host || "未設定") + " · " + i(p.value ? "RBCP 応答あり" : "未接続・読出し異常"), 1)
      ]),
      n("nav", he, [
        (s(), r(y, null, _(Z, (a) => n("button", {
          key: a,
          type: "button",
          "aria-pressed": x.value === a,
          onClick: (l) => ne(a)
        }, i(a), 9, ke)), 64))
      ]),
      S.value || o.value.error ? (s(), r("p", be, i(S.value || o.value.error), 1)) : d("", !0),
      x.value === "Scalers" ? (s(), r("section", ge, [
        n("div", ye, [
          e[10] || (e[10] = n("h3", null, "フリーラン入力レート", -1)),
          n("span", null, [
            e[7] || (e[7] = h("全入力合計 ", -1)),
            n("b", null, i(p.value ? j(Y.value) : "—"), 1)
          ]),
          p.value && M.value > 0 ? (s(), r("span", qe, "横棒の上限 " + i(j(M.value)), 1)) : d("", !0),
          o.value.firmware === "Str-HRTDC" && A.value.length !== 0 ? (s(), r("label", we, [
            e[9] || (e[9] = h(" メザニン ", -1)),
            T(n("select", {
              "onUpdate:modelValue": e[0] || (e[0] = (a) => k.value = a)
            }, [
              e[8] || (e[8] = n("option", { value: "all" }, "全スロット", -1)),
              f.value.some((a) => a.slot === "up") ? (s(), r("option", _e, "Upper")) : d("", !0),
              f.value.some((a) => a.slot === "low") ? (s(), r("option", xe, "Lower")) : d("", !0)
            ], 512), [
              [G, k.value]
            ])
          ])) : d("", !0)
        ]),
        !p.value || !A.value.length ? (s(), r("p", Ce, "スケーラーデータを待っています。")) : (s(), r("div", ze, [
          (s(!0), r(y, null, _(A.value, (a) => (s(), r("table", {
            key: a.first,
            class: "amaneq-scaler"
          }, [
            n("caption", null, [
              h("CH " + i(a.first) + "–" + i(a.first + 31) + " ", 1),
              a.label ? (s(), r("span", Se, "· " + i(a.label), 1)) : d("", !0)
            ]),
            e[11] || (e[11] = n("thead", null, [
              n("tr", null, [
                n("th", { scope: "col" }, "CH"),
                n("th", { scope: "col" }, "積算値"),
                n("th", { scope: "col" }, "レート (Hz)")
              ])
            ], -1)),
            n("tbody", null, [
              (s(!0), r(y, null, _(a.rows, (l) => (s(), r("tr", {
                key: l.channel,
                style: de({ "--rate-width": M.value > 0 ? `${100 * (l.rate ?? 0) / M.value}%` : "0%" })
              }, [
                n("th", De, i(l.channel), 1),
                n("td", null, i(E(N).format(l.count)), 1),
                n("td", null, i(l.rate == null ? "—" : E(N).format(l.rate)), 1)
              ], 4))), 128))
            ])
          ]))), 128))
        ]))
      ])) : x.value === "TDC Settings" ? (s(), r("section", He, [
        n("div", Me, [
          e[13] || (e[13] = n("h3", null, "TDC マスク", -1)),
          n("button", {
            type: "button",
            disabled: m.value || !p.value,
            onClick: e[1] || (e[1] = (a) => w("read_mask"))
          }, "再読出し", 8, Te),
          n("button", {
            class: "amaneq-mask-apply",
            type: "button",
            disabled: m.value || !H.value.length,
            onClick: te
          }, [
            e[12] || (e[12] = h("適用", -1)),
            H.value.length ? (s(), r("span", $e, " (" + i(H.value.length) + ")", 1)) : d("", !0)
          ], 8, Ue),
          u.value ? (s(), r("span", Ne, "ON＝TDC 出力有効")) : (s(), r("span", Ae, "未取得"))
        ]),
        n("div", Ve, [
          (s(!0), r(y, null, _(J.value, (a) => (s(), r("fieldset", {
            key: a.first
          }, [
            n("legend", null, "CH " + i(a.first) + "–" + i(a.first + 31) + " " + i(a.label ?? ""), 1),
            n("div", Re, [
              e[14] || (e[14] = h("現在値 ", -1)),
              n("code", null, i(ee(a)), 1)
            ]),
            n("form", {
              class: "amaneq-mask-actions",
              onSubmit: Q((l) => ae(a), ["prevent"])
            }, [
              n("label", null, [
                e[15] || (e[15] = h("HEX ", -1)),
                T(n("input", {
                  title: "最下位ビットが先頭 CH。1 は無効、0 は有効",
                  "onUpdate:modelValue": (l) => b.value[a.first] = l,
                  type: "text",
                  size: "10",
                  maxlength: "10",
                  placeholder: "0x00000000",
                  autocomplete: "off",
                  spellcheck: "false",
                  disabled: m.value
                }, null, 8, Le), [
                  [W, b.value[a.first]]
                ])
              ]),
              n("button", {
                type: "submit",
                disabled: m.value || !u.value || V(b.value[a.first]) == null
              }, "確定", 8, Be),
              b.value[a.first]?.trim() ? (s(), r("span", Fe, i(V(b.value[a.first]) == null ? "HEX は最大8桁" : ""), 1)) : d("", !0)
            ], 40, Ee),
            n("div", Ie, [
              (s(!0), r(y, null, _(a.rows, (l) => (s(), r("div", {
                key: l.channel,
                class: "amaneq-mask-channel"
              }, [
                n("span", null, i(l.channel), 1),
                n("button", {
                  type: "button",
                  role: "switch",
                  class: "amaneq-mask-switch",
                  "aria-label": `CH ${l.channel} TDC 出力`,
                  "aria-checked": R(l.channel) === !1,
                  "aria-description": u.value ? O(l.channel) ? "未適用" : void 0 : "未取得",
                  "data-pending": O(l.channel),
                  "data-known": u.value != null,
                  disabled: m.value || !u.value,
                  onClick: (K) => P(l.channel, !R(l.channel))
                }, null, 8, je)
              ]))), 128))
            ])
          ]))), 128))
        ])
      ])) : x.value === "Synchronization" ? (s(), r("section", Oe, [
        e[16] || (e[16] = n("h3", null, "MIKUMARI リンク", -1)),
        n("button", {
          type: "button",
          disabled: m.value || !p.value,
          onClick: e[2] || (e[2] = (a) => w("read_sync"))
        }, "同期状態を読み出す", 8, Pe),
        D.value ? (s(), r("pre", Ke, i(D.value), 1)) : d("", !0)
      ])) : (s(), r("section", Ge, [
        e[21] || (e[21] = n("h3", null, "接続設定", -1)),
        n("form", {
          onSubmit: e[5] || (e[5] = Q((a) => w("configure", { host: C.value, mezzanine: z.value }), ["prevent"]))
        }, [
          n("label", null, [
            e[17] || (e[17] = h("ボード IPv4 ", -1)),
            T(n("input", {
              "onUpdate:modelValue": e[3] || (e[3] = (a) => C.value = a),
              placeholder: "192.168.10.10"
            }, null, 512), [
              [
                W,
                C.value,
                void 0,
                { trim: !0 }
              ]
            ])
          ]),
          n("label", null, [
            e[19] || (e[19] = h("HRTDC メザニン ", -1)),
            T(n("select", {
              "onUpdate:modelValue": e[4] || (e[4] = (a) => z.value = a)
            }, [...e[18] || (e[18] = [
              n("option", { value: "up" }, "Upper", -1),
              n("option", { value: "low" }, "Lower", -1),
              n("option", { value: "both" }, "両方", -1)
            ])], 512), [
              [G, z.value]
            ])
          ]),
          n("button", {
            type: "submit",
            disabled: m.value || !o.value.connected
          }, "適用", 8, Qe)
        ], 32),
        o.value.firmware === "Str-HRTDC" ? (s(), r(y, { key: 0 }, [
          e[20] || (e[20] = n("h3", null, "HRTDC 初期化", -1)),
          n("button", {
            type: "button",
            disabled: m.value || !p.value,
            onClick: le
          }, "リセットして初期化", 8, We),
          q.value ? (s(), r("p", Xe, i(q.value.state) + " " + i(q.value.error), 1)) : d("", !0),
          q.value?.slots ? (s(), r("ul", Je, [
            (s(!0), r(y, null, _(q.value.slots, (a, l) => (s(), r("li", { key: l }, i(l) + " · DDR " + i(a.ddr ? "OK" : "失敗") + " · LUT " + i(a.lut ? "OK" : "失敗"), 1))), 128))
          ])) : d("", !0)
        ], 64)) : d("", !0)
      ]))
    ]));
  }
};
function ea(U) {
  return me({
    setup() {
      return () => ce(Ye, { client: U });
    }
  });
}
export {
  ea as mount
};
