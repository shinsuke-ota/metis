import { ref as _, computed as N, onMounted as Se, onUnmounted as Me, openBlock as s, createElementBlock as o, createBlock as Oe, resolveDynamicComponent as je, withCtx as Ie, createTextVNode as y, toDisplayString as a, unref as Te, createElementVNode as e, createCommentVNode as E, withDirectives as v, vModelText as x, withModifiers as B, Fragment as f, renderList as h, vModelSelect as S, vModelCheckbox as me, defineComponent as ze, h as Be } from "vue";
const Ae = '.nestdaq{--surface:#f5f8fb;--raised:#e6edf3;--line:#b9c8d4;--text:#152532;--muted:#566b7b;--accent:#1d5f8c;--run:#1e7a46;--ready:#2a6fb0;--idle:#8a5a12;--error:#b3261e;--none:#7b8792;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:.6rem;padding:.8rem 1rem;display:grid;gap:1rem}.nestdaq h2,.nestdaq h3{margin:0}.nestdaq h3{font-size:1.05rem;margin-bottom:.4rem}.nestdaq section{background:#fff;border:1px solid var(--line);border-radius:.5rem;padding:.7rem .85rem}.nestdaq button{padding:.35rem .7rem;border-radius:.35rem;border:1px solid var(--line);background:var(--raised);color:var(--text);cursor:pointer}.nestdaq button:disabled{opacity:.5;cursor:default}.nestdaq button.primary{background:var(--run);border-color:var(--run);color:#fff}.nestdaq button.danger{background:var(--error);border-color:var(--error);color:#fff}.nestdaq input,.nestdaq select{padding:.3rem .4rem;border:1px solid var(--line);border-radius:.3rem;font:inherit}.nestdaq table{border-collapse:collapse;width:100%;font-size:.9rem}.nestdaq th,.nestdaq td{text-align:left;padding:.25rem .45rem;border-bottom:1px solid var(--raised);white-space:nowrap}.nestdaq td.num,.nestdaq th.num{text-align:right;font-variant-numeric:tabular-nums}.nestdaq-header{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;justify-content:space-between}.nestdaq-header p{margin:0;color:var(--muted);font-size:.9rem}.nestdaq-badge{display:inline-block;padding:.1rem .5rem;border-radius:1rem;font-size:.85rem;font-weight:600;color:#fff;background:var(--none)}.nestdaq-badge[data-state=RUNNING]{background:var(--run)}.nestdaq-badge[data-state=READY],.nestdaq-badge[data-state="DEVICE READY"]{background:var(--ready)}.nestdaq-badge[data-state=IDLE],.nestdaq-badge[data-state=MIXED]{background:var(--idle)}.nestdaq-badge[data-state=ERROR]{background:var(--error)}.nestdaq-run{display:grid;grid-template-columns:auto 1fr;gap:1rem 2rem;align-items:start}.nestdaq-run .numbers{display:grid;gap:.3rem}.nestdaq-run .big{font-size:2rem;font-weight:700;font-variant-numeric:tabular-nums}.nestdaq-run .controls{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center}.nestdaq-run .controls button{font-size:1.05rem;padding:.5rem 1.2rem}.nestdaq-job{margin:.5rem 0 0;padding:.4rem .6rem;border-radius:.35rem;background:var(--raised)}.nestdaq-job[data-status=failed]{background:#fbe3e1;color:var(--error)}.nestdaq-job[data-status=succeeded]{background:#e1f3e8}.nestdaq-message{margin:0;color:var(--accent)}.nestdaq-error{margin:0;color:var(--error)}.nestdaq-row{display:flex;flex-wrap:wrap;gap:.45rem;align-items:center;margin:.35rem 0}.nestdaq-graph{width:100%;overflow-x:auto}.nestdaq-graph svg{display:block}.nestdaq-graph .node rect{fill:#fff;stroke:var(--line);stroke-width:1.5}.nestdaq-graph .node[data-state=RUNNING] rect{stroke:var(--run);fill:#e8f5ed}.nestdaq-graph .node[data-state=READY] rect,.nestdaq-graph .node[data-state="DEVICE READY"] rect{stroke:var(--ready);fill:#e7f0fa}.nestdaq-graph .node[data-state=ERROR] rect{stroke:var(--error);fill:#fbe3e1}.nestdaq-graph .node[data-state=MIXED] rect,.nestdaq-graph .node[data-state=IDLE] rect{stroke:var(--idle);fill:#fbf1e1}.nestdaq-graph .node[data-selected=true] rect{stroke-width:3}.nestdaq-graph .node text{font-size:13px;fill:var(--text)}.nestdaq-graph .node text.sub{font-size:11px;fill:var(--muted)}.nestdaq-graph .edge path{fill:none;stroke:var(--muted);stroke-width:1.5}.nestdaq-graph .edge text{font-size:11px;fill:var(--muted)}.nestdaq details summary{cursor:pointer;font-weight:600}.nestdaq dialog{border:1px solid var(--line);border-radius:.6rem;padding:1rem;max-width:32rem}.nestdaq dialog label{display:grid;gap:.2rem;margin:.4rem 0}.nestdaq .events{max-height:14rem;overflow:auto;font-size:.85rem}.nestdaq .events td{white-space:normal}.nestdaq .events tr[data-outcome=failed] td,.nestdaq .events tr[data-outcome=cancelled] td{color:var(--error)}@media(max-width:700px){.nestdaq-run{grid-template-columns:1fr}}.nestdaq{box-sizing:border-box;max-width:100%;min-width:0}.nestdaq section{min-width:0;overflow-x:auto}.nestdaq-job strong{font-size:1rem}', Le = { class: "nestdaq" }, Ye = { class: "nestdaq-header" }, Ge = ["data-state"], He = {
  key: 0,
  class: "nestdaq-error"
}, Xe = {
  key: 1,
  class: "nestdaq-error"
}, Ke = {
  key: 2,
  class: "nestdaq-message",
  role: "status"
}, Qe = {
  key: 3,
  class: "nestdaq-error",
  role: "alert"
}, We = {
  class: "nestdaq-run",
  "aria-label": "ラン制御"
}, Fe = { class: "numbers" }, Pe = { class: "big" }, Je = { class: "controls" }, Ze = ["disabled"], et = ["disabled"], tt = ["disabled"], nt = ["disabled"], lt = ["disabled"], at = {
  key: 0,
  class: "nestdaq-error"
}, st = { class: "nestdaq-row" }, ot = ["data-status"], rt = { key: 0 }, ut = { key: 1 }, dt = ["disabled"], it = { "aria-label": "プロセス" }, vt = { class: "num" }, mt = ["data-state"], pt = ["onClick"], ct = { key: 0 }, bt = {
  key: 0,
  style: { "margin-top": ".6rem" }
}, ft = ["data-state"], ht = { class: "num" }, _t = { class: "num" }, gt = { class: "num" }, yt = { class: "num" }, kt = { class: "num" }, qt = { class: "num" }, xt = { "aria-label": "トポロジー" }, $t = { class: "nestdaq-graph" }, wt = ["width", "height"], Et = ["d"], Ct = ["x", "y"], Nt = ["data-state", "data-selected", "onClick"], Rt = ["x", "y", "width", "height"], Ut = ["x", "y"], Dt = ["x", "y"], Vt = ["disabled", "onClick"], St = ["disabled", "onClick"], Mt = ["disabled"], Ot = { style: { "margin-top": ".6rem" } }, jt = ["disabled", "onClick"], It = ["disabled"], Tt = { "aria-label": "開始・停止の前後に実行するスクリプト" }, zt = { style: { "white-space": "normal" } }, Bt = ["value", "onInput"], At = { style: { "white-space": "normal" } }, Lt = ["disabled", "onClick"], Yt = ["disabled", "onClick"], Gt = ["disabled", "onClick"], Ht = { "aria-label": "個別コマンド" }, Xt = ["disabled"], Kt = { "aria-label": "操作の記録" }, Qt = { class: "events" }, Wt = ["data-outcome"], Ft = { style: { display: "flex", gap: ".4rem", "align-items": "center" } }, Pt = { style: { display: "flex", gap: ".4rem", "align-items": "center" } }, Jt = { class: "nestdaq-row" }, Zt = ["disabled"], en = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(J) {
    const se = J, u = _({}), Z = _(!1), m = _(!1), A = _(""), I = _(""), R = _(""), M = _(""), L = _("CONNECT"), T = _("all"), Y = _(null), p = _({}), c = _(re()), q = _({ from_service: "", from_channel: "", to_service: "", to_channel: "" }), G = _(""), H = _({}), X = { pre_start: "開始前 (pre-start)", post_start: "開始後 (post-start)", pre_stop: "停止前 (pre-stop)", post_stop: "停止後 (post-stop)" }, pe = { start_run: "ラン開始", stop_run: "ラン停止", run_hook: "スクリプト実行" };
    let oe;
    function re() {
      return { service: "", channel: "", type: "push", method: "bind", address: "", transport: "", extra: "" };
    }
    const k = N(() => Z.value && !!u.value.online), U = N(() => u.value.services ?? []), $ = N(() => u.value.job), z = N(() => $.value?.status === "running"), ue = N(() => U.value.some((l) => (l.counts?.RUNNING ?? 0) > 0)), D = N(() => u.value.topology ?? { endpoints: [], links: [] }), ee = N(() => {
      const l = new Set(U.value.map((n) => n.service));
      for (const n of D.value.endpoints) l.add(n.service);
      for (const n of D.value.links)
        l.add(n.from_service), l.add(n.to_service);
      return [...l].sort();
    }), ce = N(() => U.value.reduce((l, n) => l + n.instances.length, 0));
    function be(l) {
      const n = U.value.find((r) => r.service === l);
      if (!n || !n.instances.length) return "NONE";
      const t = Object.keys(n.counts);
      return t.length === 1 ? t[0] : t.includes("ERROR") ? "ERROR" : "MIXED";
    }
    function de(l, n) {
      return D.value.endpoints.find((t) => t.service === l && t.channel === n)?.options?.type;
    }
    const K = N(() => {
      const l = ee.value, n = D.value.links.map((d) => ["pull", "sub"].includes(de(d.from_service, d.from_channel)) && ["push", "pub"].includes(de(d.to_service, d.to_channel)) ? { from: d.to_service, to: d.from_service, label: `${d.to_channel} → ${d.from_channel}`, link: d } : { from: d.from_service, to: d.to_service, label: `${d.from_channel} → ${d.to_channel}`, link: d }), t = Object.fromEntries(l.map((d) => [d, 0]));
      for (let d = 0; d < l.length; d += 1) {
        let C = !1;
        for (const b of n)
          b.from !== b.to && t[b.to] < t[b.from] + 1 && t[b.from] + 1 < l.length && (t[b.to] = t[b.from] + 1, C = !0);
        if (!C) break;
      }
      const r = {};
      for (const d of l) (r[t[d]] ??= []).push(d);
      const i = 170, w = 54, O = 110, Q = 26, W = {};
      let ne = 0;
      for (const [d, C] of Object.entries(r))
        C.forEach((b, V) => {
          W[b] = { x: 10 + d * (i + O), y: 10 + V * (w + Q) };
        }), ne = Math.max(ne, 10 + C.length * (w + Q));
      const Ue = 20 + (Math.max(0, ...Object.keys(r).map(Number)) + 1) * (i + O) - O, De = n.map((d, C) => {
        const b = W[d.from], V = W[d.to];
        if (!b || !V) return null;
        const F = b.x + i, le = b.y + w / 2, P = V.x, ae = V.y + w / 2, Ve = P <= F ? `M${b.x + i / 2},${b.y + w} C${b.x + i / 2},${b.y + w + 40} ${V.x + i / 2},${V.y + w + 40} ${V.x + i / 2},${V.y + w}` : `M${F},${le} C${F + O / 2},${le} ${P - O / 2},${ae} ${P},${ae}`;
        return { key: C, d: Ve, label: d.label, lx: (F + P) / 2, ly: (le + ae) / 2 - 4 };
      }).filter(Boolean);
      return {
        nodes: l.map((d) => ({
          name: d,
          ...W[d],
          W: i,
          H: w,
          state: be(d),
          count: U.value.find((C) => C.service === d)?.instances.length ?? 0
        })),
        paths: De,
        width: Math.max(Ue, 200),
        height: Math.max(ne, 80)
      };
    }), fe = N(() => U.value.find((l) => l.service === M.value)?.instances ?? []);
    async function g(l, n = {}, t) {
      m.value = !0, A.value = "", I.value = "";
      try {
        const r = await se.client.request(l, n);
        return A.value = t ? t(r) : "受け付けました。", r;
      } catch (r) {
        return I.value = r.message, null;
      } finally {
        m.value = !1;
      }
    }
    function he() {
      const l = {};
      R.value !== "" && R.value !== null && (l.run_number = Number(R.value));
      const n = l.run_number ?? u.value.run_number ?? "（未設定）";
      confirm(`ラン ${n} を開始しますか？`) && (g("start_run", l, () => "ラン開始を受け付けました。進捗は下に表示します。"), R.value = "");
    }
    function _e() {
      confirm(`ラン ${u.value.latest_run_number ?? ""} を停止しますか？`) && g("stop_run", {}, () => "ラン停止を受け付けました。");
    }
    function ge() {
      const l = Number(R.value);
      if (!Number.isInteger(l) || l < 0) {
        I.value = "ラン番号は 0 以上の整数です";
        return;
      }
      g("set_run_number", { run_number: l }, (n) => `次のラン番号を ${n.run_number} にしました。`), R.value = "";
    }
    function ye() {
      const l = T.value === "all" ? ["all"] : [T.value];
      confirm(`${L.value} を ${T.value} に送りますか？`) && g(
        "change_state",
        { command: L.value, services: l },
        (n) => `${n.command} を送りました（受信プロセス数 ${n.receivers}）。`
      );
    }
    function ke() {
      g("set_run_comment", { comment: G.value }, () => "ランコメントを設定しました。").then((l) => {
        l && (G.value = "");
      });
    }
    function ie(l, n) {
      g("set_hook", { name: l, command: n }, (t) => t.command ? `${X[l]} を設定しました。` : `${X[l]} を解除しました。`).then((t) => {
        t && delete H.value[l];
      });
    }
    function qe(l) {
      confirm(`${X[l]} のスクリプトを今すぐ実行しますか？`) && g("run_hook", { name: l }, () => "実行を受け付けました。結果は下の操作記録に出ます。");
    }
    function xe() {
      p.value = {
        registry_url: u.value.registry_url ?? "",
        metrics_url: u.value.metrics_url ?? "",
        separator: u.value.separator ?? ":",
        step_timeout: u.value.step_timeout ?? 60,
        auto_increment: u.value.auto_increment ?? !0,
        hook_timeout: u.value.hook_timeout ?? 60,
        stop_to_idle: u.value.stop_to_idle ?? !0
      }, Y.value?.showModal();
    }
    async function $e() {
      await g(
        "configure",
        { ...p.value, step_timeout: Number(p.value.step_timeout), hook_timeout: Number(p.value.hook_timeout) },
        () => "接続設定を保存しました。"
      ) && Y.value?.close();
    }
    function we(l) {
      const { type: n = "", method: t = "", address: r = "", transport: i = "", ...w } = l.options;
      c.value = {
        service: l.service,
        channel: l.channel,
        type: n,
        method: t,
        address: r,
        transport: i,
        extra: Object.entries(w).map(([O, Q]) => `${O}=${Q}`).join(" ")
      };
    }
    function Ee() {
      const l = c.value, n = { type: l.type, method: l.method };
      l.address.trim() && (n.address = l.address.trim()), l.transport.trim() && (n.transport = l.transport.trim());
      for (const t of l.extra.split(/\s+/).filter(Boolean)) {
        const [r, ...i] = t.split("=");
        n[r] = i.join("=");
      }
      g(
        "set_endpoint",
        { service: l.service.trim(), channel: l.channel.trim(), options: n },
        () => `エンドポイント ${l.service}:${l.channel} を保存しました。次の CONNECT から有効です。`
      ).then((t) => {
        t && (c.value = re());
      });
    }
    function Ce(l) {
      confirm(`エンドポイント ${l.service}:${l.channel} を削除しますか？`) && g("delete_endpoint", { service: l.service, channel: l.channel }, () => "削除しました。");
    }
    function Ne() {
      g("add_link", { ...q.value }, () => "リンクを追加しました。次の CONNECT から有効です。").then((l) => {
        l && (q.value = { from_service: "", from_channel: "", to_service: "", to_channel: "" });
      });
    }
    function Re(l) {
      confirm(`リンク ${l.from_service}:${l.from_channel} → ${l.to_service}:${l.to_channel} を削除しますか？`) && g("delete_link", { ...l }, () => "リンクを削除しました。");
    }
    function ve(l) {
      return D.value.endpoints.filter((n) => n.service === l).map((n) => n.channel);
    }
    function j(l, n = 1) {
      return typeof l == "number" ? l.toFixed(n) : "–";
    }
    function te(l) {
      if (!l) return "";
      const n = new Date(l);
      return Number.isNaN(n.getTime()) ? l : n.toLocaleString();
    }
    return Se(() => {
      oe = se.client.subscribe("nestdaq", (l) => {
        Z.value = !!l.connected, "online" in l && (u.value = l);
      });
    }), Me(() => oe?.()), (l, n) => (s(), o("article", Le, [
      (s(), Oe(je("style"), null, {
        default: Ie(() => [
          y(a(Te(Ae)), 1)
        ]),
        _: 1
      })),
      e("header", Ye, [
        e("div", null, [
          e("h2", null, [
            n[25] || (n[25] = y("NestDAQ ", -1)),
            e("span", {
              class: "nestdaq-badge",
              "data-state": k.value ? u.value.summary : "NONE"
            }, a(k.value ? u.value.summary : Z.value ? "Redis 未接続" : "ノード未接続"), 9, Ge)
          ]),
          e("p", null, a(u.value.registry_url || "接続先未設定") + " · プロセス " + a(ce.value) + " 個 · 更新 " + a(te(u.value.polled_at)), 1)
        ]),
        e("button", {
          type: "button",
          onClick: xe
        }, "接続設定")
      ]),
      u.value.error ? (s(), o("p", He, a(u.value.error), 1)) : E("", !0),
      u.value.metrics_error ? (s(), o("p", Xe, a(u.value.metrics_error), 1)) : E("", !0),
      A.value ? (s(), o("p", Ke, a(A.value), 1)) : E("", !0),
      I.value ? (s(), o("p", Qe, a(I.value), 1)) : E("", !0),
      e("section", We, [
        e("div", Fe, [
          n[26] || (n[26] = e("span", null, "次のラン番号", -1)),
          e("span", Pe, a(u.value.run_number ?? "–"), 1),
          e("span", null, "最後に開始したラン: " + a(u.value.latest_run_number ?? "–"), 1)
        ]),
        e("div", null, [
          e("div", Je, [
            e("button", {
              type: "button",
              class: "primary",
              disabled: !k.value || m.value || z.value || ue.value,
              onClick: he
            }, "ラン開始", 8, Ze),
            e("button", {
              type: "button",
              class: "danger",
              disabled: !k.value || m.value || z.value || !ue.value,
              onClick: _e
            }, "ラン停止", 8, et),
            e("label", null, [
              n[27] || (n[27] = y("番号 ", -1)),
              v(e("input", {
                "onUpdate:modelValue": n[0] || (n[0] = (t) => R.value = t),
                type: "number",
                min: "0",
                step: "1",
                style: { width: "7rem" },
                placeholder: "次の番号"
              }, null, 512), [
                [x, R.value]
              ])
            ]),
            e("button", {
              type: "button",
              disabled: !k.value || m.value || R.value === "",
              onClick: ge
            }, "設定", 8, tt),
            e("button", {
              type: "button",
              disabled: !k.value || m.value,
              onClick: n[1] || (n[1] = (t) => g("increment_run_number", {}, (r) => `次のラン番号を ${r.run_number} にしました。`))
            }, "+1", 8, nt)
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: B(ke, ["prevent"])
          }, [
            e("span", null, "コメント: " + a(u.value.run_comment || "（なし）"), 1),
            v(e("input", {
              "onUpdate:modelValue": n[2] || (n[2] = (t) => G.value = t),
              size: "30",
              maxlength: "1000",
              placeholder: "ランコメント"
            }, null, 512), [
              [x, G.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !k.value || m.value
            }, "設定", 8, lt)
          ], 32),
          u.value.daq_error_status ? (s(), o("p", at, "エラー状態（run_info:daq_error_status）: " + a(u.value.daq_error_status), 1)) : E("", !0),
          e("p", st, "開始: pre-start → CONNECT → INIT TASK → RUN → post-start。停止: pre-stop → STOP" + a(u.value.stop_to_idle ? " → RESET TASK → RESET DEVICE" : "") + " → post-stop。各状態を最大 " + a(u.value.step_timeout) + " 秒待ちます。停止後に番号を 1 増やす: " + a(u.value.auto_increment ? "する" : "しない") + "（接続設定で変更）。", 1),
          $.value ? (s(), o("div", {
            key: 1,
            class: "nestdaq-job",
            "data-status": $.value.status,
            role: "status"
          }, [
            e("strong", null, a(pe[$.value.operation] ?? $.value.operation), 1),
            y(": " + a({ running: "実行中", succeeded: "完了", failed: "失敗", cancelled: "中止" }[$.value.status]) + " ", 1),
            $.value.status === "running" ? (s(), o("span", rt, " — " + a($.value.step), 1)) : E("", !0),
            $.value.message ? (s(), o("span", ut, " — " + a($.value.message), 1)) : E("", !0),
            e("small", null, " (" + a(te($.value.started_at)) + ")", 1),
            z.value ? (s(), o("button", {
              key: 2,
              type: "button",
              disabled: m.value,
              onClick: n[3] || (n[3] = (t) => g("cancel_job", {}, () => "待機を中止しました。"))
            }, "待機を中止", 8, dt)) : E("", !0)
          ], 8, ot)) : E("", !0)
        ])
      ]),
      e("section", it, [
        n[31] || (n[31] = e("h3", null, "サービスとプロセス", -1)),
        e("table", null, [
          n[29] || (n[29] = e("thead", null, [
            e("tr", null, [
              e("th", null, "サービス"),
              e("th", { class: "num" }, "数"),
              e("th", null, "状態"),
              e("th")
            ])
          ], -1)),
          e("tbody", null, [
            (s(!0), o(f, null, h(U.value, (t) => (s(), o("tr", {
              key: t.service
            }, [
              e("td", null, a(t.service), 1),
              e("td", vt, a(t.instances.length), 1),
              e("td", null, [
                (s(!0), o(f, null, h(t.counts, (r, i) => (s(), o("span", {
                  key: i,
                  class: "nestdaq-badge",
                  "data-state": i,
                  style: { "margin-right": ".25rem" }
                }, a(i) + " " + a(r), 9, mt))), 128))
              ]),
              e("td", null, [
                e("button", {
                  type: "button",
                  onClick: (r) => M.value = M.value === t.service ? "" : t.service
                }, a(M.value === t.service ? "閉じる" : "詳細"), 9, pt)
              ])
            ]))), 128)),
            U.value.length ? E("", !0) : (s(), o("tr", ct, [...n[28] || (n[28] = [
              e("td", { colspan: "4" }, "登録されているプロセスはありません。", -1)
            ])]))
          ])
        ]),
        M.value ? (s(), o("table", bt, [
          n[30] || (n[30] = e("thead", null, [
            e("tr", null, [
              e("th", null, "インスタンス"),
              e("th", null, "状態"),
              e("th", null, "ホスト"),
              e("th", { class: "num" }, "CPU %"),
              e("th", { class: "num" }, "RAM MiB"),
              e("th", { class: "num" }, "入力 msg/s"),
              e("th", { class: "num" }, "出力 msg/s"),
              e("th", { class: "num" }, "入力 MB/s"),
              e("th", { class: "num" }, "出力 MB/s"),
              e("th", null, "更新")
            ])
          ], -1)),
          e("tbody", null, [
            (s(!0), o(f, null, h(fe.value, (t) => (s(), o("tr", {
              key: t.instance
            }, [
              e("td", null, a(t.instance), 1),
              e("td", null, [
                e("span", {
                  class: "nestdaq-badge",
                  "data-state": t.state
                }, a(t.state), 9, ft)
              ]),
              e("td", null, a(t.host || "") + " " + a(t.ip ? `(${t.ip})` : ""), 1),
              e("td", ht, a(j(t.cpu)), 1),
              e("td", _t, a(j(t.ram)), 1),
              e("td", gt, a(j(t.msg_in, 0)), 1),
              e("td", yt, a(j(t.msg_out, 0)), 1),
              e("td", kt, a(j(t.mb_in, 3)), 1),
              e("td", qt, a(j(t.mb_out, 3)), 1),
              e("td", null, a(t.updated), 1)
            ]))), 128))
          ])
        ])) : E("", !0)
      ]),
      e("section", xt, [
        n[42] || (n[42] = e("h3", null, "トポロジー", -1)),
        e("div", $t, [
          (s(), o("svg", {
            width: K.value.width,
            height: K.value.height + 40,
            role: "img",
            "aria-label": "サービス間の接続"
          }, [
            n[32] || (n[32] = e("defs", null, [
              e("marker", {
                id: "nestdaq-arrow",
                viewBox: "0 0 10 10",
                refX: "10",
                refY: "5",
                markerWidth: "7",
                markerHeight: "7",
                orient: "auto-start-reverse"
              }, [
                e("path", {
                  d: "M0,0 L10,5 L0,10 z",
                  fill: "#566b7b"
                })
              ])
            ], -1)),
            (s(!0), o(f, null, h(K.value.paths, (t) => (s(), o("g", {
              key: t.key,
              class: "edge"
            }, [
              e("path", {
                d: t.d,
                "marker-end": "url(#nestdaq-arrow)"
              }, null, 8, Et),
              e("text", {
                x: t.lx,
                y: t.ly,
                "text-anchor": "middle"
              }, a(t.label), 9, Ct)
            ]))), 128)),
            (s(!0), o(f, null, h(K.value.nodes, (t) => (s(), o("g", {
              key: t.name,
              class: "node",
              "data-state": t.state,
              "data-selected": M.value === t.name,
              style: { cursor: "pointer" },
              onClick: (r) => M.value = t.name
            }, [
              e("rect", {
                x: t.x,
                y: t.y,
                width: t.W,
                height: t.H,
                rx: "8"
              }, null, 8, Rt),
              e("text", {
                x: t.x + 10,
                y: t.y + 21
              }, a(t.name), 9, Ut),
              e("text", {
                class: "sub",
                x: t.x + 10,
                y: t.y + 40
              }, a(t.count) + " プロセス · " + a(t.state === "NONE" ? "未起動" : t.state), 9, Dt)
            ], 8, Nt))), 128))
          ], 8, wt))
        ]),
        e("details", null, [
          e("summary", null, "接続情報を編集（エンドポイント " + a(D.value.endpoints.length) + "・リンク " + a(D.value.links.length) + "）", 1),
          n[41] || (n[41] = e("p", null, "変更は Redis の daq_service:topology に書き込まれ、各プロセスが次に CONNECT するときに使われます。", -1)),
          e("table", null, [
            n[33] || (n[33] = e("thead", null, [
              e("tr", null, [
                e("th", null, "サービス"),
                e("th", null, "チャネル"),
                e("th", null, "type"),
                e("th", null, "method"),
                e("th", null, "address"),
                e("th", null, "その他"),
                e("th")
              ])
            ], -1)),
            e("tbody", null, [
              (s(!0), o(f, null, h(D.value.endpoints, (t) => (s(), o("tr", {
                key: t.service + ":" + t.channel
              }, [
                e("td", null, a(t.service), 1),
                e("td", null, a(t.channel), 1),
                e("td", null, a(t.options.type), 1),
                e("td", null, a(t.options.method), 1),
                e("td", null, a(t.options.address), 1),
                e("td", null, a(Object.entries(t.options).filter(([r]) => !["type", "method", "address"].includes(r)).map(([r, i]) => `${r}=${i}`).join(" ")), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (r) => we(t)
                  }, "編集", 8, Vt),
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (r) => Ce(t)
                  }, "削除", 8, St)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: B(Ee, ["prevent"])
          }, [
            v(e("input", {
              "onUpdate:modelValue": n[4] || (n[4] = (t) => c.value.service = t),
              placeholder: "サービス",
              required: "",
              size: "10"
            }, null, 512), [
              [x, c.value.service]
            ]),
            v(e("input", {
              "onUpdate:modelValue": n[5] || (n[5] = (t) => c.value.channel = t),
              placeholder: "チャネル",
              required: "",
              size: "8"
            }, null, 512), [
              [x, c.value.channel]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[6] || (n[6] = (t) => c.value.type = t)
            }, [
              (s(), o(f, null, h(["push", "pull", "pub", "sub", "req", "rep", "dealer", "router", "pair"], (t) => e("option", { key: t }, a(t), 1)), 64))
            ], 512), [
              [S, c.value.type]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[7] || (n[7] = (t) => c.value.method = t)
            }, [...n[34] || (n[34] = [
              e("option", null, "bind", -1),
              e("option", null, "connect", -1)
            ])], 512), [
              [S, c.value.method]
            ]),
            v(e("input", {
              "onUpdate:modelValue": n[8] || (n[8] = (t) => c.value.address = t),
              placeholder: "address（任意）",
              size: "14"
            }, null, 512), [
              [x, c.value.address]
            ]),
            v(e("input", {
              "onUpdate:modelValue": n[9] || (n[9] = (t) => c.value.transport = t),
              placeholder: "transport（任意）",
              size: "8"
            }, null, 512), [
              [x, c.value.transport]
            ]),
            v(e("input", {
              "onUpdate:modelValue": n[10] || (n[10] = (t) => c.value.extra = t),
              placeholder: "その他 例: autoSubChannel=true",
              size: "24"
            }, null, 512), [
              [x, c.value.extra]
            ]),
            e("button", {
              type: "submit",
              disabled: !k.value || m.value
            }, "エンドポイントを保存", 8, Mt)
          ], 32),
          e("table", Ot, [
            n[35] || (n[35] = e("thead", null, [
              e("tr", null, [
                e("th", null, "接続元"),
                e("th", null, "接続先"),
                e("th")
              ])
            ], -1)),
            e("tbody", null, [
              (s(!0), o(f, null, h(D.value.links, (t) => (s(), o("tr", {
                key: `${t.from_service}:${t.from_channel},${t.to_service}:${t.to_channel}`
              }, [
                e("td", null, a(t.from_service) + ":" + a(t.from_channel), 1),
                e("td", null, a(t.to_service) + ":" + a(t.to_channel), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (r) => Re(t)
                  }, "削除", 8, jt)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: B(Ne, ["prevent"])
          }, [
            v(e("select", {
              "onUpdate:modelValue": n[11] || (n[11] = (t) => q.value.from_service = t),
              required: ""
            }, [
              n[36] || (n[36] = e("option", {
                value: "",
                disabled: ""
              }, "接続元サービス", -1)),
              (s(!0), o(f, null, h(ee.value, (t) => (s(), o("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [S, q.value.from_service]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[12] || (n[12] = (t) => q.value.from_channel = t),
              required: ""
            }, [
              n[37] || (n[37] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (s(!0), o(f, null, h(ve(q.value.from_service), (t) => (s(), o("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [S, q.value.from_channel]
            ]),
            n[40] || (n[40] = y(" → ", -1)),
            v(e("select", {
              "onUpdate:modelValue": n[13] || (n[13] = (t) => q.value.to_service = t),
              required: ""
            }, [
              n[38] || (n[38] = e("option", {
                value: "",
                disabled: ""
              }, "接続先サービス", -1)),
              (s(!0), o(f, null, h(ee.value, (t) => (s(), o("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [S, q.value.to_service]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[14] || (n[14] = (t) => q.value.to_channel = t),
              required: ""
            }, [
              n[39] || (n[39] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (s(!0), o(f, null, h(ve(q.value.to_service), (t) => (s(), o("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [S, q.value.to_channel]
            ]),
            e("button", {
              type: "submit",
              disabled: !k.value || m.value
            }, "リンクを追加", 8, It)
          ], 32)
        ])
      ]),
      e("section", Tt, [
        e("details", null, [
          n[43] || (n[43] = e("summary", null, "開始・停止の前後に実行するスクリプト", -1)),
          e("p", null, "設定は Redis の run_info:*_script に保存され、以前の metis_vue と共通です。実行ファイルは絶対パスで書き、引数を続けられます（シェルは通しません）。 実行できるのは " + a(u.value.allowed_dirs?.length ? u.value.allowed_dirs.join(", ") : "（未設定：このプラグインを担当するノードの /setup で「プログラムを実行できるディレクトリ」を設定してください）") + " の中のファイルだけです。 環境変数 METIS_HOOK、METIS_RUN_NUMBER、NESTDAQ_REGISTRY_URL を渡します。制限時間は " + a(u.value.hook_timeout) + " 秒です。pre-start が失敗すると開始を中止し、その他の失敗は報告して続けます。", 1),
          e("table", null, [
            e("tbody", null, [
              (s(), o(f, null, h(X, (t, r) => e("tr", { key: r }, [
                e("th", null, a(t), 1),
                e("td", zt, [
                  e("code", null, a(u.value.hooks?.[r] || "（なし）"), 1)
                ]),
                e("td", null, [
                  e("input", {
                    value: H.value[r] ?? u.value.hooks?.[r] ?? "",
                    size: "28",
                    placeholder: "/path/to/script.sh 引数",
                    onInput: (i) => H.value[r] = i.target.value
                  }, null, 40, Bt)
                ]),
                e("td", At, [
                  e("button", {
                    type: "button",
                    disabled: !k.value || m.value,
                    onClick: (i) => ie(r, H.value[r] ?? u.value.hooks?.[r] ?? "")
                  }, "設定", 8, Lt),
                  e("button", {
                    type: "button",
                    disabled: !k.value || m.value || !u.value.hooks?.[r],
                    onClick: (i) => ie(r, "")
                  }, "解除", 8, Yt),
                  e("button", {
                    type: "button",
                    disabled: !k.value || m.value || z.value || !u.value.hooks?.[r],
                    onClick: (i) => qe(r)
                  }, "今すぐ実行", 8, Gt)
                ])
              ])), 64))
            ])
          ])
        ])
      ]),
      e("section", Ht, [
        e("details", null, [
          n[45] || (n[45] = e("summary", null, "状態遷移コマンドを個別に送る", -1)),
          e("form", {
            class: "nestdaq-row",
            onSubmit: B(ye, ["prevent"])
          }, [
            v(e("select", {
              "onUpdate:modelValue": n[15] || (n[15] = (t) => L.value = t)
            }, [
              (s(!0), o(f, null, h(u.value.commands ?? [], (t) => (s(), o("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [S, L.value]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[16] || (n[16] = (t) => T.value = t)
            }, [
              n[44] || (n[44] = e("option", { value: "all" }, "all", -1)),
              (s(!0), o(f, null, h(U.value, (t) => (s(), o("option", {
                key: t.service
              }, a(t.service), 1))), 128))
            ], 512), [
              [S, T.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !k.value || m.value || z.value
            }, "送信", 8, Xt)
          ], 32),
          n[46] || (n[46] = e("p", null, "END はプロセスを終了させます。待機はしないので、結果は上の状態表で確認してください。", -1))
        ])
      ]),
      e("section", Kt, [
        n[47] || (n[47] = e("h3", null, "このプラグインが行った操作", -1)),
        e("div", Qt, [
          e("table", null, [
            e("tbody", null, [
              (s(!0), o(f, null, h(u.value.events ?? [], (t, r) => (s(), o("tr", {
                key: r,
                "data-outcome": t.outcome
              }, [
                e("td", null, a(te(t.at)), 1),
                e("td", null, a(t.action), 1),
                e("td", null, a(t.outcome), 1),
                e("td", null, a(t.detail), 1)
              ], 8, Wt))), 128))
            ])
          ])
        ]),
        n[48] || (n[48] = e("p", null, [
          y("誰が操作したかを含む全記録は、このページを開いたノードの "),
          e("a", {
            href: "/api/operation-log",
            target: "_blank"
          }, "操作ログ"),
          y(" にあります。")
        ], -1))
      ]),
      e("dialog", {
        ref_key: "settingsDialog",
        ref: Y,
        "aria-label": "NestDAQ 接続設定"
      }, [
        e("form", {
          onSubmit: B($e, ["prevent"])
        }, [
          e("label", null, [
            n[49] || (n[49] = y("daq_service の Redis", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[17] || (n[17] = (t) => p.value.registry_url = t),
              required: "",
              placeholder: "redis://127.0.0.1:6379/0"
            }, null, 512), [
              [x, p.value.registry_url]
            ])
          ]),
          e("label", null, [
            n[50] || (n[50] = y("メトリクスの Redis（空欄で読まない）", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[18] || (n[18] = (t) => p.value.metrics_url = t),
              placeholder: "redis://127.0.0.1:6379/1"
            }, null, 512), [
              [x, p.value.metrics_url]
            ])
          ]),
          e("label", null, [
            n[51] || (n[51] = y("区切り文字", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[19] || (n[19] = (t) => p.value.separator = t),
              maxlength: "3",
              size: "3"
            }, null, 512), [
              [x, p.value.separator]
            ])
          ]),
          e("label", null, [
            n[52] || (n[52] = y("各段階の待ち時間（秒）", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[20] || (n[20] = (t) => p.value.step_timeout = t),
              type: "number",
              min: "1",
              max: "3600"
            }, null, 512), [
              [x, p.value.step_timeout]
            ])
          ]),
          e("label", Ft, [
            v(e("input", {
              "onUpdate:modelValue": n[21] || (n[21] = (t) => p.value.auto_increment = t),
              type: "checkbox"
            }, null, 512), [
              [me, p.value.auto_increment]
            ]),
            n[53] || (n[53] = y(" 停止後にラン番号を 1 増やす", -1))
          ]),
          e("label", Pt, [
            v(e("input", {
              "onUpdate:modelValue": n[22] || (n[22] = (t) => p.value.stop_to_idle = t),
              type: "checkbox"
            }, null, 512), [
              [me, p.value.stop_to_idle]
            ]),
            n[54] || (n[54] = y(" 停止時に RESET TASK・RESET DEVICE まで進める（IDLE にする）", -1))
          ]),
          e("label", null, [
            n[55] || (n[55] = y("スクリプトの制限時間（秒）", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[23] || (n[23] = (t) => p.value.hook_timeout = t),
              type: "number",
              min: "1",
              max: "3600"
            }, null, 512), [
              [x, p.value.hook_timeout]
            ])
          ]),
          e("div", Jt, [
            e("button", {
              type: "submit",
              class: "primary",
              disabled: m.value
            }, "保存", 8, Zt),
            e("button", {
              type: "button",
              onClick: n[24] || (n[24] = (t) => Y.value.close())
            }, "閉じる")
          ])
        ], 32)
      ], 512)
    ]));
  }
};
function ln(J) {
  return ze({
    setup() {
      return () => Be(en, { client: J });
    }
  });
}
export {
  ln as mount
};
