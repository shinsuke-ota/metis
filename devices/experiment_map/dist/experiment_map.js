import { ref as g, useId as Q, computed as z, onMounted as R, openBlock as i, createElementBlock as a, createBlock as W, resolveDynamicComponent as X, withCtx as Y, createTextVNode as d, toDisplayString as m, unref as M, createElementVNode as l, withModifiers as S, withDirectives as r, vModelText as f, vModelCheckbox as F, Fragment as x, renderList as C, createCommentVNode as _, vModelSelect as Z, defineComponent as w, h as ee } from "vue";
const le = ".names .line{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center}.names form.line{margin-block:.8rem}.names td form.line{margin-block:0}.names h3{margin-top:1.8rem}.names .message:empty{display:none}.names .scroll{overflow-x:auto}.names table{border-collapse:collapse}.names th,.names td{padding:.35rem .7rem;border-bottom:1px solid #cfdae2;text-align:left;white-space:nowrap}.names td button{padding:.25rem .7rem}", te = { class: "names" }, ne = ["disabled"], ue = {
  role: "status",
  class: "message"
}, ie = ["disabled"], ae = { class: "scroll" }, oe = { key: 0 }, de = { key: 0 }, se = {
  key: 0,
  colspan: "3"
}, re = ["onSubmit"], ve = ["disabled"], me = ["disabled"], pe = ["disabled", "aria-label", "onClick"], be = { key: 0 }, fe = ["list", "disabled"], ye = ["id"], ge = ["value"], ke = ["value"], xe = ["disabled"], ce = ["disabled"], Ve = { class: "scroll" }, Se = { key: 0 }, Ce = ["checked"], _e = ["value", "aria-label"], Ue = {
  key: 0,
  colspan: "3"
}, De = ["onSubmit"], $e = ["disabled"], qe = ["disabled"], Ie = ["disabled", "aria-label", "onClick"], he = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(I) {
    const L = I, p = g({ devices: [], experiments: [], channels: [] }), U = g({ groups: [], items: [] }), b = g({ id: "", from: "", until: "", alone: !0 }), o = g({ name: "", device: "", item: "", from: "" }), s = g(null), y = g([]), h = g(""), V = g(""), v = g(!1), N = Q(), D = (n) => n ? new Date(n).toLocaleString() : "—", c = (n) => new Date(n).toISOString();
    function $(n) {
      if (!n) return "";
      const e = new Date(n);
      return new Date(e - e.getTimezoneOffset() * 6e4).toISOString().slice(0, 19);
    }
    const k = (n) => JSON.stringify([n.experiment_id ?? null, n.logical_channel ?? null, n.valid_from]), j = (n) => new Date(n.valid_from) <= Date.now() && (!n.valid_until || new Date(n.valid_until) > Date.now()), B = z(() => [...p.value.experiments].reverse()), J = z(() => y.value.length > 0 && y.value.length === p.value.channels.length);
    async function O(n, e = {}) {
      v.value = !0, V.value = "";
      try {
        return await L.client.request(n, e);
      } catch (t) {
        return V.value = t.message, null;
      } finally {
        v.value = !1;
      }
    }
    async function q(n, e, t) {
      const u = await O(n, e);
      return u ? (p.value = u, s.value = null, y.value = [], V.value = t, !0) : !1;
    }
    async function E() {
      p.value = await O("list") ?? p.value, y.value = [];
    }
    async function A() {
      o.value.item = "", U.value = { groups: [], items: [] };
      const n = o.value.device, e = await O("items", { device_id: n });
      e && n === o.value.device && (U.value = e);
    }
    async function G() {
      const { id: n, from: e, until: t, alone: u } = b.value;
      await q("add_experiment", {
        experiment_id: n,
        alone: u,
        ...e && { valid_from: c(e) },
        ...t && { valid_until: c(t) }
      }, `実験 ${n} を登録しました。`) && (b.value = { id: "", from: "", until: "", alone: !0 });
    }
    async function H() {
      const { name: n, device: e, item: t, from: u } = o.value;
      await q(
        "assign",
        { logical_channel: n, device_id: e, item: t, ...u && { valid_from: c(u) } },
        `${n} の対応を登録しました。`
      ) && (o.value = { ...o.value, name: "", item: "" });
    }
    function P(n) {
      s.value = { key: k(n), from: $(n.valid_from), until: $(n.valid_until) }, V.value = "";
    }
    function T(n) {
      const { from: e, until: t } = s.value;
      q(n.experiment_id ? "change_experiment" : "change_channels", {
        periods: [n],
        ...e !== $(n.valid_from) && { new_valid_from: c(e) },
        ...t !== $(n.valid_until) && { new_valid_until: t ? c(t) : null }
      }, "期間を変更しました。");
    }
    function K() {
      const n = p.value.channels.filter((e) => y.value.includes(k(e)));
      q("change_channels", { periods: n, new_valid_from: c(h.value) }, `${n.length} 件の開始日時を変更しました。`);
    }
    return R(E), (n, e) => (i(), a("section", te, [
      (i(), W(X("style"), null, {
        default: Y(() => [
          d(m(M(le)), 1)
        ]),
        _: 1
      })),
      e[38] || (e[38] = l("h2", null, "実験とチャンネルの対応", -1)),
      e[39] || (e[39] = l("p", null, "実験の期間と、呼び名がどの値を指すかを、別々に登録します。実験が変わっても、配線が同じならチャンネルの登録はそのまま使えます。", -1)),
      l("button", {
        type: "button",
        disabled: v.value,
        onClick: E
      }, "更新", 8, ne),
      l("p", ue, m(V.value), 1),
      e[40] || (e[40] = l("h3", null, "実験", -1)),
      l("form", {
        class: "line",
        onSubmit: S(G, ["prevent"])
      }, [
        l("label", null, [
          e[17] || (e[17] = d("実験 ID ", -1)),
          r(l("input", {
            "onUpdate:modelValue": e[0] || (e[0] = (t) => b.value.id = t),
            required: ""
          }, null, 512), [
            [
              f,
              b.value.id,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        l("label", null, [
          e[18] || (e[18] = d("開始（空欄は現在） ", -1)),
          r(l("input", {
            "onUpdate:modelValue": e[1] || (e[1] = (t) => b.value.from = t),
            type: "datetime-local",
            step: "1"
          }, null, 512), [
            [f, b.value.from]
          ])
        ]),
        l("label", null, [
          e[19] || (e[19] = d("終了（空欄は未定） ", -1)),
          r(l("input", {
            "onUpdate:modelValue": e[2] || (e[2] = (t) => b.value.until = t),
            type: "datetime-local",
            step: "1"
          }, null, 512), [
            [f, b.value.until]
          ])
        ]),
        l("label", null, [
          r(l("input", {
            "onUpdate:modelValue": e[3] || (e[3] = (t) => b.value.alone = t),
            type: "checkbox"
          }, null, 512), [
            [F, b.value.alone]
          ]),
          e[20] || (e[20] = d(" 続いている実験を、この開始で終える", -1))
        ]),
        l("button", {
          disabled: v.value || !b.value.id
        }, "登録", 8, ie)
      ], 32),
      l("div", ae, [
        B.value.length ? (i(), a("table", oe, [
          e[23] || (e[23] = l("thead", null, [
            l("tr", null, [
              l("th", null, "実験 ID"),
              l("th", null, "開始"),
              l("th", null, "終了"),
              l("th")
            ])
          ], -1)),
          l("tbody", null, [
            (i(!0), a(x, null, C(B.value, (t) => (i(), a("tr", {
              key: k(t)
            }, [
              l("td", null, [
                d(m(t.experiment_id), 1),
                j(t) ? (i(), a("b", de, " 実施中")) : _("", !0)
              ]),
              s.value?.key === k(t) ? (i(), a("td", se, [
                l("form", {
                  class: "line",
                  onSubmit: S((u) => T(t), ["prevent"])
                }, [
                  l("label", null, [
                    e[21] || (e[21] = d("開始 ", -1)),
                    r(l("input", {
                      "onUpdate:modelValue": e[4] || (e[4] = (u) => s.value.from = u),
                      type: "datetime-local",
                      step: "1",
                      required: ""
                    }, null, 512), [
                      [f, s.value.from]
                    ])
                  ]),
                  l("label", null, [
                    e[22] || (e[22] = d("終了（空欄は未定） ", -1)),
                    r(l("input", {
                      "onUpdate:modelValue": e[5] || (e[5] = (u) => s.value.until = u),
                      type: "datetime-local",
                      step: "1"
                    }, null, 512), [
                      [f, s.value.until]
                    ])
                  ]),
                  l("button", { disabled: v.value }, "保存", 8, ve),
                  l("button", {
                    type: "button",
                    disabled: v.value,
                    onClick: e[6] || (e[6] = (u) => s.value = null)
                  }, "取り消す", 8, me)
                ], 40, re)
              ])) : (i(), a(x, { key: 1 }, [
                l("td", null, m(D(t.valid_from)), 1),
                l("td", null, m(D(t.valid_until)), 1),
                l("td", null, [
                  l("button", {
                    type: "button",
                    disabled: v.value,
                    "aria-label": `${t.experiment_id} の期間を変更`,
                    onClick: (u) => P(t)
                  }, "変更", 8, pe)
                ])
              ], 64))
            ]))), 128))
          ])
        ])) : _("", !0)
      ]),
      e[41] || (e[41] = l("h3", null, "チャンネル対応", -1)),
      p.value.devices.length ? _("", !0) : (i(), a("p", be, "監視履歴に値が保存されると、機器を選べます。")),
      l("form", {
        class: "line",
        onSubmit: S(H, ["prevent"])
      }, [
        l("label", null, [
          e[24] || (e[24] = d("呼び名 ", -1)),
          r(l("input", {
            "onUpdate:modelValue": e[7] || (e[7] = (t) => o.value.name = t),
            required: ""
          }, null, 512), [
            [
              f,
              o.value.name,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        l("label", null, [
          e[26] || (e[26] = d("機器 ", -1)),
          r(l("select", {
            "onUpdate:modelValue": e[8] || (e[8] = (t) => o.value.device = t),
            required: "",
            onChange: A
          }, [
            e[25] || (e[25] = l("option", {
              value: "",
              disabled: ""
            }, "選択", -1)),
            (i(!0), a(x, null, C(p.value.devices, (t) => (i(), a("option", { key: t }, m(t), 1))), 128))
          ], 544), [
            [Z, o.value.device]
          ])
        ]),
        l("label", null, [
          e[27] || (e[27] = d("項目 ", -1)),
          r(l("input", {
            "onUpdate:modelValue": e[9] || (e[9] = (t) => o.value.item = t),
            list: M(N),
            disabled: !o.value.device,
            size: "40",
            autocomplete: "off",
            placeholder: "文字を入れると候補が絞られます",
            required: ""
          }, null, 8, fe), [
            [
              f,
              o.value.item,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        l("datalist", { id: M(N) }, [
          (i(!0), a(x, null, C(U.value.groups, (t) => (i(), a("option", {
            key: t,
            value: t
          }, "まとめて", 8, ge))), 128)),
          (i(!0), a(x, null, C(U.value.items, (t) => (i(), a("option", {
            key: t,
            value: t
          }, null, 8, ke))), 128))
        ], 8, ye),
        l("label", null, [
          e[28] || (e[28] = d("開始（空欄は現在） ", -1)),
          r(l("input", {
            "onUpdate:modelValue": e[10] || (e[10] = (t) => o.value.from = t),
            type: "datetime-local",
            step: "1"
          }, null, 512), [
            [f, o.value.from]
          ])
        ]),
        l("button", {
          disabled: v.value || !o.value.name || !o.value.device || !o.value.item
        }, "登録", 8, xe)
      ], 32),
      e[42] || (e[42] = l("p", null, [
        d("「まとめて」の項目を選ぶと、その下の値をすべて指します（例："),
        l("code", null, "amaneq/channels/35"),
        d(" はレートとカウント）。呼び名のグラフには、開始より後の値だけが出ます。")
      ], -1)),
      y.value.length ? (i(), a("form", {
        key: 1,
        class: "line",
        onSubmit: S(K, ["prevent"])
      }, [
        l("b", null, "選んだ " + m(y.value.length) + " 件", 1),
        l("label", null, [
          e[29] || (e[29] = d("新しい開始 ", -1)),
          r(l("input", {
            "onUpdate:modelValue": e[11] || (e[11] = (t) => h.value = t),
            type: "datetime-local",
            step: "1",
            required: ""
          }, null, 512), [
            [f, h.value]
          ])
        ]),
        l("button", { disabled: v.value }, "まとめて変更", 8, ce)
      ], 32)) : _("", !0),
      l("div", Ve, [
        p.value.channels.length ? (i(), a("table", Se, [
          l("thead", null, [
            l("tr", null, [
              l("th", null, [
                l("input", {
                  type: "checkbox",
                  "aria-label": "すべて選ぶ",
                  checked: J.value,
                  onChange: e[12] || (e[12] = (t) => y.value = t.target.checked ? p.value.channels.map(k) : [])
                }, null, 40, Ce)
              ]),
              e[30] || (e[30] = l("th", null, "呼び名", -1)),
              e[31] || (e[31] = l("th", null, "機器", -1)),
              e[32] || (e[32] = l("th", null, "項目", -1)),
              e[33] || (e[33] = l("th", null, "開始", -1)),
              e[34] || (e[34] = l("th", null, "終了", -1)),
              e[35] || (e[35] = l("th", null, null, -1))
            ])
          ]),
          l("tbody", null, [
            (i(!0), a(x, null, C(p.value.channels, (t) => (i(), a("tr", {
              key: k(t)
            }, [
              l("td", null, [
                r(l("input", {
                  "onUpdate:modelValue": e[13] || (e[13] = (u) => y.value = u),
                  type: "checkbox",
                  value: k(t),
                  "aria-label": `${t.logical_channel} を選ぶ`
                }, null, 8, _e), [
                  [F, y.value]
                ])
              ]),
              l("td", null, m(t.logical_channel), 1),
              l("td", null, m(t.device_id), 1),
              l("td", null, m(t.item), 1),
              s.value?.key === k(t) ? (i(), a("td", Ue, [
                l("form", {
                  class: "line",
                  onSubmit: S((u) => T(t), ["prevent"])
                }, [
                  l("label", null, [
                    e[36] || (e[36] = d("開始 ", -1)),
                    r(l("input", {
                      "onUpdate:modelValue": e[14] || (e[14] = (u) => s.value.from = u),
                      type: "datetime-local",
                      step: "1",
                      required: ""
                    }, null, 512), [
                      [f, s.value.from]
                    ])
                  ]),
                  l("label", null, [
                    e[37] || (e[37] = d("終了（空欄は未定） ", -1)),
                    r(l("input", {
                      "onUpdate:modelValue": e[15] || (e[15] = (u) => s.value.until = u),
                      type: "datetime-local",
                      step: "1"
                    }, null, 512), [
                      [f, s.value.until]
                    ])
                  ]),
                  l("button", { disabled: v.value }, "保存", 8, $e),
                  l("button", {
                    type: "button",
                    disabled: v.value,
                    onClick: e[16] || (e[16] = (u) => s.value = null)
                  }, "取り消す", 8, qe)
                ], 40, De)
              ])) : (i(), a(x, { key: 1 }, [
                l("td", null, m(D(t.valid_from)), 1),
                l("td", null, m(D(t.valid_until)), 1),
                l("td", null, [
                  l("button", {
                    type: "button",
                    disabled: v.value,
                    "aria-label": `${t.logical_channel} の期間を変更`,
                    onClick: (u) => P(t)
                  }, "変更", 8, Ie)
                ])
              ], 64))
            ]))), 128))
          ])
        ])) : _("", !0)
      ])
    ]));
  }
};
function Me(I) {
  return w({
    setup() {
      return () => ee(he, { client: I });
    }
  });
}
export {
  Me as mount
};
