import { ref as u, useId as ue, computed as N, onMounted as oe, onUnmounted as ie, openBlock as r, createElementBlock as d, createElementVNode as e, toDisplayString as s, createCommentVNode as H, createTextVNode as h, normalizeClass as z, Fragment as D, renderList as re, withModifiers as x, unref as W, withDirectives as G, vModelText as J, defineComponent as de, h as ce } from "vue";
const ve = ["data-theme"], me = { class: "hv-toolbar" }, pe = { class: "hv-actions" }, be = ["data-online"], he = {
  key: 0,
  class: "hv-status",
  role: "status"
}, _e = {
  class: "rph-control",
  role: "group",
  "aria-label": "全チャンネルの操作"
}, fe = ["disabled"], ge = ["disabled"], ke = ["data-kill"], xe = ["disabled"], $e = ["disabled"], ye = { class: "rph-mode" }, Ce = ["aria-checked"], Ie = {
  class: "rph-scroll",
  tabindex: "0",
  role: "region",
  "aria-label": "RPH-034 チャンネル"
}, Le = { key: 0 }, Se = { key: 1 }, Oe = ["data-state"], Ve = { scope: "row" }, Fe = ["onSubmit"], Ne = ["value", "aria-label", "disabled", "onInput"], He = ["disabled"], Ae = ["onSubmit"], Ke = ["value", "disabled", "onInput"], Be = ["value", "disabled", "onInput"], Pe = ["disabled"], Te = ["onSubmit"], De = ["aria-label", "value", "disabled", "onInput"], Me = ["disabled"], Re = ["title"], qe = ["onSubmit"], Ue = { class: "rph-number rph-present" }, Ee = ["max", "aria-label", "value", "placeholder", "disabled", "onInput"], je = ["disabled"], ze = { class: "rph-number rph-measured" }, We = ["onSubmit"], Ge = { class: "rph-number rph-present" }, Je = ["max", "aria-label", "value", "placeholder", "disabled", "onInput"], Qe = ["disabled"], Xe = { class: "rph-number rph-measured" }, Ye = ["disabled", "onClick"], Ze = { key: 1 }, we = {
  key: 2,
  role: "status"
}, et = ["aria-labelledby"], tt = { class: "hv-toolbar" }, lt = ["id"], nt = ["disabled"], at = {
  key: 0,
  role: "status"
}, st = 15, ut = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(A) {
    const M = A, g = u("dark"), p = u(!1), K = u(null), R = ue(), o = u(!1), m = u(!1), C = u(Array.from({ length: 4 }, (l, n) => ({ channel: n + 1 }))), I = u({}), c = u(!1), _ = u(""), q = u(""), L = u(""), S = u(4660), U = u(""), v = u({ remote: null, kill: null, error: "" }), Q = N(() => ({ 0: "OFF", 1: "ON" })[v.value.remote] ?? "不明"), X = N(() => {
      const { kill: l } = v.value;
      return l == null ? "不明" : l === 0 ? "解除" : l === st ? "全チャンネル" : `一部（0x${l.toString(16).padStart(2, "0")}）`;
    }), $ = N(() => !c.value && o.value && !!U.value), f = N(() => $.value && m.value && v.value.remote === 1);
    async function b(l, n, t) {
      if (c.value || !o.value) return !1;
      c.value = !0, _.value = "処理中…";
      try {
        return await M.client.request(l, n), _.value = t, !0;
      } catch (a) {
        return _.value = a.message, !1;
      } finally {
        c.value = !1;
      }
    }
    const Y = () => b("configure", { host: L.value, port: Number(S.value) }, "接続設定を保存しました。"), Z = (l) => b("off", { channel: l }, `CH ${l} の設定電圧をゼロにしたことを確認しました。`), O = (l) => l.label ? `CH ${l.channel}（${l.label}）` : `CH ${l.channel}`, V = (l, n) => `${l.channel}:${n}`, i = (l, n) => I.value[V(l, n)] ?? l[n] ?? "", k = (l, n, t) => {
      I.value[V(l, n)] = t.target.value;
    }, y = (l, n) => V(l, n) in I.value, B = (l, ...n) => n.forEach((t) => delete I.value[V(l, t)]);
    async function w(l) {
      await b("set_label", { channel: l.channel, label: String(i(l, "label")) }, "表示名を保存しました。") && B(l, "label");
    }
    async function ee(l) {
      const n = (t) => i(l, t) === "" ? null : Number(i(l, t));
      await b(
        "set_limits",
        { channel: l.channel, voltage_max: n("voltage_max"), current_max: n("current_max") },
        `${O(l)} の許容値を保存しました。`
      ) && B(l, "voltage_max", "current_max");
    }
    const te = {
      set_voltage: ["set_voltage", "設定電圧", " V"],
      current_limit: ["set_current_limit", "電流上限", " µA"],
      ramp: ["set_ramp", "ランプ", ""]
    };
    async function P(l, n) {
      if (i(l, n) === "") return;
      const [t, a, se] = te[n], F = Number(i(l, n));
      n === "set_voltage" && F > (l.set_voltage ?? 0) && !window.confirm(
        `${O(l)} の設定電圧を ${l.set_voltage ?? "不明"} V から ${F} V に上げますか？
電流上限 ${l.current_limit ?? "不明"} µA、ランプ ${l.ramp ?? "不明"}`
      ) || await b(
        t,
        { channel: l.channel, value: F },
        `${O(l)} の${a}を ${F}${se} にし、読み戻して確認しました。`
      ) && B(l, n);
    }
    const T = () => C.value.map((l) => `${O(l)}：${l.set_voltage ?? "不明"} V`).join(`
`);
    function E(l) {
      const n = l ? `リモート操作を ON にしますか？
現在の設定電圧
${T()}` : `リモート操作を OFF にしますか？
出力中の電圧がどうなるかは、実機で確かめてください。
${T()}`;
      window.confirm(n) && b("set_remote", { value: l }, `リモート操作を ${l ? "ON" : "OFF"} にしました。`);
    }
    const le = () => b("kill", {}, "全チャンネルを KILL しました。");
    function ne() {
      window.confirm(`KILL を解除しますか？
設定電圧が 0 V でないチャンネルは電圧が上がります。
${T()}`) && b("release_kill", {}, "KILL を解除しました。");
    }
    let j;
    oe(() => {
      g.value = localStorage.getItem("metis-hv-theme") === "light" ? "light" : "dark", j = M.client.subscribe("rph034", (l) => {
        o.value = !!l.connected, "host" in l && (U.value = l.host, q.value = l.error || "", K.value?.open || (L.value = l.host, S.value = l.port)), m.value = o.value && !!l.online, v.value = {
          remote: m.value ? l.remote : null,
          kill: m.value ? l.kill : null,
          error: l.control_error || ""
        }, Array.isArray(l.channels) && (C.value = l.channels);
      });
    }), ie(() => j?.());
    function ae() {
      g.value = g.value === "dark" ? "light" : "dark", localStorage.setItem("metis-hv-theme", g.value);
    }
    return (l, n) => (r(), d("section", {
      class: "rph-panel hv-panel",
      "data-theme": g.value
    }, [
      e("header", me, [
        n[6] || (n[6] = e("h2", null, "RPH-034", -1)),
        e("div", pe, [
          e("button", {
            type: "button",
            onClick: ae
          }, s(g.value === "dark" ? "ライト" : "ダーク"), 1),
          e("button", {
            type: "button",
            "aria-label": "接続設定",
            title: "接続設定",
            onClick: n[0] || (n[0] = (t) => K.value?.showModal())
          }, "⚙")
        ])
      ]),
      e("p", {
        class: "hv-status",
        "data-online": m.value,
        role: "status"
      }, s(o.value ? m.value ? "RBCP 読み出し中" : q.value || "電源との通信未設定" : "Metis ノード未接続"), 9, be),
      m.value && v.value.error ? (r(), d("p", he, s(v.value.error), 1)) : H("", !0),
      e("div", _e, [
        e("span", null, [
          n[7] || (n[7] = h("リモート操作 ", -1)),
          e("strong", null, s(Q.value), 1)
        ]),
        e("button", {
          type: "button",
          disabled: !$.value || !m.value || v.value.remote === 1,
          onClick: n[1] || (n[1] = (t) => E(!0))
        }, "ON にする", 8, fe),
        e("button", {
          type: "button",
          disabled: !$.value || v.value.remote === 0,
          onClick: n[2] || (n[2] = (t) => E(!1))
        }, "OFF にする", 8, ge),
        e("span", {
          class: "rph-kill-state",
          "data-kill": v.value.kill > 0
        }, [
          n[8] || (n[8] = h("KILL ", -1)),
          e("strong", null, s(X.value), 1)
        ], 8, ke),
        e("button", {
          type: "button",
          class: "rph-kill",
          disabled: !$.value,
          onClick: le
        }, "全チャンネル KILL", 8, xe),
        e("button", {
          type: "button",
          disabled: !f.value || !v.value.kill,
          onClick: ne
        }, "KILL 解除", 8, $e)
      ]),
      e("div", ye, [
        e("span", {
          class: z({ "rph-active": !p.value })
        }, "モニター", 2),
        e("button", {
          type: "button",
          role: "switch",
          "aria-label": "詳細モード",
          "aria-checked": p.value,
          onClick: n[3] || (n[3] = (t) => p.value = !p.value)
        }, [...n[9] || (n[9] = [
          e("span", { "aria-hidden": "true" }, null, -1)
        ])], 8, Ce),
        e("span", {
          class: z({ "rph-active": p.value })
        }, "詳細", 2)
      ]),
      e("div", Ie, [
        e("table", null, [
          e("thead", null, [
            p.value ? (r(), d("tr", Le, [...n[10] || (n[10] = [
              e("th", { scope: "col" }, "チャンネル", -1),
              e("th", { scope: "col" }, "表示名", -1),
              e("th", { scope: "col" }, "許容値（上限）", -1),
              e("th", { scope: "col" }, "ランプ", -1),
              e("th", { scope: "col" }, "出力", -1)
            ])])) : (r(), d("tr", Se, [...n[11] || (n[11] = [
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
            (r(!0), d(D, null, re(C.value, (t) => (r(), d("tr", {
              key: t.channel,
              "data-state": !m.value || t.output == null ? "unknown" : t.output ? "on" : "off"
            }, [
              p.value ? (r(), d(D, { key: 0 }, [
                e("th", Ve, "CH " + s(t.channel), 1),
                e("td", null, [
                  e("form", {
                    onSubmit: x((a) => w(t), ["prevent"])
                  }, [
                    e("input", {
                      value: i(t, "label"),
                      "aria-label": "CH " + t.channel + " の表示名",
                      placeholder: "表示名",
                      maxlength: "100",
                      disabled: c.value || !o.value,
                      onInput: (a) => k(t, "label", a)
                    }, null, 40, Ne),
                    e("button", {
                      disabled: c.value || !o.value
                    }, "保存", 8, He)
                  ], 40, Fe)
                ]),
                e("td", null, [
                  e("form", {
                    onSubmit: x((a) => ee(t), ["prevent"])
                  }, [
                    e("label", null, [
                      n[12] || (n[12] = h("電圧 ", -1)),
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
                      n[13] || (n[13] = h(" V", -1))
                    ]),
                    e("label", null, [
                      n[14] || (n[14] = h("電流 ", -1)),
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
                      n[15] || (n[15] = h(" µA", -1))
                    ]),
                    e("button", {
                      disabled: c.value || !o.value
                    }, "保存", 8, Pe)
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
                    }, null, 40, De),
                    e("button", {
                      disabled: !f.value || !y(t, "ramp")
                    }, "設定", 8, Me)
                  ], 40, Te)
                ]),
                e("td", null, s(t.output == null ? "不明" : t.output ? "ON" : "OFF"), 1)
              ], 64)) : (r(), d(D, { key: 1 }, [
                e("th", {
                  scope: "row",
                  title: t.label
                }, s(t.label || "CH " + t.channel), 9, Re),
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
                      value: y(t, "set_voltage") ? i(t, "set_voltage") : "",
                      placeholder: t.voltage_max == null ? "未設定" : "0〜" + t.voltage_max,
                      disabled: !f.value || t.voltage_max == null,
                      onInput: (a) => k(t, "set_voltage", a)
                    }, null, 40, Ee),
                    e("button", {
                      disabled: !f.value || !y(t, "set_voltage")
                    }, "設定", 8, je)
                  ], 40, qe)
                ]),
                e("td", ze, s(t.voltage ?? "—"), 1),
                e("td", null, [
                  e("form", {
                    onSubmit: x((a) => P(t, "current_limit"), ["prevent"])
                  }, [
                    e("span", Ge, s(t.current_limit ?? "—"), 1),
                    e("input", {
                      class: "rph-value",
                      type: "number",
                      min: "0",
                      max: t.current_max ?? 2e3,
                      step: "1",
                      "aria-label": "CH " + t.channel + " の電流上限",
                      value: y(t, "current_limit") ? i(t, "current_limit") : "",
                      placeholder: t.current_max == null ? "未設定" : "0〜" + t.current_max,
                      disabled: !f.value || t.current_max == null,
                      onInput: (a) => k(t, "current_limit", a)
                    }, null, 40, Je),
                    e("button", {
                      disabled: !f.value || !y(t, "current_limit")
                    }, "設定", 8, Qe)
                  ], 40, We)
                ]),
                e("td", Xe, s(t.current ?? "—"), 1),
                e("td", null, s(t.output == null ? "不明" : t.output ? "ON" : "OFF"), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: !$.value,
                    onClick: (a) => Z(t.channel)
                  }, " 0 V にする ", 8, Ye)
                ])
              ], 64))
            ], 8, Oe))), 128))
          ])
        ])
      ]),
      !p.value && C.value.some((t) => t.voltage_max == null || t.current_max == null) ? (r(), d("p", Ze, " 許容値が未設定のチャンネルは設定できません。「詳細」で保存してください。")) : H("", !0),
      _.value ? (r(), d("p", we, s(_.value), 1)) : H("", !0),
      e("dialog", {
        ref_key: "settingsDialog",
        ref: K,
        class: "hv-settings",
        "aria-labelledby": W(R)
      }, [
        e("header", tt, [
          e("h3", { id: W(R) }, "接続設定", 8, lt),
          n[16] || (n[16] = e("form", { method: "dialog" }, [
            e("button", null, "閉じる")
          ], -1))
        ]),
        e("form", {
          class: "hv-settings-form",
          onSubmit: x(Y, ["prevent"])
        }, [
          e("label", null, [
            n[17] || (n[17] = h("RBCP IPv4 アドレス ", -1)),
            G(e("input", {
              "onUpdate:modelValue": n[4] || (n[4] = (t) => L.value = t),
              placeholder: "未設定"
            }, null, 512), [
              [
                J,
                L.value,
                void 0,
                { trim: !0 }
              ]
            ])
          ]),
          e("label", null, [
            n[18] || (n[18] = h("UDP ポート ", -1)),
            G(e("input", {
              "onUpdate:modelValue": n[5] || (n[5] = (t) => S.value = t),
              type: "number",
              min: "1",
              max: "65535",
              required: ""
            }, null, 512), [
              [
                J,
                S.value,
                void 0,
                { number: !0 }
              ]
            ])
          ]),
          e("button", {
            disabled: c.value || !o.value
          }, "接続設定を保存", 8, nt)
        ], 32),
        _.value ? (r(), d("p", at, s(_.value), 1)) : H("", !0)
      ], 8, et)
    ], 8, ve));
  }
};
function it(A) {
  return de({
    setup() {
      return () => ce(ut, { client: A });
    }
  });
}
export {
  it as mount
};
