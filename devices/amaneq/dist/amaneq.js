import { ref as f, computed as h, onMounted as _e, onUnmounted as we, openBlock as i, createElementBlock as o, createBlock as qe, resolveDynamicComponent as Ce, withCtx as xe, createTextVNode as v, toDisplayString as u, unref as W, createElementVNode as a, Fragment as b, renderList as k, createCommentVNode as m, withDirectives as z, vModelSelect as X, vModelText as J, withModifiers as Y, normalizeStyle as Se, defineComponent as De, h as ze } from "vue";
const Me = '.amaneq-header,.amaneq-tabs,.amaneq-scaler-summary{display:flex;align-items:baseline;flex-wrap:wrap;gap:.25rem .75rem}.amaneq-header h2,.amaneq-header p,.amaneq-scaler-summary h3{margin:0}.amaneq-tabs{margin-block:.5rem}.amaneq-tabs button{padding:.3rem .55rem;background:#dce7ef;color:#172d3a}.amaneq-tabs button[aria-pressed=true]{background:#145780;color:#fff}.amaneq-scaler-summary{margin-block:.5rem;font-size:.79rem;font-variant-numeric:tabular-nums}.amaneq-scaler-summary label{margin-inline-start:auto}.amaneq-rate-limit{width:7em}.amaneq-scaler-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.5rem;align-items:start}.amaneq-scaler{width:100%;table-layout:fixed;border-spacing:0;color:#172d3a;background:#f9fcfe;font-size:.72rem;font-variant-numeric:tabular-nums}.amaneq-scaler caption{text-align:left;padding:.2rem .35rem;color:#f6fcff;background:#174b62;font-weight:650}.amaneq-scaler thead{background:#dce9ef}.amaneq-scaler th,.amaneq-scaler td{text-align:right;white-space:nowrap;padding:0 .32rem;line-height:1.03rem}.amaneq-scaler th:first-child{text-align:left;width:3.5ch}.amaneq-scaler tbody tr{background-image:linear-gradient(to right,#a5dce2 var(--rate-width),transparent var(--rate-width))}.amaneq-scaler tbody tr:nth-child(2n){background-color:#eaf2f7}.amaneq-scaler tbody tr:hover{outline:1px solid #145780;outline-offset:-1px}.amaneq-mask-actions{display:flex;align-items:center;flex-wrap:wrap;gap:.3rem .55rem;margin-block:.35rem;font-size:.82rem}.amaneq-mask-actions h3,.amaneq-mask-note{margin:.3rem 0}.amaneq-mask-note{font-size:.8rem}.amaneq-mask-actions button{padding:.3rem .55rem}.amaneq-mask-actions button:disabled{opacity:.55;cursor:default}.amaneq-mask-groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,28rem),1fr));gap:.55rem}.amaneq-mask-groups fieldset{min-width:0;margin:0;padding:.35rem .5rem .5rem;border:1px solid #afc6d2;border-radius:.4rem}.amaneq-mask-groups legend{font-weight:650}.amaneq-mask-channels{display:grid;grid-template-columns:repeat(auto-fit,minmax(5rem,1fr));gap:.25rem}.amaneq-mask-channel{display:flex;align-items:center;justify-content:space-between;gap:.25rem;padding:.15rem .25rem;border-radius:.25rem;background:#f8fbfd;font-size:.75rem}.amaneq-mask-switch{position:relative;width:2rem;height:1.1rem;padding:0;border:1px solid transparent;border-radius:1rem;background:#ad582d}.amaneq-mask-switch:after{content:"";position:absolute;top:.12rem;left:.14rem;width:.72rem;height:.72rem;border-radius:50%;background:#fff}.amaneq-mask-switch[aria-checked=true]{background:#237854}.amaneq-mask-switch[aria-checked=true]:after{transform:translate(.84rem)}.amaneq-mask-switch[data-known=false]{background:#75858e;opacity:.55}.amaneq-mask-switch[data-known=false]:after{display:none}.amaneq-mask-switch[data-pending=true]{animation:amaneq-pending-switch 1.6s ease-in-out infinite}@keyframes amaneq-pending-switch{50%{opacity:.35}}@media(prefers-reduced-motion:reduce){.amaneq-mask-switch[data-pending=true]{animation:none;background-image:repeating-linear-gradient(135deg,transparent 0 3px,#ffffff65 3px 5px)}}', $e = { class: "amaneq" }, Fe = { class: "amaneq-header" }, He = {
  "aria-label": "AMANEQ",
  class: "amaneq-tabs"
}, Ne = ["aria-pressed", "onClick"], Te = {
  key: 0,
  role: "alert"
}, Oe = { key: 1 }, Ue = { class: "amaneq-scaler-summary" }, Ve = ["placeholder"], Ae = ["value", "disabled"], Ie = ["disabled"], Re = { key: 0 }, Le = {
  key: 0,
  value: "up"
}, je = {
  key: 1,
  value: "low"
}, Ee = { key: 0 }, Be = {
  key: 1,
  role: "status"
}, Pe = {
  key: 2,
  class: "amaneq-scaler-grid"
}, Ge = { key: 0 }, Ke = ["data-over-limit"], Qe = { scope: "row" }, We = {
  key: 0,
  title: "表示上限を超過",
  "aria-label": "表示上限を超過"
}, Xe = { key: 3 }, Je = { class: "amaneq-mask-groups" }, Ye = { class: "amaneq-mask-actions" }, Ze = ["disabled", "onClick"], et = ["disabled", "onClick"], tt = { class: "amaneq-mask-channels" }, at = ["aria-label", "aria-checked", "disabled", "onClick"], lt = { key: 2 }, nt = { class: "amaneq-mask-actions" }, st = ["disabled"], it = ["disabled"], ot = { key: 0 }, ut = {
  key: 0,
  role: "status"
}, rt = {
  key: 1,
  class: "amaneq-mask-note"
}, dt = { class: "amaneq-mask-groups" }, mt = { class: "amaneq-mask-actions" }, vt = ["onSubmit"], ct = ["onUpdate:modelValue", "disabled"], ft = ["disabled"], bt = {
  key: 0,
  role: "status"
}, pt = { class: "amaneq-mask-channels" }, ht = ["aria-label", "aria-checked", "aria-description", "data-pending", "data-known", "disabled", "onClick"], kt = {
  key: 0,
  class: "amaneq-registers"
}, yt = { class: "amaneq-mask-actions" }, gt = ["disabled"], _t = { class: "amaneq-mask-actions" }, wt = {
  key: 0,
  role: "status"
}, qt = ["checked", "disabled", "onChange"], Ct = ["value", "disabled", "onChange"], xt = ["value"], St = { key: 2 }, Dt = ["max", "value", "disabled", "onInput"], zt = {
  key: 3,
  class: "amaneq-mask-note"
}, Mt = ["disabled", "onClick"], $t = {
  key: 3,
  "data-tab": "sync"
}, Ft = ["disabled"], Ht = ["disabled"], Nt = ["disabled"], Tt = {
  key: 0,
  style: { "white-space": "pre-wrap" }
}, Ot = { key: 4 }, Ut = {
  key: 0,
  role: "status"
}, Vt = {
  key: 1,
  class: "amaneq-xadc"
}, At = { scope: "row" }, It = { key: 0 }, Rt = ["disabled"], Lt = ["disabled"], jt = {
  key: 0,
  role: "status"
}, Et = { key: 1 }, Bt = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(I) {
    const Z = I, s = f({}), H = f(""), N = f("up"), S = f(null), R = f("linear"), M = f(null), $ = f("Scalers"), _ = f("all"), C = f(/* @__PURE__ */ new Map()), w = f({}), F = f(""), T = f(""), L = f(!1);
    let ee, te = !1;
    const y = h(() => s.value.channels ?? []), re = h(() => y.value.filter((l) => _.value === "all" || l.slot === _.value));
    function ae(l) {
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
    const O = h(() => ae(re.value)), le = h(() => ae(y.value)), c = h(() => g.value && Array.isArray(s.value.masked_channels) ? new Set(s.value.masked_channels) : null), U = h(() => c.value ? [...C.value].filter(
      ([l, e]) => c.value.has(l) !== e
    ) : []), V = h(() => new Set(s.value.unsaved_channels ?? []));
    function j(l, e) {
      const t = new Set(V.value);
      for (const n of l) e ? t.delete(n) : t.add(n);
      p("set_unsaved_channels", { channels: [...t] });
    }
    const E = h(() => Math.max(0, ...y.value.map(({ rate: l }) => l ?? 0))), B = h(() => Number.isFinite(M.value) && M.value > 0 ? M.value : E.value);
    function de(l, e, t) {
      if (!(l > 0 && e > 0)) return "0%";
      const n = Math.min(l, e);
      return `${100 * (t === "log" ? Math.log1p(n) / Math.log1p(e) : n / e)}%`;
    }
    const ne = h(() => y.value.length > 0 && y.value.every(({ rate: l }) => l != null) ? y.value.reduce((l, { rate: e }) => l + e, 0) : null), D = h(() => s.value.initialization), d = h(() => L.value || ["queued", "running"].includes(D.value?.state)), g = h(() => s.value.connected && s.value.online), P = new Intl.NumberFormat("ja-JP", { maximumFractionDigits: 1 }), me = (l) => l == null ? "—" : `${P.format(l)} Hz`, ve = ["Scalers", "TDC Settings", "Synchronization", "Diagnostics"];
    async function p(l, e) {
      L.value = !0, F.value = "";
      try {
        const t = await Z.client.request(l, e);
        if (l === "configure" && (C.value.clear(), w.value = {}, T.value = "", _.value = "all"), l === "initialize" && s.value.initialization?.id !== t.id && (s.value = { ...s.value, initialization: t }), l === "set_unsaved_channels" && (s.value = { ...s.value, unsaved_channels: t.unsaved_channels }), l === "set_scaler_interval" && (s.value = { ...s.value, scaler_interval: t.scaler_interval }, S.value = null), l === "read_sync" && (T.value = t.report), l === "set_hbf_state" && (s.value = { ...s.value, hbf_state: t.hbf_state }), t && "tdc_registers" in t && (s.value = { ...s.value, tdc_registers: t.tdc_registers }), Array.isArray(t.masked_channels) && (s.value = { ...s.value, masked_channels: t.masked_channels }, l === "apply_mask"))
          for (const [n, r] of C.value)
            t.masked_channels.includes(n) === r && C.value.delete(n);
      } catch (t) {
        F.value = t.message, l === "apply_mask" && (s.value = { ...s.value, masked_channels: null });
      } finally {
        L.value = !1;
      }
    }
    function ce(l) {
      return c.value ? `0x${l.rows.reduce((t, { channel: n }) => c.value.has(n) ? t + 2 ** (n - l.first) : t, 0).toString(16).toUpperCase().padStart(8, "0")}` : "未取得";
    }
    function G(l = "") {
      const e = l.trim();
      return /^(?:0x)?[0-9a-f]{1,8}$/i.test(e) ? Number.parseInt(e, 16) : null;
    }
    function K(l) {
      return C.value.get(l) ?? c.value?.has(l);
    }
    function se(l) {
      return c.value != null && K(l) !== c.value.has(l);
    }
    function ie(l, e) {
      e === c.value.has(l) ? C.value.delete(l) : C.value.set(l, e);
    }
    function fe(l) {
      const e = G(w.value[l.first]);
      if (!(e == null || !c.value || d.value)) {
        for (const { channel: t } of l.rows)
          ie(t, !!(e & 1 << t - l.first));
        delete w.value[l.first];
      }
    }
    function be() {
      const l = [], e = [];
      for (const [t, n] of U.value)
        (n ? l : e).push(t);
      !d.value && l.length + e.length && p("apply_mask", { mask: l, unmask: e });
    }
    function pe(l) {
      $.value = l, l === "TDC Settings" && g.value && !d.value && p("read_mask").then(() => p("read_tdc_registers"));
    }
    const x = f({});
    function oe(l) {
      const e = Object.values(s.value.tdc_registers?.[l] ?? {});
      return e.length && e.every((t) => t === e[0]) ? e[0] : null;
    }
    function q(l) {
      return x.value[l] ?? oe(l) ?? 0;
    }
    function A(l) {
      return l.write_only ? g.value : !!s.value.tdc_registers;
    }
    function ue(l, e) {
      x.value = { ...x.value, [l]: e };
    }
    function he(l, e) {
      const t = q(l);
      return Number.isInteger(t) && t >= 0 && t <= e.max;
    }
    function ke(l, e) {
      x.value = { ...x.value, [l]: q(l) ^ e };
    }
    async function ye(l) {
      if (await p("write_tdc_register", { name: l, value: q(l) }), !F.value) {
        const e = { ...x.value };
        delete e[l], x.value = e;
      }
    }
    function ge() {
      window.confirm(`${s.value.host} の本体とメザニンをリセットして初期化しますか？`) && p("initialize");
    }
    return _e(() => {
      ee = Z.client.subscribe("amaneq", (l) => {
        if (!l.connected) {
          s.value = { ...s.value, connected: !1 };
          return;
        }
        te || (H.value = l.host ?? "", N.value = l.mezzanine ?? "up", te = !0), s.value = l, _.value !== "all" && !y.value.some((e) => e.slot === _.value) && (_.value = "all");
      });
    }), we(() => ee?.()), (l, e) => (i(), o("article", $e, [
      (i(), qe(Ce("style"), null, {
        default: xe(() => [
          v(u(W(Me)), 1)
        ]),
        _: 1
      })),
      a("header", Fe, [
        e[13] || (e[13] = a("h2", null, "AMANEQ", -1)),
        a("p", null, u(s.value.firmware ?? (s.value.firmware_id == null ? "FW 未取得" : "未対応 FW")) + " " + u(s.value.version) + " · " + u(s.value.host || "未設定") + " · " + u(g.value ? "RBCP 応答あり" : "未接続・読出し異常"), 1)
      ]),
      a("nav", He, [
        (i(), o(b, null, k(ve, (t) => a("button", {
          key: t,
          type: "button",
          "aria-pressed": $.value === t,
          onClick: (n) => pe(t)
        }, u(t), 9, Ne)), 64))
      ]),
      F.value || s.value.error ? (i(), o("p", Te, u(F.value || s.value.error), 1)) : m("", !0),
      $.value === "Scalers" ? (i(), o("section", Oe, [
        a("div", Ue, [
          e[21] || (e[21] = a("h3", null, "フリーラン入力レート", -1)),
          a("span", null, [
            e[14] || (e[14] = v("全入力合計 ", -1)),
            a("b", null, u(g.value ? me(ne.value) : "—"), 1)
          ]),
          a("label", null, [
            e[16] || (e[16] = v("表示 ", -1)),
            z(a("select", {
              "onUpdate:modelValue": e[0] || (e[0] = (t) => R.value = t)
            }, [...e[15] || (e[15] = [
              a("option", { value: "linear" }, "線形", -1),
              a("option", { value: "log" }, "対数", -1)
            ])], 512), [
              [X, R.value]
            ])
          ]),
          a("label", null, [
            e[17] || (e[17] = v("上限 (Hz) ", -1)),
            z(a("input", {
              "onUpdate:modelValue": e[1] || (e[1] = (t) => M.value = t),
              type: "number",
              min: "0",
              step: "any",
              placeholder: E.value > 0 ? String(E.value.toPrecision(4)) : "自動",
              title: "空欄または 0 で自動",
              class: "amaneq-rate-limit"
            }, null, 8, Ve), [
              [
                J,
                M.value,
                void 0,
                { number: !0 }
              ]
            ])
          ]),
          a("form", {
            onSubmit: e[3] || (e[3] = Y((t) => p("set_scaler_interval", { seconds: S.value }), ["prevent"]))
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
            }, "設定", 8, Ie)
          ], 32),
          s.value.firmware === "Str-HRTDC" && O.value.length !== 0 ? (i(), o("label", Re, [
            e[20] || (e[20] = v(" メザニン ", -1)),
            z(a("select", {
              "onUpdate:modelValue": e[4] || (e[4] = (t) => _.value = t)
            }, [
              e[19] || (e[19] = a("option", { value: "all" }, "全スロット", -1)),
              y.value.some((t) => t.slot === "up") ? (i(), o("option", Le, "Upper")) : m("", !0),
              y.value.some((t) => t.slot === "low") ? (i(), o("option", je, "Lower")) : m("", !0)
            ], 512), [
              [X, _.value]
            ])
          ])) : m("", !0)
        ]),
        !g.value || !O.value.length ? (i(), o("p", Ee, "スケーラーデータを待っています。")) : ne.value == null ? (i(), o("p", Be, u(Object.values(s.value.scaler_frames ?? {}).some((t) => t.delta === 0) ? "ハートビートフレーム番号の更新待ち" : "次のラッチからレートを計算します"), 1)) : m("", !0),
        g.value && O.value.length ? (i(), o("div", Pe, [
          (i(!0), o(b, null, k(O.value, (t) => (i(), o("table", {
            key: t.first,
            class: "amaneq-scaler"
          }, [
            a("caption", null, [
              v("CH " + u(t.first) + "–" + u(t.first + 31) + " ", 1),
              t.label ? (i(), o("span", Ge, "· " + u(t.label), 1)) : m("", !0)
            ]),
            e[22] || (e[22] = a("thead", null, [
              a("tr", null, [
                a("th", { scope: "col" }, "CH"),
                a("th", { scope: "col" }, "積算値"),
                a("th", { scope: "col" }, "レート (Hz)")
              ])
            ], -1)),
            a("tbody", null, [
              (i(!0), o(b, null, k(t.rows, (n) => (i(), o("tr", {
                key: n.channel,
                style: Se({ "--rate-width": de(n.rate, B.value, R.value) }),
                "data-over-limit": n.rate > B.value
              }, [
                a("th", Qe, u(n.channel), 1),
                a("td", null, u(W(P).format(n.count)), 1),
                a("td", null, [
                  n.rate > B.value ? (i(), o("span", We, "▸ ")) : m("", !0),
                  v(u(n.rate == null ? "—" : W(P).format(n.rate)), 1)
                ])
              ], 12, Ke))), 128))
            ])
          ]))), 128))
        ])) : m("", !0),
        y.value.length ? (i(), o("details", Xe, [
          a("summary", null, "監視履歴に保存するチャンネル（" + u(y.value.filter((t) => !V.value.has(t.channel)).length) + " / " + u(y.value.length) + "）", 1),
          e[23] || (e[23] = a("p", { class: "amaneq-mask-note" }, "OFF にすると、そのチャンネルの積算値とレートを監視履歴に保存しません。OFF の間の値は、あとから見られません。この画面の表示と TDC マスクは変わりません。計算値、グラフ、チャンネルの呼び名で使うチャンネルは ON のままにしてください。", -1)),
          a("div", Je, [
            (i(!0), o(b, null, k(le.value, (t) => (i(), o("fieldset", {
              key: t.first
            }, [
              a("legend", null, "CH " + u(t.first) + "–" + u(t.first + 31) + " " + u(t.label ?? ""), 1),
              a("div", Ye, [
                a("button", {
                  type: "button",
                  disabled: d.value || !s.value.connected,
                  onClick: (n) => j(t.rows.map((r) => r.channel), !0)
                }, "すべて ON", 8, Ze),
                a("button", {
                  type: "button",
                  disabled: d.value || !s.value.connected,
                  onClick: (n) => j(t.rows.map((r) => r.channel), !1)
                }, "すべて OFF", 8, et)
              ]),
              a("div", tt, [
                (i(!0), o(b, null, k(t.rows, (n) => (i(), o("div", {
                  key: n.channel,
                  class: "amaneq-mask-channel"
                }, [
                  a("span", null, u(n.channel), 1),
                  a("button", {
                    type: "button",
                    role: "switch",
                    class: "amaneq-mask-switch",
                    "aria-label": `CH ${n.channel} を監視履歴に保存`,
                    "aria-checked": !V.value.has(n.channel),
                    disabled: d.value || !s.value.connected,
                    onClick: (r) => j([n.channel], V.value.has(n.channel))
                  }, null, 8, at)
                ]))), 128))
              ])
            ]))), 128))
          ])
        ])) : m("", !0)
      ])) : $.value === "TDC Settings" ? (i(), o("section", lt, [
        a("div", nt, [
          e[25] || (e[25] = a("h3", null, "TDC マスク", -1)),
          a("button", {
            type: "button",
            disabled: d.value || !g.value,
            onClick: e[5] || (e[5] = (t) => p("read_mask"))
          }, "再読出し", 8, st),
          a("button", {
            class: "amaneq-mask-apply",
            type: "button",
            disabled: d.value || !U.value.length,
            onClick: be
          }, [
            e[24] || (e[24] = v("適用", -1)),
            U.value.length ? (i(), o("span", ot, " (" + u(U.value.length) + ")", 1)) : m("", !0)
          ], 8, it),
          c.value ? (i(), o("span", rt, "ON＝TDC 出力有効")) : (i(), o("span", ut, "未取得"))
        ]),
        a("div", dt, [
          (i(!0), o(b, null, k(le.value, (t) => (i(), o("fieldset", {
            key: t.first
          }, [
            a("legend", null, "CH " + u(t.first) + "–" + u(t.first + 31) + " " + u(t.label ?? ""), 1),
            a("div", mt, [
              e[26] || (e[26] = v("現在値 ", -1)),
              a("code", null, u(ce(t)), 1)
            ]),
            a("form", {
              class: "amaneq-mask-actions",
              onSubmit: Y((n) => fe(t), ["prevent"])
            }, [
              a("label", null, [
                e[27] || (e[27] = v("HEX ", -1)),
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
                }, null, 8, ct), [
                  [J, w.value[t.first]]
                ])
              ]),
              a("button", {
                type: "submit",
                disabled: d.value || !c.value || G(w.value[t.first]) == null
              }, "確定", 8, ft),
              w.value[t.first]?.trim() ? (i(), o("span", bt, u(G(w.value[t.first]) == null ? "HEX は最大8桁" : ""), 1)) : m("", !0)
            ], 40, vt),
            a("div", pt, [
              (i(!0), o(b, null, k(t.rows, (n) => (i(), o("div", {
                key: n.channel,
                class: "amaneq-mask-channel"
              }, [
                a("span", null, u(n.channel), 1),
                a("button", {
                  type: "button",
                  role: "switch",
                  class: "amaneq-mask-switch",
                  "aria-label": `CH ${n.channel} TDC 出力`,
                  "aria-checked": K(n.channel) === !1,
                  "aria-description": c.value ? se(n.channel) ? "未適用" : void 0 : "未取得",
                  "data-pending": se(n.channel),
                  "data-known": c.value != null,
                  disabled: d.value || !c.value,
                  onClick: (r) => ie(n.channel, !K(n.channel))
                }, null, 8, ht)
              ]))), 128))
            ])
          ]))), 128))
        ]),
        Object.keys(s.value.tdc_register_specs ?? {}).length ? (i(), o("div", kt, [
          a("div", yt, [
            e[28] || (e[28] = a("h3", null, "TDC 制御レジスタ", -1)),
            a("button", {
              type: "button",
              disabled: d.value || !g.value,
              onClick: e[6] || (e[6] = (t) => p("read_tdc_registers"))
            }, "再読出し", 8, gt)
          ]),
          (i(!0), o(b, null, k(s.value.tdc_register_specs, (t, n) => (i(), o("fieldset", { key: n }, [
            a("legend", null, u(t.label) + " · 0x" + u(t.address.toString(16).toUpperCase()), 1),
            a("div", _t, [
              e[29] || (e[29] = v("現在値 ", -1)),
              (i(!0), o(b, null, k(s.value.tdc_registers?.[n] ?? {}, (r, Q) => (i(), o("code", { key: Q }, u(Q) + ": 0x" + u(r.toString(16)) + " (" + u(r) + ")", 1))), 128)),
              s.value.tdc_registers?.[n] ? m("", !0) : (i(), o("span", wt, u(t.write_only ? "未書き込み" : "未取得"), 1))
            ]),
            t.bits ? (i(!0), o(b, { key: 0 }, k(t.bits, (r) => (i(), o("label", {
              key: r.name,
              style: { display: "block" }
            }, [
              a("input", {
                type: "checkbox",
                checked: (q(n) & r.bit) !== 0,
                disabled: d.value || !A(t),
                onChange: (Q) => ke(n, r.bit)
              }, null, 40, qt),
              v(" " + u(r.label) + " (bit " + u(Math.log2(r.bit)) + ") ", 1)
            ]))), 128)) : t.choices ? (i(), o("select", {
              key: 1,
              value: q(n),
              disabled: d.value || !A(t),
              onChange: (r) => ue(n, Number(r.target.value))
            }, [
              (i(!0), o(b, null, k(t.choices, (r) => (i(), o("option", {
                key: r.value,
                value: r.value
              }, u(r.label), 9, xt))), 128))
            ], 40, Ct)) : (i(), o("label", St, [
              v("値（0〜" + u(t.max) + "） ", 1),
              a("input", {
                type: "number",
                min: "0",
                max: t.max,
                step: "1",
                value: q(n),
                style: { width: "8em" },
                disabled: d.value || !A(t),
                onInput: (r) => ue(n, r.target.valueAsNumber)
              }, null, 40, Dt)
            ])),
            t.write_only ? (i(), o("span", zt, " 書き込み専用のため、表示は METIS が最後に書いた値です。")) : m("", !0),
            a("button", {
              type: "button",
              disabled: d.value || !A(t) || !he(n, t) || !t.write_only && q(n) === oe(n),
              onClick: (r) => ye(n)
            }, "書き込む（0x" + u((q(n) || 0).toString(16)) + "）", 9, Mt)
          ]))), 128))
        ])) : m("", !0)
      ])) : $.value === "Synchronization" ? (i(), o("section", $t, [
        e[31] || (e[31] = a("h3", null, "Heartbeat frame", -1)),
        a("p", null, [
          e[30] || (e[30] = v("状態 ", -1)),
          a("b", null, u(s.value.hbf_state == null ? "未取得" : s.value.hbf_state ? "ON（DAQ running）" : "OFF（idle）"), 1),
          a("button", {
            type: "button",
            disabled: d.value || !s.value.connected || !s.value.host,
            onClick: e[7] || (e[7] = (t) => p("set_hbf_state", { on: !0 }))
          }, "ON", 8, Ft),
          a("button", {
            type: "button",
            disabled: d.value || !s.value.connected || !s.value.host,
            onClick: e[8] || (e[8] = (t) => p("set_hbf_state", { on: !1 }))
          }, "OFF", 8, Ht)
        ]),
        e[32] || (e[32] = a("p", { class: "amaneq-mask-note" }, "クロック網の root（MikumariClock-Root など）で切り替えると下流に伝わります。スタンドアロンのボードは常に ON です。", -1)),
        e[33] || (e[33] = a("h3", null, "MIKUMARI リンク", -1)),
        a("button", {
          type: "button",
          disabled: d.value || !g.value,
          onClick: e[9] || (e[9] = (t) => p("read_sync"))
        }, "同期状態を読み出す", 8, Nt),
        T.value ? (i(), o("pre", Tt, u(T.value), 1)) : m("", !0)
      ])) : (i(), o("section", Ot, [
        e[39] || (e[39] = a("h3", null, "FPGA の温度と電源電圧", -1)),
        s.value.xadc ? (i(), o("table", Vt, [
          e[34] || (e[34] = a("thead", null, [
            a("tr", null, [
              a("th", null, "FPGA"),
              a("th", null, "温度"),
              a("th", null, "VCCINT"),
              a("th", null, "VCCAUX"),
              a("th", null, "警報")
            ])
          ], -1)),
          a("tbody", null, [
            (i(!0), o(b, null, k(s.value.xadc, (t, n) => (i(), o("tr", { key: n }, [
              a("th", At, u({ base: "本体", up: "メザニン Upper", low: "メザニン Lower" }[n] ?? n), 1),
              a("td", null, u(t.temperature?.toFixed(1)) + " °C", 1),
              a("td", null, u(t.vccint == null ? "—" : t.vccint.toFixed(3) + " V"), 1),
              a("td", null, u(t.vccaux == null ? "—" : t.vccaux.toFixed(3) + " V"), 1),
              a("td", null, u(t.alarms.length ? t.alarms.join(", ") : "なし"), 1)
            ]))), 128))
          ])
        ])) : (i(), o("p", Ut, "未取得（10 秒ごとに読みます）")),
        e[40] || (e[40] = a("h3", null, "接続設定", -1)),
        a("form", {
          onSubmit: e[12] || (e[12] = Y((t) => p("configure", { host: H.value, mezzanine: N.value }), ["prevent"]))
        }, [
          a("label", null, [
            e[35] || (e[35] = v("ボード IPv4 ", -1)),
            z(a("input", {
              "onUpdate:modelValue": e[10] || (e[10] = (t) => H.value = t),
              placeholder: "192.168.10.10"
            }, null, 512), [
              [
                J,
                H.value,
                void 0,
                { trim: !0 }
              ]
            ])
          ]),
          s.value.firmware == null || s.value.firmware === "Str-HRTDC" ? (i(), o("label", It, [
            e[37] || (e[37] = v("HRTDC メザニン ", -1)),
            z(a("select", {
              "onUpdate:modelValue": e[11] || (e[11] = (t) => N.value = t)
            }, [...e[36] || (e[36] = [
              a("option", { value: "up" }, "Upper", -1),
              a("option", { value: "low" }, "Lower", -1),
              a("option", { value: "both" }, "両方", -1)
            ])], 512), [
              [X, N.value]
            ])
          ])) : m("", !0),
          a("button", {
            type: "submit",
            disabled: d.value || !s.value.connected
          }, "適用", 8, Rt)
        ], 32),
        s.value.firmware === "Str-HRTDC" ? (i(), o(b, { key: 2 }, [
          e[38] || (e[38] = a("h3", null, "HRTDC 初期化", -1)),
          a("button", {
            type: "button",
            disabled: d.value || !g.value,
            onClick: ge
          }, "リセットして初期化", 8, Lt),
          D.value ? (i(), o("p", jt, u(D.value.state) + " " + u(D.value.error), 1)) : m("", !0),
          D.value?.slots ? (i(), o("ul", Et, [
            (i(!0), o(b, null, k(D.value.slots, (t, n) => (i(), o("li", { key: n }, u(n) + " · DDR " + u(t.ddr ? "OK" : "失敗") + " · LUT " + u(t.lut ? "OK" : "失敗"), 1))), 128))
          ])) : m("", !0)
        ], 64)) : m("", !0)
      ]))
    ]));
  }
};
function Gt(I) {
  return De({
    setup() {
      return () => ze(Bt, { client: I });
    }
  });
}
export {
  Gt as mount
};
