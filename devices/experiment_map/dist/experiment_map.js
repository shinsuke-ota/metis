import { ref as a, useId as L, onMounted as j, openBlock as u, createElementBlock as i, createElementVNode as t, createCommentVNode as w, withModifiers as M, createTextVNode as o, withDirectives as p, vModelText as b, Fragment as x, renderList as q, toDisplayString as d, vModelSelect as F, unref as N, defineComponent as J, h as K } from "vue";
const A = ["disabled"], G = { key: 0 }, H = ["list", "disabled"], P = ["id"], Q = ["value"], R = ["value"], W = ["disabled"], X = {
  key: 1,
  role: "status"
}, Y = { style: { "overflow-x": "auto" } }, Z = { key: 0 }, ee = { key: 0 }, te = ["onSubmit"], le = ["disabled"], ne = ["disabled"], ue = { key: 1 }, ie = ["disabled", "aria-label", "onClick"], ae = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(D) {
    const $ = D, s = a({ devices: [], assignments: [] }), c = a({ groups: [], items: [] }), V = a(""), C = a(""), r = a(""), f = a(""), g = a(""), v = a(""), m = a(!1), I = L();
    async function y(n, e = {}) {
      m.value = !0, v.value = "";
      try {
        return await $.client.request(n, e);
      } catch (l) {
        return v.value = l.message, null;
      } finally {
        m.value = !1;
      }
    }
    async function O() {
      s.value = await y("list") ?? s.value;
    }
    async function T() {
      f.value = "", c.value = { groups: [], items: [] };
      const n = r.value, e = await y("items", { device_id: n });
      e && n === r.value && (c.value = e);
    }
    async function z() {
      const n = await y("assign", {
        experiment_id: V.value,
        logical_channel: C.value,
        device_id: r.value,
        item: f.value,
        valid_from: (g.value ? new Date(g.value) : /* @__PURE__ */ new Date()).toISOString()
      });
      n && (s.value = n, v.value = "対応を登録しました。");
    }
    const _ = a(""), k = a(""), h = (n) => JSON.stringify([n.experiment_id, n.logical_channel, n.valid_from]);
    function B(n) {
      const e = new Date(n.valid_from);
      k.value = new Date(e - e.getTimezoneOffset() * 6e4).toISOString().slice(0, 19), _.value = h(n), v.value = "";
    }
    async function E(n) {
      const e = await y("move_start", {
        experiment_id: n.experiment_id,
        logical_channel: n.logical_channel,
        valid_from: n.valid_from,
        new_valid_from: new Date(k.value).toISOString()
      });
      e && (s.value = e, _.value = "", v.value = "開始日時を変更しました。");
    }
    const U = (n) => n ? new Date(n).toLocaleString() : "—";
    return j(O), (n, e) => (u(), i("section", null, [
      e[14] || (e[14] = t("h2", null, "実験チャンネル対応", -1)),
      e[15] || (e[15] = t("p", null, "実験での呼び名が、いつからどの値を指すかを登録します。", -1)),
      t("button", {
        type: "button",
        disabled: m.value,
        onClick: O
      }, "機器と対応を更新", 8, A),
      s.value.devices.length ? w("", !0) : (u(), i("p", G, "監視履歴に値が保存されると、機器を選べます。")),
      t("form", {
        style: { display: "flex", "flex-wrap": "wrap", gap: ".6rem", "align-items": "center", "margin-block": "1rem" },
        onSubmit: M(z, ["prevent"])
      }, [
        t("label", null, [
          e[7] || (e[7] = o("実験 ID ", -1)),
          p(t("input", {
            "onUpdate:modelValue": e[0] || (e[0] = (l) => V.value = l),
            required: ""
          }, null, 512), [
            [
              b,
              V.value,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        t("label", null, [
          e[8] || (e[8] = o("論理チャンネル ", -1)),
          p(t("input", {
            "onUpdate:modelValue": e[1] || (e[1] = (l) => C.value = l),
            required: ""
          }, null, 512), [
            [
              b,
              C.value,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        t("label", null, [
          e[10] || (e[10] = o("機器 ", -1)),
          p(t("select", {
            "onUpdate:modelValue": e[2] || (e[2] = (l) => r.value = l),
            required: "",
            onChange: T
          }, [
            e[9] || (e[9] = t("option", {
              value: "",
              disabled: ""
            }, "選択", -1)),
            (u(!0), i(x, null, q(s.value.devices, (l) => (u(), i("option", { key: l }, d(l), 1))), 128))
          ], 544), [
            [F, r.value]
          ])
        ]),
        t("label", null, [
          e[11] || (e[11] = o("項目 ", -1)),
          p(t("input", {
            "onUpdate:modelValue": e[3] || (e[3] = (l) => f.value = l),
            list: N(I),
            disabled: !r.value,
            size: "45",
            autocomplete: "off",
            placeholder: "文字を入れると候補が絞られます",
            required: ""
          }, null, 8, H), [
            [
              b,
              f.value,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        t("datalist", { id: N(I) }, [
          (u(!0), i(x, null, q(c.value.groups, (l) => (u(), i("option", {
            key: l,
            value: l
          }, "まとめて", 8, Q))), 128)),
          (u(!0), i(x, null, q(c.value.items, (l) => (u(), i("option", {
            key: l,
            value: l
          }, null, 8, R))), 128))
        ], 8, P),
        t("label", null, [
          e[12] || (e[12] = o("開始日時（現地時刻、空欄は現在） ", -1)),
          p(t("input", {
            "onUpdate:modelValue": e[4] || (e[4] = (l) => g.value = l),
            type: "datetime-local"
          }, null, 512), [
            [b, g.value]
          ])
        ]),
        t("button", {
          disabled: m.value || !r.value || !f.value
        }, "登録", 8, W)
      ], 32),
      e[16] || (e[16] = t("p", null, [
        o("「まとめて」の項目を選ぶと、その下の値をすべて指します（例："),
        t("code", null, "amaneq/channels/35"),
        o(" はレートとカウント）。")
      ], -1)),
      e[17] || (e[17] = t("p", null, [
        o("グラフと "),
        t("code", null, "channel_log"),
        o(" には、開始日時より後の値だけが出ます。開始日時は、登録したあとも下の表で変えられます。")
      ], -1)),
      v.value ? (u(), i("p", X, d(v.value), 1)) : w("", !0),
      t("div", Y, [
        s.value.assignments.length ? (u(), i("table", Z, [
          e[13] || (e[13] = t("thead", null, [
            t("tr", null, [
              t("th", null, "実験"),
              t("th", null, "論理チャンネル"),
              t("th", null, "機器"),
              t("th", null, "項目"),
              t("th", null, "開始"),
              t("th", null, "終了")
            ])
          ], -1)),
          t("tbody", null, [
            (u(!0), i(x, null, q(s.value.assignments, (l) => (u(), i("tr", {
              key: h(l)
            }, [
              t("td", null, d(l.experiment_id), 1),
              t("td", null, d(l.logical_channel), 1),
              t("td", null, d(l.device_id), 1),
              t("td", null, d(l.item), 1),
              _.value === h(l) ? (u(), i("td", ee, [
                t("form", {
                  style: { display: "flex", "flex-wrap": "wrap", gap: ".4rem" },
                  onSubmit: M((S) => E(l), ["prevent"])
                }, [
                  p(t("input", {
                    "onUpdate:modelValue": e[5] || (e[5] = (S) => k.value = S),
                    type: "datetime-local",
                    step: "1",
                    "aria-label": "新しい開始日時",
                    required: ""
                  }, null, 512), [
                    [b, k.value]
                  ]),
                  t("button", { disabled: m.value }, "保存", 8, le),
                  t("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: e[6] || (e[6] = (S) => _.value = "")
                  }, "取り消す", 8, ne)
                ], 40, te)
              ])) : (u(), i("td", ue, [
                o(d(U(l.valid_from)) + " ", 1),
                t("button", {
                  type: "button",
                  disabled: m.value,
                  "aria-label": `${l.logical_channel} の開始を変更`,
                  onClick: (S) => B(l)
                }, "変更", 8, ie)
              ])),
              t("td", null, d(U(l.valid_until)), 1)
            ]))), 128))
          ])
        ])) : w("", !0)
      ])
    ]));
  }
};
function se(D) {
  return J({
    setup() {
      return () => K(ae, { client: D });
    }
  });
}
export {
  se as mount
};
