import { ref as o, useId as O, onMounted as B, openBlock as n, createElementBlock as u, createElementVNode as l, createCommentVNode as _, withModifiers as E, createTextVNode as r, withDirectives as m, vModelText as b, Fragment as c, renderList as k, toDisplayString as s, vModelSelect as L, unref as w, defineComponent as T, h } from "vue";
const j = ["disabled"], z = { key: 0 }, F = ["list", "disabled"], J = ["id"], A = ["value"], G = ["value"], H = ["disabled"], K = {
  key: 1,
  role: "status"
}, P = { style: { "overflow-x": "auto" } }, Q = { key: 0 }, R = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(x) {
    const I = x, a = o({ devices: [], assignments: [] }), f = o({ groups: [], items: [] }), q = o(""), V = o(""), d = o(""), v = o(""), g = o(""), p = o(""), y = o(!1), C = O();
    async function S(i, e = {}) {
      y.value = !0, p.value = "";
      try {
        return await I.client.request(i, e);
      } catch (t) {
        return p.value = t.message, null;
      } finally {
        y.value = !1;
      }
    }
    async function D() {
      a.value = await S("list") ?? a.value;
    }
    async function M() {
      v.value = "", f.value = { groups: [], items: [] };
      const i = d.value, e = await S("items", { device_id: i });
      e && i === d.value && (f.value = e);
    }
    async function N() {
      const i = await S("assign", {
        experiment_id: q.value,
        logical_channel: V.value,
        device_id: d.value,
        item: v.value,
        ...g.value && { valid_from: new Date(g.value).toISOString() }
      });
      i && (a.value = i, p.value = "対応を登録しました。");
    }
    const U = (i) => i ? new Date(i).toLocaleString() : "—";
    return B(D), (i, e) => (n(), u("section", null, [
      e[12] || (e[12] = l("h2", null, "実験チャンネル対応", -1)),
      e[13] || (e[13] = l("p", null, "実験での呼び名が、いつからどの値を指すかを登録します。", -1)),
      l("button", {
        type: "button",
        disabled: y.value,
        onClick: D
      }, "機器と対応を更新", 8, j),
      a.value.devices.length ? _("", !0) : (n(), u("p", z, "監視履歴に値が保存されると、機器を選べます。")),
      l("form", {
        style: { display: "flex", "flex-wrap": "wrap", gap: ".6rem", "align-items": "center", "margin-block": "1rem" },
        onSubmit: E(N, ["prevent"])
      }, [
        l("label", null, [
          e[5] || (e[5] = r("実験 ID ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[0] || (e[0] = (t) => q.value = t),
            required: ""
          }, null, 512), [
            [
              b,
              q.value,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        l("label", null, [
          e[6] || (e[6] = r("論理チャンネル ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[1] || (e[1] = (t) => V.value = t),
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
        l("label", null, [
          e[8] || (e[8] = r("機器 ", -1)),
          m(l("select", {
            "onUpdate:modelValue": e[2] || (e[2] = (t) => d.value = t),
            required: "",
            onChange: M
          }, [
            e[7] || (e[7] = l("option", {
              value: "",
              disabled: ""
            }, "選択", -1)),
            (n(!0), u(c, null, k(a.value.devices, (t) => (n(), u("option", { key: t }, s(t), 1))), 128))
          ], 544), [
            [L, d.value]
          ])
        ]),
        l("label", null, [
          e[9] || (e[9] = r("項目 ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[3] || (e[3] = (t) => v.value = t),
            list: w(C),
            disabled: !d.value,
            size: "45",
            autocomplete: "off",
            placeholder: "文字を入れると候補が絞られます",
            required: ""
          }, null, 8, F), [
            [
              b,
              v.value,
              void 0,
              { trim: !0 }
            ]
          ])
        ]),
        l("datalist", { id: w(C) }, [
          (n(!0), u(c, null, k(f.value.groups, (t) => (n(), u("option", {
            key: t,
            value: t
          }, "まとめて", 8, A))), 128)),
          (n(!0), u(c, null, k(f.value.items, (t) => (n(), u("option", {
            key: t,
            value: t
          }, null, 8, G))), 128))
        ], 8, J),
        l("label", null, [
          e[10] || (e[10] = r("開始日時（現地時刻、空欄可） ", -1)),
          m(l("input", {
            "onUpdate:modelValue": e[4] || (e[4] = (t) => g.value = t),
            type: "datetime-local"
          }, null, 512), [
            [b, g.value]
          ])
        ]),
        l("button", {
          disabled: y.value || !d.value || !v.value
        }, "登録", 8, H)
      ], 32),
      e[14] || (e[14] = l("p", null, [
        r("「まとめて」の項目を選ぶと、その下の値をすべて指します（例："),
        l("code", null, "amaneq/channels/35"),
        r(" はレートとカウント）。")
      ], -1)),
      e[15] || (e[15] = l("p", null, "開始を空欄にすると、初めての呼び名は記録の最初から、別の項目への付け替えは今からになります。同じ項目をもう一度登録すると、開始を早められます。", -1)),
      p.value ? (n(), u("p", K, s(p.value), 1)) : _("", !0),
      l("div", P, [
        a.value.assignments.length ? (n(), u("table", Q, [
          e[11] || (e[11] = l("thead", null, [
            l("tr", null, [
              l("th", null, "実験"),
              l("th", null, "論理チャンネル"),
              l("th", null, "機器"),
              l("th", null, "項目"),
              l("th", null, "開始"),
              l("th", null, "終了")
            ])
          ], -1)),
          l("tbody", null, [
            (n(!0), u(c, null, k(a.value.assignments, (t) => (n(), u("tr", {
              key: JSON.stringify([t.experiment_id, t.logical_channel, t.valid_from])
            }, [
              l("td", null, s(t.experiment_id), 1),
              l("td", null, s(t.logical_channel), 1),
              l("td", null, s(t.device_id), 1),
              l("td", null, s(t.item), 1),
              l("td", null, s(U(t.valid_from)), 1),
              l("td", null, s(U(t.valid_until)), 1)
            ]))), 128))
          ])
        ])) : _("", !0)
      ])
    ]));
  }
};
function X(x) {
  return T({
    setup() {
      return () => h(R, { client: x });
    }
  });
}
export {
  X as mount
};
