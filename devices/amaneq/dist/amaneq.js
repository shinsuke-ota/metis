import { ref as c, computed as f, onMounted as de, onUnmounted as me, openBlock as o, createElementBlock as i, createBlock as ve, resolveDynamicComponent as ce, withCtx as fe, createTextVNode as m, toDisplayString as r, unref as j, createElementVNode as t, Fragment as q, renderList as x, createCommentVNode as v, withDirectives as C, vModelSelect as B, vModelText as P, withModifiers as K, normalizeStyle as pe, defineComponent as be, h as ke } from "vue";
const he = '.amaneq-header,.amaneq-tabs,.amaneq-scaler-summary{display:flex;align-items:baseline;flex-wrap:wrap;gap:.25rem .75rem}.amaneq-header h2,.amaneq-header p,.amaneq-scaler-summary h3{margin:0}.amaneq-tabs{margin-block:.5rem}.amaneq-tabs button{padding:.3rem .55rem;background:#dce7ef;color:#172d3a}.amaneq-tabs button[aria-pressed=true]{background:#145780;color:#fff}.amaneq-scaler-summary{margin-block:.5rem;font-size:.79rem;font-variant-numeric:tabular-nums}.amaneq-scaler-summary label{margin-inline-start:auto}.amaneq-rate-limit{width:7em}.amaneq-scaler-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.5rem;align-items:start}.amaneq-scaler{width:100%;table-layout:fixed;border-spacing:0;color:#172d3a;background:#f9fcfe;font-size:.72rem;font-variant-numeric:tabular-nums}.amaneq-scaler caption{text-align:left;padding:.2rem .35rem;color:#f6fcff;background:#174b62;font-weight:650}.amaneq-scaler thead{background:#dce9ef}.amaneq-scaler th,.amaneq-scaler td{text-align:right;white-space:nowrap;padding:0 .32rem;line-height:1.03rem}.amaneq-scaler th:first-child{text-align:left;width:3.5ch}.amaneq-scaler tbody tr{background-image:linear-gradient(to right,#a5dce2 var(--rate-width),transparent var(--rate-width))}.amaneq-scaler tbody tr:nth-child(2n){background-color:#eaf2f7}.amaneq-scaler tbody tr:hover{outline:1px solid #145780;outline-offset:-1px}.amaneq-mask-actions{display:flex;align-items:center;flex-wrap:wrap;gap:.3rem .55rem;margin-block:.35rem;font-size:.82rem}.amaneq-mask-actions h3,.amaneq-mask-note{margin:.3rem 0}.amaneq-mask-note{font-size:.8rem}.amaneq-mask-actions button{padding:.3rem .55rem}.amaneq-mask-actions button:disabled{opacity:.55;cursor:default}.amaneq-mask-groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,28rem),1fr));gap:.55rem}.amaneq-mask-groups fieldset{min-width:0;margin:0;padding:.35rem .5rem .5rem;border:1px solid #afc6d2;border-radius:.4rem}.amaneq-mask-groups legend{font-weight:650}.amaneq-mask-channels{display:grid;grid-template-columns:repeat(auto-fit,minmax(5rem,1fr));gap:.25rem}.amaneq-mask-channel{display:flex;align-items:center;justify-content:space-between;gap:.25rem;padding:.15rem .25rem;border-radius:.25rem;background:#f8fbfd;font-size:.75rem}.amaneq-mask-switch{position:relative;width:2rem;height:1.1rem;padding:0;border:1px solid transparent;border-radius:1rem;background:#ad582d}.amaneq-mask-switch:after{content:"";position:absolute;top:.12rem;left:.14rem;width:.72rem;height:.72rem;border-radius:50%;background:#fff}.amaneq-mask-switch[aria-checked=true]{background:#237854}.amaneq-mask-switch[aria-checked=true]:after{transform:translate(.84rem)}.amaneq-mask-switch[data-known=false]{background:#75858e;opacity:.55}.amaneq-mask-switch[data-known=false]:after{display:none}.amaneq-mask-switch[data-pending=true]{animation:amaneq-pending-switch 1.6s ease-in-out infinite}@keyframes amaneq-pending-switch{50%{opacity:.35}}@media(prefers-reduced-motion:reduce){.amaneq-mask-switch[data-pending=true]{animation:none;background-image:repeating-linear-gradient(135deg,transparent 0 3px,#ffffff65 3px 5px)}}', ye = { class: "amaneq" }, ge = { class: "amaneq-header" }, qe = {
  "aria-label": "AMANEQ",
  class: "amaneq-tabs"
}, we = ["aria-pressed", "onClick"], _e = {
  key: 0,
  role: "alert"
}, xe = { key: 1 }, Ce = { class: "amaneq-scaler-summary" }, ze = ["placeholder"], Se = ["value", "disabled"], De = ["disabled"], Me = { key: 0 }, He = {
  key: 0,
  value: "up"
}, $e = {
  key: 1,
  value: "low"
}, Te = { key: 0 }, Ue = {
  key: 1,
  role: "status"
}, Ne = {
  key: 2,
  class: "amaneq-scaler-grid"
}, Ae = { key: 0 }, Fe = ["data-over-limit"], Oe = { scope: "row" }, Ve = {
  key: 0,
  title: "表示上限を超過",
  "aria-label": "表示上限を超過"
}, Le = { key: 2 }, Re = { class: "amaneq-mask-actions" }, Ie = ["disabled"], Ee = ["disabled"], je = { key: 0 }, Be = {
  key: 0,
  role: "status"
}, Pe = {
  key: 1,
  class: "amaneq-mask-note"
}, Ke = { class: "amaneq-mask-groups" }, Qe = { class: "amaneq-mask-actions" }, We = ["onSubmit"], Ge = ["onUpdate:modelValue", "disabled"], Xe = ["disabled"], Je = {
  key: 0,
  role: "status"
}, Ye = { class: "amaneq-mask-channels" }, Ze = ["aria-label", "aria-checked", "aria-description", "data-pending", "data-known", "disabled", "onClick"], ea = { key: 3 }, aa = ["disabled"], ta = ["disabled"], la = ["disabled"], na = {
  key: 0,
  style: { "white-space": "pre-wrap" }
}, sa = { key: 4 }, oa = ["disabled"], ia = ["disabled"], ra = {
  key: 0,
  role: "status"
}, ua = { key: 1 }, da = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(N) {
    const Q = N, s = c({}), D = c(""), M = c("up"), w = c(null), A = c("linear"), z = c(null), S = c("Scalers"), h = c("all"), g = c(/* @__PURE__ */ new Map()), y = c({}), H = c(""), $ = c(""), F = c(!1);
    let W, G = !1;
    const p = f(() => s.value.channels ?? []), ee = f(() => p.value.filter((l) => h.value === "all" || l.slot === h.value));
    function X(l) {
      const e = /* @__PURE__ */ new Map();
      for (const a of l) {
        const n = Math.floor(a.channel / 32) * 32;
        e.has(n) || e.set(n, []), e.get(n).push(a);
      }
      return [...e].map(([a, n]) => ({
        first: a,
        rows: n,
        label: { up: "Upper", low: "Lower" }[n[0].slot]
      }));
    }
    const T = f(() => X(ee.value)), ae = f(() => X(p.value)), d = f(() => b.value && Array.isArray(s.value.masked_channels) ? new Set(s.value.masked_channels) : null), U = f(() => d.value ? [...g.value].filter(
      ([l, e]) => d.value.has(l) !== e
    ) : []), O = f(() => Math.max(0, ...p.value.map(({ rate: l }) => l ?? 0))), V = f(() => Number.isFinite(z.value) && z.value > 0 ? z.value : O.value);
    function te(l, e, a) {
      if (!(l > 0 && e > 0)) return "0%";
      const n = Math.min(l, e);
      return `${100 * (a === "log" ? Math.log1p(n) / Math.log1p(e) : n / e)}%`;
    }
    const J = f(() => p.value.length > 0 && p.value.every(({ rate: l }) => l != null) ? p.value.reduce((l, { rate: e }) => l + e, 0) : null), _ = f(() => s.value.initialization), u = f(() => F.value || ["queued", "running"].includes(_.value?.state)), b = f(() => s.value.connected && s.value.online), L = new Intl.NumberFormat("ja-JP", { maximumFractionDigits: 1 }), le = (l) => l == null ? "—" : `${L.format(l)} Hz`, ne = ["Scalers", "TDC Settings", "Synchronization", "Diagnostics"];
    async function k(l, e) {
      F.value = !0, H.value = "";
      try {
        const a = await Q.client.request(l, e);
        if (l === "configure" && (g.value.clear(), y.value = {}, $.value = "", h.value = "all"), l === "initialize" && s.value.initialization?.id !== a.id && (s.value = { ...s.value, initialization: a }), l === "set_scaler_interval" && (s.value = { ...s.value, scaler_interval: a.scaler_interval }, w.value = null), l === "read_sync" && ($.value = a.report), l === "set_hbf_state" && (s.value = { ...s.value, hbf_state: a.hbf_state }), Array.isArray(a.masked_channels) && (s.value = { ...s.value, masked_channels: a.masked_channels }, l === "apply_mask"))
          for (const [n, E] of g.value)
            a.masked_channels.includes(n) === E && g.value.delete(n);
      } catch (a) {
        H.value = a.message, l === "apply_mask" && (s.value = { ...s.value, masked_channels: null });
      } finally {
        F.value = !1;
      }
    }
    function se(l) {
      return d.value ? `0x${l.rows.reduce((a, { channel: n }) => d.value.has(n) ? a + 2 ** (n - l.first) : a, 0).toString(16).toUpperCase().padStart(8, "0")}` : "未取得";
    }
    function R(l = "") {
      const e = l.trim();
      return /^(?:0x)?[0-9a-f]{1,8}$/i.test(e) ? Number.parseInt(e, 16) : null;
    }
    function I(l) {
      return g.value.get(l) ?? d.value?.has(l);
    }
    function Y(l) {
      return d.value != null && I(l) !== d.value.has(l);
    }
    function Z(l, e) {
      e === d.value.has(l) ? g.value.delete(l) : g.value.set(l, e);
    }
    function oe(l) {
      const e = R(y.value[l.first]);
      if (!(e == null || !d.value || u.value)) {
        for (const { channel: a } of l.rows)
          Z(a, !!(e & 1 << a - l.first));
        delete y.value[l.first];
      }
    }
    function ie() {
      const l = [], e = [];
      for (const [a, n] of U.value)
        (n ? l : e).push(a);
      !u.value && l.length + e.length && k("apply_mask", { mask: l, unmask: e });
    }
    function re(l) {
      S.value = l, l === "TDC Settings" && b.value && !u.value && k("read_mask");
    }
    function ue() {
      window.confirm(`${s.value.host} の本体とメザニンをリセットして初期化しますか？`) && k("initialize");
    }
    return de(() => {
      W = Q.client.subscribe("amaneq", (l) => {
        if (!l.connected) {
          s.value = { ...s.value, connected: !1 };
          return;
        }
        G || (D.value = l.host ?? "", M.value = l.mezzanine ?? "up", G = !0), s.value = l, h.value !== "all" && !p.value.some((e) => e.slot === h.value) && (h.value = "all");
      });
    }), me(() => W?.()), (l, e) => (o(), i("article", ye, [
      (o(), ve(ce("style"), null, {
        default: fe(() => [
          m(r(j(he)), 1)
        ]),
        _: 1
      })),
      t("header", ge, [
        e[12] || (e[12] = t("h2", null, "AMANEQ", -1)),
        t("p", null, r(s.value.firmware ?? (s.value.firmware_id == null ? "FW 未取得" : "未対応 FW")) + " " + r(s.value.version) + " · " + r(s.value.host || "未設定") + " · " + r(b.value ? "RBCP 応答あり" : "未接続・読出し異常"), 1)
      ]),
      t("nav", qe, [
        (o(), i(q, null, x(ne, (a) => t("button", {
          key: a,
          type: "button",
          "aria-pressed": S.value === a,
          onClick: (n) => re(a)
        }, r(a), 9, we)), 64))
      ]),
      H.value || s.value.error ? (o(), i("p", _e, r(H.value || s.value.error), 1)) : v("", !0),
      S.value === "Scalers" ? (o(), i("section", xe, [
        t("div", Ce, [
          e[20] || (e[20] = t("h3", null, "フリーラン入力レート", -1)),
          t("span", null, [
            e[13] || (e[13] = m("全入力合計 ", -1)),
            t("b", null, r(b.value ? le(J.value) : "—"), 1)
          ]),
          t("label", null, [
            e[15] || (e[15] = m("表示 ", -1)),
            C(t("select", {
              "onUpdate:modelValue": e[0] || (e[0] = (a) => A.value = a)
            }, [...e[14] || (e[14] = [
              t("option", { value: "linear" }, "線形", -1),
              t("option", { value: "log" }, "対数", -1)
            ])], 512), [
              [B, A.value]
            ])
          ]),
          t("label", null, [
            e[16] || (e[16] = m("上限 (Hz) ", -1)),
            C(t("input", {
              "onUpdate:modelValue": e[1] || (e[1] = (a) => z.value = a),
              type: "number",
              min: "0",
              step: "any",
              placeholder: O.value > 0 ? String(O.value.toPrecision(4)) : "自動",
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
            onSubmit: e[3] || (e[3] = K((a) => k("set_scaler_interval", { seconds: w.value }), ["prevent"]))
          }, [
            t("label", null, [
              e[17] || (e[17] = m("更新周期 (秒) ", -1)),
              t("input", {
                type: "number",
                min: "1",
                max: "60",
                step: "any",
                required: "",
                value: w.value ?? s.value.scaler_interval ?? 1,
                onInput: e[2] || (e[2] = (a) => w.value = a.target.valueAsNumber),
                style: { width: "4.5em" },
                disabled: u.value || !s.value.connected
              }, null, 40, Se)
            ]),
            t("button", {
              type: "submit",
              disabled: u.value || !s.value.connected || !(w.value >= 1 && w.value <= 60)
            }, "設定", 8, De)
          ], 32),
          s.value.firmware === "Str-HRTDC" && T.value.length !== 0 ? (o(), i("label", Me, [
            e[19] || (e[19] = m(" メザニン ", -1)),
            C(t("select", {
              "onUpdate:modelValue": e[4] || (e[4] = (a) => h.value = a)
            }, [
              e[18] || (e[18] = t("option", { value: "all" }, "全スロット", -1)),
              p.value.some((a) => a.slot === "up") ? (o(), i("option", He, "Upper")) : v("", !0),
              p.value.some((a) => a.slot === "low") ? (o(), i("option", $e, "Lower")) : v("", !0)
            ], 512), [
              [B, h.value]
            ])
          ])) : v("", !0)
        ]),
        !b.value || !T.value.length ? (o(), i("p", Te, "スケーラーデータを待っています。")) : J.value == null ? (o(), i("p", Ue, r(Object.values(s.value.scaler_frames ?? {}).some((a) => a.delta === 0) ? "ハートビートフレーム番号の更新待ち" : "次のラッチからレートを計算します"), 1)) : v("", !0),
        b.value && T.value.length ? (o(), i("div", Ne, [
          (o(!0), i(q, null, x(T.value, (a) => (o(), i("table", {
            key: a.first,
            class: "amaneq-scaler"
          }, [
            t("caption", null, [
              m("CH " + r(a.first) + "–" + r(a.first + 31) + " ", 1),
              a.label ? (o(), i("span", Ae, "· " + r(a.label), 1)) : v("", !0)
            ]),
            e[21] || (e[21] = t("thead", null, [
              t("tr", null, [
                t("th", { scope: "col" }, "CH"),
                t("th", { scope: "col" }, "積算値"),
                t("th", { scope: "col" }, "レート (Hz)")
              ])
            ], -1)),
            t("tbody", null, [
              (o(!0), i(q, null, x(a.rows, (n) => (o(), i("tr", {
                key: n.channel,
                style: pe({ "--rate-width": te(n.rate, V.value, A.value) }),
                "data-over-limit": n.rate > V.value
              }, [
                t("th", Oe, r(n.channel), 1),
                t("td", null, r(j(L).format(n.count)), 1),
                t("td", null, [
                  n.rate > V.value ? (o(), i("span", Ve, "▸ ")) : v("", !0),
                  m(r(n.rate == null ? "—" : j(L).format(n.rate)), 1)
                ])
              ], 12, Fe))), 128))
            ])
          ]))), 128))
        ])) : v("", !0)
      ])) : S.value === "TDC Settings" ? (o(), i("section", Le, [
        t("div", Re, [
          e[23] || (e[23] = t("h3", null, "TDC マスク", -1)),
          t("button", {
            type: "button",
            disabled: u.value || !b.value,
            onClick: e[5] || (e[5] = (a) => k("read_mask"))
          }, "再読出し", 8, Ie),
          t("button", {
            class: "amaneq-mask-apply",
            type: "button",
            disabled: u.value || !U.value.length,
            onClick: ie
          }, [
            e[22] || (e[22] = m("適用", -1)),
            U.value.length ? (o(), i("span", je, " (" + r(U.value.length) + ")", 1)) : v("", !0)
          ], 8, Ee),
          d.value ? (o(), i("span", Pe, "ON＝TDC 出力有効")) : (o(), i("span", Be, "未取得"))
        ]),
        t("div", Ke, [
          (o(!0), i(q, null, x(ae.value, (a) => (o(), i("fieldset", {
            key: a.first
          }, [
            t("legend", null, "CH " + r(a.first) + "–" + r(a.first + 31) + " " + r(a.label ?? ""), 1),
            t("div", Qe, [
              e[24] || (e[24] = m("現在値 ", -1)),
              t("code", null, r(se(a)), 1)
            ]),
            t("form", {
              class: "amaneq-mask-actions",
              onSubmit: K((n) => oe(a), ["prevent"])
            }, [
              t("label", null, [
                e[25] || (e[25] = m("HEX ", -1)),
                C(t("input", {
                  title: "最下位ビットが先頭 CH。1 は無効、0 は有効",
                  "onUpdate:modelValue": (n) => y.value[a.first] = n,
                  type: "text",
                  size: "10",
                  maxlength: "10",
                  placeholder: "0x00000000",
                  autocomplete: "off",
                  spellcheck: "false",
                  disabled: u.value
                }, null, 8, Ge), [
                  [P, y.value[a.first]]
                ])
              ]),
              t("button", {
                type: "submit",
                disabled: u.value || !d.value || R(y.value[a.first]) == null
              }, "確定", 8, Xe),
              y.value[a.first]?.trim() ? (o(), i("span", Je, r(R(y.value[a.first]) == null ? "HEX は最大8桁" : ""), 1)) : v("", !0)
            ], 40, We),
            t("div", Ye, [
              (o(!0), i(q, null, x(a.rows, (n) => (o(), i("div", {
                key: n.channel,
                class: "amaneq-mask-channel"
              }, [
                t("span", null, r(n.channel), 1),
                t("button", {
                  type: "button",
                  role: "switch",
                  class: "amaneq-mask-switch",
                  "aria-label": `CH ${n.channel} TDC 出力`,
                  "aria-checked": I(n.channel) === !1,
                  "aria-description": d.value ? Y(n.channel) ? "未適用" : void 0 : "未取得",
                  "data-pending": Y(n.channel),
                  "data-known": d.value != null,
                  disabled: u.value || !d.value,
                  onClick: (E) => Z(n.channel, !I(n.channel))
                }, null, 8, Ze)
              ]))), 128))
            ])
          ]))), 128))
        ])
      ])) : S.value === "Synchronization" ? (o(), i("section", ea, [
        e[27] || (e[27] = t("h3", null, "Heartbeat frame", -1)),
        t("p", null, [
          e[26] || (e[26] = m("状態 ", -1)),
          t("b", null, r(s.value.hbf_state == null ? "未取得" : s.value.hbf_state ? "ON（DAQ running）" : "OFF（idle）"), 1),
          t("button", {
            type: "button",
            disabled: u.value || !s.value.connected || !s.value.host,
            onClick: e[6] || (e[6] = (a) => k("set_hbf_state", { on: !0 }))
          }, "ON", 8, aa),
          t("button", {
            type: "button",
            disabled: u.value || !s.value.connected || !s.value.host,
            onClick: e[7] || (e[7] = (a) => k("set_hbf_state", { on: !1 }))
          }, "OFF", 8, ta)
        ]),
        e[28] || (e[28] = t("p", { class: "amaneq-mask-note" }, "クロック網の root（MikumariClock-Root など）で切り替えると下流に伝わります。スタンドアロンのボードは常に ON です。", -1)),
        e[29] || (e[29] = t("h3", null, "MIKUMARI リンク", -1)),
        t("button", {
          type: "button",
          disabled: u.value || !b.value,
          onClick: e[8] || (e[8] = (a) => k("read_sync"))
        }, "同期状態を読み出す", 8, la),
        $.value ? (o(), i("pre", na, r($.value), 1)) : v("", !0)
      ])) : (o(), i("section", sa, [
        e[34] || (e[34] = t("h3", null, "接続設定", -1)),
        t("form", {
          onSubmit: e[11] || (e[11] = K((a) => k("configure", { host: D.value, mezzanine: M.value }), ["prevent"]))
        }, [
          t("label", null, [
            e[30] || (e[30] = m("ボード IPv4 ", -1)),
            C(t("input", {
              "onUpdate:modelValue": e[9] || (e[9] = (a) => D.value = a),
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
            e[32] || (e[32] = m("HRTDC メザニン ", -1)),
            C(t("select", {
              "onUpdate:modelValue": e[10] || (e[10] = (a) => M.value = a)
            }, [...e[31] || (e[31] = [
              t("option", { value: "up" }, "Upper", -1),
              t("option", { value: "low" }, "Lower", -1),
              t("option", { value: "both" }, "両方", -1)
            ])], 512), [
              [B, M.value]
            ])
          ]),
          t("button", {
            type: "submit",
            disabled: u.value || !s.value.connected
          }, "適用", 8, oa)
        ], 32),
        s.value.firmware === "Str-HRTDC" ? (o(), i(q, { key: 0 }, [
          e[33] || (e[33] = t("h3", null, "HRTDC 初期化", -1)),
          t("button", {
            type: "button",
            disabled: u.value || !b.value,
            onClick: ue
          }, "リセットして初期化", 8, ia),
          _.value ? (o(), i("p", ra, r(_.value.state) + " " + r(_.value.error), 1)) : v("", !0),
          _.value?.slots ? (o(), i("ul", ua, [
            (o(!0), i(q, null, x(_.value.slots, (a, n) => (o(), i("li", { key: n }, r(n) + " · DDR " + r(a.ddr ? "OK" : "失敗") + " · LUT " + r(a.lut ? "OK" : "失敗"), 1))), 128))
          ])) : v("", !0)
        ], 64)) : v("", !0)
      ]))
    ]));
  }
};
function va(N) {
  return be({
    setup() {
      return () => ke(da, { client: N });
    }
  });
}
export {
  va as mount
};
