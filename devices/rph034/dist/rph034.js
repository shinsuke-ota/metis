import { ref as u, useId as ue, computed as O, onMounted as oe, onUnmounted as ie, openBlock as r, createElementBlock as d, createElementVNode as e, toDisplayString as s, createCommentVNode as A, createTextVNode as h, normalizeClass as j, Fragment as T, renderList as re, withModifiers as x, unref as z, withDirectives as W, vModelText as G, defineComponent as de, h as ce } from "vue";
const ve = ["data-theme"], me = { class: "hv-toolbar" }, pe = { class: "hv-actions" }, be = ["data-online"], he = {
  key: 0,
  class: "hv-status",
  role: "status"
}, _e = {
  class: "rph-control",
  role: "group",
  "aria-label": "全チャンネルの操作"
}, fe = ["disabled"], ge = ["data-kill"], ke = ["disabled"], xe = ["disabled"], $e = { class: "rph-mode" }, ye = ["aria-checked"], Ce = {
  class: "rph-scroll",
  tabindex: "0",
  role: "region",
  "aria-label": "RPH-034 チャンネル"
}, Ie = { key: 0 }, Le = { key: 1 }, Se = ["data-state"], Ve = { scope: "row" }, Ne = ["onSubmit"], He = ["value", "aria-label", "disabled", "onInput"], Oe = ["disabled"], Ae = ["onSubmit"], Ke = ["value", "disabled", "onInput"], Be = ["value", "disabled", "onInput"], Fe = ["disabled"], Pe = ["onSubmit"], Te = ["aria-label", "value", "disabled", "onInput"], De = ["disabled"], Me = ["title"], Re = ["onSubmit"], Ue = { class: "rph-number rph-present" }, qe = ["max", "aria-label", "value", "placeholder", "disabled", "onInput"], Ee = ["disabled"], je = { class: "rph-number rph-measured" }, ze = ["onSubmit"], We = { class: "rph-number rph-present" }, Ge = ["max", "aria-label", "value", "placeholder", "disabled", "onInput"], Je = ["disabled"], Qe = { class: "rph-number rph-measured" }, Xe = ["disabled", "onClick"], Ye = { key: 1 }, Ze = {
  key: 2,
  role: "status"
}, we = ["aria-labelledby"], et = { class: "hv-toolbar" }, tt = ["id"], lt = ["disabled"], nt = {
  key: 0,
  role: "status"
}, at = 15, st = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(K) {
    const D = K, g = u("dark"), p = u(!1), B = u(null), M = ue(), o = u(!1), v = u(!1), y = u(Array.from({ length: 4 }, (l, n) => ({ channel: n + 1 }))), C = u({}), c = u(!1), _ = u(""), R = u(""), I = u(""), L = u(4660), U = u(""), m = u({ remote: null, kill: null, error: "" }), J = O(() => ({ 0: "OFF", 1: "ON" })[m.value.remote] ?? "不明"), Q = O(() => {
      const { kill: l } = m.value;
      return l == null ? "不明" : l === 0 ? "解除" : l === at ? "全チャンネル" : `一部（0x${l.toString(16).padStart(2, "0")}）`;
    }), S = O(() => !c.value && o.value && !!U.value), f = O(() => S.value && v.value && m.value.remote === 1);
    async function b(l, n, t) {
      if (c.value || !o.value) return !1;
      c.value = !0, _.value = "処理中…";
      try {
        return await D.client.request(l, n), _.value = t, !0;
      } catch (a) {
        return _.value = a.message, !1;
      } finally {
        c.value = !1;
      }
    }
    const X = () => b("configure", { host: I.value, port: Number(L.value) }, "接続設定を保存しました。"), Y = (l) => b("off", { channel: l }, `CH ${l} の設定電圧をゼロにしたことを確認しました。`), V = (l) => l.label ? `CH ${l.channel}（${l.label}）` : `CH ${l.channel}`, N = (l, n) => `${l.channel}:${n}`, i = (l, n) => C.value[N(l, n)] ?? l[n] ?? "", k = (l, n, t) => {
      C.value[N(l, n)] = t.target.value;
    }, $ = (l, n) => N(l, n) in C.value, F = (l, ...n) => n.forEach((t) => delete C.value[N(l, t)]);
    async function Z(l) {
      await b("set_label", { channel: l.channel, label: String(i(l, "label")) }, "表示名を保存しました。") && F(l, "label");
    }
    async function w(l) {
      const n = (t) => i(l, t) === "" ? null : Number(i(l, t));
      await b(
        "set_limits",
        { channel: l.channel, voltage_max: n("voltage_max"), current_max: n("current_max") },
        `${V(l)} の許容値を保存しました。`
      ) && F(l, "voltage_max", "current_max");
    }
    const ee = {
      set_voltage: ["set_voltage", "設定電圧", " V"],
      current_limit: ["set_current_limit", "電流上限", " µA"],
      ramp: ["set_ramp", "ランプ", ""]
    };
    async function P(l, n) {
      if (i(l, n) === "") return;
      const [t, a, se] = ee[n], H = Number(i(l, n));
      n === "set_voltage" && H > (l.set_voltage ?? 0) && !window.confirm(
        `${V(l)} の設定電圧を ${l.set_voltage ?? "不明"} V から ${H} V に上げますか？
電流上限 ${l.current_limit ?? "不明"} µA、ランプ ${l.ramp ?? "不明"}`
      ) || await b(
        t,
        { channel: l.channel, value: H },
        `${V(l)} の${a}を ${H}${se} にし、読み戻して確認しました。`
      ) && F(l, n);
    }
    const q = () => y.value.map((l) => `${V(l)}：${l.set_voltage ?? "不明"} V`).join(`
`);
    function te() {
      window.confirm(`リモート操作を ON にしますか？
現在の設定電圧
${q()}`) && b("set_remote", { value: !0 }, "リモート操作を ON にしました。");
    }
    const le = () => b("kill", {}, "全チャンネルを KILL しました。");
    function ne() {
      window.confirm(`KILL を解除しますか？
設定電圧が 0 V でないチャンネルは電圧が上がります。
${q()}`) && b("release_kill", {}, "KILL を解除しました。");
    }
    let E;
    oe(() => {
      g.value = localStorage.getItem("metis-hv-theme") === "light" ? "light" : "dark", E = D.client.subscribe("rph034", (l) => {
        o.value = !!l.connected, "host" in l && (U.value = l.host, R.value = l.error || "", B.value?.open || (I.value = l.host, L.value = l.port)), v.value = o.value && !!l.online, m.value = {
          remote: v.value ? l.remote : null,
          kill: v.value ? l.kill : null,
          error: l.control_error || ""
        }, Array.isArray(l.channels) && (y.value = l.channels);
      });
    }), ie(() => E?.());
    function ae() {
      g.value = g.value === "dark" ? "light" : "dark", localStorage.setItem("metis-hv-theme", g.value);
    }
    return (l, n) => (r(), d("section", {
      class: "rph-panel hv-panel",
      "data-theme": g.value
    }, [
      e("header", me, [
        n[4] || (n[4] = e("h2", null, "RPH-034", -1)),
        e("div", pe, [
          e("button", {
            type: "button",
            onClick: ae
          }, s(g.value === "dark" ? "ライト" : "ダーク"), 1),
          e("button", {
            type: "button",
            "aria-label": "接続設定",
            title: "接続設定",
            onClick: n[0] || (n[0] = (t) => B.value?.showModal())
          }, "⚙")
        ])
      ]),
      e("p", {
        class: "hv-status",
        "data-online": v.value,
        role: "status"
      }, s(o.value ? v.value ? "RBCP 読み出し中" : R.value || "電源との通信未設定" : "Metis ノード未接続"), 9, be),
      v.value && m.value.error ? (r(), d("p", he, s(m.value.error), 1)) : A("", !0),
      e("div", _e, [
        e("span", null, [
          n[5] || (n[5] = h("リモート操作 ", -1)),
          e("strong", null, s(J.value), 1)
        ]),
        e("button", {
          type: "button",
          disabled: !S.value || !v.value || m.value.remote === 1,
          onClick: te
        }, "ON にする", 8, fe),
        e("span", {
          class: "rph-kill-state",
          "data-kill": m.value.kill > 0
        }, [
          n[6] || (n[6] = h("KILL ", -1)),
          e("strong", null, s(Q.value), 1)
        ], 8, ge),
        e("button", {
          type: "button",
          class: "rph-kill",
          disabled: !S.value,
          onClick: le
        }, "全チャンネル KILL", 8, ke),
        e("button", {
          type: "button",
          disabled: !f.value || !m.value.kill,
          onClick: ne
        }, "KILL 解除", 8, xe)
      ]),
      e("div", $e, [
        e("span", {
          class: j({ "rph-active": !p.value })
        }, "モニター", 2),
        e("button", {
          type: "button",
          role: "switch",
          "aria-label": "詳細モード",
          "aria-checked": p.value,
          onClick: n[1] || (n[1] = (t) => p.value = !p.value)
        }, [...n[7] || (n[7] = [
          e("span", { "aria-hidden": "true" }, null, -1)
        ])], 8, ye),
        e("span", {
          class: j({ "rph-active": p.value })
        }, "詳細", 2)
      ]),
      e("div", Ce, [
        e("table", null, [
          e("thead", null, [
            p.value ? (r(), d("tr", Ie, [...n[8] || (n[8] = [
              e("th", { scope: "col" }, "チャンネル", -1),
              e("th", { scope: "col" }, "表示名", -1),
              e("th", { scope: "col" }, "許容値（上限）", -1),
              e("th", { scope: "col" }, "ランプ", -1),
              e("th", { scope: "col" }, "出力", -1)
            ])])) : (r(), d("tr", Le, [...n[9] || (n[9] = [
              e("th", { scope: "col" }, "表示名", -1),
              e("th", { scope: "col" }, "電圧設定（V）", -1),
              e("th", { scope: "col" }, "電圧実測（V）", -1),
              e("th", { scope: "col" }, "電流上限（µA）", -1),
              e("th", { scope: "col" }, "電流実測（µA）", -1),
              e("th", { scope: "col" }, "出力", -1),
              e("th", { scope: "col" }, "操作", -1)
            ])]))
          ]),
          e("tbody", null, [
            (r(!0), d(T, null, re(y.value, (t) => (r(), d("tr", {
              key: t.channel,
              "data-state": !v.value || t.output == null ? "unknown" : t.output ? "on" : "off"
            }, [
              p.value ? (r(), d(T, { key: 0 }, [
                e("th", Ve, "CH " + s(t.channel), 1),
                e("td", null, [
                  e("form", {
                    onSubmit: x((a) => Z(t), ["prevent"])
                  }, [
                    e("input", {
                      value: i(t, "label"),
                      "aria-label": "CH " + t.channel + " の表示名",
                      placeholder: "表示名",
                      maxlength: "100",
                      disabled: c.value || !o.value,
                      onInput: (a) => k(t, "label", a)
                    }, null, 40, He),
                    e("button", {
                      disabled: c.value || !o.value
                    }, "保存", 8, Oe)
                  ], 40, Ne)
                ]),
                e("td", null, [
                  e("form", {
                    onSubmit: x((a) => w(t), ["prevent"])
                  }, [
                    e("label", null, [
                      n[10] || (n[10] = h("電圧 ", -1)),
                      e("input", {
                        class: "rph-value",
                        type: "number",
                        min: "0",
                        max: "3000",
                        step: "1",
                        placeholder: "未設定",
                        value: i(t, "voltage_max"),
                        disabled: c.value || !o.value,
                        onInput: (a) => k(t, "voltage_max", a)
                      }, null, 40, Ke),
                      n[11] || (n[11] = h(" V", -1))
                    ]),
                    e("label", null, [
                      n[12] || (n[12] = h("電流 ", -1)),
                      e("input", {
                        class: "rph-value",
                        type: "number",
                        min: "0",
                        max: "2000",
                        step: "1",
                        placeholder: "未設定",
                        value: i(t, "current_max"),
                        disabled: c.value || !o.value,
                        onInput: (a) => k(t, "current_max", a)
                      }, null, 40, Be),
                      n[13] || (n[13] = h(" µA", -1))
                    ]),
                    e("button", {
                      disabled: c.value || !o.value
                    }, "保存", 8, Fe)
                  ], 40, Ae)
                ]),
                e("td", null, [
                  e("form", {
                    onSubmit: x((a) => P(t, "ramp"), ["prevent"])
                  }, [
                    e("input", {
                      class: "rph-value",
                      type: "number",
                      min: "1",
                      max: "255",
                      step: "1",
                      title: "単位は未確認です",
                      "aria-label": "CH " + t.channel + " のランプ",
                      value: i(t, "ramp"),
                      disabled: !f.value,
                      onInput: (a) => k(t, "ramp", a)
                    }, null, 40, Te),
                    e("button", {
                      disabled: !f.value || !$(t, "ramp")
                    }, "設定", 8, De)
                  ], 40, Pe)
                ]),
                e("td", null, s(t.output == null ? "不明" : t.output ? "ON" : "OFF"), 1)
              ], 64)) : (r(), d(T, { key: 1 }, [
                e("th", {
                  scope: "row",
                  title: t.label
                }, s(t.label || "CH " + t.channel), 9, Me),
                e("td", null, [
                  e("form", {
                    onSubmit: x((a) => P(t, "set_voltage"), ["prevent"])
                  }, [
                    e("span", Ue, s(t.set_voltage ?? "—"), 1),
                    e("input", {
                      class: "rph-value",
                      type: "number",
                      min: "0",
                      max: t.voltage_max ?? 3e3,
                      step: "1",
                      "aria-label": "CH " + t.channel + " の設定電圧",
                      value: $(t, "set_voltage") ? i(t, "set_voltage") : "",
                      placeholder: t.voltage_max == null ? "未設定" : "0〜" + t.voltage_max,
                      disabled: !f.value || t.voltage_max == null,
                      onInput: (a) => k(t, "set_voltage", a)
                    }, null, 40, qe),
                    e("button", {
                      disabled: !f.value || !$(t, "set_voltage")
                    }, "設定", 8, Ee)
                  ], 40, Re)
                ]),
                e("td", je, s(t.voltage ?? "—"), 1),
                e("td", null, [
                  e("form", {
                    onSubmit: x((a) => P(t, "current_limit"), ["prevent"])
                  }, [
                    e("span", We, s(t.current_limit ?? "—"), 1),
                    e("input", {
                      class: "rph-value",
                      type: "number",
                      min: "0",
                      max: t.current_max ?? 2e3,
                      step: "1",
                      "aria-label": "CH " + t.channel + " の電流上限",
                      value: $(t, "current_limit") ? i(t, "current_limit") : "",
                      placeholder: t.current_max == null ? "未設定" : "0〜" + t.current_max,
                      disabled: !f.value || t.current_max == null,
                      onInput: (a) => k(t, "current_limit", a)
                    }, null, 40, Ge),
                    e("button", {
                      disabled: !f.value || !$(t, "current_limit")
                    }, "設定", 8, Je)
                  ], 40, ze)
                ]),
                e("td", Qe, s(t.current ?? "—"), 1),
                e("td", null, s(t.output == null ? "不明" : t.output ? "ON" : "OFF"), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: !S.value,
                    onClick: (a) => Y(t.channel)
                  }, " 0 V にする ", 8, Xe)
                ])
              ], 64))
            ], 8, Se))), 128))
          ])
        ])
      ]),
      !p.value && y.value.some((t) => t.voltage_max == null || t.current_max == null) ? (r(), d("p", Ye, " 許容値が未設定のチャンネルは設定できません。「詳細」で保存してください。")) : A("", !0),
      _.value ? (r(), d("p", Ze, s(_.value), 1)) : A("", !0),
      e("dialog", {
        ref_key: "settingsDialog",
        ref: B,
        class: "hv-settings",
        "aria-labelledby": z(M)
      }, [
        e("header", et, [
          e("h3", { id: z(M) }, "接続設定", 8, tt),
          n[14] || (n[14] = e("form", { method: "dialog" }, [
            e("button", null, "閉じる")
          ], -1))
        ]),
        e("form", {
          class: "hv-settings-form",
          onSubmit: x(X, ["prevent"])
        }, [
          e("label", null, [
            n[15] || (n[15] = h("RBCP IPv4 アドレス ", -1)),
            W(e("input", {
              "onUpdate:modelValue": n[2] || (n[2] = (t) => I.value = t),
              placeholder: "未設定"
            }, null, 512), [
              [
                G,
                I.value,
                void 0,
                { trim: !0 }
              ]
            ])
          ]),
          e("label", null, [
            n[16] || (n[16] = h("UDP ポート ", -1)),
            W(e("input", {
              "onUpdate:modelValue": n[3] || (n[3] = (t) => L.value = t),
              type: "number",
              min: "1",
              max: "65535",
              required: ""
            }, null, 512), [
              [
                G,
                L.value,
                void 0,
                { number: !0 }
              ]
            ])
          ]),
          e("button", {
            disabled: c.value || !o.value
          }, "接続設定を保存", 8, lt)
        ], 32),
        _.value ? (r(), d("p", nt, s(_.value), 1)) : A("", !0)
      ], 8, we)
    ], 8, ve));
  }
};
function ot(K) {
  return de({
    setup() {
      return () => ce(st, { client: K });
    }
  });
}
export {
  ot as mount
};
