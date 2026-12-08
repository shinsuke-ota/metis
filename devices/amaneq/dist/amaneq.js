import { ref as c, computed as v, onMounted as re, onUnmounted as ie, openBlock as s, createElementBlock as r, createBlock as oe, resolveDynamicComponent as ue, withCtx as de, createTextVNode as f, toDisplayString as o, unref as E, createElementVNode as n, Fragment as q, renderList as x, createCommentVNode as d, withModifiers as L, withDirectives as U, vModelSelect as X, normalizeStyle as me, vModelText as J, defineComponent as ce, h as ve } from "vue";
const pe = '.amaneq-header,.amaneq-tabs,.amaneq-scaler-summary{display:flex;align-items:baseline;flex-wrap:wrap;gap:.25rem .75rem}.amaneq-header h2,.amaneq-header p,.amaneq-scaler-summary h3{margin:0}.amaneq-tabs{margin-block:.5rem}.amaneq-tabs button{padding:.3rem .55rem;background:#dce7ef;color:#172d3a}.amaneq-tabs button[aria-pressed=true]{background:#145780;color:#fff}.amaneq-scaler-summary{margin-block:.5rem;font-size:.79rem;font-variant-numeric:tabular-nums}.amaneq-scaler-summary label{margin-inline-start:auto}.amaneq-scaler-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.5rem;align-items:start}.amaneq-scaler{width:100%;table-layout:fixed;border-spacing:0;color:#172d3a;background:#f9fcfe;font-size:.72rem;font-variant-numeric:tabular-nums}.amaneq-scaler caption{text-align:left;padding:.2rem .35rem;color:#f6fcff;background:#174b62;font-weight:650}.amaneq-scaler thead{background:#dce9ef}.amaneq-scaler th,.amaneq-scaler td{text-align:right;white-space:nowrap;padding:0 .32rem;line-height:1.03rem}.amaneq-scaler th:first-child{text-align:left;width:3.5ch}.amaneq-scaler tbody tr{background-image:linear-gradient(to right,#a5dce2 var(--rate-width),transparent var(--rate-width))}.amaneq-scaler tbody tr:nth-child(2n){background-color:#eaf2f7}.amaneq-scaler tbody tr:hover{outline:1px solid #145780;outline-offset:-1px}body:has(.amaneq-scaler-grid){padding-block:.75rem}main:has(.amaneq-scaler-grid)>h1{margin:0;font-size:1.2rem}main:has(.amaneq-scaler-grid)>p{margin-block:.2rem .55rem}main:has(.amaneq-scaler-grid) .device-tabs button{padding-block:.35rem}main:has(.amaneq-scaler-grid) .device-panel{padding-top:.5rem}.amaneq-mask-actions{display:flex;align-items:center;flex-wrap:wrap;gap:.3rem .55rem;margin-block:.35rem;font-size:.82rem}.amaneq-mask-actions h3,.amaneq-mask-note{margin:.3rem 0}.amaneq-mask-note{font-size:.8rem}.amaneq-mask-actions button{padding:.3rem .55rem}.amaneq-mask-actions button:disabled{opacity:.55;cursor:default}.amaneq-mask-groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,28rem),1fr));gap:.55rem}.amaneq-mask-groups fieldset{min-width:0;margin:0;padding:.35rem .5rem .5rem;border:1px solid #afc6d2;border-radius:.4rem}.amaneq-mask-groups legend{font-weight:650}.amaneq-mask-channels{display:grid;grid-template-columns:repeat(auto-fit,minmax(5rem,1fr));gap:.25rem}.amaneq-mask-channel{display:flex;align-items:center;justify-content:space-between;gap:.25rem;padding:.15rem .25rem;border-radius:.25rem;background:#f8fbfd;font-size:.75rem}.amaneq-mask-switch{position:relative;width:2rem;height:1.1rem;padding:0;border:1px solid transparent;border-radius:1rem;background:#ad582d}.amaneq-mask-switch:after{content:"";position:absolute;top:.12rem;left:.14rem;width:.72rem;height:.72rem;border-radius:50%;background:#fff}.amaneq-mask-switch[aria-checked=true]{background:#237854}.amaneq-mask-switch[aria-checked=true]:after{transform:translate(.84rem)}.amaneq-mask-switch[data-known=false]{background:#75858e;opacity:.55}.amaneq-mask-switch[data-known=false]:after{display:none}.amaneq-mask-switch[data-pending=true]{animation:amaneq-pending-switch 1.6s ease-in-out infinite}@keyframes amaneq-pending-switch{50%{opacity:.35}}@media(prefers-reduced-motion:reduce){.amaneq-mask-switch[data-pending=true]{animation:none;background-image:repeating-linear-gradient(135deg,transparent 0 3px,#ffffff65 3px 5px)}}', fe = { class: "amaneq" }, be = { class: "amaneq-header" }, he = {
  "aria-label": "AMANEQ",
  class: "amaneq-tabs"
}, ke = ["aria-pressed", "onClick"], ge = {
  key: 0,
  role: "alert"
}, ye = { key: 1 }, qe = { class: "amaneq-scaler-summary" }, we = { key: 0 }, _e = ["value", "disabled"], xe = ["disabled"], Ce = { key: 1 }, ze = {
  key: 0,
  value: "up"
}, Se = {
  key: 1,
  value: "low"
}, De = { key: 0 }, He = {
  key: 1,
  role: "status"
}, Me = {
  key: 2,
  class: "amaneq-scaler-grid"
}, Te = { key: 0 }, $e = { scope: "row" }, Ue = { key: 2 }, Ae = { class: "amaneq-mask-actions" }, Ne = ["disabled"], Ve = ["disabled"], Ie = { key: 0 }, Re = {
  key: 0,
  role: "status"
}, Ee = {
  key: 1,
  class: "amaneq-mask-note"
}, Le = { class: "amaneq-mask-groups" }, je = { class: "amaneq-mask-actions" }, Be = ["onSubmit"], Fe = ["onUpdate:modelValue", "disabled"], Oe = ["disabled"], Pe = {
  key: 0,
  role: "status"
}, Ke = { class: "amaneq-mask-channels" }, Ge = ["aria-label", "aria-checked", "aria-description", "data-pending", "data-known", "disabled", "onClick"], Qe = { key: 3 }, We = ["disabled"], Xe = {
  key: 0,
  style: { "white-space": "pre-wrap" }
}, Je = { key: 4 }, Ye = ["disabled"], Ze = ["disabled"], ea = {
  key: 0,
  role: "status"
}, aa = { key: 1 }, ta = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(A) {
    const j = A, i = c({}), z = c(""), S = c("up"), w = c(null), C = c("Scalers"), h = c("all"), g = c(/* @__PURE__ */ new Map()), k = c({}), D = c(""), H = c(""), N = c(!1);
    let B, F = !1;
    const b = v(() => i.value.channels ?? []), Y = v(() => b.value.filter((t) => h.value === "all" || t.slot === h.value));
    function O(t) {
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
    const M = v(() => O(Y.value)), Z = v(() => O(b.value)), u = v(() => p.value && Array.isArray(i.value.masked_channels) ? new Set(i.value.masked_channels) : null), T = v(() => u.value ? [...g.value].filter(
      ([t, e]) => u.value.has(t) !== e
    ) : []), $ = v(() => Math.max(0, ...b.value.map(({ rate: t }) => t ?? 0))), P = v(() => b.value.length > 0 && b.value.every(({ rate: t }) => t != null) ? b.value.reduce((t, { rate: e }) => t + e, 0) : null), _ = v(() => i.value.initialization), m = v(() => N.value || ["queued", "running"].includes(_.value?.state)), p = v(() => i.value.connected && i.value.online), V = new Intl.NumberFormat("ja-JP", { maximumFractionDigits: 1 }), K = (t) => t == null ? "—" : `${V.format(t)} Hz`, ee = ["Scalers", "TDC Settings", "Synchronization", "Diagnostics"];
    async function y(t, e) {
      N.value = !0, D.value = "";
      try {
        const a = await j.client.request(t, e);
        if (t === "configure" && (g.value.clear(), k.value = {}, H.value = "", h.value = "all"), t === "initialize" && i.value.initialization?.id !== a.id && (i.value = { ...i.value, initialization: a }), t === "set_scaler_interval" && (i.value = { ...i.value, scaler_interval: a.scaler_interval }, w.value = null), t === "read_sync" && (H.value = a.report), Array.isArray(a.masked_channels) && (i.value = { ...i.value, masked_channels: a.masked_channels }, t === "apply_mask"))
          for (const [l, W] of g.value)
            a.masked_channels.includes(l) === W && g.value.delete(l);
      } catch (a) {
        D.value = a.message, t === "apply_mask" && (i.value = { ...i.value, masked_channels: null });
      } finally {
        N.value = !1;
      }
    }
    function ae(t) {
      return u.value ? `0x${t.rows.reduce((a, { channel: l }) => u.value.has(l) ? a + 2 ** (l - t.first) : a, 0).toString(16).toUpperCase().padStart(8, "0")}` : "未取得";
    }
    function I(t = "") {
      const e = t.trim();
      return /^(?:0x)?[0-9a-f]{1,8}$/i.test(e) ? Number.parseInt(e, 16) : null;
    }
    function R(t) {
      return g.value.get(t) ?? u.value?.has(t);
    }
    function G(t) {
      return u.value != null && R(t) !== u.value.has(t);
    }
    function Q(t, e) {
      e === u.value.has(t) ? g.value.delete(t) : g.value.set(t, e);
    }
    function te(t) {
      const e = I(k.value[t.first]);
      if (!(e == null || !u.value || m.value)) {
        for (const { channel: a } of t.rows)
          Q(a, !!(e & 1 << a - t.first));
        delete k.value[t.first];
      }
    }
    function ne() {
      const t = [], e = [];
      for (const [a, l] of T.value)
        (l ? t : e).push(a);
      !m.value && t.length + e.length && y("apply_mask", { mask: t, unmask: e });
    }
    function le(t) {
      C.value = t, t === "TDC Settings" && p.value && !m.value && y("read_mask");
    }
    function se() {
      window.confirm(`${i.value.host} の本体とメザニンをリセットして初期化しますか？`) && y("initialize");
    }
    return re(() => {
      B = j.client.subscribe("amaneq", (t) => {
        if (!t.connected) {
          i.value = { ...i.value, connected: !1 };
          return;
        }
        F || (z.value = t.host ?? "", S.value = t.mezzanine ?? "up", F = !0), i.value = t, h.value !== "all" && !b.value.some((e) => e.slot === h.value) && (h.value = "all");
      });
    }), ie(() => B?.()), (t, e) => (s(), r("article", fe, [
      (s(), oe(ue("style"), null, {
        default: de(() => [
          f(o(E(pe)), 1)
        ]),
        _: 1
      })),
      n("header", be, [
        e[8] || (e[8] = n("h2", null, "AMANEQ", -1)),
        n("p", null, o(i.value.firmware ?? (i.value.firmware_id == null ? "FW 未取得" : "未対応 FW")) + " " + o(i.value.version) + " · " + o(i.value.host || "未設定") + " · " + o(p.value ? "RBCP 応答あり" : "未接続・読出し異常"), 1)
      ]),
      n("nav", he, [
        (s(), r(q, null, x(ee, (a) => n("button", {
          key: a,
          type: "button",
          "aria-pressed": C.value === a,
          onClick: (l) => le(a)
        }, o(a), 9, ke)), 64))
      ]),
      D.value || i.value.error ? (s(), r("p", ge, o(D.value || i.value.error), 1)) : d("", !0),
      C.value === "Scalers" ? (s(), r("section", ye, [
        n("div", qe, [
          e[13] || (e[13] = n("h3", null, "フリーラン入力レート", -1)),
          n("span", null, [
            e[9] || (e[9] = f("全入力合計 ", -1)),
            n("b", null, o(p.value ? K(P.value) : "—"), 1)
          ]),
          p.value && $.value > 0 ? (s(), r("span", we, "横棒の上限 " + o(K($.value)), 1)) : d("", !0),
          n("form", {
            onSubmit: e[1] || (e[1] = L((a) => y("set_scaler_interval", { seconds: w.value }), ["prevent"]))
          }, [
            n("label", null, [
              e[10] || (e[10] = f("更新周期 (秒) ", -1)),
              n("input", {
                type: "number",
                min: "1",
                max: "60",
                step: "any",
                required: "",
                value: w.value ?? i.value.scaler_interval ?? 1,
                onInput: e[0] || (e[0] = (a) => w.value = a.target.valueAsNumber),
                style: { width: "4.5em" },
                disabled: m.value || !i.value.connected
              }, null, 40, _e)
            ]),
            n("button", {
              type: "submit",
              disabled: m.value || !i.value.connected || !(w.value >= 1 && w.value <= 60)
            }, "設定", 8, xe)
          ], 32),
          i.value.firmware === "Str-HRTDC" && M.value.length !== 0 ? (s(), r("label", Ce, [
            e[12] || (e[12] = f(" メザニン ", -1)),
            U(n("select", {
              "onUpdate:modelValue": e[2] || (e[2] = (a) => h.value = a)
            }, [
              e[11] || (e[11] = n("option", { value: "all" }, "全スロット", -1)),
              b.value.some((a) => a.slot === "up") ? (s(), r("option", ze, "Upper")) : d("", !0),
              b.value.some((a) => a.slot === "low") ? (s(), r("option", Se, "Lower")) : d("", !0)
            ], 512), [
              [X, h.value]
            ])
          ])) : d("", !0)
        ]),
        !p.value || !M.value.length ? (s(), r("p", De, "スケーラーデータを待っています。")) : P.value == null ? (s(), r("p", He, o(Object.values(i.value.scaler_frames ?? {}).some((a) => a.delta === 0) ? "ハートビートフレーム番号の更新待ち" : "次のラッチからレートを計算します"), 1)) : d("", !0),
        p.value && M.value.length ? (s(), r("div", Me, [
          (s(!0), r(q, null, x(M.value, (a) => (s(), r("table", {
            key: a.first,
            class: "amaneq-scaler"
          }, [
            n("caption", null, [
              f("CH " + o(a.first) + "–" + o(a.first + 31) + " ", 1),
              a.label ? (s(), r("span", Te, "· " + o(a.label), 1)) : d("", !0)
            ]),
            e[14] || (e[14] = n("thead", null, [
              n("tr", null, [
                n("th", { scope: "col" }, "CH"),
                n("th", { scope: "col" }, "積算値"),
                n("th", { scope: "col" }, "レート (Hz)")
              ])
            ], -1)),
            n("tbody", null, [
              (s(!0), r(q, null, x(a.rows, (l) => (s(), r("tr", {
                key: l.channel,
                style: me({ "--rate-width": $.value > 0 ? `${100 * (l.rate ?? 0) / $.value}%` : "0%" })
              }, [
                n("th", $e, o(l.channel), 1),
                n("td", null, o(E(V).format(l.count)), 1),
                n("td", null, o(l.rate == null ? "—" : E(V).format(l.rate)), 1)
              ], 4))), 128))
            ])
          ]))), 128))
        ])) : d("", !0)
      ])) : C.value === "TDC Settings" ? (s(), r("section", Ue, [
        n("div", Ae, [
          e[16] || (e[16] = n("h3", null, "TDC マスク", -1)),
          n("button", {
            type: "button",
            disabled: m.value || !p.value,
            onClick: e[3] || (e[3] = (a) => y("read_mask"))
          }, "再読出し", 8, Ne),
          n("button", {
            class: "amaneq-mask-apply",
            type: "button",
            disabled: m.value || !T.value.length,
            onClick: ne
          }, [
            e[15] || (e[15] = f("適用", -1)),
            T.value.length ? (s(), r("span", Ie, " (" + o(T.value.length) + ")", 1)) : d("", !0)
          ], 8, Ve),
          u.value ? (s(), r("span", Ee, "ON＝TDC 出力有効")) : (s(), r("span", Re, "未取得"))
        ]),
        n("div", Le, [
          (s(!0), r(q, null, x(Z.value, (a) => (s(), r("fieldset", {
            key: a.first
          }, [
            n("legend", null, "CH " + o(a.first) + "–" + o(a.first + 31) + " " + o(a.label ?? ""), 1),
            n("div", je, [
              e[17] || (e[17] = f("現在値 ", -1)),
              n("code", null, o(ae(a)), 1)
            ]),
            n("form", {
              class: "amaneq-mask-actions",
              onSubmit: L((l) => te(a), ["prevent"])
            }, [
              n("label", null, [
                e[18] || (e[18] = f("HEX ", -1)),
                U(n("input", {
                  title: "最下位ビットが先頭 CH。1 は無効、0 は有効",
                  "onUpdate:modelValue": (l) => k.value[a.first] = l,
                  type: "text",
                  size: "10",
                  maxlength: "10",
                  placeholder: "0x00000000",
                  autocomplete: "off",
                  spellcheck: "false",
                  disabled: m.value
                }, null, 8, Fe), [
                  [J, k.value[a.first]]
                ])
              ]),
              n("button", {
                type: "submit",
                disabled: m.value || !u.value || I(k.value[a.first]) == null
              }, "確定", 8, Oe),
              k.value[a.first]?.trim() ? (s(), r("span", Pe, o(I(k.value[a.first]) == null ? "HEX は最大8桁" : ""), 1)) : d("", !0)
            ], 40, Be),
            n("div", Ke, [
              (s(!0), r(q, null, x(a.rows, (l) => (s(), r("div", {
                key: l.channel,
                class: "amaneq-mask-channel"
              }, [
                n("span", null, o(l.channel), 1),
                n("button", {
                  type: "button",
                  role: "switch",
                  class: "amaneq-mask-switch",
                  "aria-label": `CH ${l.channel} TDC 出力`,
                  "aria-checked": R(l.channel) === !1,
                  "aria-description": u.value ? G(l.channel) ? "未適用" : void 0 : "未取得",
                  "data-pending": G(l.channel),
                  "data-known": u.value != null,
                  disabled: m.value || !u.value,
                  onClick: (W) => Q(l.channel, !R(l.channel))
                }, null, 8, Ge)
              ]))), 128))
            ])
          ]))), 128))
        ])
      ])) : C.value === "Synchronization" ? (s(), r("section", Qe, [
        e[19] || (e[19] = n("h3", null, "MIKUMARI リンク", -1)),
        n("button", {
          type: "button",
          disabled: m.value || !p.value,
          onClick: e[4] || (e[4] = (a) => y("read_sync"))
        }, "同期状態を読み出す", 8, We),
        H.value ? (s(), r("pre", Xe, o(H.value), 1)) : d("", !0)
      ])) : (s(), r("section", Je, [
        e[24] || (e[24] = n("h3", null, "接続設定", -1)),
        n("form", {
          onSubmit: e[7] || (e[7] = L((a) => y("configure", { host: z.value, mezzanine: S.value }), ["prevent"]))
        }, [
          n("label", null, [
            e[20] || (e[20] = f("ボード IPv4 ", -1)),
            U(n("input", {
              "onUpdate:modelValue": e[5] || (e[5] = (a) => z.value = a),
              placeholder: "192.168.10.10"
            }, null, 512), [
              [
                J,
                z.value,
                void 0,
                { trim: !0 }
              ]
            ])
          ]),
          n("label", null, [
            e[22] || (e[22] = f("HRTDC メザニン ", -1)),
            U(n("select", {
              "onUpdate:modelValue": e[6] || (e[6] = (a) => S.value = a)
            }, [...e[21] || (e[21] = [
              n("option", { value: "up" }, "Upper", -1),
              n("option", { value: "low" }, "Lower", -1),
              n("option", { value: "both" }, "両方", -1)
            ])], 512), [
              [X, S.value]
            ])
          ]),
          n("button", {
            type: "submit",
            disabled: m.value || !i.value.connected
          }, "適用", 8, Ye)
        ], 32),
        i.value.firmware === "Str-HRTDC" ? (s(), r(q, { key: 0 }, [
          e[23] || (e[23] = n("h3", null, "HRTDC 初期化", -1)),
          n("button", {
            type: "button",
            disabled: m.value || !p.value,
            onClick: se
          }, "リセットして初期化", 8, Ze),
          _.value ? (s(), r("p", ea, o(_.value.state) + " " + o(_.value.error), 1)) : d("", !0),
          _.value?.slots ? (s(), r("ul", aa, [
            (s(!0), r(q, null, x(_.value.slots, (a, l) => (s(), r("li", { key: l }, o(l) + " · DDR " + o(a.ddr ? "OK" : "失敗") + " · LUT " + o(a.lut ? "OK" : "失敗"), 1))), 128))
          ])) : d("", !0)
        ], 64)) : d("", !0)
      ]))
    ]));
  }
};
function la(A) {
  return ce({
    setup() {
      return () => ve(ta, { client: A });
    }
  });
}
export {
  la as mount
};
