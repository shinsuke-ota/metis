import { ref as y, computed as j, onMounted as K, onUnmounted as W, openBlock as u, createElementBlock as a, createBlock as X, resolveDynamicComponent as Y, withCtx as Z, createTextVNode as s, toDisplayString as i, unref as h, createElementVNode as t, Fragment as m, renderList as w, createCommentVNode as r, withModifiers as z, withDirectives as p, vModelSelect as N, vModelText as k, vModelCheckbox as ee, defineComponent as le, h as te } from "vue";
const ne = ".calculated form{display:grid;gap:.5rem;max-width:44rem}.calculated form label{display:grid;gap:.2rem}.calculated form label.tick{display:block}.calculated .insert{display:flex;flex-wrap:wrap;gap:.5rem 1rem}.calculated textarea,.calculated code{font-family:ui-monospace,monospace}.calculated code{overflow-wrap:anywhere}.calculated .value,.calculated .actions{white-space:nowrap}.calculated .value small{white-space:normal}", ue = { class: "clock summary calculated" }, ae = { key: 0 }, oe = { class: "value" }, se = { key: 0 }, ie = { key: 1 }, re = { key: 2 }, de = { key: 0 }, ve = { key: 1 }, pe = { key: 2 }, be = { class: "actions" }, me = ["disabled", "onClick"], ye = ["disabled", "onClick"], ke = ["disabled", "onClick"], fe = { key: 0 }, ge = ["disabled"], xe = ["disabled"], we = { key: 0 }, Ce = {
  key: 1,
  role: "alert"
}, $e = ["onUpdate:modelValue"], qe = ["value"], Ve = ["disabled"], Ue = ["disabled"], ce = { class: "insert" }, _e = { key: 0 }, Ne = ["value"], Ie = ["disabled"], Be = { key: 0 }, De = { class: "tick" }, Me = ["disabled"], Se = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(_) {
    const I = _, g = y(null), o = y(null), d = y(null), C = y([]), V = y(""), x = y(null), U = y(""), $ = y(""), b = y(!1);
    let B;
    const E = j(() => o.value && !g.value.some((n) => n.id === o.value.id)), c = (n) => C.value.filter((e) => e.plugin_id === n), D = j(() => C.value.find((n) => n.device_id === V.value));
    async function M() {
      try {
        const n = await fetch("/api/readings");
        C.value = n.ok ? await n.json() : [];
      } catch {
        C.value = [];
      }
    }
    async function q(n, e, l) {
      b.value = !0, U.value = "", $.value = "";
      try {
        const v = await I.client.request(n, e);
        return U.value = l, v ?? !0;
      } catch (v) {
        return $.value = v.message, null;
      } finally {
        b.value = !1;
      }
    }
    function S(n) {
      M(), d.value = null, x.value = null;
      const { id: e = "", label: l = "", unit: v = "", expr: f = "", integral: J = !1, while_expr: O = "", reset_expr: Q = "" } = n ?? {};
      o.value = { id: e, label: l, unit: v, expr: f, integral: J, while_expr: O, reset_expr: Q, existing: !!n };
    }
    async function R() {
      await M(), o.value = null;
      const n = c("amaneq");
      d.value = { device_id: n[0]?.device_id ?? "", range: [6, 7, 8, 9], rate: 35, nestdaq: c("nestdaq")[0]?.device_id ?? "" };
    }
    async function F() {
      const n = d.value;
      g.value.some((e) => ["beam_range", "beam_current", "beam_charge"].includes(e.id)) && !confirm("登録済みのビーム電流、レンジ、積算電荷の式を置き換えますか？") || await q("add_beam_current", {
        device_id: n.device_id,
        range_channels: n.range.map(Number),
        rate_channel: Number(n.rate),
        nestdaq: n.nestdaq
      }, "ビーム電流、レンジ、積算電荷を登録しました。") && (d.value = null);
    }
    async function L() {
      const { existing: n, ...e } = o.value;
      if (!n && !E.value) {
        $.value = "この ID は使われています";
        return;
      }
      await q("save_value", e, "保存しました。") && (o.value = null);
    }
    async function P() {
      x.value = await q("try_formula", { expr: o.value.expr }, "");
    }
    function T(n) {
      confirm(`「${n.label}」を削除しますか？${n.integral ? "積算した値も消えます。" : ""}`) && q("delete_value", { id: n.id }, "削除しました。");
    }
    function G(n) {
      confirm(`「${n.label}」を 0 から数え直しますか？今の値は「前回」に残ります。`) && q("reset_integral", { id: n.id }, "0 から数え直しています。");
    }
    function H(n) {
      if (!n) return;
      const [e, ...l] = n.split(":"), v = [V.value, ...l].map((f) => /^(0|[1-9]\d*)$/.test(f) ? f : `'${f.replace(/[\\']/g, "\\$&")}'`);
      o.value.expr = `${o.value.expr} ${e}(${v.join(", ")})`.trim();
    }
    const A = (n) => new Date(n).toLocaleString("ja-JP");
    return K(() => {
      B = I.client.subscribe("values", (n) => {
        Array.isArray(n.items) && (g.value = n.items);
      });
    }), W(() => B?.()), (n, e) => (u(), a("article", ue, [
      (u(), X(Y("style"), null, {
        default: Z(() => [
          s(i(h(ne)), 1)
        ]),
        _: 1
      })),
      e[46] || (e[46] = t("h2", null, "計算値", -1)),
      e[47] || (e[47] = t("p", null, "機器の値から式で計算します。計算できないときは 0 ではなく「—」と理由を表示します。", -1)),
      g.value ? (u(), a(m, { key: 1 }, [
        t("table", null, [
          e[25] || (e[25] = t("thead", null, [
            t("tr", null, [
              t("th", null, "表示名"),
              t("th", null, "値"),
              t("th", null, "式"),
              t("th")
            ])
          ], -1)),
          t("tbody", null, [
            (u(!0), a(m, null, w(g.value, (l) => (u(), a("tr", {
              key: l.id
            }, [
              t("td", null, [
                s(i(l.label), 1),
                e[16] || (e[16] = t("br", null, null, -1)),
                t("small", null, i(l.id), 1)
              ]),
              t("td", oe, [
                s(i(l.text) + " ", 1),
                l.error ? (u(), a("small", se, [
                  e[17] || (e[17] = t("br", null, null, -1)),
                  s(i(l.error), 1)
                ])) : r("", !0),
                l.integral ? (u(), a("small", ie, [
                  e[18] || (e[18] = t("br", null, null, -1)),
                  s(i(A(l.since)) + " から", 1),
                  !l.counting && !l.error ? (u(), a(m, { key: 0 }, [
                    s("（停止中）")
                  ], 64)) : r("", !0),
                  l.missing_seconds ? (u(), a(m, { key: 1 }, [
                    s("、欠測 " + i(l.missing_seconds) + " 秒", 1)
                  ], 64)) : r("", !0)
                ])) : r("", !0),
                l.previous ? (u(), a("small", re, [
                  e[19] || (e[19] = t("br", null, null, -1)),
                  s("前回 " + i(l.previous.text) + "（" + i(A(l.previous.until)) + " まで）", 1)
                ])) : r("", !0)
              ]),
              t("td", null, [
                t("code", null, i(l.expr), 1),
                l.integral ? (u(), a("small", de, " を時間で積算")) : r("", !0),
                l.while_expr ? (u(), a("small", ve, [
                  e[20] || (e[20] = t("br", null, null, -1)),
                  e[21] || (e[21] = s("積算する条件 ", -1)),
                  t("code", null, i(l.while_expr), 1)
                ])) : r("", !0),
                l.reset_expr ? (u(), a("small", pe, [
                  e[22] || (e[22] = t("br", null, null, -1)),
                  e[23] || (e[23] = s("変わると 0 に戻す ", -1)),
                  t("code", null, i(l.reset_expr), 1)
                ])) : r("", !0)
              ]),
              t("td", be, [
                t("button", {
                  type: "button",
                  disabled: b.value,
                  onClick: (v) => S(l)
                }, "編集", 8, me),
                l.integral ? (u(), a("button", {
                  key: 0,
                  type: "button",
                  disabled: b.value,
                  onClick: (v) => G(l)
                }, "0 に戻す", 8, ye)) : r("", !0),
                t("button", {
                  type: "button",
                  disabled: b.value,
                  onClick: (v) => T(l)
                }, "削除", 8, ke)
              ])
            ]))), 128)),
            g.value.length ? r("", !0) : (u(), a("tr", fe, [...e[24] || (e[24] = [
              t("td", { colspan: "4" }, "まだありません。", -1)
            ])]))
          ])
        ]),
        t("p", null, [
          t("button", {
            type: "button",
            disabled: b.value,
            onClick: e[0] || (e[0] = (l) => S(null))
          }, "計算値を追加", 8, ge),
          t("button", {
            type: "button",
            disabled: b.value,
            onClick: R
          }, "ビーム電流（BIC1000C）を追加", 8, xe)
        ]),
        U.value ? (u(), a("p", we, i(U.value), 1)) : r("", !0),
        $.value ? (u(), a("p", Ce, i($.value), 1)) : r("", !0),
        d.value ? (u(), a("form", {
          key: 2,
          onSubmit: z(F, ["prevent"])
        }, [
          e[31] || (e[31] = t("h3", null, "ビーム電流（BIC1000C）", -1)),
          e[32] || (e[32] = t("p", null, "電流は「CI Rate（kHz）× レンジ」です。レンジ、電流、積算電荷の3つを登録します。", -1)),
          t("label", null, [
            e[26] || (e[26] = s("信号を数えている AMANEQ ", -1)),
            p(t("select", {
              "onUpdate:modelValue": e[1] || (e[1] = (l) => d.value.device_id = l),
              required: ""
            }, [
              (u(!0), a(m, null, w(c("amaneq"), (l) => (u(), a("option", {
                key: l.device_id
              }, i(l.device_id), 1))), 128))
            ], 512), [
              [N, d.value.device_id]
            ])
          ]),
          (u(!0), a(m, null, w(d.value.range, (l, v) => (u(), a("label", { key: v }, [
            s("レンジ信号 " + i(v) + " の ch ", 1),
            p(t("input", {
              "onUpdate:modelValue": (f) => d.value.range[v] = f,
              type: "number",
              min: "0",
              max: "127",
              required: ""
            }, null, 8, $e), [
              [k, d.value.range[v]]
            ])
          ]))), 128)),
          t("label", null, [
            e[27] || (e[27] = s("CI Rate の ch（下メザニンの ch 0 は 32）", -1)),
            p(t("input", {
              "onUpdate:modelValue": e[2] || (e[2] = (l) => d.value.rate = l),
              type: "number",
              min: "0",
              max: "127",
              required: ""
            }, null, 512), [
              [k, d.value.rate]
            ])
          ]),
          t("label", null, [
            e[29] || (e[29] = s("電荷の積算 ", -1)),
            p(t("select", {
              "onUpdate:modelValue": e[3] || (e[3] = (l) => d.value.nestdaq = l)
            }, [
              e[28] || (e[28] = t("option", { value: "" }, "いつも積算する", -1)),
              (u(!0), a(m, null, w(c("nestdaq"), (l) => (u(), a("option", {
                key: l.device_id,
                value: l.device_id
              }, i(l.device_id) + " の RUNNING 中だけ、ランごとに数え直す", 9, qe))), 128))
            ], 512), [
              [N, d.value.nestdaq]
            ])
          ]),
          t("p", null, [
            t("button", {
              type: "submit",
              disabled: b.value || !d.value.device_id
            }, "登録", 8, Ve),
            e[30] || (e[30] = s()),
            t("button", {
              type: "button",
              onClick: e[4] || (e[4] = (l) => d.value = null)
            }, "閉じる")
          ])
        ], 32)) : r("", !0),
        o.value ? (u(), a("form", {
          key: 3,
          onSubmit: z(L, ["prevent"])
        }, [
          t("h3", null, i(o.value.existing ? "計算値を編集" : "計算値を追加"), 1),
          t("label", null, [
            e[33] || (e[33] = s("ID（英小文字・数字・_。ほかの式でも使う名前）", -1)),
            p(t("input", {
              "onUpdate:modelValue": e[5] || (e[5] = (l) => o.value.id = l),
              required: "",
              pattern: "[a-z][a-z0-9_]*",
              maxlength: "40",
              disabled: o.value.existing,
              autocapitalize: "none"
            }, null, 8, Ue), [
              [k, o.value.id]
            ])
          ]),
          t("label", null, [
            e[34] || (e[34] = s("表示名 ", -1)),
            p(t("input", {
              "onUpdate:modelValue": e[6] || (e[6] = (l) => o.value.label = l),
              maxlength: "60"
            }, null, 512), [
              [k, o.value.label]
            ])
          ]),
          t("label", null, [
            e[35] || (e[35] = s("単位 ", -1)),
            p(t("input", {
              "onUpdate:modelValue": e[7] || (e[7] = (l) => o.value.unit = l),
              maxlength: "20"
            }, null, 512), [
              [k, o.value.unit]
            ])
          ]),
          t("label", null, [
            e[36] || (e[36] = s("式 ", -1)),
            p(t("textarea", {
              "onUpdate:modelValue": e[8] || (e[8] = (l) => o.value.expr = l),
              rows: "3",
              required: "",
              maxlength: "2000",
              spellcheck: "false",
              onInput: e[9] || (e[9] = (l) => x.value = null)
            }, null, 544), [
              [k, o.value.expr]
            ])
          ]),
          t("div", ce, [
            t("label", null, [
              e[38] || (e[38] = s("機器の値を式に入れる ", -1)),
              p(t("select", {
                "onUpdate:modelValue": e[10] || (e[10] = (l) => V.value = l)
              }, [
                e[37] || (e[37] = t("option", { value: "" }, "機器を選ぶ", -1)),
                (u(!0), a(m, null, w(C.value, (l) => (u(), a("option", {
                  key: l.device_id
                }, i(l.device_id), 1))), 128))
              ], 512), [
                [N, V.value]
              ])
            ]),
            D.value ? (u(), a("label", _e, [
              e[40] || (e[40] = s("値 ", -1)),
              t("select", {
                value: "",
                onChange: e[11] || (e[11] = (l) => {
                  H(l.target.value), l.target.value = "";
                })
              }, [
                e[39] || (e[39] = t("option", { value: "" }, "値を選ぶ", -1)),
                (u(!0), a(m, null, w(D.value.readings, (l) => (u(), a("option", {
                  key: l.key,
                  value: l.key
                }, i(l.label) + i(l.unit ? `（${l.unit}）` : ""), 9, Ne))), 128))
              ], 32)
            ])) : r("", !0)
          ]),
          t("p", null, [
            t("button", {
              type: "button",
              disabled: b.value || !o.value.expr,
              onClick: P
            }, "今の値で計算してみる", 8, Ie),
            x.value ? (u(), a("output", Be, i(x.value.value ?? `計算できません：${x.value.error}`), 1)) : r("", !0)
          ]),
          e[45] || (e[45] = t("p", null, [
            t("small", null, "使えるもの：+ - * / %、かっこ、比較（> >= < <= == !=）、and or not、ビット演算（& | ^ << >>）、min max abs、 pick(番号, 0番の値, 1番の値, …)、ほかの計算値の ID。比較の結果は 1 か 0 です。")
          ], -1)),
          t("label", De, [
            p(t("input", {
              "onUpdate:modelValue": e[12] || (e[12] = (l) => o.value.integral = l),
              type: "checkbox"
            }, null, 512), [
              [ee, o.value.integral]
            ]),
            e[41] || (e[41] = s(" 時間で積算する（単位は「式の単位 × 秒」。nA なら nC）", -1))
          ]),
          o.value.integral ? (u(), a(m, { key: 0 }, [
            t("label", null, [
              e[42] || (e[42] = s("積算する条件の式（空ならいつも。例：running('ノード:機器')）", -1)),
              p(t("input", {
                "onUpdate:modelValue": e[13] || (e[13] = (l) => o.value.while_expr = l),
                maxlength: "2000",
                spellcheck: "false"
              }, null, 512), [
                [k, o.value.while_expr]
              ])
            ]),
            t("label", null, [
              e[43] || (e[43] = s("変わると 0 に戻す式（例：run_number('ノード:機器')）", -1)),
              p(t("input", {
                "onUpdate:modelValue": e[14] || (e[14] = (l) => o.value.reset_expr = l),
                maxlength: "2000",
                spellcheck: "false"
              }, null, 512), [
                [k, o.value.reset_expr]
              ])
            ])
          ], 64)) : r("", !0),
          t("p", null, [
            t("button", {
              type: "submit",
              disabled: b.value
            }, "保存", 8, Me),
            e[44] || (e[44] = s()),
            t("button", {
              type: "button",
              onClick: e[15] || (e[15] = (l) => o.value = null)
            }, "閉じる")
          ])
        ], 32)) : r("", !0)
      ], 64)) : (u(), a("p", ae, "読み込み中です。"))
    ]));
  }
};
function je(_) {
  return le({
    setup() {
      return () => te(Se, { client: _ });
    }
  });
}
export {
  je as mount
};
