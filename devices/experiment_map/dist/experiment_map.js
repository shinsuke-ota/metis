import { ref as c, useId as ee, computed as G, onMounted as le, openBlock as u, createElementBlock as a, createBlock as te, resolveDynamicComponent as ne, withCtx as ie, createTextVNode as d, toDisplayString as b, unref as E, createElementVNode as l, withModifiers as V, withDirectives as m, vModelText as y, vModelCheckbox as H, Fragment as x, renderList as D, createCommentVNode as U, vModelSelect as ue, defineComponent as ae, h as oe } from "vue";
const de = ".names .line{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center}.names form.line{margin-block:.8rem}.names td form.line{margin-block:0}.names h3{margin-top:1.8rem}.names .message:empty{display:none}.names .scroll{overflow-x:auto}.names table{border-collapse:collapse}.names th,.names td{padding:.35rem .7rem;border-bottom:1px solid #cfdae2;text-align:left;white-space:nowrap}.names td button{padding:.25rem .7rem}.names td button+button{margin-left:.4rem}", se = { class: "names" }, re = ["disabled"], ve = {
  role: "status",
  class: "message"
}, me = ["disabled"], pe = { class: "scroll" }, be = { key: 0 }, fe = { key: 0 }, ye = {
  key: 0,
  colspan: "3"
}, ge = ["onSubmit"], ce = ["disabled"], ke = ["disabled"], _e = ["disabled", "aria-label", "onClick"], xe = ["disabled", "aria-label", "onClick"], $e = { key: 0 }, Ce = ["list", "disabled"], he = ["id"], Se = ["value"], Ve = ["value"], De = ["disabled"], Ue = ["disabled"], qe = ["disabled"], Ie = { class: "scroll" }, Oe = { key: 0 }, Me = ["checked"], je = ["value", "aria-label"], Ne = {
  key: 0,
  colspan: "3"
}, ze = ["onSubmit"], Be = ["disabled"], Ee = ["disabled"], Pe = ["disabled", "aria-label", "onClick"], Te = ["disabled", "aria-label", "onClick"], Fe = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(O) {
    const K = O, p = c({ devices: [], experiments: [], channels: [] }), q = c({ groups: [], items: [] }), f = c({ id: "", from: "", until: "", alone: !0 }), o = c({ name: "", device: "", item: "", from: "" }), s = c(null), g = c([]), M = c(""), C = c(""), r = c(!1), P = ee(), h = (n) => n ? new Date(n).toLocaleString() : "—", $ = (n) => new Date(n).toISOString();
    function I(n) {
      if (!n) return "";
      const e = new Date(n);
      return new Date(e - e.getTimezoneOffset() * 6e4).toISOString().slice(0, 19);
    }
    const k = (n) => JSON.stringify([n.experiment_id ?? null, n.logical_channel ?? null, n.valid_from]), Q = (n) => new Date(n.valid_from) <= Date.now() && (!n.valid_until || new Date(n.valid_until) > Date.now()), T = G(() => [...p.value.experiments].reverse()), W = G(() => g.value.length > 0 && g.value.length === p.value.channels.length);
    async function j(n, e = {}) {
      r.value = !0, C.value = "";
      try {
        return await K.client.request(n, e);
      } catch (t) {
        return C.value = t.message, null;
      } finally {
        r.value = !1;
      }
    }
    async function S(n, e, t) {
      const i = await j(n, e);
      return i ? (p.value = i, s.value = null, g.value = [], C.value = t, !0) : !1;
    }
    async function F() {
      p.value = await j("list") ?? p.value, g.value = [];
    }
    async function X() {
      o.value.item = "", q.value = { groups: [], items: [] };
      const n = o.value.device, e = await j("items", { device_id: n });
      e && n === o.value.device && (q.value = e);
    }
    async function Y() {
      const { id: n, from: e, until: t, alone: i } = f.value;
      await S("add_experiment", {
        experiment_id: n,
        alone: i,
        ...e && { valid_from: $(e) },
        ...t && { valid_until: $(t) }
      }, `実験 ${n} を登録しました。`) && (f.value = { id: "", from: "", until: "", alone: !0 });
    }
    async function Z() {
      const { name: n, device: e, item: t, from: i } = o.value;
      await S(
        "assign",
        { logical_channel: n, device_id: e, item: t, ...i && { valid_from: $(i) } },
        `${n} の対応を登録しました。`
      ) && (o.value = { ...o.value, name: "", item: "" });
    }
    function L(n) {
      s.value = { key: k(n), from: I(n.valid_from), until: I(n.valid_until) }, C.value = "";
    }
    function J(n) {
      const { from: e, until: t } = s.value;
      S(n.experiment_id ? "change_experiment" : "change_channels", {
        periods: [n],
        ...e !== I(n.valid_from) && { new_valid_from: $(e) },
        ...t !== I(n.valid_until) && { new_valid_until: t ? $(t) : null }
      }, "期間を変更しました。");
    }
    function w() {
      const n = R();
      S("change_channels", { periods: n, new_valid_from: $(M.value) }, `${n.length} 件の開始日時を変更しました。`);
    }
    function N(n) {
      const e = n[0].experiment_id ? p.value.experiments : p.value.channels, t = (v) => v.experiment_id ?? v.logical_channel, i = e.filter((v) => !n.includes(v)), z = /* @__PURE__ */ new Set(), B = n.filter((v) => !v.valid_until);
      for (const v of B)
        for (const _ of e)
          _.valid_until !== v.valid_from || !_.experiment_id && t(_) !== t(v) || (i.includes(_) ? z.add(_) : B.includes(_) || B.push(_));
      const A = [
        n.length === 1 ? `「${t(n[0])}」（${h(n[0].valid_from)} から）の登録を削除しますか？` : `選んだ ${n.length} 件の登録を削除しますか？
${n.map(t).join("、")}`,
        n[0].experiment_id ? "記録した値は消えませんが、この実験 ID では引けなくなります。" : "記録した値は消えませんが、その期間の値を呼び名で引けなくなり、呼び名のグラフからも消えます。使い終わっただけなら、削除せずに「変更」で終了を入れてください。"
      ];
      z.size && A.push(`この登録で終わっていた次のものは、また続きます：
${[...z].map((v) => v.experiment_id ?? `${v.logical_channel}（${v.device_id} ${v.item}）`).join(`
`)}`), confirm(A.join(`

`)) && S(
        n[0].experiment_id ? "delete_experiment" : "delete_channels",
        { periods: n },
        n.length === 1 ? `${t(n[0])} の登録を削除しました。` : `${n.length} 件の登録を削除しました。`
      );
    }
    const R = () => p.value.channels.filter((n) => g.value.includes(k(n)));
    return le(F), (n, e) => (u(), a("section", se, [
      (u(), te(ne("style"), null, {
        default: ie(() => [
          d(b(E(de)), 1)
        ]),
        _: 1
      })),
      e[39] || (e[39] = l("h2", null, "実験とチャンネルの対応", -1)),
      e[40] || (e[40] = l("p", null, "実験の期間と、呼び名がどの値を指すかを、別々に登録します。実験が変わっても、配線が同じならチャンネルの登録はそのまま使えます。", -1)),
      l("button", {
        type: "button",
        disabled: r.value,
        onClick: F
      }, "更新", 8, re),
      l("p", ve, b(C.value), 1),
      e[41] || (e[41] = l("h3", null, "実験", -1)),
      l("form", {
        class: "line",
        onSubmit: V(Y, ["prevent"])
      }, [
        l("label", null, [
          e[18] || (e[18] = d("実験 ID ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[0] || (e[0] = (t) => f.value.id = t),
            required: ""
          }, null, 512), [
            [
              y,
              f.value.id,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        l("label", null, [
          e[19] || (e[19] = d("開始（空欄は現在） ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[1] || (e[1] = (t) => f.value.from = t),
            type: "datetime-local",
            step: "1"
          }, null, 512), [
            [y, f.value.from]
          ])
        ]),
        l("label", null, [
          e[20] || (e[20] = d("終了（空欄は未定） ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[2] || (e[2] = (t) => f.value.until = t),
            type: "datetime-local",
            step: "1"
          }, null, 512), [
            [y, f.value.until]
          ])
        ]),
        l("label", null, [
          m(l("input", {
            "onUpdate:modelValue": e[3] || (e[3] = (t) => f.value.alone = t),
            type: "checkbox"
          }, null, 512), [
            [H, f.value.alone]
          ]),
          e[21] || (e[21] = d(" 続いている実験を、この開始で終える", -1))
        ]),
        l("button", {
          disabled: r.value || !f.value.id
        }, "登録", 8, me)
      ], 32),
      l("div", pe, [
        T.value.length ? (u(), a("table", be, [
          e[24] || (e[24] = l("thead", null, [
            l("tr", null, [
              l("th", null, "実験 ID"),
              l("th", null, "開始"),
              l("th", null, "終了"),
              l("th")
            ])
          ], -1)),
          l("tbody", null, [
            (u(!0), a(x, null, D(T.value, (t) => (u(), a("tr", {
              key: k(t)
            }, [
              l("td", null, [
                d(b(t.experiment_id), 1),
                Q(t) ? (u(), a("b", fe, " 実施中")) : U("", !0)
              ]),
              s.value?.key === k(t) ? (u(), a("td", ye, [
                l("form", {
                  class: "line",
                  onSubmit: V((i) => J(t), ["prevent"])
                }, [
                  l("label", null, [
                    e[22] || (e[22] = d("開始 ", -1)),
                    m(l("input", {
                      "onUpdate:modelValue": e[4] || (e[4] = (i) => s.value.from = i),
                      type: "datetime-local",
                      step: "1",
                      required: ""
                    }, null, 512), [
                      [y, s.value.from]
                    ])
                  ]),
                  l("label", null, [
                    e[23] || (e[23] = d("終了（空欄は未定） ", -1)),
                    m(l("input", {
                      "onUpdate:modelValue": e[5] || (e[5] = (i) => s.value.until = i),
                      type: "datetime-local",
                      step: "1"
                    }, null, 512), [
                      [y, s.value.until]
                    ])
                  ]),
                  l("button", { disabled: r.value }, "保存", 8, ce),
                  l("button", {
                    type: "button",
                    disabled: r.value,
                    onClick: e[6] || (e[6] = (i) => s.value = null)
                  }, "取り消す", 8, ke)
                ], 40, ge)
              ])) : (u(), a(x, { key: 1 }, [
                l("td", null, b(h(t.valid_from)), 1),
                l("td", null, b(h(t.valid_until)), 1),
                l("td", null, [
                  l("button", {
                    type: "button",
                    disabled: r.value,
                    "aria-label": `${t.experiment_id} の期間を変更`,
                    onClick: (i) => L(t)
                  }, "変更", 8, _e),
                  l("button", {
                    type: "button",
                    disabled: r.value,
                    "aria-label": `${t.experiment_id} の登録を削除`,
                    onClick: (i) => N([t])
                  }, "削除", 8, xe)
                ])
              ], 64))
            ]))), 128))
          ])
        ])) : U("", !0)
      ]),
      e[42] || (e[42] = l("h3", null, "チャンネル対応", -1)),
      p.value.devices.length ? U("", !0) : (u(), a("p", $e, "監視履歴に値が保存されると、機器を選べます。")),
      l("form", {
        class: "line",
        onSubmit: V(Z, ["prevent"])
      }, [
        l("label", null, [
          e[25] || (e[25] = d("呼び名 ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[7] || (e[7] = (t) => o.value.name = t),
            required: ""
          }, null, 512), [
            [
              y,
              o.value.name,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        l("label", null, [
          e[27] || (e[27] = d("機器 ", -1)),
          m(l("select", {
            "onUpdate:modelValue": e[8] || (e[8] = (t) => o.value.device = t),
            required: "",
            onChange: X
          }, [
            e[26] || (e[26] = l("option", {
              value: "",
              disabled: ""
            }, "選択", -1)),
            (u(!0), a(x, null, D(p.value.devices, (t) => (u(), a("option", { key: t }, b(t), 1))), 128))
          ], 544), [
            [ue, o.value.device]
          ])
        ]),
        l("label", null, [
          e[28] || (e[28] = d("項目 ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[9] || (e[9] = (t) => o.value.item = t),
            list: E(P),
            disabled: !o.value.device,
            size: "40",
            autocomplete: "off",
            placeholder: "文字を入れると候補が絞られます",
            required: ""
          }, null, 8, Ce), [
            [
              y,
              o.value.item,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        l("datalist", { id: E(P) }, [
          (u(!0), a(x, null, D(q.value.groups, (t) => (u(), a("option", {
            key: t,
            value: t
          }, "まとめて", 8, Se))), 128)),
          (u(!0), a(x, null, D(q.value.items, (t) => (u(), a("option", {
            key: t,
            value: t
          }, null, 8, Ve))), 128))
        ], 8, he),
        l("label", null, [
          e[29] || (e[29] = d("開始（空欄は現在） ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[10] || (e[10] = (t) => o.value.from = t),
            type: "datetime-local",
            step: "1"
          }, null, 512), [
            [y, o.value.from]
          ])
        ]),
        l("button", {
          disabled: r.value || !o.value.name || !o.value.device || !o.value.item
        }, "登録", 8, De)
      ], 32),
      e[43] || (e[43] = l("p", null, [
        d("「まとめて」の項目を選ぶと、その下の値をすべて指します（例："),
        l("code", null, "amaneq/channels/35"),
        d(" はレートとカウント）。呼び名のグラフには、開始より後の値だけが出ます。")
      ], -1)),
      g.value.length ? (u(), a("form", {
        key: 1,
        class: "line",
        onSubmit: V(w, ["prevent"])
      }, [
        l("b", null, "選んだ " + b(g.value.length) + " 件", 1),
        l("label", null, [
          e[30] || (e[30] = d("新しい開始 ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[11] || (e[11] = (t) => M.value = t),
            type: "datetime-local",
            step: "1",
            required: ""
          }, null, 512), [
            [y, M.value]
          ])
        ]),
        l("button", { disabled: r.value }, "まとめて変更", 8, Ue),
        l("button", {
          type: "button",
          disabled: r.value,
          onClick: e[12] || (e[12] = (t) => N(R()))
        }, "まとめて削除", 8, qe)
      ], 32)) : U("", !0),
      l("div", Ie, [
        p.value.channels.length ? (u(), a("table", Oe, [
          l("thead", null, [
            l("tr", null, [
              l("th", null, [
                l("input", {
                  type: "checkbox",
                  "aria-label": "すべて選ぶ",
                  checked: W.value,
                  onChange: e[13] || (e[13] = (t) => g.value = t.target.checked ? p.value.channels.map(k) : [])
                }, null, 40, Me)
              ]),
              e[31] || (e[31] = l("th", null, "呼び名", -1)),
              e[32] || (e[32] = l("th", null, "機器", -1)),
              e[33] || (e[33] = l("th", null, "項目", -1)),
              e[34] || (e[34] = l("th", null, "開始", -1)),
              e[35] || (e[35] = l("th", null, "終了", -1)),
              e[36] || (e[36] = l("th", null, null, -1))
            ])
          ]),
          l("tbody", null, [
            (u(!0), a(x, null, D(p.value.channels, (t) => (u(), a("tr", {
              key: k(t)
            }, [
              l("td", null, [
                m(l("input", {
                  "onUpdate:modelValue": e[14] || (e[14] = (i) => g.value = i),
                  type: "checkbox",
                  value: k(t),
                  "aria-label": `${t.logical_channel} を選ぶ`
                }, null, 8, je), [
                  [H, g.value]
                ])
              ]),
              l("td", null, b(t.logical_channel), 1),
              l("td", null, b(t.device_id), 1),
              l("td", null, b(t.item), 1),
              s.value?.key === k(t) ? (u(), a("td", Ne, [
                l("form", {
                  class: "line",
                  onSubmit: V((i) => J(t), ["prevent"])
                }, [
                  l("label", null, [
                    e[37] || (e[37] = d("開始 ", -1)),
                    m(l("input", {
                      "onUpdate:modelValue": e[15] || (e[15] = (i) => s.value.from = i),
                      type: "datetime-local",
                      step: "1",
                      required: ""
                    }, null, 512), [
                      [y, s.value.from]
                    ])
                  ]),
                  l("label", null, [
                    e[38] || (e[38] = d("終了（空欄は未定） ", -1)),
                    m(l("input", {
                      "onUpdate:modelValue": e[16] || (e[16] = (i) => s.value.until = i),
                      type: "datetime-local",
                      step: "1"
                    }, null, 512), [
                      [y, s.value.until]
                    ])
                  ]),
                  l("button", { disabled: r.value }, "保存", 8, Be),
                  l("button", {
                    type: "button",
                    disabled: r.value,
                    onClick: e[17] || (e[17] = (i) => s.value = null)
                  }, "取り消す", 8, Ee)
                ], 40, ze)
              ])) : (u(), a(x, { key: 1 }, [
                l("td", null, b(h(t.valid_from)), 1),
                l("td", null, b(h(t.valid_until)), 1),
                l("td", null, [
                  l("button", {
                    type: "button",
                    disabled: r.value,
                    "aria-label": `${t.logical_channel} の期間を変更`,
                    onClick: (i) => L(t)
                  }, "変更", 8, Pe),
                  l("button", {
                    type: "button",
                    disabled: r.value,
                    "aria-label": `${t.logical_channel} の登録を削除`,
                    onClick: (i) => N([t])
                  }, "削除", 8, Te)
                ])
              ], 64))
            ]))), 128))
          ])
        ])) : U("", !0)
      ])
    ]));
  }
};
function Je(O) {
  return ae({
    setup() {
      return () => oe(Fe, { client: O });
    }
  });
}
export {
  Je as mount
};
