import { ref as v, computed as p, onMounted as de, onUnmounted as me, openBlock as s, createElementBlock as r, createBlock as ve, resolveDynamicComponent as ce, withCtx as pe, createTextVNode as c, toDisplayString as o, unref as B, createElementVNode as t, Fragment as q, renderList as x, createCommentVNode as d, withDirectives as C, vModelSelect as O, vModelText as P, withModifiers as K, normalizeStyle as fe, defineComponent as be, h as ke } from "vue";
const he = '.amaneq-header,.amaneq-tabs,.amaneq-scaler-summary{display:flex;align-items:baseline;flex-wrap:wrap;gap:.25rem .75rem}.amaneq-header h2,.amaneq-header p,.amaneq-scaler-summary h3{margin:0}.amaneq-tabs{margin-block:.5rem}.amaneq-tabs button{padding:.3rem .55rem;background:#dce7ef;color:#172d3a}.amaneq-tabs button[aria-pressed=true]{background:#145780;color:#fff}.amaneq-scaler-summary{margin-block:.5rem;font-size:.79rem;font-variant-numeric:tabular-nums}.amaneq-scaler-summary label{margin-inline-start:auto}.amaneq-rate-limit{width:7em}.amaneq-scaler-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.5rem;align-items:start}.amaneq-scaler{width:100%;table-layout:fixed;border-spacing:0;color:#172d3a;background:#f9fcfe;font-size:.72rem;font-variant-numeric:tabular-nums}.amaneq-scaler caption{text-align:left;padding:.2rem .35rem;color:#f6fcff;background:#174b62;font-weight:650}.amaneq-scaler thead{background:#dce9ef}.amaneq-scaler th,.amaneq-scaler td{text-align:right;white-space:nowrap;padding:0 .32rem;line-height:1.03rem}.amaneq-scaler th:first-child{text-align:left;width:3.5ch}.amaneq-scaler tbody tr{background-image:linear-gradient(to right,#a5dce2 var(--rate-width),transparent var(--rate-width))}.amaneq-scaler tbody tr:nth-child(2n){background-color:#eaf2f7}.amaneq-scaler tbody tr:hover{outline:1px solid #145780;outline-offset:-1px}.amaneq-mask-actions{display:flex;align-items:center;flex-wrap:wrap;gap:.3rem .55rem;margin-block:.35rem;font-size:.82rem}.amaneq-mask-actions h3,.amaneq-mask-note{margin:.3rem 0}.amaneq-mask-note{font-size:.8rem}.amaneq-mask-actions button{padding:.3rem .55rem}.amaneq-mask-actions button:disabled{opacity:.55;cursor:default}.amaneq-mask-groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,28rem),1fr));gap:.55rem}.amaneq-mask-groups fieldset{min-width:0;margin:0;padding:.35rem .5rem .5rem;border:1px solid #afc6d2;border-radius:.4rem}.amaneq-mask-groups legend{font-weight:650}.amaneq-mask-channels{display:grid;grid-template-columns:repeat(auto-fit,minmax(5rem,1fr));gap:.25rem}.amaneq-mask-channel{display:flex;align-items:center;justify-content:space-between;gap:.25rem;padding:.15rem .25rem;border-radius:.25rem;background:#f8fbfd;font-size:.75rem}.amaneq-mask-switch{position:relative;width:2rem;height:1.1rem;padding:0;border:1px solid transparent;border-radius:1rem;background:#ad582d}.amaneq-mask-switch:after{content:"";position:absolute;top:.12rem;left:.14rem;width:.72rem;height:.72rem;border-radius:50%;background:#fff}.amaneq-mask-switch[aria-checked=true]{background:#237854}.amaneq-mask-switch[aria-checked=true]:after{transform:translate(.84rem)}.amaneq-mask-switch[data-known=false]{background:#75858e;opacity:.55}.amaneq-mask-switch[data-known=false]:after{display:none}.amaneq-mask-switch[data-pending=true]{animation:amaneq-pending-switch 1.6s ease-in-out infinite}@keyframes amaneq-pending-switch{50%{opacity:.35}}@media(prefers-reduced-motion:reduce){.amaneq-mask-switch[data-pending=true]{animation:none;background-image:repeating-linear-gradient(135deg,transparent 0 3px,#ffffff65 3px 5px)}}', ge = { class: "amaneq" }, ye = { class: "amaneq-header" }, qe = {
  "aria-label": "AMANEQ",
  class: "amaneq-tabs"
}, we = ["aria-pressed", "onClick"], _e = {
  key: 0,
  role: "alert"
}, xe = { key: 1 }, Ce = { class: "amaneq-scaler-summary" }, ze = ["placeholder"], Se = ["value", "disabled"], De = ["disabled"], Me = { key: 0 }, He = {
  key: 0,
  value: "up"
}, Te = {
  key: 1,
  value: "low"
}, Ue = { key: 0 }, $e = {
  key: 1,
  role: "status"
}, Ae = {
  key: 2,
  class: "amaneq-scaler-grid"
}, Ne = { key: 0 }, Ve = ["data-over-limit"], Le = { scope: "row" }, Ie = {
  key: 0,
  title: "表示上限を超過",
  "aria-label": "表示上限を超過"
}, Re = { key: 2 }, Ee = { class: "amaneq-mask-actions" }, Fe = ["disabled"], je = ["disabled"], Be = { key: 0 }, Oe = {
  key: 0,
  role: "status"
}, Pe = {
  key: 1,
  class: "amaneq-mask-note"
}, Ke = { class: "amaneq-mask-groups" }, We = { class: "amaneq-mask-actions" }, Ge = ["onSubmit"], Qe = ["onUpdate:modelValue", "disabled"], Xe = ["disabled"], Je = {
  key: 0,
  role: "status"
}, Ye = { class: "amaneq-mask-channels" }, Ze = ["aria-label", "aria-checked", "aria-description", "data-pending", "data-known", "disabled", "onClick"], ea = { key: 3 }, aa = ["disabled"], ta = {
  key: 0,
  style: { "white-space": "pre-wrap" }
}, na = { key: 4 }, la = ["disabled"], sa = ["disabled"], ra = {
  key: 0,
  role: "status"
}, ia = { key: 1 }, oa = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(A) {
    const W = A, i = v({}), D = v(""), M = v("up"), w = v(null), N = v("linear"), z = v(null), S = v("Scalers"), k = v("all"), g = v(/* @__PURE__ */ new Map()), h = v({}), H = v(""), T = v(""), V = v(!1);
    let G, Q = !1;
    const f = p(() => i.value.channels ?? []), ee = p(() => f.value.filter((n) => k.value === "all" || n.slot === k.value));
    function X(n) {
      const e = /* @__PURE__ */ new Map();
      for (const a of n) {
        const l = Math.floor(a.channel / 32) * 32;
        e.has(l) || e.set(l, []), e.get(l).push(a);
      }
      return [...e].map(([a, l]) => ({
        first: a,
        rows: l,
        label: { up: "Upper", low: "Lower" }[l[0].slot]
      }));
    }
    const U = p(() => X(ee.value)), ae = p(() => X(f.value)), u = p(() => b.value && Array.isArray(i.value.masked_channels) ? new Set(i.value.masked_channels) : null), $ = p(() => u.value ? [...g.value].filter(
      ([n, e]) => u.value.has(n) !== e
    ) : []), L = p(() => Math.max(0, ...f.value.map(({ rate: n }) => n ?? 0))), I = p(() => Number.isFinite(z.value) && z.value > 0 ? z.value : L.value);
    function te(n, e, a) {
      if (!(n > 0 && e > 0)) return "0%";
      const l = Math.min(n, e);
      return `${100 * (a === "log" ? Math.log1p(l) / Math.log1p(e) : l / e)}%`;
    }
    const J = p(() => f.value.length > 0 && f.value.every(({ rate: n }) => n != null) ? f.value.reduce((n, { rate: e }) => n + e, 0) : null), _ = p(() => i.value.initialization), m = p(() => V.value || ["queued", "running"].includes(_.value?.state)), b = p(() => i.value.connected && i.value.online), R = new Intl.NumberFormat("ja-JP", { maximumFractionDigits: 1 }), ne = (n) => n == null ? "—" : `${R.format(n)} Hz`, le = ["Scalers", "TDC Settings", "Synchronization", "Diagnostics"];
    async function y(n, e) {
      V.value = !0, H.value = "";
      try {
        const a = await W.client.request(n, e);
        if (n === "configure" && (g.value.clear(), h.value = {}, T.value = "", k.value = "all"), n === "initialize" && i.value.initialization?.id !== a.id && (i.value = { ...i.value, initialization: a }), n === "set_scaler_interval" && (i.value = { ...i.value, scaler_interval: a.scaler_interval }, w.value = null), n === "read_sync" && (T.value = a.report), Array.isArray(a.masked_channels) && (i.value = { ...i.value, masked_channels: a.masked_channels }, n === "apply_mask"))
          for (const [l, j] of g.value)
            a.masked_channels.includes(l) === j && g.value.delete(l);
      } catch (a) {
        H.value = a.message, n === "apply_mask" && (i.value = { ...i.value, masked_channels: null });
      } finally {
        V.value = !1;
      }
    }
    function se(n) {
      return u.value ? `0x${n.rows.reduce((a, { channel: l }) => u.value.has(l) ? a + 2 ** (l - n.first) : a, 0).toString(16).toUpperCase().padStart(8, "0")}` : "未取得";
    }
    function E(n = "") {
      const e = n.trim();
      return /^(?:0x)?[0-9a-f]{1,8}$/i.test(e) ? Number.parseInt(e, 16) : null;
    }
    function F(n) {
      return g.value.get(n) ?? u.value?.has(n);
    }
    function Y(n) {
      return u.value != null && F(n) !== u.value.has(n);
    }
    function Z(n, e) {
      e === u.value.has(n) ? g.value.delete(n) : g.value.set(n, e);
    }
    function re(n) {
      const e = E(h.value[n.first]);
      if (!(e == null || !u.value || m.value)) {
        for (const { channel: a } of n.rows)
          Z(a, !!(e & 1 << a - n.first));
        delete h.value[n.first];
      }
    }
    function ie() {
      const n = [], e = [];
      for (const [a, l] of $.value)
        (l ? n : e).push(a);
      !m.value && n.length + e.length && y("apply_mask", { mask: n, unmask: e });
    }
    function oe(n) {
      S.value = n, n === "TDC Settings" && b.value && !m.value && y("read_mask");
    }
    function ue() {
      window.confirm(`${i.value.host} の本体とメザニンをリセットして初期化しますか？`) && y("initialize");
    }
    return de(() => {
      G = W.client.subscribe("amaneq", (n) => {
        if (!n.connected) {
          i.value = { ...i.value, connected: !1 };
          return;
        }
        Q || (D.value = n.host ?? "", M.value = n.mezzanine ?? "up", Q = !0), i.value = n, k.value !== "all" && !f.value.some((e) => e.slot === k.value) && (k.value = "all");
      });
    }), me(() => G?.()), (n, e) => (s(), r("article", ge, [
      (s(), ve(ce("style"), null, {
        default: pe(() => [
          c(o(B(he)), 1)
        ]),
        _: 1
      })),
      t("header", ye, [
        e[10] || (e[10] = t("h2", null, "AMANEQ", -1)),
        t("p", null, o(i.value.firmware ?? (i.value.firmware_id == null ? "FW 未取得" : "未対応 FW")) + " " + o(i.value.version) + " · " + o(i.value.host || "未設定") + " · " + o(b.value ? "RBCP 応答あり" : "未接続・読出し異常"), 1)
      ]),
      t("nav", qe, [
        (s(), r(q, null, x(le, (a) => t("button", {
          key: a,
          type: "button",
          "aria-pressed": S.value === a,
          onClick: (l) => oe(a)
        }, o(a), 9, we)), 64))
      ]),
      H.value || i.value.error ? (s(), r("p", _e, o(H.value || i.value.error), 1)) : d("", !0),
      S.value === "Scalers" ? (s(), r("section", xe, [
        t("div", Ce, [
          e[18] || (e[18] = t("h3", null, "フリーラン入力レート", -1)),
          t("span", null, [
            e[11] || (e[11] = c("全入力合計 ", -1)),
            t("b", null, o(b.value ? ne(J.value) : "—"), 1)
          ]),
          t("label", null, [
            e[13] || (e[13] = c("表示 ", -1)),
            C(t("select", {
              "onUpdate:modelValue": e[0] || (e[0] = (a) => N.value = a)
            }, [...e[12] || (e[12] = [
              t("option", { value: "linear" }, "線形", -1),
              t("option", { value: "log" }, "対数", -1)
            ])], 512), [
              [O, N.value]
            ])
          ]),
          t("label", null, [
            e[14] || (e[14] = c("上限 (Hz) ", -1)),
            C(t("input", {
              "onUpdate:modelValue": e[1] || (e[1] = (a) => z.value = a),
              type: "number",
              min: "0",
              step: "any",
              placeholder: L.value > 0 ? String(L.value.toPrecision(4)) : "自動",
              title: "空欄または 0 で自動",
              class: "amaneq-rate-limit"
            }, null, 8, ze), [
              [
                P,
                z.value,
                void 0,
                { number: !0 }
              ]
            ])
          ]),
          t("form", {
            onSubmit: e[3] || (e[3] = K((a) => y("set_scaler_interval", { seconds: w.value }), ["prevent"]))
          }, [
            t("label", null, [
              e[15] || (e[15] = c("更新周期 (秒) ", -1)),
              t("input", {
                type: "number",
                min: "1",
                max: "60",
                step: "any",
                required: "",
                value: w.value ?? i.value.scaler_interval ?? 1,
                onInput: e[2] || (e[2] = (a) => w.value = a.target.valueAsNumber),
                style: { width: "4.5em" },
                disabled: m.value || !i.value.connected
              }, null, 40, Se)
            ]),
            t("button", {
              type: "submit",
              disabled: m.value || !i.value.connected || !(w.value >= 1 && w.value <= 60)
            }, "設定", 8, De)
          ], 32),
          i.value.firmware === "Str-HRTDC" && U.value.length !== 0 ? (s(), r("label", Me, [
            e[17] || (e[17] = c(" メザニン ", -1)),
            C(t("select", {
              "onUpdate:modelValue": e[4] || (e[4] = (a) => k.value = a)
            }, [
              e[16] || (e[16] = t("option", { value: "all" }, "全スロット", -1)),
              f.value.some((a) => a.slot === "up") ? (s(), r("option", He, "Upper")) : d("", !0),
              f.value.some((a) => a.slot === "low") ? (s(), r("option", Te, "Lower")) : d("", !0)
            ], 512), [
              [O, k.value]
            ])
          ])) : d("", !0)
        ]),
        !b.value || !U.value.length ? (s(), r("p", Ue, "スケーラーデータを待っています。")) : J.value == null ? (s(), r("p", $e, o(Object.values(i.value.scaler_frames ?? {}).some((a) => a.delta === 0) ? "ハートビートフレーム番号の更新待ち" : "次のラッチからレートを計算します"), 1)) : d("", !0),
        b.value && U.value.length ? (s(), r("div", Ae, [
          (s(!0), r(q, null, x(U.value, (a) => (s(), r("table", {
            key: a.first,
            class: "amaneq-scaler"
          }, [
            t("caption", null, [
              c("CH " + o(a.first) + "–" + o(a.first + 31) + " ", 1),
              a.label ? (s(), r("span", Ne, "· " + o(a.label), 1)) : d("", !0)
            ]),
            e[19] || (e[19] = t("thead", null, [
              t("tr", null, [
                t("th", { scope: "col" }, "CH"),
                t("th", { scope: "col" }, "積算値"),
                t("th", { scope: "col" }, "レート (Hz)")
              ])
            ], -1)),
            t("tbody", null, [
              (s(!0), r(q, null, x(a.rows, (l) => (s(), r("tr", {
                key: l.channel,
                style: fe({ "--rate-width": te(l.rate, I.value, N.value) }),
                "data-over-limit": l.rate > I.value
              }, [
                t("th", Le, o(l.channel), 1),
                t("td", null, o(B(R).format(l.count)), 1),
                t("td", null, [
                  l.rate > I.value ? (s(), r("span", Ie, "▸ ")) : d("", !0),
                  c(o(l.rate == null ? "—" : B(R).format(l.rate)), 1)
                ])
              ], 12, Ve))), 128))
            ])
          ]))), 128))
        ])) : d("", !0)
      ])) : S.value === "TDC Settings" ? (s(), r("section", Re, [
        t("div", Ee, [
          e[21] || (e[21] = t("h3", null, "TDC マスク", -1)),
          t("button", {
            type: "button",
            disabled: m.value || !b.value,
            onClick: e[5] || (e[5] = (a) => y("read_mask"))
          }, "再読出し", 8, Fe),
          t("button", {
            class: "amaneq-mask-apply",
            type: "button",
            disabled: m.value || !$.value.length,
            onClick: ie
          }, [
            e[20] || (e[20] = c("適用", -1)),
            $.value.length ? (s(), r("span", Be, " (" + o($.value.length) + ")", 1)) : d("", !0)
          ], 8, je),
          u.value ? (s(), r("span", Pe, "ON＝TDC 出力有効")) : (s(), r("span", Oe, "未取得"))
        ]),
        t("div", Ke, [
          (s(!0), r(q, null, x(ae.value, (a) => (s(), r("fieldset", {
            key: a.first
          }, [
            t("legend", null, "CH " + o(a.first) + "–" + o(a.first + 31) + " " + o(a.label ?? ""), 1),
            t("div", We, [
              e[22] || (e[22] = c("現在値 ", -1)),
              t("code", null, o(se(a)), 1)
            ]),
            t("form", {
              class: "amaneq-mask-actions",
              onSubmit: K((l) => re(a), ["prevent"])
            }, [
              t("label", null, [
                e[23] || (e[23] = c("HEX ", -1)),
                C(t("input", {
                  title: "最下位ビットが先頭 CH。1 は無効、0 は有効",
                  "onUpdate:modelValue": (l) => h.value[a.first] = l,
                  type: "text",
                  size: "10",
                  maxlength: "10",
                  placeholder: "0x00000000",
                  autocomplete: "off",
                  spellcheck: "false",
                  disabled: m.value
                }, null, 8, Qe), [
                  [P, h.value[a.first]]
                ])
              ]),
              t("button", {
                type: "submit",
                disabled: m.value || !u.value || E(h.value[a.first]) == null
              }, "確定", 8, Xe),
              h.value[a.first]?.trim() ? (s(), r("span", Je, o(E(h.value[a.first]) == null ? "HEX は最大8桁" : ""), 1)) : d("", !0)
            ], 40, Ge),
            t("div", Ye, [
              (s(!0), r(q, null, x(a.rows, (l) => (s(), r("div", {
                key: l.channel,
                class: "amaneq-mask-channel"
              }, [
                t("span", null, o(l.channel), 1),
                t("button", {
                  type: "button",
                  role: "switch",
                  class: "amaneq-mask-switch",
                  "aria-label": `CH ${l.channel} TDC 出力`,
                  "aria-checked": F(l.channel) === !1,
                  "aria-description": u.value ? Y(l.channel) ? "未適用" : void 0 : "未取得",
                  "data-pending": Y(l.channel),
                  "data-known": u.value != null,
                  disabled: m.value || !u.value,
                  onClick: (j) => Z(l.channel, !F(l.channel))
                }, null, 8, Ze)
              ]))), 128))
            ])
          ]))), 128))
        ])
      ])) : S.value === "Synchronization" ? (s(), r("section", ea, [
        e[24] || (e[24] = t("h3", null, "MIKUMARI リンク", -1)),
        t("button", {
          type: "button",
          disabled: m.value || !b.value,
          onClick: e[6] || (e[6] = (a) => y("read_sync"))
        }, "同期状態を読み出す", 8, aa),
        T.value ? (s(), r("pre", ta, o(T.value), 1)) : d("", !0)
      ])) : (s(), r("section", na, [
        e[29] || (e[29] = t("h3", null, "接続設定", -1)),
        t("form", {
          onSubmit: e[9] || (e[9] = K((a) => y("configure", { host: D.value, mezzanine: M.value }), ["prevent"]))
        }, [
          t("label", null, [
            e[25] || (e[25] = c("ボード IPv4 ", -1)),
            C(t("input", {
              "onUpdate:modelValue": e[7] || (e[7] = (a) => D.value = a),
              placeholder: "192.168.10.10"
            }, null, 512), [
              [
                P,
                D.value,
                void 0,
                { trim: !0 }
              ]
            ])
          ]),
          t("label", null, [
            e[27] || (e[27] = c("HRTDC メザニン ", -1)),
            C(t("select", {
              "onUpdate:modelValue": e[8] || (e[8] = (a) => M.value = a)
            }, [...e[26] || (e[26] = [
              t("option", { value: "up" }, "Upper", -1),
              t("option", { value: "low" }, "Lower", -1),
              t("option", { value: "both" }, "両方", -1)
            ])], 512), [
              [O, M.value]
            ])
          ]),
          t("button", {
            type: "submit",
            disabled: m.value || !i.value.connected
          }, "適用", 8, la)
        ], 32),
        i.value.firmware === "Str-HRTDC" ? (s(), r(q, { key: 0 }, [
          e[28] || (e[28] = t("h3", null, "HRTDC 初期化", -1)),
          t("button", {
            type: "button",
            disabled: m.value || !b.value,
            onClick: ue
          }, "リセットして初期化", 8, sa),
          _.value ? (s(), r("p", ra, o(_.value.state) + " " + o(_.value.error), 1)) : d("", !0),
          _.value?.slots ? (s(), r("ul", ia, [
            (s(!0), r(q, null, x(_.value.slots, (a, l) => (s(), r("li", { key: l }, o(l) + " · DDR " + o(a.ddr ? "OK" : "失敗") + " · LUT " + o(a.lut ? "OK" : "失敗"), 1))), 128))
          ])) : d("", !0)
        ], 64)) : d("", !0)
      ]))
    ]));
  }
};
function da(A) {
  return be({
    setup() {
      return () => ke(oa, { client: A });
    }
  });
}
export {
  da as mount
};
