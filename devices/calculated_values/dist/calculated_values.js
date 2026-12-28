import { ref as m, computed as z, onMounted as W, onUnmounted as X, openBlock as u, createElementBlock as o, createBlock as Y, resolveDynamicComponent as Z, withCtx as h, createTextVNode as i, toDisplayString as r, unref as ee, createElementVNode as t, Fragment as y, renderList as C, createCommentVNode as s, withModifiers as E, withDirectives as p, vModelSelect as N, vModelText as k, vModelCheckbox as le, defineComponent as te, h as ne } from "vue";
const ue = ".calculated form{display:grid;gap:.5rem;max-width:44rem}.calculated form label{display:grid;gap:.2rem}.calculated form label.tick{display:block}.calculated .insert{display:flex;flex-wrap:wrap;gap:.5rem 1rem}.calculated textarea,.calculated code{font-family:ui-monospace,monospace}.calculated code{overflow-wrap:anywhere}.calculated .value,.calculated .actions{white-space:nowrap}.calculated .value small{white-space:normal}", ae = { class: "clock summary calculated" }, oe = { key: 0 }, ie = { class: "value" }, re = { key: 0 }, se = { key: 1 }, de = { key: 2 }, ve = { key: 0 }, pe = { key: 1 }, be = { key: 2 }, me = { class: "actions" }, ye = ["disabled", "onClick"], ke = ["disabled", "onClick"], fe = ["disabled", "onClick"], ge = { key: 0 }, xe = ["disabled"], we = ["disabled"], Ce = { key: 0 }, $e = {
  key: 1,
  role: "alert"
}, ce = ["onUpdate:modelValue"], qe = ["value"], Ve = ["disabled"], Ue = ["disabled"], _e = { class: "insert" }, Ie = { key: 0 }, Ne = ["value"], Be = ["disabled"], De = { key: 0 }, Me = { class: "tick" }, Se = ["disabled"], Ae = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(_) {
    const B = _, g = m(null), I = m(""), a = m(null), d = m(null), $ = m([]), x = m(""), w = m(null), V = m(""), c = m(""), b = m(!1);
    let D;
    const R = z(() => a.value && !g.value.some((n) => n.id === a.value.id)), U = (n) => $.value.filter((e) => e.plugin_id === n), M = z(() => $.value.find((n) => n.device_id === x.value));
    async function S() {
      try {
        const n = await fetch("/api/readings");
        $.value = n.ok ? await n.json() : [];
      } catch {
        $.value = [];
      }
    }
    async function q(n, e, l) {
      b.value = !0, V.value = "", c.value = "";
      try {
        const v = await B.client.request(n, e);
        return V.value = l, v ?? !0;
      } catch (v) {
        return c.value = v.message, null;
      } finally {
        b.value = !1;
      }
    }
    function A(n) {
      S(), d.value = null, w.value = null;
      const { id: e = "", label: l = "", unit: v = "", expr: f = "", integral: O = !1, while_expr: Q = "", reset_expr: K = "" } = n ?? {};
      a.value = { id: e, label: l, unit: v, expr: f, integral: O, while_expr: Q, reset_expr: K, existing: !!n };
    }
    async function F() {
      await S(), a.value = null;
      const n = U("amaneq");
      d.value = { device_id: n[0]?.device_id ?? "", range: [6, 7, 8, 9], rate: 35, nestdaq: U("nestdaq")[0]?.device_id ?? "" };
    }
    async function L() {
      const n = d.value;
      g.value.some((e) => ["beam_range", "beam_current", "beam_charge"].includes(e.id)) && !confirm("登録済みのビーム電流、レンジ、積算電荷の式を置き換えますか？") || await q("add_beam_current", {
        device_id: n.device_id,
        range_channels: n.range.map(Number),
        rate_channel: Number(n.rate),
        nestdaq: n.nestdaq
      }, "ビーム電流、レンジ、積算電荷を登録しました。") && (d.value = null);
    }
    async function P() {
      const { existing: n, ...e } = a.value;
      if (!n && !R.value) {
        c.value = "この ID は使われています";
        return;
      }
      await q("save_value", e, "保存しました。") && (a.value = null);
    }
    async function T() {
      w.value = await q("try_formula", { expr: a.value.expr }, "");
    }
    function G(n) {
      confirm(`「${n.label}」を削除しますか？${n.integral ? "積算した値も消えます。" : ""}`) && q("delete_value", { id: n.id }, "削除しました。");
    }
    function H(n) {
      confirm(`「${n.label}」を 0 から数え直しますか？今の値は「前回」に残ります。`) && q("reset_integral", { id: n.id }, "0 から数え直しています。");
    }
    function J(n) {
      if (!n) return;
      const [e, ...l] = n.split(":");
      if (x.value === I.value) {
        a.value.expr = `${a.value.expr} ${l[0]}`.trim();
        return;
      }
      const v = [x.value, ...l].map((f) => /^(0|[1-9]\d*)$/.test(f) ? f : `'${f.replace(/[\\']/g, "\\$&")}'`);
      a.value.expr = `${a.value.expr} ${e}(${v.join(", ")})`.trim();
    }
    const j = (n) => new Date(n).toLocaleString("ja-JP");
    return W(() => {
      D = B.client.subscribe("values", (n) => {
        Array.isArray(n.items) && (g.value = n.items, I.value = n.device_id);
      });
    }), X(() => D?.()), (n, e) => (u(), o("article", ae, [
      (u(), Y(Z("style"), null, {
        default: h(() => [
          i(r(ee(ue)), 1)
        ]),
        _: 1
      })),
      e[46] || (e[46] = t("h2", null, "計算値", -1)),
      e[47] || (e[47] = t("p", null, "機器の値から式で計算します。計算できないときは 0 ではなく「—」と理由を表示します。", -1)),
      g.value ? (u(), o(y, { key: 1 }, [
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
            (u(!0), o(y, null, C(g.value, (l) => (u(), o("tr", {
              key: l.id
            }, [
              t("td", null, [
                i(r(l.label), 1),
                e[16] || (e[16] = t("br", null, null, -1)),
                t("small", null, r(l.id), 1)
              ]),
              t("td", ie, [
                i(r(l.text) + " ", 1),
                l.error ? (u(), o("small", re, [
                  e[17] || (e[17] = t("br", null, null, -1)),
                  i(r(l.error), 1)
                ])) : s("", !0),
                l.integral ? (u(), o("small", se, [
                  e[18] || (e[18] = t("br", null, null, -1)),
                  i(r(j(l.since)) + " から", 1),
                  !l.counting && !l.error ? (u(), o(y, { key: 0 }, [
                    i("（停止中）")
                  ], 64)) : s("", !0),
                  l.missing_seconds ? (u(), o(y, { key: 1 }, [
                    i("、欠測 " + r(l.missing_seconds) + " 秒", 1)
                  ], 64)) : s("", !0)
                ])) : s("", !0),
                l.previous ? (u(), o("small", de, [
                  e[19] || (e[19] = t("br", null, null, -1)),
                  i("前回 " + r(l.previous.text) + "（" + r(j(l.previous.until)) + " まで）", 1)
                ])) : s("", !0)
              ]),
              t("td", null, [
                t("code", null, r(l.expr), 1),
                l.integral ? (u(), o("small", ve, " を時間で積算")) : s("", !0),
                l.while_expr ? (u(), o("small", pe, [
                  e[20] || (e[20] = t("br", null, null, -1)),
                  e[21] || (e[21] = i("積算する条件 ", -1)),
                  t("code", null, r(l.while_expr), 1)
                ])) : s("", !0),
                l.reset_expr ? (u(), o("small", be, [
                  e[22] || (e[22] = t("br", null, null, -1)),
                  e[23] || (e[23] = i("変わると 0 に戻す ", -1)),
                  t("code", null, r(l.reset_expr), 1)
                ])) : s("", !0)
              ]),
              t("td", me, [
                t("button", {
                  type: "button",
                  disabled: b.value,
                  onClick: (v) => A(l)
                }, "編集", 8, ye),
                l.integral ? (u(), o("button", {
                  key: 0,
                  type: "button",
                  disabled: b.value,
                  onClick: (v) => H(l)
                }, "0 に戻す", 8, ke)) : s("", !0),
                t("button", {
                  type: "button",
                  disabled: b.value,
                  onClick: (v) => G(l)
                }, "削除", 8, fe)
              ])
            ]))), 128)),
            g.value.length ? s("", !0) : (u(), o("tr", ge, [...e[24] || (e[24] = [
              t("td", { colspan: "4" }, "まだありません。", -1)
            ])]))
          ])
        ]),
        t("p", null, [
          t("button", {
            type: "button",
            disabled: b.value,
            onClick: e[0] || (e[0] = (l) => A(null))
          }, "計算値を追加", 8, xe),
          t("button", {
            type: "button",
            disabled: b.value,
            onClick: F
          }, "ビーム電流（BIC1000C）を追加", 8, we)
        ]),
        V.value ? (u(), o("p", Ce, r(V.value), 1)) : s("", !0),
        c.value ? (u(), o("p", $e, r(c.value), 1)) : s("", !0),
        d.value ? (u(), o("form", {
          key: 2,
          onSubmit: E(L, ["prevent"])
        }, [
          e[31] || (e[31] = t("h3", null, "ビーム電流（BIC1000C）", -1)),
          e[32] || (e[32] = t("p", null, "電流は「CI Rate（kHz）× レンジ」です。レンジ、電流、積算電荷の3つを登録します。", -1)),
          t("label", null, [
            e[26] || (e[26] = i("信号を数えている AMANEQ ", -1)),
            p(t("select", {
              "onUpdate:modelValue": e[1] || (e[1] = (l) => d.value.device_id = l),
              required: ""
            }, [
              (u(!0), o(y, null, C(U("amaneq"), (l) => (u(), o("option", {
                key: l.device_id
              }, r(l.device_id), 1))), 128))
            ], 512), [
              [N, d.value.device_id]
            ])
          ]),
          (u(!0), o(y, null, C(d.value.range, (l, v) => (u(), o("label", { key: v }, [
            i("レンジ信号 " + r(v) + " の ch ", 1),
            p(t("input", {
              "onUpdate:modelValue": (f) => d.value.range[v] = f,
              type: "number",
              min: "0",
              max: "127",
              required: ""
            }, null, 8, ce), [
              [k, d.value.range[v]]
            ])
          ]))), 128)),
          t("label", null, [
            e[27] || (e[27] = i("CI Rate の ch（下メザニンの ch 0 は 32）", -1)),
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
            e[29] || (e[29] = i("電荷の積算 ", -1)),
            p(t("select", {
              "onUpdate:modelValue": e[3] || (e[3] = (l) => d.value.nestdaq = l)
            }, [
              e[28] || (e[28] = t("option", { value: "" }, "いつも積算する", -1)),
              (u(!0), o(y, null, C(U("nestdaq"), (l) => (u(), o("option", {
                key: l.device_id,
                value: l.device_id
              }, r(l.device_id) + " の RUNNING 中だけ、ランごとに数え直す", 9, qe))), 128))
            ], 512), [
              [N, d.value.nestdaq]
            ])
          ]),
          t("p", null, [
            t("button", {
              type: "submit",
              disabled: b.value || !d.value.device_id
            }, "登録", 8, Ve),
            e[30] || (e[30] = i()),
            t("button", {
              type: "button",
              onClick: e[4] || (e[4] = (l) => d.value = null)
            }, "閉じる")
          ])
        ], 32)) : s("", !0),
        a.value ? (u(), o("form", {
          key: 3,
          onSubmit: E(P, ["prevent"])
        }, [
          t("h3", null, r(a.value.existing ? "計算値を編集" : "計算値を追加"), 1),
          t("label", null, [
            e[33] || (e[33] = i("ID（英小文字・数字・_。ほかの式でも使う名前）", -1)),
            p(t("input", {
              "onUpdate:modelValue": e[5] || (e[5] = (l) => a.value.id = l),
              required: "",
              pattern: "[a-z][a-z0-9_]*",
              maxlength: "40",
              disabled: a.value.existing,
              autocapitalize: "none"
            }, null, 8, Ue), [
              [k, a.value.id]
            ])
          ]),
          t("label", null, [
            e[34] || (e[34] = i("表示名 ", -1)),
            p(t("input", {
              "onUpdate:modelValue": e[6] || (e[6] = (l) => a.value.label = l),
              maxlength: "60"
            }, null, 512), [
              [k, a.value.label]
            ])
          ]),
          t("label", null, [
            e[35] || (e[35] = i("単位 ", -1)),
            p(t("input", {
              "onUpdate:modelValue": e[7] || (e[7] = (l) => a.value.unit = l),
              maxlength: "20"
            }, null, 512), [
              [k, a.value.unit]
            ])
          ]),
          t("label", null, [
            e[36] || (e[36] = i("式 ", -1)),
            p(t("textarea", {
              "onUpdate:modelValue": e[8] || (e[8] = (l) => a.value.expr = l),
              rows: "3",
              required: "",
              maxlength: "2000",
              spellcheck: "false",
              onInput: e[9] || (e[9] = (l) => w.value = null)
            }, null, 544), [
              [k, a.value.expr]
            ])
          ]),
          t("div", _e, [
            t("label", null, [
              e[38] || (e[38] = i("機器の値を式に入れる ", -1)),
              p(t("select", {
                "onUpdate:modelValue": e[10] || (e[10] = (l) => x.value = l)
              }, [
                e[37] || (e[37] = t("option", { value: "" }, "機器を選ぶ", -1)),
                (u(!0), o(y, null, C($.value, (l) => (u(), o("option", {
                  key: l.device_id
                }, r(l.device_id), 1))), 128))
              ], 512), [
                [N, x.value]
              ])
            ]),
            M.value ? (u(), o("label", Ie, [
              e[40] || (e[40] = i("値 ", -1)),
              t("select", {
                value: "",
                onChange: e[11] || (e[11] = (l) => {
                  J(l.target.value), l.target.value = "";
                })
              }, [
                e[39] || (e[39] = t("option", { value: "" }, "値を選ぶ", -1)),
                (u(!0), o(y, null, C(M.value.readings.filter((l) => x.value !== I.value || l.key !== `value:${a.value.id}`), (l) => (u(), o("option", {
                  key: l.key,
                  value: l.key
                }, r(l.label) + r(l.unit ? `（${l.unit}）` : ""), 9, Ne))), 128))
              ], 32)
            ])) : s("", !0)
          ]),
          t("p", null, [
            t("button", {
              type: "button",
              disabled: b.value || !a.value.expr,
              onClick: T
            }, "今の値で計算してみる", 8, Be),
            w.value ? (u(), o("output", De, r(w.value.value ?? `計算できません：${w.value.error}`), 1)) : s("", !0)
          ]),
          e[45] || (e[45] = t("p", null, [
            t("small", null, "使えるもの：+ - * / %、かっこ、比較（> >= < <= == !=）、and or not、ビット演算（& | ^ << >>）、min max abs、 pick(番号, 0番の値, 1番の値, …)、ほかの計算値の ID。比較の結果は 1 か 0 です。")
          ], -1)),
          t("label", Me, [
            p(t("input", {
              "onUpdate:modelValue": e[12] || (e[12] = (l) => a.value.integral = l),
              type: "checkbox"
            }, null, 512), [
              [le, a.value.integral]
            ]),
            e[41] || (e[41] = i(" 時間で積算する（単位は「式の単位 × 秒」。nA なら nC）", -1))
          ]),
          a.value.integral ? (u(), o(y, { key: 0 }, [
            t("label", null, [
              e[42] || (e[42] = i("積算する条件の式（空ならいつも。例：running('ノード:機器')）", -1)),
              p(t("input", {
                "onUpdate:modelValue": e[13] || (e[13] = (l) => a.value.while_expr = l),
                maxlength: "2000",
                spellcheck: "false"
              }, null, 512), [
                [k, a.value.while_expr]
              ])
            ]),
            t("label", null, [
              e[43] || (e[43] = i("変わると 0 に戻す式（例：run_number('ノード:機器')）", -1)),
              p(t("input", {
                "onUpdate:modelValue": e[14] || (e[14] = (l) => a.value.reset_expr = l),
                maxlength: "2000",
                spellcheck: "false"
              }, null, 512), [
                [k, a.value.reset_expr]
              ])
            ])
          ], 64)) : s("", !0),
          t("p", null, [
            t("button", {
              type: "submit",
              disabled: b.value
            }, "保存", 8, Se),
            e[44] || (e[44] = i()),
            t("button", {
              type: "button",
              onClick: e[15] || (e[15] = (l) => a.value = null)
            }, "閉じる")
          ])
        ], 32)) : s("", !0)
      ], 64)) : (u(), o("p", oe, "読み込み中です。"))
    ]));
  }
};
function ze(_) {
  return te({
    setup() {
      return () => ne(Ae, { client: _ });
    }
  });
}
export {
  ze as mount
};
