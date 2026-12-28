import { ref as f, computed as b, onMounted as ge, onUnmounted as ye, openBlock as r, createElementBlock as i, createBlock as _e, resolveDynamicComponent as we, withCtx as qe, createTextVNode as v, toDisplayString as o, unref as K, createElementVNode as a, Fragment as k, renderList as g, createCommentVNode as m, withDirectives as z, vModelSelect as Q, vModelText as W, withModifiers as X, normalizeStyle as xe, defineComponent as Ce, h as Se } from "vue";
const De = '.amaneq-header,.amaneq-tabs,.amaneq-scaler-summary{display:flex;align-items:baseline;flex-wrap:wrap;gap:.25rem .75rem}.amaneq-header h2,.amaneq-header p,.amaneq-scaler-summary h3{margin:0}.amaneq-tabs{margin-block:.5rem}.amaneq-tabs button{padding:.3rem .55rem;background:#dce7ef;color:#172d3a}.amaneq-tabs button[aria-pressed=true]{background:#145780;color:#fff}.amaneq-scaler-summary{margin-block:.5rem;font-size:.79rem;font-variant-numeric:tabular-nums}.amaneq-scaler-summary label{margin-inline-start:auto}.amaneq-rate-limit{width:7em}.amaneq-scaler-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.5rem;align-items:start}.amaneq-scaler{width:100%;table-layout:fixed;border-spacing:0;color:#172d3a;background:#f9fcfe;font-size:.72rem;font-variant-numeric:tabular-nums}.amaneq-scaler caption{text-align:left;padding:.2rem .35rem;color:#f6fcff;background:#174b62;font-weight:650}.amaneq-scaler thead{background:#dce9ef}.amaneq-scaler th,.amaneq-scaler td{text-align:right;white-space:nowrap;padding:0 .32rem;line-height:1.03rem}.amaneq-scaler th:first-child{text-align:left;width:3.5ch}.amaneq-scaler tbody tr{background-image:linear-gradient(to right,#a5dce2 var(--rate-width),transparent var(--rate-width))}.amaneq-scaler tbody tr:nth-child(2n){background-color:#eaf2f7}.amaneq-scaler tbody tr:hover{outline:1px solid #145780;outline-offset:-1px}.amaneq-mask-actions{display:flex;align-items:center;flex-wrap:wrap;gap:.3rem .55rem;margin-block:.35rem;font-size:.82rem}.amaneq-mask-actions h3,.amaneq-mask-note{margin:.3rem 0}.amaneq-mask-note{font-size:.8rem}.amaneq-mask-actions button{padding:.3rem .55rem}.amaneq-mask-actions button:disabled{opacity:.55;cursor:default}.amaneq-mask-groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,28rem),1fr));gap:.55rem}.amaneq-mask-groups fieldset{min-width:0;margin:0;padding:.35rem .5rem .5rem;border:1px solid #afc6d2;border-radius:.4rem}.amaneq-mask-groups legend{font-weight:650}.amaneq-mask-channels{display:grid;grid-template-columns:repeat(auto-fit,minmax(5rem,1fr));gap:.25rem}.amaneq-mask-channel{display:flex;align-items:center;justify-content:space-between;gap:.25rem;padding:.15rem .25rem;border-radius:.25rem;background:#f8fbfd;font-size:.75rem}.amaneq-mask-switch{position:relative;width:2rem;height:1.1rem;padding:0;border:1px solid transparent;border-radius:1rem;background:#ad582d}.amaneq-mask-switch:after{content:"";position:absolute;top:.12rem;left:.14rem;width:.72rem;height:.72rem;border-radius:50%;background:#fff}.amaneq-mask-switch[aria-checked=true]{background:#237854}.amaneq-mask-switch[aria-checked=true]:after{transform:translate(.84rem)}.amaneq-mask-switch[data-known=false]{background:#75858e;opacity:.55}.amaneq-mask-switch[data-known=false]:after{display:none}.amaneq-mask-switch[data-pending=true]{animation:amaneq-pending-switch 1.6s ease-in-out infinite}@keyframes amaneq-pending-switch{50%{opacity:.35}}@media(prefers-reduced-motion:reduce){.amaneq-mask-switch[data-pending=true]{animation:none;background-image:repeating-linear-gradient(135deg,transparent 0 3px,#ffffff65 3px 5px)}}', ze = { class: "amaneq" }, Me = { class: "amaneq-header" }, He = {
  "aria-label": "AMANEQ",
  class: "amaneq-tabs"
}, Te = ["aria-pressed", "onClick"], $e = {
  key: 0,
  role: "alert"
}, Ne = { key: 1 }, Ue = { class: "amaneq-scaler-summary" }, Ve = ["placeholder"], Ae = ["value", "disabled"], Fe = ["disabled"], Ie = { key: 0 }, Oe = {
  key: 0,
  value: "up"
}, Re = {
  key: 1,
  value: "low"
}, Le = { key: 0 }, je = {
  key: 1,
  role: "status"
}, Ee = {
  key: 2,
  class: "amaneq-scaler-grid"
}, Be = { key: 0 }, Pe = ["data-over-limit"], Ge = { scope: "row" }, Ke = {
  key: 0,
  title: "表示上限を超過",
  "aria-label": "表示上限を超過"
}, Qe = { key: 2 }, We = { class: "amaneq-mask-actions" }, Xe = ["disabled"], Je = ["disabled"], Ye = { key: 0 }, Ze = {
  key: 0,
  role: "status"
}, et = {
  key: 1,
  class: "amaneq-mask-note"
}, tt = { class: "amaneq-mask-groups" }, at = { class: "amaneq-mask-actions" }, lt = ["onSubmit"], nt = ["onUpdate:modelValue", "disabled"], st = ["disabled"], rt = {
  key: 0,
  role: "status"
}, it = { class: "amaneq-mask-channels" }, ot = ["aria-label", "aria-checked", "aria-description", "data-pending", "data-known", "disabled", "onClick"], ut = {
  key: 0,
  class: "amaneq-registers"
}, dt = { class: "amaneq-mask-actions" }, mt = ["disabled"], vt = { class: "amaneq-mask-actions" }, ct = {
  key: 0,
  role: "status"
}, ft = ["checked", "disabled", "onChange"], pt = ["value", "disabled", "onChange"], bt = ["value"], kt = { key: 2 }, ht = ["max", "value", "disabled", "onInput"], gt = {
  key: 3,
  class: "amaneq-mask-note"
}, yt = ["disabled", "onClick"], _t = {
  key: 3,
  "data-tab": "sync"
}, wt = ["disabled"], qt = ["disabled"], xt = ["disabled"], Ct = {
  key: 0,
  style: { "white-space": "pre-wrap" }
}, St = { key: 4 }, Dt = {
  key: 0,
  role: "status"
}, zt = {
  key: 1,
  class: "amaneq-xadc"
}, Mt = { scope: "row" }, Ht = { key: 0 }, Tt = ["disabled"], $t = ["disabled"], Nt = {
  key: 0,
  role: "status"
}, Ut = { key: 1 }, Vt = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(I) {
    const J = I, s = f({}), $ = f(""), N = f("up"), S = f(null), O = f("linear"), M = f(null), H = f("Scalers"), _ = f("all"), x = f(/* @__PURE__ */ new Map()), w = f({}), T = f(""), U = f(""), R = f(!1);
    let Y, Z = !1;
    const y = b(() => s.value.channels ?? []), re = b(() => y.value.filter((l) => _.value === "all" || l.slot === _.value));
    function ee(l) {
      const e = /* @__PURE__ */ new Map();
      for (const t of l) {
        const n = Math.floor(t.channel / 32) * 32;
        e.has(n) || e.set(n, []), e.get(n).push(t);
      }
      return [...e].map(([t, n]) => ({
        first: t,
        rows: n,
        label: { up: "Upper", low: "Lower" }[n[0].slot]
      }));
    }
    const V = b(() => ee(re.value)), ie = b(() => ee(y.value)), c = b(() => h.value && Array.isArray(s.value.masked_channels) ? new Set(s.value.masked_channels) : null), A = b(() => c.value ? [...x.value].filter(
      ([l, e]) => c.value.has(l) !== e
    ) : []), L = b(() => Math.max(0, ...y.value.map(({ rate: l }) => l ?? 0))), j = b(() => Number.isFinite(M.value) && M.value > 0 ? M.value : L.value);
    function oe(l, e, t) {
      if (!(l > 0 && e > 0)) return "0%";
      const n = Math.min(l, e);
      return `${100 * (t === "log" ? Math.log1p(n) / Math.log1p(e) : n / e)}%`;
    }
    const te = b(() => y.value.length > 0 && y.value.every(({ rate: l }) => l != null) ? y.value.reduce((l, { rate: e }) => l + e, 0) : null), D = b(() => s.value.initialization), d = b(() => R.value || ["queued", "running"].includes(D.value?.state)), h = b(() => s.value.connected && s.value.online), E = new Intl.NumberFormat("ja-JP", { maximumFractionDigits: 1 }), ue = (l) => l == null ? "—" : `${E.format(l)} Hz`, de = ["Scalers", "TDC Settings", "Synchronization", "Diagnostics"];
    async function p(l, e) {
      R.value = !0, T.value = "";
      try {
        const t = await J.client.request(l, e);
        if (l === "configure" && (x.value.clear(), w.value = {}, U.value = "", _.value = "all"), l === "initialize" && s.value.initialization?.id !== t.id && (s.value = { ...s.value, initialization: t }), l === "set_scaler_interval" && (s.value = { ...s.value, scaler_interval: t.scaler_interval }, S.value = null), l === "read_sync" && (U.value = t.report), l === "set_hbf_state" && (s.value = { ...s.value, hbf_state: t.hbf_state }), t && "tdc_registers" in t && (s.value = { ...s.value, tdc_registers: t.tdc_registers }), Array.isArray(t.masked_channels) && (s.value = { ...s.value, masked_channels: t.masked_channels }, l === "apply_mask"))
          for (const [n, u] of x.value)
            t.masked_channels.includes(n) === u && x.value.delete(n);
      } catch (t) {
        T.value = t.message, l === "apply_mask" && (s.value = { ...s.value, masked_channels: null });
      } finally {
        R.value = !1;
      }
    }
    function me(l) {
      return c.value ? `0x${l.rows.reduce((t, { channel: n }) => c.value.has(n) ? t + 2 ** (n - l.first) : t, 0).toString(16).toUpperCase().padStart(8, "0")}` : "未取得";
    }
    function B(l = "") {
      const e = l.trim();
      return /^(?:0x)?[0-9a-f]{1,8}$/i.test(e) ? Number.parseInt(e, 16) : null;
    }
    function P(l) {
      return x.value.get(l) ?? c.value?.has(l);
    }
    function ae(l) {
      return c.value != null && P(l) !== c.value.has(l);
    }
    function le(l, e) {
      e === c.value.has(l) ? x.value.delete(l) : x.value.set(l, e);
    }
    function ve(l) {
      const e = B(w.value[l.first]);
      if (!(e == null || !c.value || d.value)) {
        for (const { channel: t } of l.rows)
          le(t, !!(e & 1 << t - l.first));
        delete w.value[l.first];
      }
    }
    function ce() {
      const l = [], e = [];
      for (const [t, n] of A.value)
        (n ? l : e).push(t);
      !d.value && l.length + e.length && p("apply_mask", { mask: l, unmask: e });
    }
    function fe(l) {
      H.value = l, l === "TDC Settings" && h.value && !d.value && p("read_mask").then(() => p("read_tdc_registers"));
    }
    const C = f({});
    function ne(l) {
      const e = Object.values(s.value.tdc_registers?.[l] ?? {});
      return e.length && e.every((t) => t === e[0]) ? e[0] : null;
    }
    function q(l) {
      return C.value[l] ?? ne(l) ?? 0;
    }
    function F(l) {
      return l.write_only ? h.value : !!s.value.tdc_registers;
    }
    function se(l, e) {
      C.value = { ...C.value, [l]: e };
    }
    function pe(l, e) {
      const t = q(l);
      return Number.isInteger(t) && t >= 0 && t <= e.max;
    }
    function be(l, e) {
      C.value = { ...C.value, [l]: q(l) ^ e };
    }
    async function ke(l) {
      if (await p("write_tdc_register", { name: l, value: q(l) }), !T.value) {
        const e = { ...C.value };
        delete e[l], C.value = e;
      }
    }
    function he() {
      window.confirm(`${s.value.host} の本体とメザニンをリセットして初期化しますか？`) && p("initialize");
    }
    return ge(() => {
      Y = J.client.subscribe("amaneq", (l) => {
        if (!l.connected) {
          s.value = { ...s.value, connected: !1 };
          return;
        }
        Z || ($.value = l.host ?? "", N.value = l.mezzanine ?? "up", Z = !0), s.value = l, _.value !== "all" && !y.value.some((e) => e.slot === _.value) && (_.value = "all");
      });
    }), ye(() => Y?.()), (l, e) => (r(), i("article", ze, [
      (r(), _e(we("style"), null, {
        default: qe(() => [
          v(o(K(De)), 1)
        ]),
        _: 1
      })),
      a("header", Me, [
        e[13] || (e[13] = a("h2", null, "AMANEQ", -1)),
        a("p", null, o(s.value.firmware ?? (s.value.firmware_id == null ? "FW 未取得" : "未対応 FW")) + " " + o(s.value.version) + " · " + o(s.value.host || "未設定") + " · " + o(h.value ? "RBCP 応答あり" : "未接続・読出し異常"), 1)
      ]),
      a("nav", He, [
        (r(), i(k, null, g(de, (t) => a("button", {
          key: t,
          type: "button",
          "aria-pressed": H.value === t,
          onClick: (n) => fe(t)
        }, o(t), 9, Te)), 64))
      ]),
      T.value || s.value.error ? (r(), i("p", $e, o(T.value || s.value.error), 1)) : m("", !0),
      H.value === "Scalers" ? (r(), i("section", Ne, [
        a("div", Ue, [
          e[21] || (e[21] = a("h3", null, "フリーラン入力レート", -1)),
          a("span", null, [
            e[14] || (e[14] = v("全入力合計 ", -1)),
            a("b", null, o(h.value ? ue(te.value) : "—"), 1)
          ]),
          a("label", null, [
            e[16] || (e[16] = v("表示 ", -1)),
            z(a("select", {
              "onUpdate:modelValue": e[0] || (e[0] = (t) => O.value = t)
            }, [...e[15] || (e[15] = [
              a("option", { value: "linear" }, "線形", -1),
              a("option", { value: "log" }, "対数", -1)
            ])], 512), [
              [Q, O.value]
            ])
          ]),
          a("label", null, [
            e[17] || (e[17] = v("上限 (Hz) ", -1)),
            z(a("input", {
              "onUpdate:modelValue": e[1] || (e[1] = (t) => M.value = t),
              type: "number",
              min: "0",
              step: "any",
              placeholder: L.value > 0 ? String(L.value.toPrecision(4)) : "自動",
              title: "空欄または 0 で自動",
              class: "amaneq-rate-limit"
            }, null, 8, Ve), [
              [
                W,
                M.value,
                void 0,
                { number: !0 }
              ]
            ])
          ]),
          a("form", {
            onSubmit: e[3] || (e[3] = X((t) => p("set_scaler_interval", { seconds: S.value }), ["prevent"]))
          }, [
            a("label", null, [
              e[18] || (e[18] = v("更新周期 (秒) ", -1)),
              a("input", {
                type: "number",
                min: "1",
                max: "60",
                step: "any",
                required: "",
                value: S.value ?? s.value.scaler_interval ?? 1,
                onInput: e[2] || (e[2] = (t) => S.value = t.target.valueAsNumber),
                style: { width: "4.5em" },
                disabled: d.value || !s.value.connected
              }, null, 40, Ae)
            ]),
            a("button", {
              type: "submit",
              disabled: d.value || !s.value.connected || !(S.value >= 1 && S.value <= 60)
            }, "設定", 8, Fe)
          ], 32),
          s.value.firmware === "Str-HRTDC" && V.value.length !== 0 ? (r(), i("label", Ie, [
            e[20] || (e[20] = v(" メザニン ", -1)),
            z(a("select", {
              "onUpdate:modelValue": e[4] || (e[4] = (t) => _.value = t)
            }, [
              e[19] || (e[19] = a("option", { value: "all" }, "全スロット", -1)),
              y.value.some((t) => t.slot === "up") ? (r(), i("option", Oe, "Upper")) : m("", !0),
              y.value.some((t) => t.slot === "low") ? (r(), i("option", Re, "Lower")) : m("", !0)
            ], 512), [
              [Q, _.value]
            ])
          ])) : m("", !0)
        ]),
        !h.value || !V.value.length ? (r(), i("p", Le, "スケーラーデータを待っています。")) : te.value == null ? (r(), i("p", je, o(Object.values(s.value.scaler_frames ?? {}).some((t) => t.delta === 0) ? "ハートビートフレーム番号の更新待ち" : "次のラッチからレートを計算します"), 1)) : m("", !0),
        h.value && V.value.length ? (r(), i("div", Ee, [
          (r(!0), i(k, null, g(V.value, (t) => (r(), i("table", {
            key: t.first,
            class: "amaneq-scaler"
          }, [
            a("caption", null, [
              v("CH " + o(t.first) + "–" + o(t.first + 31) + " ", 1),
              t.label ? (r(), i("span", Be, "· " + o(t.label), 1)) : m("", !0)
            ]),
            e[22] || (e[22] = a("thead", null, [
              a("tr", null, [
                a("th", { scope: "col" }, "CH"),
                a("th", { scope: "col" }, "積算値"),
                a("th", { scope: "col" }, "レート (Hz)")
              ])
            ], -1)),
            a("tbody", null, [
              (r(!0), i(k, null, g(t.rows, (n) => (r(), i("tr", {
                key: n.channel,
                style: xe({ "--rate-width": oe(n.rate, j.value, O.value) }),
                "data-over-limit": n.rate > j.value
              }, [
                a("th", Ge, o(n.channel), 1),
                a("td", null, o(K(E).format(n.count)), 1),
                a("td", null, [
                  n.rate > j.value ? (r(), i("span", Ke, "▸ ")) : m("", !0),
                  v(o(n.rate == null ? "—" : K(E).format(n.rate)), 1)
                ])
              ], 12, Pe))), 128))
            ])
          ]))), 128))
        ])) : m("", !0)
      ])) : H.value === "TDC Settings" ? (r(), i("section", Qe, [
        a("div", We, [
          e[24] || (e[24] = a("h3", null, "TDC マスク", -1)),
          a("button", {
            type: "button",
            disabled: d.value || !h.value,
            onClick: e[5] || (e[5] = (t) => p("read_mask"))
          }, "再読出し", 8, Xe),
          a("button", {
            class: "amaneq-mask-apply",
            type: "button",
            disabled: d.value || !A.value.length,
            onClick: ce
          }, [
            e[23] || (e[23] = v("適用", -1)),
            A.value.length ? (r(), i("span", Ye, " (" + o(A.value.length) + ")", 1)) : m("", !0)
          ], 8, Je),
          c.value ? (r(), i("span", et, "ON＝TDC 出力有効")) : (r(), i("span", Ze, "未取得"))
        ]),
        a("div", tt, [
          (r(!0), i(k, null, g(ie.value, (t) => (r(), i("fieldset", {
            key: t.first
          }, [
            a("legend", null, "CH " + o(t.first) + "–" + o(t.first + 31) + " " + o(t.label ?? ""), 1),
            a("div", at, [
              e[25] || (e[25] = v("現在値 ", -1)),
              a("code", null, o(me(t)), 1)
            ]),
            a("form", {
              class: "amaneq-mask-actions",
              onSubmit: X((n) => ve(t), ["prevent"])
            }, [
              a("label", null, [
                e[26] || (e[26] = v("HEX ", -1)),
                z(a("input", {
                  title: "最下位ビットが先頭 CH。1 は無効、0 は有効",
                  "onUpdate:modelValue": (n) => w.value[t.first] = n,
                  type: "text",
                  size: "10",
                  maxlength: "10",
                  placeholder: "0x00000000",
                  autocomplete: "off",
                  spellcheck: "false",
                  disabled: d.value
                }, null, 8, nt), [
                  [W, w.value[t.first]]
                ])
              ]),
              a("button", {
                type: "submit",
                disabled: d.value || !c.value || B(w.value[t.first]) == null
              }, "確定", 8, st),
              w.value[t.first]?.trim() ? (r(), i("span", rt, o(B(w.value[t.first]) == null ? "HEX は最大8桁" : ""), 1)) : m("", !0)
            ], 40, lt),
            a("div", it, [
              (r(!0), i(k, null, g(t.rows, (n) => (r(), i("div", {
                key: n.channel,
                class: "amaneq-mask-channel"
              }, [
                a("span", null, o(n.channel), 1),
                a("button", {
                  type: "button",
                  role: "switch",
                  class: "amaneq-mask-switch",
                  "aria-label": `CH ${n.channel} TDC 出力`,
                  "aria-checked": P(n.channel) === !1,
                  "aria-description": c.value ? ae(n.channel) ? "未適用" : void 0 : "未取得",
                  "data-pending": ae(n.channel),
                  "data-known": c.value != null,
                  disabled: d.value || !c.value,
                  onClick: (u) => le(n.channel, !P(n.channel))
                }, null, 8, ot)
              ]))), 128))
            ])
          ]))), 128))
        ]),
        Object.keys(s.value.tdc_register_specs ?? {}).length ? (r(), i("div", ut, [
          a("div", dt, [
            e[27] || (e[27] = a("h3", null, "TDC 制御レジスタ", -1)),
            a("button", {
              type: "button",
              disabled: d.value || !h.value,
              onClick: e[6] || (e[6] = (t) => p("read_tdc_registers"))
            }, "再読出し", 8, mt)
          ]),
          (r(!0), i(k, null, g(s.value.tdc_register_specs, (t, n) => (r(), i("fieldset", { key: n }, [
            a("legend", null, o(t.label) + " · 0x" + o(t.address.toString(16).toUpperCase()), 1),
            a("div", vt, [
              e[28] || (e[28] = v("現在値 ", -1)),
              (r(!0), i(k, null, g(s.value.tdc_registers?.[n] ?? {}, (u, G) => (r(), i("code", { key: G }, o(G) + ": 0x" + o(u.toString(16)) + " (" + o(u) + ")", 1))), 128)),
              s.value.tdc_registers?.[n] ? m("", !0) : (r(), i("span", ct, o(t.write_only ? "未書き込み" : "未取得"), 1))
            ]),
            t.bits ? (r(!0), i(k, { key: 0 }, g(t.bits, (u) => (r(), i("label", {
              key: u.name,
              style: { display: "block" }
            }, [
              a("input", {
                type: "checkbox",
                checked: (q(n) & u.bit) !== 0,
                disabled: d.value || !F(t),
                onChange: (G) => be(n, u.bit)
              }, null, 40, ft),
              v(" " + o(u.label) + " (bit " + o(Math.log2(u.bit)) + ") ", 1)
            ]))), 128)) : t.choices ? (r(), i("select", {
              key: 1,
              value: q(n),
              disabled: d.value || !F(t),
              onChange: (u) => se(n, Number(u.target.value))
            }, [
              (r(!0), i(k, null, g(t.choices, (u) => (r(), i("option", {
                key: u.value,
                value: u.value
              }, o(u.label), 9, bt))), 128))
            ], 40, pt)) : (r(), i("label", kt, [
              v("値（0〜" + o(t.max) + "） ", 1),
              a("input", {
                type: "number",
                min: "0",
                max: t.max,
                step: "1",
                value: q(n),
                style: { width: "8em" },
                disabled: d.value || !F(t),
                onInput: (u) => se(n, u.target.valueAsNumber)
              }, null, 40, ht)
            ])),
            t.write_only ? (r(), i("span", gt, " 書き込み専用のため、表示は METIS が最後に書いた値です。")) : m("", !0),
            a("button", {
              type: "button",
              disabled: d.value || !F(t) || !pe(n, t) || !t.write_only && q(n) === ne(n),
              onClick: (u) => ke(n)
            }, "書き込む（0x" + o((q(n) || 0).toString(16)) + "）", 9, yt)
          ]))), 128))
        ])) : m("", !0)
      ])) : H.value === "Synchronization" ? (r(), i("section", _t, [
        e[30] || (e[30] = a("h3", null, "Heartbeat frame", -1)),
        a("p", null, [
          e[29] || (e[29] = v("状態 ", -1)),
          a("b", null, o(s.value.hbf_state == null ? "未取得" : s.value.hbf_state ? "ON（DAQ running）" : "OFF（idle）"), 1),
          a("button", {
            type: "button",
            disabled: d.value || !s.value.connected || !s.value.host,
            onClick: e[7] || (e[7] = (t) => p("set_hbf_state", { on: !0 }))
          }, "ON", 8, wt),
          a("button", {
            type: "button",
            disabled: d.value || !s.value.connected || !s.value.host,
            onClick: e[8] || (e[8] = (t) => p("set_hbf_state", { on: !1 }))
          }, "OFF", 8, qt)
        ]),
        e[31] || (e[31] = a("p", { class: "amaneq-mask-note" }, "クロック網の root（MikumariClock-Root など）で切り替えると下流に伝わります。スタンドアロンのボードは常に ON です。", -1)),
        e[32] || (e[32] = a("h3", null, "MIKUMARI リンク", -1)),
        a("button", {
          type: "button",
          disabled: d.value || !h.value,
          onClick: e[9] || (e[9] = (t) => p("read_sync"))
        }, "同期状態を読み出す", 8, xt),
        U.value ? (r(), i("pre", Ct, o(U.value), 1)) : m("", !0)
      ])) : (r(), i("section", St, [
        e[38] || (e[38] = a("h3", null, "FPGA の温度と電源電圧", -1)),
        s.value.xadc ? (r(), i("table", zt, [
          e[33] || (e[33] = a("thead", null, [
            a("tr", null, [
              a("th", null, "FPGA"),
              a("th", null, "温度"),
              a("th", null, "VCCINT"),
              a("th", null, "VCCAUX"),
              a("th", null, "警報")
            ])
          ], -1)),
          a("tbody", null, [
            (r(!0), i(k, null, g(s.value.xadc, (t, n) => (r(), i("tr", { key: n }, [
              a("th", Mt, o({ base: "本体", up: "メザニン Upper", low: "メザニン Lower" }[n] ?? n), 1),
              a("td", null, o(t.temperature?.toFixed(1)) + " °C", 1),
              a("td", null, o(t.vccint == null ? "—" : t.vccint.toFixed(3) + " V"), 1),
              a("td", null, o(t.vccaux == null ? "—" : t.vccaux.toFixed(3) + " V"), 1),
              a("td", null, o(t.alarms.length ? t.alarms.join(", ") : "なし"), 1)
            ]))), 128))
          ])
        ])) : (r(), i("p", Dt, "未取得（10 秒ごとに読みます）")),
        e[39] || (e[39] = a("h3", null, "接続設定", -1)),
        a("form", {
          onSubmit: e[12] || (e[12] = X((t) => p("configure", { host: $.value, mezzanine: N.value }), ["prevent"]))
        }, [
          a("label", null, [
            e[34] || (e[34] = v("ボード IPv4 ", -1)),
            z(a("input", {
              "onUpdate:modelValue": e[10] || (e[10] = (t) => $.value = t),
              placeholder: "192.168.10.10"
            }, null, 512), [
              [
                W,
                $.value,
                void 0,
                { trim: !0 }
              ]
            ])
          ]),
          s.value.firmware == null || s.value.firmware === "Str-HRTDC" ? (r(), i("label", Ht, [
            e[36] || (e[36] = v("HRTDC メザニン ", -1)),
            z(a("select", {
              "onUpdate:modelValue": e[11] || (e[11] = (t) => N.value = t)
            }, [...e[35] || (e[35] = [
              a("option", { value: "up" }, "Upper", -1),
              a("option", { value: "low" }, "Lower", -1),
              a("option", { value: "both" }, "両方", -1)
            ])], 512), [
              [Q, N.value]
            ])
          ])) : m("", !0),
          a("button", {
            type: "submit",
            disabled: d.value || !s.value.connected
          }, "適用", 8, Tt)
        ], 32),
        s.value.firmware === "Str-HRTDC" ? (r(), i(k, { key: 2 }, [
          e[37] || (e[37] = a("h3", null, "HRTDC 初期化", -1)),
          a("button", {
            type: "button",
            disabled: d.value || !h.value,
            onClick: he
          }, "リセットして初期化", 8, $t),
          D.value ? (r(), i("p", Nt, o(D.value.state) + " " + o(D.value.error), 1)) : m("", !0),
          D.value?.slots ? (r(), i("ul", Ut, [
            (r(!0), i(k, null, g(D.value.slots, (t, n) => (r(), i("li", { key: n }, o(n) + " · DDR " + o(t.ddr ? "OK" : "失敗") + " · LUT " + o(t.lut ? "OK" : "失敗"), 1))), 128))
          ])) : m("", !0)
        ], 64)) : m("", !0)
      ]))
    ]));
  }
};
function Ft(I) {
  return Ce({
    setup() {
      return () => Se(Vt, { client: I });
    }
  });
}
export {
  Ft as mount
};
