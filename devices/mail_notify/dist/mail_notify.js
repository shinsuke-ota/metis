import { ref as b, onMounted as D, onUnmounted as I, openBlock as a, createElementBlock as i, createBlock as O, resolveDynamicComponent as $, withCtx as B, createTextVNode as r, toDisplayString as s, unref as A, createElementVNode as l, Fragment as x, createCommentVNode as y, withModifiers as K, withDirectives as d, vModelCheckbox as j, vModelText as p, vModelSelect as P, renderList as c, defineComponent as W, h as E } from "vue";
const F = ".mail-notify .settings{display:grid;gap:.4rem;max-width:40rem}.mail-notify .settings label{display:grid;gap:.2rem}.mail-notify .settings label:has(input[type=checkbox]){display:block}", G = { class: "clock summary mail-notify" }, z = { key: 0 }, H = ["data-state"], J = { key: 0 }, Q = {
  key: 0,
  role: "alert",
  "data-state": "warning"
}, X = ["disabled"], Y = ["disabled"], Z = { key: 1 }, h = {
  key: 2,
  role: "alert"
}, ee = ["placeholder"], le = ["disabled"], te = { key: 0 }, ne = { key: 0 }, ue = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(k) {
    const g = k, o = b(null), n = b(null), w = b(!1), f = b(""), v = b(""), m = b(!1);
    let C;
    function S(u) {
      return {
        enabled: u.enabled,
        smtp_host: u.smtp_host,
        smtp_port: u.smtp_port,
        security: u.security,
        username: u.username,
        password: "",
        sender: u.sender,
        recipients: (u.recipients || []).join(`
`),
        cooldown_sec: u.cooldown_sec,
        delay_sec: u.delay_sec,
        watch: (u.watch || []).join(`
`),
        notify_recovery: u.notify_recovery,
        subject_prefix: u.subject_prefix
      };
    }
    function N(u) {
      return u.split(/[\s,;]+/).map((e) => e.trim()).filter(Boolean);
    }
    function T() {
      n.value = S(o.value), w.value = !0, v.value = "";
    }
    function L() {
      Object.assign(n.value, { smtp_host: "172.16.6.31", smtp_port: 25, security: "none", username: "", password: "" });
    }
    function q() {
      Object.assign(n.value, { smtp_host: "smtp.gmail.com", smtp_port: 587, security: "starttls" });
    }
    async function M() {
      m.value = !0;
      try {
        const u = {
          ...n.value,
          smtp_port: Number(n.value.smtp_port),
          cooldown_sec: Number(n.value.cooldown_sec),
          delay_sec: Number(n.value.delay_sec),
          recipients: N(n.value.recipients),
          watch: N(n.value.watch)
        };
        u.password || delete u.password, await g.client.request("configure", u), w.value = !1, f.value = "保存しました。", v.value = "";
      } catch (u) {
        v.value = `保存できません: ${u.message}`;
      } finally {
        m.value = !1;
      }
    }
    async function R() {
      m.value = !0, f.value = "";
      try {
        const u = await g.client.request("send_test", {});
        f.value = `テストメールを ${u.sent_to.length} 件の宛先に送りました。届いたか確認してください。`, v.value = "";
      } catch (u) {
        v.value = `送れませんでした: ${u.message}`;
      } finally {
        m.value = !1;
      }
    }
    const _ = { disconnected: "接続断", critical: "CRITICAL", unknown: "UNKNOWN", test: "テスト", recovered: "復旧" };
    function U(u) {
      return u.startsWith("job:") ? `ジョブ失敗（${u.slice(4)}）` : u.split("/").map((e) => _[e] || e).join("・");
    }
    function V(u) {
      return u ? new Date(u).toLocaleString() : "—";
    }
    return D(() => {
      C = g.client.subscribe("notify", (u) => {
        o.value = u;
      });
    }), I(() => C?.()), (u, e) => (a(), i("article", G, [
      (a(), O($("style"), null, {
        default: B(() => [
          r(s(A(F)), 1)
        ]),
        _: 1
      })),
      e[36] || (e[36] = l("h2", null, "Mail Notify", -1)),
      o.value ? (a(), i(x, { key: 1 }, [
        l("p", null, [
          l("strong", {
            "data-state": o.value.enabled ? "healthy" : "unknown"
          }, s(o.value.enabled ? "通知は有効です" : "通知は無効です"), 9, H),
          o.value.smtp_host ? (a(), i("span", J, "　" + s(o.value.smtp_host) + ":" + s(o.value.smtp_port) + "（" + s(o.value.security) + s(o.value.username ? "・認証あり" : "") + "）", 1)) : y("", !0)
        ]),
        l("p", null, "ジョブの失敗、デバイスの CRITICAL / UNKNOWN、接続断が " + s(o.value.delay_sec) + " 秒続いたときに送ります。 同じデバイスの同じ種類は " + s(o.value.cooldown_sec) + " 秒に 1 回までです。 監視対象: " + s(o.value.watch.length ? o.value.watch.join(", ") : "このノードから見えるすべてのデバイス"), 1),
        o.value.last_error ? (a(), i("p", Q, "最後の送信に失敗しました: " + s(o.value.last_error) + "（自動では再送しません）", 1)) : y("", !0),
        l("p", null, [
          l("button", {
            type: "button",
            onClick: T,
            disabled: m.value
          }, "設定", 8, X),
          l("button", {
            type: "button",
            onClick: R,
            disabled: m.value || !o.value.smtp_host
          }, "テストメールを送る", 8, Y)
        ]),
        f.value ? (a(), i("p", Z, s(f.value), 1)) : y("", !0),
        v.value ? (a(), i("p", h, s(v.value), 1)) : y("", !0),
        w.value ? (a(), i("form", {
          key: 3,
          onSubmit: K(M, ["prevent"]),
          class: "settings"
        }, [
          l("label", null, [
            d(l("input", {
              type: "checkbox",
              "onUpdate:modelValue": e[0] || (e[0] = (t) => n.value.enabled = t)
            }, null, 512), [
              [j, n.value.enabled]
            ]),
            e[14] || (e[14] = r(" 通知を送る", -1))
          ]),
          l("p", null, [
            l("button", {
              type: "button",
              onClick: L
            }, "RCNP の所内リレー（smtp1:25）"),
            l("button", {
              type: "button",
              onClick: q
            }, "Google（587・アプリパスワード）")
          ]),
          l("label", null, [
            e[15] || (e[15] = r("SMTP サーバー ", -1)),
            d(l("input", {
              "onUpdate:modelValue": e[1] || (e[1] = (t) => n.value.smtp_host = t),
              required: ""
            }, null, 512), [
              [p, n.value.smtp_host]
            ])
          ]),
          l("label", null, [
            e[16] || (e[16] = r("ポート ", -1)),
            d(l("input", {
              "onUpdate:modelValue": e[2] || (e[2] = (t) => n.value.smtp_port = t),
              type: "number",
              min: "1",
              max: "65535",
              required: ""
            }, null, 512), [
              [p, n.value.smtp_port]
            ])
          ]),
          l("label", null, [
            e[18] || (e[18] = r("暗号化 ", -1)),
            d(l("select", {
              "onUpdate:modelValue": e[3] || (e[3] = (t) => n.value.security = t)
            }, [...e[17] || (e[17] = [
              l("option", { value: "none" }, "なし", -1),
              l("option", { value: "starttls" }, "STARTTLS", -1),
              l("option", { value: "ssl" }, "SSL/TLS", -1)
            ])], 512), [
              [P, n.value.security]
            ])
          ]),
          l("label", null, [
            e[19] || (e[19] = r("ユーザー名（空なら認証なし） ", -1)),
            d(l("input", {
              "onUpdate:modelValue": e[4] || (e[4] = (t) => n.value.username = t),
              autocomplete: "off"
            }, null, 512), [
              [p, n.value.username]
            ])
          ]),
          l("label", null, [
            e[20] || (e[20] = r("パスワード ", -1)),
            d(l("input", {
              "onUpdate:modelValue": e[5] || (e[5] = (t) => n.value.password = t),
              type: "password",
              autocomplete: "new-password",
              placeholder: o.value.password_set ? "保存済み（空欄のままなら変更しません）" : ""
            }, null, 8, ee), [
              [p, n.value.password]
            ])
          ]),
          l("label", null, [
            e[21] || (e[21] = r("差出人 ", -1)),
            d(l("input", {
              "onUpdate:modelValue": e[6] || (e[6] = (t) => n.value.sender = t),
              type: "email",
              required: ""
            }, null, 512), [
              [p, n.value.sender]
            ])
          ]),
          l("label", null, [
            e[22] || (e[22] = r("宛先（1 行に 1 アドレス） ", -1)),
            d(l("textarea", {
              "onUpdate:modelValue": e[7] || (e[7] = (t) => n.value.recipients = t),
              rows: "3",
              required: ""
            }, null, 512), [
              [p, n.value.recipients]
            ])
          ]),
          l("label", null, [
            e[23] || (e[23] = r("通知までの継続時間（秒） ", -1)),
            d(l("input", {
              "onUpdate:modelValue": e[8] || (e[8] = (t) => n.value.delay_sec = t),
              type: "number",
              min: "0",
              max: "3600"
            }, null, 512), [
              [p, n.value.delay_sec]
            ])
          ]),
          l("label", null, [
            e[24] || (e[24] = r("同じ通知の間隔（秒） ", -1)),
            d(l("input", {
              "onUpdate:modelValue": e[9] || (e[9] = (t) => n.value.cooldown_sec = t),
              type: "number",
              min: "0",
              max: "86400"
            }, null, 512), [
              [p, n.value.cooldown_sec]
            ])
          ]),
          l("label", null, [
            e[25] || (e[25] = r("監視対象（1 行に 1 つ。node、node:instance、node:* など。空ならすべて） ", -1)),
            d(l("textarea", {
              "onUpdate:modelValue": e[10] || (e[10] = (t) => n.value.watch = t),
              rows: "3"
            }, null, 512), [
              [p, n.value.watch]
            ])
          ]),
          l("label", null, [
            d(l("input", {
              type: "checkbox",
              "onUpdate:modelValue": e[11] || (e[11] = (t) => n.value.notify_recovery = t)
            }, null, 512), [
              [j, n.value.notify_recovery]
            ]),
            e[26] || (e[26] = r(" 復旧したときも知らせる", -1))
          ]),
          l("label", null, [
            e[27] || (e[27] = r("件名の先頭 ", -1)),
            d(l("input", {
              "onUpdate:modelValue": e[12] || (e[12] = (t) => n.value.subject_prefix = t)
            }, null, 512), [
              [p, n.value.subject_prefix]
            ])
          ]),
          l("p", null, [
            l("button", {
              type: "submit",
              disabled: m.value
            }, "保存", 8, le),
            e[28] || (e[28] = r()),
            l("button", {
              type: "button",
              onClick: e[13] || (e[13] = (t) => w.value = !1)
            }, "閉じる")
          ]),
          e[29] || (e[29] = l("p", null, [
            l("small", null, "RCNP の所内リレーは、送信元ホストがファイアウォールで許可されている必要があります。このノードのホストが許可されていなければ、計算機室に依頼してください。")
          ], -1))
        ], 32)) : y("", !0),
        e[34] || (e[34] = l("h3", null, "いま続いている異常", -1)),
        l("table", null, [
          e[31] || (e[31] = l("thead", null, [
            l("tr", null, [
              l("th", null, "デバイス"),
              l("th", null, "種類"),
              l("th", null, "発生"),
              l("th", null, "内容"),
              l("th", null, "通知")
            ])
          ], -1)),
          l("tbody", null, [
            (a(!0), i(x, null, c(o.value.problems, (t) => (a(), i("tr", {
              key: t.device_id + t.kind
            }, [
              l("td", null, s(t.device_id), 1),
              l("td", null, s(U(t.kind)), 1),
              l("td", null, s(V(t.since)), 1),
              l("td", null, s(t.detail), 1),
              l("td", null, s(t.notified ? "済み" : "待機中"), 1)
            ]))), 128)),
            o.value.problems.length ? y("", !0) : (a(), i("tr", te, [...e[30] || (e[30] = [
              l("td", { colspan: "5" }, "ありません。", -1)
            ])]))
          ])
        ]),
        e[35] || (e[35] = l("h3", null, "最近の通知", -1)),
        l("table", null, [
          e[33] || (e[33] = l("thead", null, [
            l("tr", null, [
              l("th", null, "時刻"),
              l("th", null, "デバイス"),
              l("th", null, "種類"),
              l("th", null, "件名"),
              l("th", null, "結果")
            ])
          ], -1)),
          l("tbody", null, [
            (a(!0), i(x, null, c(o.value.history, (t) => (a(), i("tr", {
              key: t.at + t.subject + t.kind
            }, [
              l("td", null, s(V(t.at)), 1),
              l("td", null, s(t.device_id || "—"), 1),
              l("td", null, s(U(t.kind)), 1),
              l("td", null, s(t.subject || "—"), 1),
              l("td", null, s(t.outcome), 1)
            ]))), 128)),
            o.value.history.length ? y("", !0) : (a(), i("tr", ne, [...e[32] || (e[32] = [
              l("td", { colspan: "5" }, "まだありません。", -1)
            ])]))
          ])
        ])
      ], 64)) : (a(), i("p", z, "読み込み中です。"))
    ]));
  }
};
function se(k) {
  return W({
    setup() {
      return () => E(ue, { client: k });
    }
  });
}
export {
  se as mount
};
