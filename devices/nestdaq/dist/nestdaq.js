import { ref as p, computed as E, onMounted as Ge, onUnmounted as Ke, openBlock as u, createElementBlock as r, createBlock as Qe, resolveDynamicComponent as Xe, withCtx as Pe, createTextVNode as b, toDisplayString as a, unref as We, createElementVNode as e, createCommentVNode as x, withDirectives as v, vModelText as q, withModifiers as T, Fragment as h, renderList as _, vModelSelect as j, vModelCheckbox as ve, defineComponent as Je, h as Ze } from "vue";
const et = '.nestdaq{--surface:#f5f8fb;--raised:#e6edf3;--line:#b9c8d4;--text:#152532;--muted:#566b7b;--accent:#1d5f8c;--run:#1e7a46;--ready:#2a6fb0;--idle:#8a5a12;--error:#b3261e;--none:#7b8792;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:.6rem;padding:.8rem 1rem;display:grid;gap:1rem}.nestdaq h2,.nestdaq h3{margin:0}.nestdaq h3{font-size:1.05rem;margin-bottom:.4rem}.nestdaq section{background:#fff;border:1px solid var(--line);border-radius:.5rem;padding:.7rem .85rem}.nestdaq button{padding:.35rem .7rem;border-radius:.35rem;border:1px solid var(--line);background:var(--raised);color:var(--text);cursor:pointer}.nestdaq button:disabled{opacity:.5;cursor:default}.nestdaq button.primary{background:var(--run);border-color:var(--run);color:#fff}.nestdaq button.danger{background:var(--error);border-color:var(--error);color:#fff}.nestdaq input,.nestdaq select{padding:.3rem .4rem;border:1px solid var(--line);border-radius:.3rem;font:inherit}.nestdaq table{border-collapse:collapse;width:100%;font-size:.9rem}.nestdaq th,.nestdaq td{text-align:left;padding:.25rem .45rem;border-bottom:1px solid var(--raised);white-space:nowrap}.nestdaq td.num,.nestdaq th.num{text-align:right;font-variant-numeric:tabular-nums}.nestdaq-header{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;justify-content:space-between}.nestdaq-header p{margin:0;color:var(--muted);font-size:.9rem}.nestdaq-badge{display:inline-block;padding:.1rem .5rem;border-radius:1rem;font-size:.85rem;font-weight:600;color:#fff;background:var(--none)}.nestdaq-badge[data-state=RUNNING]{background:var(--run)}.nestdaq-badge[data-state=READY],.nestdaq-badge[data-state="DEVICE READY"]{background:var(--ready)}.nestdaq-badge[data-state=IDLE],.nestdaq-badge[data-state=MIXED]{background:var(--idle)}.nestdaq-badge[data-state=ERROR]{background:var(--error)}.nestdaq-run{display:grid;grid-template-columns:auto 1fr;gap:1rem 2rem;align-items:start}.nestdaq-run .numbers{display:grid;gap:.3rem}.nestdaq-run .big{font-size:2rem;font-weight:700;font-variant-numeric:tabular-nums}.nestdaq-run .controls{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center}.nestdaq-run .controls button{font-size:1.05rem;padding:.5rem 1.2rem}.nestdaq-job{margin:.5rem 0 0;padding:.4rem .6rem;border-radius:.35rem;background:var(--raised)}.nestdaq-job[data-status=failed]{background:#fbe3e1;color:var(--error)}.nestdaq-job[data-status=succeeded]{background:#e1f3e8}.nestdaq-message{margin:0;color:var(--accent)}.nestdaq-error{margin:0;color:var(--error)}.nestdaq-row{display:flex;flex-wrap:wrap;gap:.45rem;align-items:center;margin:.35rem 0}.nestdaq-graph{width:100%;overflow-x:auto}.nestdaq-graph svg{display:block}.nestdaq-graph .node rect{fill:#fff;stroke:var(--line);stroke-width:1.5}.nestdaq-graph .node[data-state=RUNNING] rect{stroke:var(--run);fill:#e8f5ed}.nestdaq-graph .node[data-state=READY] rect,.nestdaq-graph .node[data-state="DEVICE READY"] rect{stroke:var(--ready);fill:#e7f0fa}.nestdaq-graph .node[data-state=ERROR] rect{stroke:var(--error);fill:#fbe3e1}.nestdaq-graph .node[data-state=MIXED] rect,.nestdaq-graph .node[data-state=IDLE] rect{stroke:var(--idle);fill:#fbf1e1}.nestdaq-graph .node[data-selected=true] rect{stroke-width:3}.nestdaq-graph .node text{font-size:13px;fill:var(--text)}.nestdaq-graph .node text.sub{font-size:11px;fill:var(--muted)}.nestdaq-graph .edge path{fill:none;stroke:var(--muted);stroke-width:1.5}.nestdaq-graph .edge text{font-size:11px;fill:var(--muted)}.nestdaq details summary{cursor:pointer;font-weight:600}.nestdaq dialog{border:1px solid var(--line);border-radius:.6rem;padding:1rem;max-width:32rem}.nestdaq dialog label{display:grid;gap:.2rem;margin:.4rem 0}.nestdaq .events{max-height:14rem;overflow:auto;font-size:.85rem}.nestdaq .events td{white-space:normal}.nestdaq .events tr[data-outcome=failed] td,.nestdaq .events tr[data-outcome=cancelled] td{color:var(--error)}@media(max-width:700px){.nestdaq-run{grid-template-columns:1fr}}.nestdaq{box-sizing:border-box;max-width:100%;min-width:0}.nestdaq section{min-width:0;overflow-x:auto}.nestdaq-job strong{font-size:1rem}', tt = { class: "nestdaq" }, nt = { class: "nestdaq-header" }, lt = ["data-state"], at = {
  key: 0,
  class: "nestdaq-error"
}, st = {
  key: 1,
  class: "nestdaq-error"
}, ot = {
  key: 2,
  class: "nestdaq-message",
  role: "status"
}, ut = {
  key: 3,
  class: "nestdaq-error",
  role: "alert"
}, rt = {
  class: "nestdaq-run",
  "aria-label": "ラン制御"
}, dt = { class: "numbers" }, it = { class: "big" }, vt = { class: "controls" }, mt = ["disabled"], pt = ["disabled"], bt = ["disabled"], ct = ["disabled"], ft = ["disabled"], ht = ["data-enabled"], _t = ["placeholder"], gt = ["disabled"], yt = ["disabled"], kt = { class: "nestdaq-row" }, qt = ["disabled"], xt = ["disabled"], wt = {
  key: 0,
  class: "nestdaq-error"
}, $t = { class: "nestdaq-row" }, Ct = ["data-status"], Nt = { key: 0 }, Et = { key: 1 }, Rt = ["disabled"], St = { "aria-label": "プロセス" }, Ut = { class: "num" }, Dt = ["data-state"], Vt = ["onClick"], Mt = { key: 0 }, jt = {
  key: 0,
  style: { "margin-top": ".6rem" }
}, Ot = ["data-state"], zt = { class: "num" }, It = { class: "num" }, Tt = { class: "num" }, Bt = { class: "num" }, At = { class: "num" }, Lt = { class: "num" }, Ht = { "aria-label": "トポロジー" }, Yt = { class: "nestdaq-graph" }, Ft = ["width", "height"], Gt = ["d"], Kt = ["x", "y"], Qt = ["data-state", "data-selected", "onClick"], Xt = ["x", "y", "width", "height"], Pt = ["x", "y"], Wt = ["x", "y"], Jt = ["disabled", "onClick"], Zt = ["disabled", "onClick"], en = ["disabled"], tn = { style: { "margin-top": ".6rem" } }, nn = ["disabled", "onClick"], ln = ["disabled"], an = { "aria-label": "開始・停止の前後に実行するスクリプト" }, sn = { style: { "white-space": "normal" } }, on = ["value", "onInput"], un = { style: { "white-space": "normal" } }, rn = ["disabled", "onClick"], dn = ["disabled", "onClick"], vn = ["disabled", "onClick"], mn = { "aria-label": "開始・停止時のスケーラー記録" }, pn = { class: "nestdaq-row" }, bn = ["disabled"], cn = ["disabled"], fn = ["value"], hn = { class: "nestdaq-row" }, _n = ["disabled"], gn = { key: 1 }, yn = { style: { "white-space": "normal" } }, kn = { style: { "white-space": "normal" } }, qn = ["disabled", "onClick"], xn = {
  key: 2,
  style: { "max-height": "16rem", overflow: "auto", "font-size": ".8rem" }
}, wn = { "aria-label": "個別コマンド" }, $n = ["disabled"], Cn = { "aria-label": "操作の記録" }, Nn = { class: "events" }, En = ["data-outcome"], Rn = { style: { display: "flex", gap: ".4rem", "align-items": "center" } }, Sn = { style: { display: "flex", gap: ".4rem", "align-items": "center" } }, Un = { class: "nestdaq-row" }, Dn = ["disabled"], Vn = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(le) {
    const me = le, s = p({}), F = p(!1), m = p(!1), G = p(""), A = p(""), S = p(""), O = p(""), K = p("CONNECT"), L = p("all"), Q = p(null), f = p({}), g = p(fe()), $ = p({ from_service: "", from_channel: "", to_service: "", to_channel: "" }), X = p(""), P = p({}), H = { pre_start: "開始前 (pre-start)", post_start: "開始後 (post-start)", pre_stop: "停止前 (pre-stop)", post_stop: "停止後 (post-stop)" }, C = p(null), ae = p(""), ke = { start_run: "ラン開始", stop_run: "ラン停止", run_hook: "スクリプト実行", auto_run_change: "auto run（ラン切り替え）" }, Y = p(""), z = p(null), pe = p(Date.now() / 1e3);
    let be, ce;
    function fe() {
      return { service: "", channel: "", type: "push", method: "bind", address: "", transport: "", extra: "" };
    }
    const y = E(() => F.value && !!s.value.online), U = E(() => s.value.services ?? []), N = E(() => s.value.job), M = E(() => N.value?.status === "running"), se = E(() => U.value.some((l) => (l.counts?.RUNNING ?? 0) > 0)), D = E(() => s.value.topology ?? { endpoints: [], links: [] }), oe = E(() => {
      const l = new Set(U.value.map((t) => t.service));
      for (const t of D.value.endpoints) l.add(t.service);
      for (const t of D.value.links)
        l.add(t.from_service), l.add(t.to_service);
      return [...l].sort();
    }), qe = E(() => {
      const l = Number(s.value.run_start_unix_time);
      return se.value && l > 0 ? Math.max(0, Math.floor(pe.value - l)) : null;
    });
    function ue(l) {
      if (l == null) return "–";
      const t = Math.floor(l / 3600), n = Math.floor(l % 3600 / 60), o = l % 60;
      return [t && `${t}時間`, n && `${n}分`, (o || !(t || n)) && `${o}秒`].filter(Boolean).join("");
    }
    function he(l) {
      const t = { auto_run_enabled: l };
      Y.value !== "" && (t.auto_run_seconds = Math.round(Number(Y.value) * 60)), c("configure", t, (n) => n.auto_run_enabled ? `auto run を有効にしました（${ue(n.auto_run_seconds)}ごと）。` : "auto run を止めました。").then((n) => {
        n && (Y.value = "");
      });
    }
    function xe() {
      c(
        "configure",
        { hbf_devices: z.value.split(",").map((l) => l.trim()).filter(Boolean) },
        () => "heartbeat frame を切り替える機器を保存しました。"
      ).then((l) => {
        l && (z.value = null);
      });
    }
    const we = E(() => U.value.reduce((l, t) => l + t.instances.length, 0));
    function $e(l) {
      const t = U.value.find((o) => o.service === l);
      if (!t || !t.instances.length) return "NONE";
      const n = Object.keys(t.counts);
      return n.length === 1 ? n[0] : n.includes("ERROR") ? "ERROR" : "MIXED";
    }
    function _e(l, t) {
      return D.value.endpoints.find((n) => n.service === l && n.channel === t)?.options?.type;
    }
    const W = E(() => {
      const l = oe.value, t = D.value.links.map((d) => ["pull", "sub"].includes(_e(d.from_service, d.from_channel)) && ["push", "pub"].includes(_e(d.to_service, d.to_channel)) ? { from: d.to_service, to: d.from_service, label: `${d.to_channel} → ${d.from_channel}`, link: d } : { from: d.from_service, to: d.to_service, label: `${d.from_channel} → ${d.to_channel}`, link: d }), n = Object.fromEntries(l.map((d) => [d, 0]));
      for (let d = 0; d < l.length; d += 1) {
        let R = !1;
        for (const k of t)
          k.from !== k.to && n[k.to] < n[k.from] + 1 && n[k.from] + 1 < l.length && (n[k.to] = n[k.from] + 1, R = !0);
        if (!R) break;
      }
      const o = {};
      for (const d of l) (o[n[d]] ??= []).push(d);
      const i = 170, w = 54, I = 110, Z = 26, ee = {};
      let re = 0;
      for (const [d, R] of Object.entries(o))
        R.forEach((k, V) => {
          ee[k] = { x: 10 + d * (i + I), y: 10 + V * (w + Z) };
        }), re = Math.max(re, 10 + R.length * (w + Z));
      const He = 20 + (Math.max(0, ...Object.keys(o).map(Number)) + 1) * (i + I) - I, Ye = t.map((d, R) => {
        const k = ee[d.from], V = ee[d.to];
        if (!k || !V) return null;
        const te = k.x + i, de = k.y + w / 2, ne = V.x, ie = V.y + w / 2, Fe = ne <= te ? `M${k.x + i / 2},${k.y + w} C${k.x + i / 2},${k.y + w + 40} ${V.x + i / 2},${V.y + w + 40} ${V.x + i / 2},${V.y + w}` : `M${te},${de} C${te + I / 2},${de} ${ne - I / 2},${ie} ${ne},${ie}`;
        return { key: R, d: Fe, label: d.label, lx: (te + ne) / 2, ly: (de + ie) / 2 - 4 };
      }).filter(Boolean);
      return {
        nodes: l.map((d) => ({
          name: d,
          ...ee[d],
          W: i,
          H: w,
          state: $e(d),
          count: U.value.find((R) => R.service === d)?.instances.length ?? 0
        })),
        paths: Ye,
        width: Math.max(He, 200),
        height: Math.max(re, 80)
      };
    }), Ce = E(() => U.value.find((l) => l.service === O.value)?.instances ?? []);
    async function c(l, t = {}, n) {
      m.value = !0, G.value = "", A.value = "";
      try {
        const o = await me.client.request(l, t);
        return G.value = n ? n(o) : "受け付けました。", o;
      } catch (o) {
        return A.value = o.message, null;
      } finally {
        m.value = !1;
      }
    }
    function Ne() {
      const l = {};
      S.value !== "" && S.value !== null && (l.run_number = Number(S.value));
      const t = l.run_number ?? s.value.run_number ?? "（未設定）";
      confirm(`ラン ${t} を開始しますか？`) && (c("start_run", l, () => "ラン開始を受け付けました。進捗は下に表示します。"), S.value = "");
    }
    function Ee() {
      confirm(`ラン ${s.value.latest_run_number ?? ""} を停止しますか？`) && c("stop_run", {}, () => "ラン停止を受け付けました。");
    }
    function Re() {
      const l = Number(S.value);
      if (!Number.isInteger(l) || l < 0) {
        A.value = "ラン番号は 0 以上の整数です";
        return;
      }
      c("set_run_number", { run_number: l }, (t) => `次のラン番号を ${t.run_number} にしました。`), S.value = "";
    }
    function Se() {
      const l = L.value === "all" ? ["all"] : [L.value];
      confirm(`${K.value} を ${L.value} に送りますか？`) && c(
        "change_state",
        { command: K.value, services: l },
        (t) => `${t.command} を送りました（受信プロセス数 ${t.receivers}）。`
      );
    }
    function Ue() {
      c("set_run_comment", { comment: X.value }, () => "ランコメントを設定しました。").then((l) => {
        l && (X.value = "");
      });
    }
    function ge(l, t) {
      c("set_hook", { name: l, command: t }, (n) => n.command ? `${H[l]} を設定しました。` : `${H[l]} を解除しました。`).then((n) => {
        n && delete P.value[l];
      });
    }
    function De(l) {
      confirm(`${H[l]} のスクリプトを今すぐ実行しますか？`) && c("run_hook", { name: l }, () => "実行を受け付けました。結果は下の操作記録に出ます。");
    }
    function Ve() {
      C.value = {
        devices: (s.value.snapshot_devices ?? []).join(", "),
        dir: s.value.snapshot_dir ?? "",
        stages: [...s.value.snapshot_stages ?? []]
      };
    }
    async function Me() {
      const l = C.value;
      await c("configure", {
        snapshot_devices: l.devices.split(",").map((n) => n.trim()).filter(Boolean),
        snapshot_dir: l.dir.trim(),
        snapshot_stages: l.stages
      }, () => "スケーラー記録の設定を保存しました。") && (C.value = null);
    }
    async function je(l) {
      const t = { limit: 50 }, n = Number(l.run_number);
      l.run_number !== "" && l.run_number !== null && Number.isInteger(n) && (t.run_number = n);
      const i = (await c("list_snapshots", t, () => ""))?.snapshots.find((w) => w.id === l.id);
      ae.value = i ? JSON.stringify(i.content, null, 1) : "見つかりません";
    }
    function Oe() {
      f.value = {
        registry_url: s.value.registry_url ?? "",
        metrics_url: s.value.metrics_url ?? "",
        separator: s.value.separator ?? ":",
        step_timeout: s.value.step_timeout ?? 60,
        auto_increment: s.value.auto_increment ?? !0,
        hook_timeout: s.value.hook_timeout ?? 60,
        stop_to_idle: s.value.stop_to_idle ?? !0
      }, Q.value?.showModal();
    }
    async function ze() {
      await c(
        "configure",
        { ...f.value, step_timeout: Number(f.value.step_timeout), hook_timeout: Number(f.value.hook_timeout) },
        () => "接続設定を保存しました。"
      ) && Q.value?.close();
    }
    function Ie(l) {
      const { type: t = "", method: n = "", address: o = "", transport: i = "", ...w } = l.options;
      g.value = {
        service: l.service,
        channel: l.channel,
        type: t,
        method: n,
        address: o,
        transport: i,
        extra: Object.entries(w).map(([I, Z]) => `${I}=${Z}`).join(" ")
      };
    }
    function Te() {
      const l = g.value, t = { type: l.type, method: l.method };
      l.address.trim() && (t.address = l.address.trim()), l.transport.trim() && (t.transport = l.transport.trim());
      for (const n of l.extra.split(/\s+/).filter(Boolean)) {
        const [o, ...i] = n.split("=");
        t[o] = i.join("=");
      }
      c(
        "set_endpoint",
        { service: l.service.trim(), channel: l.channel.trim(), options: t },
        () => `エンドポイント ${l.service}:${l.channel} を保存しました。次の CONNECT から有効です。`
      ).then((n) => {
        n && (g.value = fe());
      });
    }
    function Be(l) {
      confirm(`エンドポイント ${l.service}:${l.channel} を削除しますか？`) && c("delete_endpoint", { service: l.service, channel: l.channel }, () => "削除しました。");
    }
    function Ae() {
      c("add_link", { ...$.value }, () => "リンクを追加しました。次の CONNECT から有効です。").then((l) => {
        l && ($.value = { from_service: "", from_channel: "", to_service: "", to_channel: "" });
      });
    }
    function Le(l) {
      confirm(`リンク ${l.from_service}:${l.from_channel} → ${l.to_service}:${l.to_channel} を削除しますか？`) && c("delete_link", { ...l }, () => "リンクを削除しました。");
    }
    function ye(l) {
      return D.value.endpoints.filter((t) => t.service === l).map((t) => t.channel);
    }
    function B(l, t = 1) {
      return typeof l == "number" ? l.toFixed(t) : "–";
    }
    function J(l) {
      if (!l) return "";
      const t = new Date(l);
      return Number.isNaN(t.getTime()) ? l : t.toLocaleString();
    }
    return Ge(() => {
      be = me.client.subscribe("nestdaq", (l) => {
        F.value = !!l.connected, "online" in l && (s.value = l);
      }), ce = setInterval(() => {
        pe.value = Date.now() / 1e3;
      }, 1e3);
    }), Ke(() => {
      be?.(), clearInterval(ce);
    }), (l, t) => (u(), r("article", tt, [
      (u(), Qe(Xe("style"), null, {
        default: Pe(() => [
          b(a(We(et)), 1)
        ]),
        _: 1
      })),
      e("header", nt, [
        e("div", null, [
          e("h2", null, [
            t[36] || (t[36] = b("NestDAQ ", -1)),
            e("span", {
              class: "nestdaq-badge",
              "data-state": y.value ? s.value.summary : "NONE"
            }, a(y.value ? s.value.summary : F.value ? "Redis 未接続" : "ノード未接続"), 9, lt)
          ]),
          e("p", null, a(s.value.registry_url || "接続先未設定") + " · プロセス " + a(we.value) + " 個 · 更新 " + a(J(s.value.polled_at)), 1)
        ]),
        e("button", {
          type: "button",
          onClick: Oe
        }, "接続設定")
      ]),
      s.value.error ? (u(), r("p", at, a(s.value.error), 1)) : x("", !0),
      s.value.metrics_error ? (u(), r("p", st, a(s.value.metrics_error), 1)) : x("", !0),
      G.value ? (u(), r("p", ot, a(G.value), 1)) : x("", !0),
      A.value ? (u(), r("p", ut, a(A.value), 1)) : x("", !0),
      e("section", rt, [
        e("div", dt, [
          t[37] || (t[37] = e("span", null, "次のラン番号", -1)),
          e("span", it, a(s.value.run_number ?? "–"), 1),
          e("span", null, "最後に開始したラン: " + a(s.value.latest_run_number ?? "–"), 1)
        ]),
        e("div", null, [
          e("div", vt, [
            e("button", {
              type: "button",
              class: "primary",
              disabled: !y.value || m.value || M.value || se.value,
              onClick: Ne
            }, "ラン開始", 8, mt),
            e("button", {
              type: "button",
              class: "danger",
              disabled: !y.value || m.value || M.value || !se.value,
              onClick: Ee
            }, "ラン停止", 8, pt),
            e("label", null, [
              t[38] || (t[38] = b("番号 ", -1)),
              v(e("input", {
                "onUpdate:modelValue": t[0] || (t[0] = (n) => S.value = n),
                type: "number",
                min: "0",
                step: "1",
                style: { width: "7rem" },
                placeholder: "次の番号"
              }, null, 512), [
                [q, S.value]
              ])
            ]),
            e("button", {
              type: "button",
              disabled: !y.value || m.value || S.value === "",
              onClick: Re
            }, "設定", 8, bt),
            e("button", {
              type: "button",
              disabled: !y.value || m.value,
              onClick: t[1] || (t[1] = (n) => c("increment_run_number", {}, (o) => `次のラン番号を ${o.run_number} にしました。`))
            }, "+1", 8, ct)
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: T(Ue, ["prevent"])
          }, [
            e("span", null, "コメント: " + a(s.value.run_comment || "（なし）"), 1),
            v(e("input", {
              "onUpdate:modelValue": t[2] || (t[2] = (n) => X.value = n),
              size: "30",
              maxlength: "1000",
              placeholder: "ランコメント"
            }, null, 512), [
              [q, X.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !y.value || m.value
            }, "設定", 8, ft)
          ], 32),
          e("div", {
            class: "nestdaq-row nestdaq-autorun",
            "data-enabled": s.value.auto_run_enabled
          }, [
            e("span", null, [
              t[39] || (t[39] = b("auto run: ", -1)),
              e("b", null, a(s.value.auto_run_enabled ? "有効" : "無効"), 1),
              b(" · " + a(ue(s.value.auto_run_seconds)) + "ごとに切り替え · 経過 " + a(ue(qe.value)), 1)
            ]),
            e("label", null, [
              t[40] || (t[40] = b("間隔（分） ", -1)),
              v(e("input", {
                "onUpdate:modelValue": t[3] || (t[3] = (n) => Y.value = n),
                type: "number",
                min: "1",
                max: "10080",
                step: "any",
                style: { width: "5rem" },
                placeholder: String((s.value.auto_run_seconds ?? 3600) / 60)
              }, null, 8, _t), [
                [q, Y.value]
              ])
            ]),
            e("button", {
              type: "button",
              disabled: !y.value || m.value || M.value,
              onClick: t[4] || (t[4] = (n) => he(!0))
            }, a(s.value.auto_run_enabled ? "間隔を変更" : "有効にする"), 9, gt),
            e("button", {
              type: "button",
              disabled: !y.value || m.value || M.value || !s.value.auto_run_enabled,
              onClick: t[5] || (t[5] = (n) => he(!1))
            }, "止める", 8, yt)
          ], 8, ht),
          e("div", kt, [
            e("span", null, "heartbeat frame を切り替える AMANEQ: " + a(s.value.hbf_devices?.length ? s.value.hbf_devices.join(", ") : "（なし）"), 1),
            z.value === null ? (u(), r("button", {
              key: 0,
              type: "button",
              disabled: !y.value || m.value || M.value,
              onClick: t[6] || (t[6] = (n) => z.value = (s.value.hbf_devices ?? []).join(", "))
            }, "変更", 8, qt)) : (u(), r("form", {
              key: 1,
              class: "nestdaq-row",
              onSubmit: T(xe, ["prevent"])
            }, [
              v(e("input", {
                "onUpdate:modelValue": t[7] || (t[7] = (n) => z.value = n),
                size: "30",
                placeholder: "RCNP:clockroot"
              }, null, 512), [
                [q, z.value]
              ]),
              e("button", {
                type: "submit",
                disabled: m.value
              }, "保存", 8, xt),
              e("button", {
                type: "button",
                onClick: t[8] || (t[8] = (n) => z.value = null)
              }, "取り消し")
            ], 32))
          ]),
          s.value.daq_error_status ? (u(), r("p", wt, "エラー状態（run_info:daq_error_status）: " + a(s.value.daq_error_status), 1)) : x("", !0),
          e("p", $t, "開始: pre-start → CONNECT → INIT TASK → RUN" + a(s.value.hbf_devices?.length ? " → HBF ON" : "") + " → post-start。停止: pre-stop" + a(s.value.hbf_devices?.length ? " → HBF OFF" : "") + " → STOP" + a(s.value.stop_to_idle ? " → RESET TASK → RESET DEVICE" : "") + " → post-stop。各状態を最大 " + a(s.value.step_timeout) + " 秒待ちます。停止後に番号を 1 増やす: " + a(s.value.auto_increment ? "する" : "しない") + "（接続設定で変更）。", 1),
          N.value ? (u(), r("div", {
            key: 1,
            class: "nestdaq-job",
            "data-status": N.value.status,
            role: "status"
          }, [
            e("strong", null, a(ke[N.value.operation] ?? N.value.operation), 1),
            b(": " + a({ running: "実行中", succeeded: "完了", failed: "失敗", cancelled: "中止" }[N.value.status]) + " ", 1),
            N.value.status === "running" ? (u(), r("span", Nt, " — " + a(N.value.step), 1)) : x("", !0),
            N.value.message ? (u(), r("span", Et, " — " + a(N.value.message), 1)) : x("", !0),
            e("small", null, " (" + a(J(N.value.started_at)) + ")", 1),
            M.value ? (u(), r("button", {
              key: 2,
              type: "button",
              disabled: m.value,
              onClick: t[9] || (t[9] = (n) => c("cancel_job", {}, () => "待機を中止しました。"))
            }, "待機を中止", 8, Rt)) : x("", !0)
          ], 8, Ct)) : x("", !0)
        ])
      ]),
      e("section", St, [
        t[44] || (t[44] = e("h3", null, "サービスとプロセス", -1)),
        e("table", null, [
          t[42] || (t[42] = e("thead", null, [
            e("tr", null, [
              e("th", null, "サービス"),
              e("th", { class: "num" }, "数"),
              e("th", null, "状態"),
              e("th")
            ])
          ], -1)),
          e("tbody", null, [
            (u(!0), r(h, null, _(U.value, (n) => (u(), r("tr", {
              key: n.service
            }, [
              e("td", null, a(n.service), 1),
              e("td", Ut, a(n.instances.length), 1),
              e("td", null, [
                (u(!0), r(h, null, _(n.counts, (o, i) => (u(), r("span", {
                  key: i,
                  class: "nestdaq-badge",
                  "data-state": i,
                  style: { "margin-right": ".25rem" }
                }, a(i) + " " + a(o), 9, Dt))), 128))
              ]),
              e("td", null, [
                e("button", {
                  type: "button",
                  onClick: (o) => O.value = O.value === n.service ? "" : n.service
                }, a(O.value === n.service ? "閉じる" : "詳細"), 9, Vt)
              ])
            ]))), 128)),
            U.value.length ? x("", !0) : (u(), r("tr", Mt, [...t[41] || (t[41] = [
              e("td", { colspan: "4" }, "登録されているプロセスはありません。", -1)
            ])]))
          ])
        ]),
        O.value ? (u(), r("table", jt, [
          t[43] || (t[43] = e("thead", null, [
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
            (u(!0), r(h, null, _(Ce.value, (n) => (u(), r("tr", {
              key: n.instance
            }, [
              e("td", null, a(n.instance), 1),
              e("td", null, [
                e("span", {
                  class: "nestdaq-badge",
                  "data-state": n.state
                }, a(n.state), 9, Ot)
              ]),
              e("td", null, a(n.host || "") + " " + a(n.ip ? `(${n.ip})` : ""), 1),
              e("td", zt, a(B(n.cpu)), 1),
              e("td", It, a(B(n.ram)), 1),
              e("td", Tt, a(B(n.msg_in, 0)), 1),
              e("td", Bt, a(B(n.msg_out, 0)), 1),
              e("td", At, a(B(n.mb_in, 3)), 1),
              e("td", Lt, a(B(n.mb_out, 3)), 1),
              e("td", null, a(n.updated), 1)
            ]))), 128))
          ])
        ])) : x("", !0)
      ]),
      e("section", Ht, [
        t[55] || (t[55] = e("h3", null, "トポロジー", -1)),
        e("div", Yt, [
          (u(), r("svg", {
            width: W.value.width,
            height: W.value.height + 40,
            role: "img",
            "aria-label": "サービス間の接続"
          }, [
            t[45] || (t[45] = e("defs", null, [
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
            (u(!0), r(h, null, _(W.value.paths, (n) => (u(), r("g", {
              key: n.key,
              class: "edge"
            }, [
              e("path", {
                d: n.d,
                "marker-end": "url(#nestdaq-arrow)"
              }, null, 8, Gt),
              e("text", {
                x: n.lx,
                y: n.ly,
                "text-anchor": "middle"
              }, a(n.label), 9, Kt)
            ]))), 128)),
            (u(!0), r(h, null, _(W.value.nodes, (n) => (u(), r("g", {
              key: n.name,
              class: "node",
              "data-state": n.state,
              "data-selected": O.value === n.name,
              style: { cursor: "pointer" },
              onClick: (o) => O.value = n.name
            }, [
              e("rect", {
                x: n.x,
                y: n.y,
                width: n.W,
                height: n.H,
                rx: "8"
              }, null, 8, Xt),
              e("text", {
                x: n.x + 10,
                y: n.y + 21
              }, a(n.name), 9, Pt),
              e("text", {
                class: "sub",
                x: n.x + 10,
                y: n.y + 40
              }, a(n.count) + " プロセス · " + a(n.state === "NONE" ? "未起動" : n.state), 9, Wt)
            ], 8, Qt))), 128))
          ], 8, Ft))
        ]),
        e("details", null, [
          e("summary", null, "接続情報を編集（エンドポイント " + a(D.value.endpoints.length) + "・リンク " + a(D.value.links.length) + "）", 1),
          t[54] || (t[54] = e("p", null, "変更は Redis の daq_service:topology に書き込まれ、各プロセスが次に CONNECT するときに使われます。", -1)),
          e("table", null, [
            t[46] || (t[46] = e("thead", null, [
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
              (u(!0), r(h, null, _(D.value.endpoints, (n) => (u(), r("tr", {
                key: n.service + ":" + n.channel
              }, [
                e("td", null, a(n.service), 1),
                e("td", null, a(n.channel), 1),
                e("td", null, a(n.options.type), 1),
                e("td", null, a(n.options.method), 1),
                e("td", null, a(n.options.address), 1),
                e("td", null, a(Object.entries(n.options).filter(([o]) => !["type", "method", "address"].includes(o)).map(([o, i]) => `${o}=${i}`).join(" ")), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (o) => Ie(n)
                  }, "編集", 8, Jt),
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (o) => Be(n)
                  }, "削除", 8, Zt)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: T(Te, ["prevent"])
          }, [
            v(e("input", {
              "onUpdate:modelValue": t[10] || (t[10] = (n) => g.value.service = n),
              placeholder: "サービス",
              required: "",
              size: "10"
            }, null, 512), [
              [q, g.value.service]
            ]),
            v(e("input", {
              "onUpdate:modelValue": t[11] || (t[11] = (n) => g.value.channel = n),
              placeholder: "チャネル",
              required: "",
              size: "8"
            }, null, 512), [
              [q, g.value.channel]
            ]),
            v(e("select", {
              "onUpdate:modelValue": t[12] || (t[12] = (n) => g.value.type = n)
            }, [
              (u(), r(h, null, _(["push", "pull", "pub", "sub", "req", "rep", "dealer", "router", "pair"], (n) => e("option", { key: n }, a(n), 1)), 64))
            ], 512), [
              [j, g.value.type]
            ]),
            v(e("select", {
              "onUpdate:modelValue": t[13] || (t[13] = (n) => g.value.method = n)
            }, [...t[47] || (t[47] = [
              e("option", null, "bind", -1),
              e("option", null, "connect", -1)
            ])], 512), [
              [j, g.value.method]
            ]),
            v(e("input", {
              "onUpdate:modelValue": t[14] || (t[14] = (n) => g.value.address = n),
              placeholder: "address（任意）",
              size: "14"
            }, null, 512), [
              [q, g.value.address]
            ]),
            v(e("input", {
              "onUpdate:modelValue": t[15] || (t[15] = (n) => g.value.transport = n),
              placeholder: "transport（任意）",
              size: "8"
            }, null, 512), [
              [q, g.value.transport]
            ]),
            v(e("input", {
              "onUpdate:modelValue": t[16] || (t[16] = (n) => g.value.extra = n),
              placeholder: "その他 例: autoSubChannel=true",
              size: "24"
            }, null, 512), [
              [q, g.value.extra]
            ]),
            e("button", {
              type: "submit",
              disabled: !y.value || m.value
            }, "エンドポイントを保存", 8, en)
          ], 32),
          e("table", tn, [
            t[48] || (t[48] = e("thead", null, [
              e("tr", null, [
                e("th", null, "接続元"),
                e("th", null, "接続先"),
                e("th")
              ])
            ], -1)),
            e("tbody", null, [
              (u(!0), r(h, null, _(D.value.links, (n) => (u(), r("tr", {
                key: `${n.from_service}:${n.from_channel},${n.to_service}:${n.to_channel}`
              }, [
                e("td", null, a(n.from_service) + ":" + a(n.from_channel), 1),
                e("td", null, a(n.to_service) + ":" + a(n.to_channel), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (o) => Le(n)
                  }, "削除", 8, nn)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: T(Ae, ["prevent"])
          }, [
            v(e("select", {
              "onUpdate:modelValue": t[17] || (t[17] = (n) => $.value.from_service = n),
              required: ""
            }, [
              t[49] || (t[49] = e("option", {
                value: "",
                disabled: ""
              }, "接続元サービス", -1)),
              (u(!0), r(h, null, _(oe.value, (n) => (u(), r("option", { key: n }, a(n), 1))), 128))
            ], 512), [
              [j, $.value.from_service]
            ]),
            v(e("select", {
              "onUpdate:modelValue": t[18] || (t[18] = (n) => $.value.from_channel = n),
              required: ""
            }, [
              t[50] || (t[50] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (u(!0), r(h, null, _(ye($.value.from_service), (n) => (u(), r("option", { key: n }, a(n), 1))), 128))
            ], 512), [
              [j, $.value.from_channel]
            ]),
            t[53] || (t[53] = b(" → ", -1)),
            v(e("select", {
              "onUpdate:modelValue": t[19] || (t[19] = (n) => $.value.to_service = n),
              required: ""
            }, [
              t[51] || (t[51] = e("option", {
                value: "",
                disabled: ""
              }, "接続先サービス", -1)),
              (u(!0), r(h, null, _(oe.value, (n) => (u(), r("option", { key: n }, a(n), 1))), 128))
            ], 512), [
              [j, $.value.to_service]
            ]),
            v(e("select", {
              "onUpdate:modelValue": t[20] || (t[20] = (n) => $.value.to_channel = n),
              required: ""
            }, [
              t[52] || (t[52] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (u(!0), r(h, null, _(ye($.value.to_service), (n) => (u(), r("option", { key: n }, a(n), 1))), 128))
            ], 512), [
              [j, $.value.to_channel]
            ]),
            e("button", {
              type: "submit",
              disabled: !y.value || m.value
            }, "リンクを追加", 8, ln)
          ], 32)
        ])
      ]),
      e("section", an, [
        e("details", null, [
          t[56] || (t[56] = e("summary", null, "開始・停止の前後に実行するスクリプト", -1)),
          e("p", null, "設定は Redis の run_info:*_script に保存され、以前の metis_vue と共通です。実行ファイルは絶対パスで書き、引数を続けられます（シェルは通しません）。 実行できるのは " + a(s.value.allowed_dirs?.length ? s.value.allowed_dirs.join(", ") : "（未設定：このプラグインを担当するノードの /setup で「プログラムを実行できるディレクトリ」を設定してください）") + " の中のファイルだけです。 環境変数 METIS_HOOK、METIS_RUN_NUMBER、NESTDAQ_REGISTRY_URL を渡します。制限時間は " + a(s.value.hook_timeout) + " 秒です。pre-start が失敗すると開始を中止し、その他の失敗は報告して続けます。", 1),
          e("table", null, [
            e("tbody", null, [
              (u(), r(h, null, _(H, (n, o) => e("tr", { key: o }, [
                e("th", null, a(n), 1),
                e("td", sn, [
                  e("code", null, a(s.value.hooks?.[o] || "（なし）"), 1)
                ]),
                e("td", null, [
                  e("input", {
                    value: P.value[o] ?? s.value.hooks?.[o] ?? "",
                    size: "28",
                    placeholder: "/path/to/script.sh 引数",
                    onInput: (i) => P.value[o] = i.target.value
                  }, null, 40, on)
                ]),
                e("td", un, [
                  e("button", {
                    type: "button",
                    disabled: !y.value || m.value,
                    onClick: (i) => ge(o, P.value[o] ?? s.value.hooks?.[o] ?? "")
                  }, "設定", 8, rn),
                  e("button", {
                    type: "button",
                    disabled: !y.value || m.value || !s.value.hooks?.[o],
                    onClick: (i) => ge(o, "")
                  }, "解除", 8, dn),
                  e("button", {
                    type: "button",
                    disabled: !y.value || m.value || M.value || !s.value.hooks?.[o],
                    onClick: (i) => De(o)
                  }, "今すぐ実行", 8, vn)
                ])
              ])), 64))
            ])
          ])
        ])
      ]),
      e("section", mn, [
        e("details", null, [
          e("summary", null, "開始・停止時のスケーラー記録（" + a(s.value.snapshot_devices?.length ? s.value.snapshot_devices.join(", ") : "未設定") + "）", 1),
          t[63] || (t[63] = e("p", null, "設定したデバイス（AMANEQ など）のスケーラーを、各段階で読み直して記録します。旧 metis_fastapi の /scaler/read/data と同じ形式で、ノードの記録に残し、保存先を指定すれば scaler.txt.run<番号>.<段階>.<日時> のファイルにも書きます。記録に失敗しても開始・停止は続けます。", -1)),
          e("p", null, "段階: " + a((s.value.snapshot_stages ?? []).join(", ") || "なし") + " · 保存先: " + a(s.value.snapshot_dir || "（ファイルは書かない）"), 1),
          e("div", pn, [
            e("button", {
              type: "button",
              disabled: !y.value || m.value,
              onClick: Ve
            }, "設定を変更", 8, bn),
            e("button", {
              type: "button",
              disabled: !F.value || m.value || !s.value.snapshot_devices?.length,
              onClick: t[21] || (t[21] = (n) => c("take_snapshot", {}, (o) => o.error || "記録しました。"))
            }, "今すぐ記録", 8, cn)
          ]),
          C.value ? (u(), r("form", {
            key: 0,
            onSubmit: T(Me, ["prevent"])
          }, [
            e("label", null, [
              t[57] || (t[57] = b("デバイス ID（カンマ区切り） ", -1)),
              v(e("input", {
                "onUpdate:modelValue": t[22] || (t[22] = (n) => C.value.devices = n),
                size: "40",
                placeholder: "Akeno:amaneq"
              }, null, 512), [
                [q, C.value.devices]
              ])
            ]),
            t[59] || (t[59] = e("br", null, null, -1)),
            e("label", null, [
              t[58] || (t[58] = b("ファイルの保存先 ", -1)),
              v(e("input", {
                "onUpdate:modelValue": t[23] || (t[23] = (n) => C.value.dir = n),
                size: "40",
                placeholder: "/home/polarize/data/scrdata"
              }, null, 512), [
                [q, C.value.dir]
              ])
            ]),
            t[60] || (t[60] = e("br", null, null, -1)),
            t[61] || (t[61] = e("span", null, "段階:", -1)),
            (u(), r(h, null, _(H, (n, o) => e("label", {
              key: o,
              style: { "margin-right": ".6rem" }
            }, [
              v(e("input", {
                "onUpdate:modelValue": t[24] || (t[24] = (i) => C.value.stages = i),
                type: "checkbox",
                value: o
              }, null, 8, fn), [
                [ve, C.value.stages]
              ]),
              b(" " + a(n), 1)
            ])), 64)),
            e("div", hn, [
              e("button", {
                type: "submit",
                disabled: m.value
              }, "保存", 8, _n),
              e("button", {
                type: "button",
                onClick: t[25] || (t[25] = (n) => C.value = null)
              }, "取り消し")
            ])
          ], 32)) : x("", !0),
          s.value.recent_snapshots?.length ? (u(), r("table", gn, [
            t[62] || (t[62] = e("thead", null, [
              e("tr", null, [
                e("th", null, "時刻"),
                e("th", null, "ラン"),
                e("th", null, "段階"),
                e("th", null, "結果"),
                e("th", null, "ファイル"),
                e("th")
              ])
            ], -1)),
            e("tbody", null, [
              (u(!0), r(h, null, _(s.value.recent_snapshots, (n) => (u(), r("tr", {
                key: n.id
              }, [
                e("td", null, a(J(n.at)), 1),
                e("td", null, a(n.run_number), 1),
                e("td", null, a(n.stage), 1),
                e("td", yn, a(n.status === 0 ? "OK" : n.message), 1),
                e("td", kn, [
                  e("code", null, a(n.file), 1)
                ]),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (o) => je(n)
                  }, "内容", 8, qn)
                ])
              ]))), 128))
            ])
          ])) : x("", !0),
          ae.value ? (u(), r("pre", xn, a(ae.value), 1)) : x("", !0)
        ])
      ]),
      e("section", wn, [
        e("details", null, [
          t[65] || (t[65] = e("summary", null, "状態遷移コマンドを個別に送る", -1)),
          e("form", {
            class: "nestdaq-row",
            onSubmit: T(Se, ["prevent"])
          }, [
            v(e("select", {
              "onUpdate:modelValue": t[26] || (t[26] = (n) => K.value = n)
            }, [
              (u(!0), r(h, null, _(s.value.commands ?? [], (n) => (u(), r("option", { key: n }, a(n), 1))), 128))
            ], 512), [
              [j, K.value]
            ]),
            v(e("select", {
              "onUpdate:modelValue": t[27] || (t[27] = (n) => L.value = n)
            }, [
              t[64] || (t[64] = e("option", { value: "all" }, "all", -1)),
              (u(!0), r(h, null, _(U.value, (n) => (u(), r("option", {
                key: n.service
              }, a(n.service), 1))), 128))
            ], 512), [
              [j, L.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !y.value || m.value || M.value
            }, "送信", 8, $n)
          ], 32),
          t[66] || (t[66] = e("p", null, "END はプロセスを終了させます。待機はしないので、結果は上の状態表で確認してください。", -1))
        ])
      ]),
      e("section", Cn, [
        t[67] || (t[67] = e("h3", null, "このプラグインが行った操作", -1)),
        e("div", Nn, [
          e("table", null, [
            e("tbody", null, [
              (u(!0), r(h, null, _(s.value.events ?? [], (n, o) => (u(), r("tr", {
                key: o,
                "data-outcome": n.outcome
              }, [
                e("td", null, a(J(n.at)), 1),
                e("td", null, a(n.action), 1),
                e("td", null, a(n.outcome), 1),
                e("td", null, a(n.detail), 1)
              ], 8, En))), 128))
            ])
          ])
        ]),
        t[68] || (t[68] = e("p", null, [
          b("誰が操作したかを含む全記録は、このページを開いたノードの "),
          e("a", {
            href: "/api/operation-log",
            target: "_blank"
          }, "操作ログ"),
          b(" にあります。")
        ], -1))
      ]),
      e("dialog", {
        ref_key: "settingsDialog",
        ref: Q,
        "aria-label": "NestDAQ 接続設定"
      }, [
        e("form", {
          onSubmit: T(ze, ["prevent"])
        }, [
          e("label", null, [
            t[69] || (t[69] = b("daq_service の Redis", -1)),
            v(e("input", {
              "onUpdate:modelValue": t[28] || (t[28] = (n) => f.value.registry_url = n),
              required: "",
              placeholder: "redis://127.0.0.1:6379/0"
            }, null, 512), [
              [q, f.value.registry_url]
            ])
          ]),
          e("label", null, [
            t[70] || (t[70] = b("メトリクスの Redis（空欄で読まない）", -1)),
            v(e("input", {
              "onUpdate:modelValue": t[29] || (t[29] = (n) => f.value.metrics_url = n),
              placeholder: "redis://127.0.0.1:6379/1"
            }, null, 512), [
              [q, f.value.metrics_url]
            ])
          ]),
          e("label", null, [
            t[71] || (t[71] = b("区切り文字", -1)),
            v(e("input", {
              "onUpdate:modelValue": t[30] || (t[30] = (n) => f.value.separator = n),
              maxlength: "3",
              size: "3"
            }, null, 512), [
              [q, f.value.separator]
            ])
          ]),
          e("label", null, [
            t[72] || (t[72] = b("各段階の待ち時間（秒）", -1)),
            v(e("input", {
              "onUpdate:modelValue": t[31] || (t[31] = (n) => f.value.step_timeout = n),
              type: "number",
              min: "1",
              max: "3600"
            }, null, 512), [
              [q, f.value.step_timeout]
            ])
          ]),
          e("label", Rn, [
            v(e("input", {
              "onUpdate:modelValue": t[32] || (t[32] = (n) => f.value.auto_increment = n),
              type: "checkbox"
            }, null, 512), [
              [ve, f.value.auto_increment]
            ]),
            t[73] || (t[73] = b(" 停止後にラン番号を 1 増やす", -1))
          ]),
          e("label", Sn, [
            v(e("input", {
              "onUpdate:modelValue": t[33] || (t[33] = (n) => f.value.stop_to_idle = n),
              type: "checkbox"
            }, null, 512), [
              [ve, f.value.stop_to_idle]
            ]),
            t[74] || (t[74] = b(" 停止時に RESET TASK・RESET DEVICE まで進める（IDLE にする）", -1))
          ]),
          e("label", null, [
            t[75] || (t[75] = b("スクリプトの制限時間（秒）", -1)),
            v(e("input", {
              "onUpdate:modelValue": t[34] || (t[34] = (n) => f.value.hook_timeout = n),
              type: "number",
              min: "1",
              max: "3600"
            }, null, 512), [
              [q, f.value.hook_timeout]
            ])
          ]),
          e("div", Un, [
            e("button", {
              type: "submit",
              class: "primary",
              disabled: m.value
            }, "保存", 8, Dn),
            e("button", {
              type: "button",
              onClick: t[35] || (t[35] = (n) => Q.value.close())
            }, "閉じる")
          ])
        ], 32)
      ], 512)
    ]));
  }
};
function On(le) {
  return Je({
    setup() {
      return () => Ze(Vn, { client: le });
    }
  });
}
export {
  On as mount
};
