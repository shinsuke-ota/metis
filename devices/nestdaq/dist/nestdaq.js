import { ref as g, computed as R, onMounted as Me, onUnmounted as Te, openBlock as o, createElementBlock as u, createBlock as Be, resolveDynamicComponent as Ae, withCtx as Le, createTextVNode as y, toDisplayString as s, unref as Ye, createElementVNode as e, createCommentVNode as q, withDirectives as v, vModelText as x, withModifiers as M, Fragment as c, renderList as b, vModelSelect as j, vModelCheckbox as re, defineComponent as Ge, h as He } from "vue";
const Ke = '.nestdaq{--surface:#f5f8fb;--raised:#e6edf3;--line:#b9c8d4;--text:#152532;--muted:#566b7b;--accent:#1d5f8c;--run:#1e7a46;--ready:#2a6fb0;--idle:#8a5a12;--error:#b3261e;--none:#7b8792;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:.6rem;padding:.8rem 1rem;display:grid;gap:1rem}.nestdaq h2,.nestdaq h3{margin:0}.nestdaq h3{font-size:1.05rem;margin-bottom:.4rem}.nestdaq section{background:#fff;border:1px solid var(--line);border-radius:.5rem;padding:.7rem .85rem}.nestdaq button{padding:.35rem .7rem;border-radius:.35rem;border:1px solid var(--line);background:var(--raised);color:var(--text);cursor:pointer}.nestdaq button:disabled{opacity:.5;cursor:default}.nestdaq button.primary{background:var(--run);border-color:var(--run);color:#fff}.nestdaq button.danger{background:var(--error);border-color:var(--error);color:#fff}.nestdaq input,.nestdaq select{padding:.3rem .4rem;border:1px solid var(--line);border-radius:.3rem;font:inherit}.nestdaq table{border-collapse:collapse;width:100%;font-size:.9rem}.nestdaq th,.nestdaq td{text-align:left;padding:.25rem .45rem;border-bottom:1px solid var(--raised);white-space:nowrap}.nestdaq td.num,.nestdaq th.num{text-align:right;font-variant-numeric:tabular-nums}.nestdaq-header{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;justify-content:space-between}.nestdaq-header p{margin:0;color:var(--muted);font-size:.9rem}.nestdaq-badge{display:inline-block;padding:.1rem .5rem;border-radius:1rem;font-size:.85rem;font-weight:600;color:#fff;background:var(--none)}.nestdaq-badge[data-state=RUNNING]{background:var(--run)}.nestdaq-badge[data-state=READY],.nestdaq-badge[data-state="DEVICE READY"]{background:var(--ready)}.nestdaq-badge[data-state=IDLE],.nestdaq-badge[data-state=MIXED]{background:var(--idle)}.nestdaq-badge[data-state=ERROR]{background:var(--error)}.nestdaq-run{display:grid;grid-template-columns:auto 1fr;gap:1rem 2rem;align-items:start}.nestdaq-run .numbers{display:grid;gap:.3rem}.nestdaq-run .big{font-size:2rem;font-weight:700;font-variant-numeric:tabular-nums}.nestdaq-run .controls{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center}.nestdaq-run .controls button{font-size:1.05rem;padding:.5rem 1.2rem}.nestdaq-job{margin:.5rem 0 0;padding:.4rem .6rem;border-radius:.35rem;background:var(--raised)}.nestdaq-job[data-status=failed]{background:#fbe3e1;color:var(--error)}.nestdaq-job[data-status=succeeded]{background:#e1f3e8}.nestdaq-message{margin:0;color:var(--accent)}.nestdaq-error{margin:0;color:var(--error)}.nestdaq-row{display:flex;flex-wrap:wrap;gap:.45rem;align-items:center;margin:.35rem 0}.nestdaq-graph{width:100%;overflow-x:auto}.nestdaq-graph svg{display:block}.nestdaq-graph .node rect{fill:#fff;stroke:var(--line);stroke-width:1.5}.nestdaq-graph .node[data-state=RUNNING] rect{stroke:var(--run);fill:#e8f5ed}.nestdaq-graph .node[data-state=READY] rect,.nestdaq-graph .node[data-state="DEVICE READY"] rect{stroke:var(--ready);fill:#e7f0fa}.nestdaq-graph .node[data-state=ERROR] rect{stroke:var(--error);fill:#fbe3e1}.nestdaq-graph .node[data-state=MIXED] rect,.nestdaq-graph .node[data-state=IDLE] rect{stroke:var(--idle);fill:#fbf1e1}.nestdaq-graph .node[data-selected=true] rect{stroke-width:3}.nestdaq-graph .node text{font-size:13px;fill:var(--text)}.nestdaq-graph .node text.sub{font-size:11px;fill:var(--muted)}.nestdaq-graph .edge path{fill:none;stroke:var(--muted);stroke-width:1.5}.nestdaq-graph .edge text{font-size:11px;fill:var(--muted)}.nestdaq details summary{cursor:pointer;font-weight:600}.nestdaq dialog{border:1px solid var(--line);border-radius:.6rem;padding:1rem;max-width:32rem}.nestdaq dialog label{display:grid;gap:.2rem;margin:.4rem 0}.nestdaq .events{max-height:14rem;overflow:auto;font-size:.85rem}.nestdaq .events td{white-space:normal}.nestdaq .events tr[data-outcome=failed] td,.nestdaq .events tr[data-outcome=cancelled] td{color:var(--error)}@media(max-width:700px){.nestdaq-run{grid-template-columns:1fr}}.nestdaq{box-sizing:border-box;max-width:100%;min-width:0}.nestdaq section{min-width:0;overflow-x:auto}.nestdaq-job strong{font-size:1rem}', Xe = { class: "nestdaq" }, Qe = { class: "nestdaq-header" }, We = ["data-state"], Fe = {
  key: 0,
  class: "nestdaq-error"
}, Pe = {
  key: 1,
  class: "nestdaq-error"
}, Je = {
  key: 2,
  class: "nestdaq-message",
  role: "status"
}, Ze = {
  key: 3,
  class: "nestdaq-error",
  role: "alert"
}, et = {
  class: "nestdaq-run",
  "aria-label": "ラン制御"
}, tt = { class: "numbers" }, nt = { class: "big" }, lt = { class: "controls" }, st = ["disabled"], at = ["disabled"], ot = ["disabled"], rt = ["disabled"], ut = ["disabled"], dt = {
  key: 0,
  class: "nestdaq-error"
}, it = { class: "nestdaq-row" }, vt = ["data-status"], mt = { key: 0 }, pt = { key: 1 }, ct = ["disabled"], bt = { "aria-label": "プロセス" }, ft = { class: "num" }, ht = ["data-state"], _t = ["onClick"], gt = { key: 0 }, yt = {
  key: 0,
  style: { "margin-top": ".6rem" }
}, kt = ["data-state"], qt = { class: "num" }, xt = { class: "num" }, wt = { class: "num" }, $t = { class: "num" }, Ct = { class: "num" }, Et = { class: "num" }, Nt = { "aria-label": "トポロジー" }, Rt = { class: "nestdaq-graph" }, Ut = ["width", "height"], St = ["d"], Vt = ["x", "y"], Dt = ["data-state", "data-selected", "onClick"], jt = ["x", "y", "width", "height"], zt = ["x", "y"], Ot = ["x", "y"], It = ["disabled", "onClick"], Mt = ["disabled", "onClick"], Tt = ["disabled"], Bt = { style: { "margin-top": ".6rem" } }, At = ["disabled", "onClick"], Lt = ["disabled"], Yt = { "aria-label": "開始・停止の前後に実行するスクリプト" }, Gt = { style: { "white-space": "normal" } }, Ht = ["value", "onInput"], Kt = { style: { "white-space": "normal" } }, Xt = ["disabled", "onClick"], Qt = ["disabled", "onClick"], Wt = ["disabled", "onClick"], Ft = { "aria-label": "開始・停止時のスケーラー記録" }, Pt = { class: "nestdaq-row" }, Jt = ["disabled"], Zt = ["disabled"], en = ["value"], tn = { class: "nestdaq-row" }, nn = ["disabled"], ln = { key: 1 }, sn = { style: { "white-space": "normal" } }, an = { style: { "white-space": "normal" } }, on = ["disabled", "onClick"], rn = {
  key: 2,
  style: { "max-height": "16rem", overflow: "auto", "font-size": ".8rem" }
}, un = { "aria-label": "個別コマンド" }, dn = ["disabled"], vn = { "aria-label": "操作の記録" }, mn = { class: "events" }, pn = ["data-outcome"], cn = { style: { display: "flex", gap: ".4rem", "align-items": "center" } }, bn = { style: { display: "flex", gap: ".4rem", "align-items": "center" } }, fn = { class: "nestdaq-row" }, hn = ["disabled"], _n = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(te) {
    const ue = te, a = g({}), Y = g(!1), m = g(!1), G = g(""), T = g(""), U = g(""), z = g(""), H = g("CONNECT"), B = g("all"), K = g(null), p = g({}), f = g(ie()), $ = g({ from_service: "", from_channel: "", to_service: "", to_channel: "" }), X = g(""), Q = g({}), A = { pre_start: "開始前 (pre-start)", post_start: "開始後 (post-start)", pre_stop: "停止前 (pre-stop)", post_stop: "停止後 (post-stop)" }, C = g(null), ne = g(""), be = { start_run: "ラン開始", stop_run: "ラン停止", run_hook: "スクリプト実行" };
    let de;
    function ie() {
      return { service: "", channel: "", type: "push", method: "bind", address: "", transport: "", extra: "" };
    }
    const k = R(() => Y.value && !!a.value.online), S = R(() => a.value.services ?? []), E = R(() => a.value.job), L = R(() => E.value?.status === "running"), ve = R(() => S.value.some((l) => (l.counts?.RUNNING ?? 0) > 0)), V = R(() => a.value.topology ?? { endpoints: [], links: [] }), le = R(() => {
      const l = new Set(S.value.map((n) => n.service));
      for (const n of V.value.endpoints) l.add(n.service);
      for (const n of V.value.links)
        l.add(n.from_service), l.add(n.to_service);
      return [...l].sort();
    }), fe = R(() => S.value.reduce((l, n) => l + n.instances.length, 0));
    function he(l) {
      const n = S.value.find((r) => r.service === l);
      if (!n || !n.instances.length) return "NONE";
      const t = Object.keys(n.counts);
      return t.length === 1 ? t[0] : t.includes("ERROR") ? "ERROR" : "MIXED";
    }
    function me(l, n) {
      return V.value.endpoints.find((t) => t.service === l && t.channel === n)?.options?.type;
    }
    const W = R(() => {
      const l = le.value, n = V.value.links.map((d) => ["pull", "sub"].includes(me(d.from_service, d.from_channel)) && ["push", "pub"].includes(me(d.to_service, d.to_channel)) ? { from: d.to_service, to: d.from_service, label: `${d.to_channel} → ${d.from_channel}`, link: d } : { from: d.from_service, to: d.to_service, label: `${d.from_channel} → ${d.to_channel}`, link: d }), t = Object.fromEntries(l.map((d) => [d, 0]));
      for (let d = 0; d < l.length; d += 1) {
        let N = !1;
        for (const _ of n)
          _.from !== _.to && t[_.to] < t[_.from] + 1 && t[_.from] + 1 < l.length && (t[_.to] = t[_.from] + 1, N = !0);
        if (!N) break;
      }
      const r = {};
      for (const d of l) (r[t[d]] ??= []).push(d);
      const i = 170, w = 54, O = 110, P = 26, J = {};
      let se = 0;
      for (const [d, N] of Object.entries(r))
        N.forEach((_, D) => {
          J[_] = { x: 10 + d * (i + O), y: 10 + D * (w + P) };
        }), se = Math.max(se, 10 + N.length * (w + P));
      const ze = 20 + (Math.max(0, ...Object.keys(r).map(Number)) + 1) * (i + O) - O, Oe = n.map((d, N) => {
        const _ = J[d.from], D = J[d.to];
        if (!_ || !D) return null;
        const Z = _.x + i, ae = _.y + w / 2, ee = D.x, oe = D.y + w / 2, Ie = ee <= Z ? `M${_.x + i / 2},${_.y + w} C${_.x + i / 2},${_.y + w + 40} ${D.x + i / 2},${D.y + w + 40} ${D.x + i / 2},${D.y + w}` : `M${Z},${ae} C${Z + O / 2},${ae} ${ee - O / 2},${oe} ${ee},${oe}`;
        return { key: N, d: Ie, label: d.label, lx: (Z + ee) / 2, ly: (ae + oe) / 2 - 4 };
      }).filter(Boolean);
      return {
        nodes: l.map((d) => ({
          name: d,
          ...J[d],
          W: i,
          H: w,
          state: he(d),
          count: S.value.find((N) => N.service === d)?.instances.length ?? 0
        })),
        paths: Oe,
        width: Math.max(ze, 200),
        height: Math.max(se, 80)
      };
    }), _e = R(() => S.value.find((l) => l.service === z.value)?.instances ?? []);
    async function h(l, n = {}, t) {
      m.value = !0, G.value = "", T.value = "";
      try {
        const r = await ue.client.request(l, n);
        return G.value = t ? t(r) : "受け付けました。", r;
      } catch (r) {
        return T.value = r.message, null;
      } finally {
        m.value = !1;
      }
    }
    function ge() {
      const l = {};
      U.value !== "" && U.value !== null && (l.run_number = Number(U.value));
      const n = l.run_number ?? a.value.run_number ?? "（未設定）";
      confirm(`ラン ${n} を開始しますか？`) && (h("start_run", l, () => "ラン開始を受け付けました。進捗は下に表示します。"), U.value = "");
    }
    function ye() {
      confirm(`ラン ${a.value.latest_run_number ?? ""} を停止しますか？`) && h("stop_run", {}, () => "ラン停止を受け付けました。");
    }
    function ke() {
      const l = Number(U.value);
      if (!Number.isInteger(l) || l < 0) {
        T.value = "ラン番号は 0 以上の整数です";
        return;
      }
      h("set_run_number", { run_number: l }, (n) => `次のラン番号を ${n.run_number} にしました。`), U.value = "";
    }
    function qe() {
      const l = B.value === "all" ? ["all"] : [B.value];
      confirm(`${H.value} を ${B.value} に送りますか？`) && h(
        "change_state",
        { command: H.value, services: l },
        (n) => `${n.command} を送りました（受信プロセス数 ${n.receivers}）。`
      );
    }
    function xe() {
      h("set_run_comment", { comment: X.value }, () => "ランコメントを設定しました。").then((l) => {
        l && (X.value = "");
      });
    }
    function pe(l, n) {
      h("set_hook", { name: l, command: n }, (t) => t.command ? `${A[l]} を設定しました。` : `${A[l]} を解除しました。`).then((t) => {
        t && delete Q.value[l];
      });
    }
    function we(l) {
      confirm(`${A[l]} のスクリプトを今すぐ実行しますか？`) && h("run_hook", { name: l }, () => "実行を受け付けました。結果は下の操作記録に出ます。");
    }
    function $e() {
      C.value = {
        devices: (a.value.snapshot_devices ?? []).join(", "),
        dir: a.value.snapshot_dir ?? "",
        stages: [...a.value.snapshot_stages ?? []]
      };
    }
    async function Ce() {
      const l = C.value;
      await h("configure", {
        snapshot_devices: l.devices.split(",").map((t) => t.trim()).filter(Boolean),
        snapshot_dir: l.dir.trim(),
        snapshot_stages: l.stages
      }, () => "スケーラー記録の設定を保存しました。") && (C.value = null);
    }
    async function Ee(l) {
      const n = { limit: 50 }, t = Number(l.run_number);
      l.run_number !== "" && l.run_number !== null && Number.isInteger(t) && (n.run_number = t);
      const i = (await h("list_snapshots", n, () => ""))?.snapshots.find((w) => w.id === l.id);
      ne.value = i ? JSON.stringify(i.content, null, 1) : "見つかりません";
    }
    function Ne() {
      p.value = {
        registry_url: a.value.registry_url ?? "",
        metrics_url: a.value.metrics_url ?? "",
        separator: a.value.separator ?? ":",
        step_timeout: a.value.step_timeout ?? 60,
        auto_increment: a.value.auto_increment ?? !0,
        hook_timeout: a.value.hook_timeout ?? 60,
        stop_to_idle: a.value.stop_to_idle ?? !0
      }, K.value?.showModal();
    }
    async function Re() {
      await h(
        "configure",
        { ...p.value, step_timeout: Number(p.value.step_timeout), hook_timeout: Number(p.value.hook_timeout) },
        () => "接続設定を保存しました。"
      ) && K.value?.close();
    }
    function Ue(l) {
      const { type: n = "", method: t = "", address: r = "", transport: i = "", ...w } = l.options;
      f.value = {
        service: l.service,
        channel: l.channel,
        type: n,
        method: t,
        address: r,
        transport: i,
        extra: Object.entries(w).map(([O, P]) => `${O}=${P}`).join(" ")
      };
    }
    function Se() {
      const l = f.value, n = { type: l.type, method: l.method };
      l.address.trim() && (n.address = l.address.trim()), l.transport.trim() && (n.transport = l.transport.trim());
      for (const t of l.extra.split(/\s+/).filter(Boolean)) {
        const [r, ...i] = t.split("=");
        n[r] = i.join("=");
      }
      h(
        "set_endpoint",
        { service: l.service.trim(), channel: l.channel.trim(), options: n },
        () => `エンドポイント ${l.service}:${l.channel} を保存しました。次の CONNECT から有効です。`
      ).then((t) => {
        t && (f.value = ie());
      });
    }
    function Ve(l) {
      confirm(`エンドポイント ${l.service}:${l.channel} を削除しますか？`) && h("delete_endpoint", { service: l.service, channel: l.channel }, () => "削除しました。");
    }
    function De() {
      h("add_link", { ...$.value }, () => "リンクを追加しました。次の CONNECT から有効です。").then((l) => {
        l && ($.value = { from_service: "", from_channel: "", to_service: "", to_channel: "" });
      });
    }
    function je(l) {
      confirm(`リンク ${l.from_service}:${l.from_channel} → ${l.to_service}:${l.to_channel} を削除しますか？`) && h("delete_link", { ...l }, () => "リンクを削除しました。");
    }
    function ce(l) {
      return V.value.endpoints.filter((n) => n.service === l).map((n) => n.channel);
    }
    function I(l, n = 1) {
      return typeof l == "number" ? l.toFixed(n) : "–";
    }
    function F(l) {
      if (!l) return "";
      const n = new Date(l);
      return Number.isNaN(n.getTime()) ? l : n.toLocaleString();
    }
    return Me(() => {
      de = ue.client.subscribe("nestdaq", (l) => {
        Y.value = !!l.connected, "online" in l && (a.value = l);
      });
    }), Te(() => de?.()), (l, n) => (o(), u("article", Xe, [
      (o(), Be(Ae("style"), null, {
        default: Le(() => [
          y(s(Ye(Ke)), 1)
        ]),
        _: 1
      })),
      e("header", Qe, [
        e("div", null, [
          e("h2", null, [
            n[30] || (n[30] = y("NestDAQ ", -1)),
            e("span", {
              class: "nestdaq-badge",
              "data-state": k.value ? a.value.summary : "NONE"
            }, s(k.value ? a.value.summary : Y.value ? "Redis 未接続" : "ノード未接続"), 9, We)
          ]),
          e("p", null, s(a.value.registry_url || "接続先未設定") + " · プロセス " + s(fe.value) + " 個 · 更新 " + s(F(a.value.polled_at)), 1)
        ]),
        e("button", {
          type: "button",
          onClick: Ne
        }, "接続設定")
      ]),
      a.value.error ? (o(), u("p", Fe, s(a.value.error), 1)) : q("", !0),
      a.value.metrics_error ? (o(), u("p", Pe, s(a.value.metrics_error), 1)) : q("", !0),
      G.value ? (o(), u("p", Je, s(G.value), 1)) : q("", !0),
      T.value ? (o(), u("p", Ze, s(T.value), 1)) : q("", !0),
      e("section", et, [
        e("div", tt, [
          n[31] || (n[31] = e("span", null, "次のラン番号", -1)),
          e("span", nt, s(a.value.run_number ?? "–"), 1),
          e("span", null, "最後に開始したラン: " + s(a.value.latest_run_number ?? "–"), 1)
        ]),
        e("div", null, [
          e("div", lt, [
            e("button", {
              type: "button",
              class: "primary",
              disabled: !k.value || m.value || L.value || ve.value,
              onClick: ge
            }, "ラン開始", 8, st),
            e("button", {
              type: "button",
              class: "danger",
              disabled: !k.value || m.value || L.value || !ve.value,
              onClick: ye
            }, "ラン停止", 8, at),
            e("label", null, [
              n[32] || (n[32] = y("番号 ", -1)),
              v(e("input", {
                "onUpdate:modelValue": n[0] || (n[0] = (t) => U.value = t),
                type: "number",
                min: "0",
                step: "1",
                style: { width: "7rem" },
                placeholder: "次の番号"
              }, null, 512), [
                [x, U.value]
              ])
            ]),
            e("button", {
              type: "button",
              disabled: !k.value || m.value || U.value === "",
              onClick: ke
            }, "設定", 8, ot),
            e("button", {
              type: "button",
              disabled: !k.value || m.value,
              onClick: n[1] || (n[1] = (t) => h("increment_run_number", {}, (r) => `次のラン番号を ${r.run_number} にしました。`))
            }, "+1", 8, rt)
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: M(xe, ["prevent"])
          }, [
            e("span", null, "コメント: " + s(a.value.run_comment || "（なし）"), 1),
            v(e("input", {
              "onUpdate:modelValue": n[2] || (n[2] = (t) => X.value = t),
              size: "30",
              maxlength: "1000",
              placeholder: "ランコメント"
            }, null, 512), [
              [x, X.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !k.value || m.value
            }, "設定", 8, ut)
          ], 32),
          a.value.daq_error_status ? (o(), u("p", dt, "エラー状態（run_info:daq_error_status）: " + s(a.value.daq_error_status), 1)) : q("", !0),
          e("p", it, "開始: pre-start → CONNECT → INIT TASK → RUN → post-start。停止: pre-stop → STOP" + s(a.value.stop_to_idle ? " → RESET TASK → RESET DEVICE" : "") + " → post-stop。各状態を最大 " + s(a.value.step_timeout) + " 秒待ちます。停止後に番号を 1 増やす: " + s(a.value.auto_increment ? "する" : "しない") + "（接続設定で変更）。", 1),
          E.value ? (o(), u("div", {
            key: 1,
            class: "nestdaq-job",
            "data-status": E.value.status,
            role: "status"
          }, [
            e("strong", null, s(be[E.value.operation] ?? E.value.operation), 1),
            y(": " + s({ running: "実行中", succeeded: "完了", failed: "失敗", cancelled: "中止" }[E.value.status]) + " ", 1),
            E.value.status === "running" ? (o(), u("span", mt, " — " + s(E.value.step), 1)) : q("", !0),
            E.value.message ? (o(), u("span", pt, " — " + s(E.value.message), 1)) : q("", !0),
            e("small", null, " (" + s(F(E.value.started_at)) + ")", 1),
            L.value ? (o(), u("button", {
              key: 2,
              type: "button",
              disabled: m.value,
              onClick: n[3] || (n[3] = (t) => h("cancel_job", {}, () => "待機を中止しました。"))
            }, "待機を中止", 8, ct)) : q("", !0)
          ], 8, vt)) : q("", !0)
        ])
      ]),
      e("section", bt, [
        n[36] || (n[36] = e("h3", null, "サービスとプロセス", -1)),
        e("table", null, [
          n[34] || (n[34] = e("thead", null, [
            e("tr", null, [
              e("th", null, "サービス"),
              e("th", { class: "num" }, "数"),
              e("th", null, "状態"),
              e("th")
            ])
          ], -1)),
          e("tbody", null, [
            (o(!0), u(c, null, b(S.value, (t) => (o(), u("tr", {
              key: t.service
            }, [
              e("td", null, s(t.service), 1),
              e("td", ft, s(t.instances.length), 1),
              e("td", null, [
                (o(!0), u(c, null, b(t.counts, (r, i) => (o(), u("span", {
                  key: i,
                  class: "nestdaq-badge",
                  "data-state": i,
                  style: { "margin-right": ".25rem" }
                }, s(i) + " " + s(r), 9, ht))), 128))
              ]),
              e("td", null, [
                e("button", {
                  type: "button",
                  onClick: (r) => z.value = z.value === t.service ? "" : t.service
                }, s(z.value === t.service ? "閉じる" : "詳細"), 9, _t)
              ])
            ]))), 128)),
            S.value.length ? q("", !0) : (o(), u("tr", gt, [...n[33] || (n[33] = [
              e("td", { colspan: "4" }, "登録されているプロセスはありません。", -1)
            ])]))
          ])
        ]),
        z.value ? (o(), u("table", yt, [
          n[35] || (n[35] = e("thead", null, [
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
            (o(!0), u(c, null, b(_e.value, (t) => (o(), u("tr", {
              key: t.instance
            }, [
              e("td", null, s(t.instance), 1),
              e("td", null, [
                e("span", {
                  class: "nestdaq-badge",
                  "data-state": t.state
                }, s(t.state), 9, kt)
              ]),
              e("td", null, s(t.host || "") + " " + s(t.ip ? `(${t.ip})` : ""), 1),
              e("td", qt, s(I(t.cpu)), 1),
              e("td", xt, s(I(t.ram)), 1),
              e("td", wt, s(I(t.msg_in, 0)), 1),
              e("td", $t, s(I(t.msg_out, 0)), 1),
              e("td", Ct, s(I(t.mb_in, 3)), 1),
              e("td", Et, s(I(t.mb_out, 3)), 1),
              e("td", null, s(t.updated), 1)
            ]))), 128))
          ])
        ])) : q("", !0)
      ]),
      e("section", Nt, [
        n[47] || (n[47] = e("h3", null, "トポロジー", -1)),
        e("div", Rt, [
          (o(), u("svg", {
            width: W.value.width,
            height: W.value.height + 40,
            role: "img",
            "aria-label": "サービス間の接続"
          }, [
            n[37] || (n[37] = e("defs", null, [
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
            (o(!0), u(c, null, b(W.value.paths, (t) => (o(), u("g", {
              key: t.key,
              class: "edge"
            }, [
              e("path", {
                d: t.d,
                "marker-end": "url(#nestdaq-arrow)"
              }, null, 8, St),
              e("text", {
                x: t.lx,
                y: t.ly,
                "text-anchor": "middle"
              }, s(t.label), 9, Vt)
            ]))), 128)),
            (o(!0), u(c, null, b(W.value.nodes, (t) => (o(), u("g", {
              key: t.name,
              class: "node",
              "data-state": t.state,
              "data-selected": z.value === t.name,
              style: { cursor: "pointer" },
              onClick: (r) => z.value = t.name
            }, [
              e("rect", {
                x: t.x,
                y: t.y,
                width: t.W,
                height: t.H,
                rx: "8"
              }, null, 8, jt),
              e("text", {
                x: t.x + 10,
                y: t.y + 21
              }, s(t.name), 9, zt),
              e("text", {
                class: "sub",
                x: t.x + 10,
                y: t.y + 40
              }, s(t.count) + " プロセス · " + s(t.state === "NONE" ? "未起動" : t.state), 9, Ot)
            ], 8, Dt))), 128))
          ], 8, Ut))
        ]),
        e("details", null, [
          e("summary", null, "接続情報を編集（エンドポイント " + s(V.value.endpoints.length) + "・リンク " + s(V.value.links.length) + "）", 1),
          n[46] || (n[46] = e("p", null, "変更は Redis の daq_service:topology に書き込まれ、各プロセスが次に CONNECT するときに使われます。", -1)),
          e("table", null, [
            n[38] || (n[38] = e("thead", null, [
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
              (o(!0), u(c, null, b(V.value.endpoints, (t) => (o(), u("tr", {
                key: t.service + ":" + t.channel
              }, [
                e("td", null, s(t.service), 1),
                e("td", null, s(t.channel), 1),
                e("td", null, s(t.options.type), 1),
                e("td", null, s(t.options.method), 1),
                e("td", null, s(t.options.address), 1),
                e("td", null, s(Object.entries(t.options).filter(([r]) => !["type", "method", "address"].includes(r)).map(([r, i]) => `${r}=${i}`).join(" ")), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (r) => Ue(t)
                  }, "編集", 8, It),
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (r) => Ve(t)
                  }, "削除", 8, Mt)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: M(Se, ["prevent"])
          }, [
            v(e("input", {
              "onUpdate:modelValue": n[4] || (n[4] = (t) => f.value.service = t),
              placeholder: "サービス",
              required: "",
              size: "10"
            }, null, 512), [
              [x, f.value.service]
            ]),
            v(e("input", {
              "onUpdate:modelValue": n[5] || (n[5] = (t) => f.value.channel = t),
              placeholder: "チャネル",
              required: "",
              size: "8"
            }, null, 512), [
              [x, f.value.channel]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[6] || (n[6] = (t) => f.value.type = t)
            }, [
              (o(), u(c, null, b(["push", "pull", "pub", "sub", "req", "rep", "dealer", "router", "pair"], (t) => e("option", { key: t }, s(t), 1)), 64))
            ], 512), [
              [j, f.value.type]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[7] || (n[7] = (t) => f.value.method = t)
            }, [...n[39] || (n[39] = [
              e("option", null, "bind", -1),
              e("option", null, "connect", -1)
            ])], 512), [
              [j, f.value.method]
            ]),
            v(e("input", {
              "onUpdate:modelValue": n[8] || (n[8] = (t) => f.value.address = t),
              placeholder: "address（任意）",
              size: "14"
            }, null, 512), [
              [x, f.value.address]
            ]),
            v(e("input", {
              "onUpdate:modelValue": n[9] || (n[9] = (t) => f.value.transport = t),
              placeholder: "transport（任意）",
              size: "8"
            }, null, 512), [
              [x, f.value.transport]
            ]),
            v(e("input", {
              "onUpdate:modelValue": n[10] || (n[10] = (t) => f.value.extra = t),
              placeholder: "その他 例: autoSubChannel=true",
              size: "24"
            }, null, 512), [
              [x, f.value.extra]
            ]),
            e("button", {
              type: "submit",
              disabled: !k.value || m.value
            }, "エンドポイントを保存", 8, Tt)
          ], 32),
          e("table", Bt, [
            n[40] || (n[40] = e("thead", null, [
              e("tr", null, [
                e("th", null, "接続元"),
                e("th", null, "接続先"),
                e("th")
              ])
            ], -1)),
            e("tbody", null, [
              (o(!0), u(c, null, b(V.value.links, (t) => (o(), u("tr", {
                key: `${t.from_service}:${t.from_channel},${t.to_service}:${t.to_channel}`
              }, [
                e("td", null, s(t.from_service) + ":" + s(t.from_channel), 1),
                e("td", null, s(t.to_service) + ":" + s(t.to_channel), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (r) => je(t)
                  }, "削除", 8, At)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: M(De, ["prevent"])
          }, [
            v(e("select", {
              "onUpdate:modelValue": n[11] || (n[11] = (t) => $.value.from_service = t),
              required: ""
            }, [
              n[41] || (n[41] = e("option", {
                value: "",
                disabled: ""
              }, "接続元サービス", -1)),
              (o(!0), u(c, null, b(le.value, (t) => (o(), u("option", { key: t }, s(t), 1))), 128))
            ], 512), [
              [j, $.value.from_service]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[12] || (n[12] = (t) => $.value.from_channel = t),
              required: ""
            }, [
              n[42] || (n[42] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (o(!0), u(c, null, b(ce($.value.from_service), (t) => (o(), u("option", { key: t }, s(t), 1))), 128))
            ], 512), [
              [j, $.value.from_channel]
            ]),
            n[45] || (n[45] = y(" → ", -1)),
            v(e("select", {
              "onUpdate:modelValue": n[13] || (n[13] = (t) => $.value.to_service = t),
              required: ""
            }, [
              n[43] || (n[43] = e("option", {
                value: "",
                disabled: ""
              }, "接続先サービス", -1)),
              (o(!0), u(c, null, b(le.value, (t) => (o(), u("option", { key: t }, s(t), 1))), 128))
            ], 512), [
              [j, $.value.to_service]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[14] || (n[14] = (t) => $.value.to_channel = t),
              required: ""
            }, [
              n[44] || (n[44] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (o(!0), u(c, null, b(ce($.value.to_service), (t) => (o(), u("option", { key: t }, s(t), 1))), 128))
            ], 512), [
              [j, $.value.to_channel]
            ]),
            e("button", {
              type: "submit",
              disabled: !k.value || m.value
            }, "リンクを追加", 8, Lt)
          ], 32)
        ])
      ]),
      e("section", Yt, [
        e("details", null, [
          n[48] || (n[48] = e("summary", null, "開始・停止の前後に実行するスクリプト", -1)),
          e("p", null, "設定は Redis の run_info:*_script に保存され、以前の metis_vue と共通です。実行ファイルは絶対パスで書き、引数を続けられます（シェルは通しません）。 実行できるのは " + s(a.value.allowed_dirs?.length ? a.value.allowed_dirs.join(", ") : "（未設定：このプラグインを担当するノードの /setup で「プログラムを実行できるディレクトリ」を設定してください）") + " の中のファイルだけです。 環境変数 METIS_HOOK、METIS_RUN_NUMBER、NESTDAQ_REGISTRY_URL を渡します。制限時間は " + s(a.value.hook_timeout) + " 秒です。pre-start が失敗すると開始を中止し、その他の失敗は報告して続けます。", 1),
          e("table", null, [
            e("tbody", null, [
              (o(), u(c, null, b(A, (t, r) => e("tr", { key: r }, [
                e("th", null, s(t), 1),
                e("td", Gt, [
                  e("code", null, s(a.value.hooks?.[r] || "（なし）"), 1)
                ]),
                e("td", null, [
                  e("input", {
                    value: Q.value[r] ?? a.value.hooks?.[r] ?? "",
                    size: "28",
                    placeholder: "/path/to/script.sh 引数",
                    onInput: (i) => Q.value[r] = i.target.value
                  }, null, 40, Ht)
                ]),
                e("td", Kt, [
                  e("button", {
                    type: "button",
                    disabled: !k.value || m.value,
                    onClick: (i) => pe(r, Q.value[r] ?? a.value.hooks?.[r] ?? "")
                  }, "設定", 8, Xt),
                  e("button", {
                    type: "button",
                    disabled: !k.value || m.value || !a.value.hooks?.[r],
                    onClick: (i) => pe(r, "")
                  }, "解除", 8, Qt),
                  e("button", {
                    type: "button",
                    disabled: !k.value || m.value || L.value || !a.value.hooks?.[r],
                    onClick: (i) => we(r)
                  }, "今すぐ実行", 8, Wt)
                ])
              ])), 64))
            ])
          ])
        ])
      ]),
      e("section", Ft, [
        e("details", null, [
          e("summary", null, "開始・停止時のスケーラー記録（" + s(a.value.snapshot_devices?.length ? a.value.snapshot_devices.join(", ") : "未設定") + "）", 1),
          n[55] || (n[55] = e("p", null, "設定したデバイス（AMANEQ など）のスケーラーを、各段階で読み直して記録します。旧 metis_fastapi の /scaler/read/data と同じ形式で、ノードの記録に残し、保存先を指定すれば scaler.txt.run<番号>.<段階>.<日時> のファイルにも書きます。記録に失敗しても開始・停止は続けます。", -1)),
          e("p", null, "段階: " + s((a.value.snapshot_stages ?? []).join(", ") || "なし") + " · 保存先: " + s(a.value.snapshot_dir || "（ファイルは書かない）"), 1),
          e("div", Pt, [
            e("button", {
              type: "button",
              disabled: !k.value || m.value,
              onClick: $e
            }, "設定を変更", 8, Jt),
            e("button", {
              type: "button",
              disabled: !Y.value || m.value || !a.value.snapshot_devices?.length,
              onClick: n[15] || (n[15] = (t) => h("take_snapshot", {}, (r) => r.error || "記録しました。"))
            }, "今すぐ記録", 8, Zt)
          ]),
          C.value ? (o(), u("form", {
            key: 0,
            onSubmit: M(Ce, ["prevent"])
          }, [
            e("label", null, [
              n[49] || (n[49] = y("デバイス ID（カンマ区切り） ", -1)),
              v(e("input", {
                "onUpdate:modelValue": n[16] || (n[16] = (t) => C.value.devices = t),
                size: "40",
                placeholder: "Akeno:amaneq"
              }, null, 512), [
                [x, C.value.devices]
              ])
            ]),
            n[51] || (n[51] = e("br", null, null, -1)),
            e("label", null, [
              n[50] || (n[50] = y("ファイルの保存先 ", -1)),
              v(e("input", {
                "onUpdate:modelValue": n[17] || (n[17] = (t) => C.value.dir = t),
                size: "40",
                placeholder: "/home/polarize/data/scrdata"
              }, null, 512), [
                [x, C.value.dir]
              ])
            ]),
            n[52] || (n[52] = e("br", null, null, -1)),
            n[53] || (n[53] = e("span", null, "段階:", -1)),
            (o(), u(c, null, b(A, (t, r) => e("label", {
              key: r,
              style: { "margin-right": ".6rem" }
            }, [
              v(e("input", {
                "onUpdate:modelValue": n[18] || (n[18] = (i) => C.value.stages = i),
                type: "checkbox",
                value: r
              }, null, 8, en), [
                [re, C.value.stages]
              ]),
              y(" " + s(t), 1)
            ])), 64)),
            e("div", tn, [
              e("button", {
                type: "submit",
                disabled: m.value
              }, "保存", 8, nn),
              e("button", {
                type: "button",
                onClick: n[19] || (n[19] = (t) => C.value = null)
              }, "取り消し")
            ])
          ], 32)) : q("", !0),
          a.value.recent_snapshots?.length ? (o(), u("table", ln, [
            n[54] || (n[54] = e("thead", null, [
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
              (o(!0), u(c, null, b(a.value.recent_snapshots, (t) => (o(), u("tr", {
                key: t.id
              }, [
                e("td", null, s(F(t.at)), 1),
                e("td", null, s(t.run_number), 1),
                e("td", null, s(t.stage), 1),
                e("td", sn, s(t.status === 0 ? "OK" : t.message), 1),
                e("td", an, [
                  e("code", null, s(t.file), 1)
                ]),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: m.value,
                    onClick: (r) => Ee(t)
                  }, "内容", 8, on)
                ])
              ]))), 128))
            ])
          ])) : q("", !0),
          ne.value ? (o(), u("pre", rn, s(ne.value), 1)) : q("", !0)
        ])
      ]),
      e("section", un, [
        e("details", null, [
          n[57] || (n[57] = e("summary", null, "状態遷移コマンドを個別に送る", -1)),
          e("form", {
            class: "nestdaq-row",
            onSubmit: M(qe, ["prevent"])
          }, [
            v(e("select", {
              "onUpdate:modelValue": n[20] || (n[20] = (t) => H.value = t)
            }, [
              (o(!0), u(c, null, b(a.value.commands ?? [], (t) => (o(), u("option", { key: t }, s(t), 1))), 128))
            ], 512), [
              [j, H.value]
            ]),
            v(e("select", {
              "onUpdate:modelValue": n[21] || (n[21] = (t) => B.value = t)
            }, [
              n[56] || (n[56] = e("option", { value: "all" }, "all", -1)),
              (o(!0), u(c, null, b(S.value, (t) => (o(), u("option", {
                key: t.service
              }, s(t.service), 1))), 128))
            ], 512), [
              [j, B.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !k.value || m.value || L.value
            }, "送信", 8, dn)
          ], 32),
          n[58] || (n[58] = e("p", null, "END はプロセスを終了させます。待機はしないので、結果は上の状態表で確認してください。", -1))
        ])
      ]),
      e("section", vn, [
        n[59] || (n[59] = e("h3", null, "このプラグインが行った操作", -1)),
        e("div", mn, [
          e("table", null, [
            e("tbody", null, [
              (o(!0), u(c, null, b(a.value.events ?? [], (t, r) => (o(), u("tr", {
                key: r,
                "data-outcome": t.outcome
              }, [
                e("td", null, s(F(t.at)), 1),
                e("td", null, s(t.action), 1),
                e("td", null, s(t.outcome), 1),
                e("td", null, s(t.detail), 1)
              ], 8, pn))), 128))
            ])
          ])
        ]),
        n[60] || (n[60] = e("p", null, [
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
        ref: K,
        "aria-label": "NestDAQ 接続設定"
      }, [
        e("form", {
          onSubmit: M(Re, ["prevent"])
        }, [
          e("label", null, [
            n[61] || (n[61] = y("daq_service の Redis", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[22] || (n[22] = (t) => p.value.registry_url = t),
              required: "",
              placeholder: "redis://127.0.0.1:6379/0"
            }, null, 512), [
              [x, p.value.registry_url]
            ])
          ]),
          e("label", null, [
            n[62] || (n[62] = y("メトリクスの Redis（空欄で読まない）", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[23] || (n[23] = (t) => p.value.metrics_url = t),
              placeholder: "redis://127.0.0.1:6379/1"
            }, null, 512), [
              [x, p.value.metrics_url]
            ])
          ]),
          e("label", null, [
            n[63] || (n[63] = y("区切り文字", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[24] || (n[24] = (t) => p.value.separator = t),
              maxlength: "3",
              size: "3"
            }, null, 512), [
              [x, p.value.separator]
            ])
          ]),
          e("label", null, [
            n[64] || (n[64] = y("各段階の待ち時間（秒）", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[25] || (n[25] = (t) => p.value.step_timeout = t),
              type: "number",
              min: "1",
              max: "3600"
            }, null, 512), [
              [x, p.value.step_timeout]
            ])
          ]),
          e("label", cn, [
            v(e("input", {
              "onUpdate:modelValue": n[26] || (n[26] = (t) => p.value.auto_increment = t),
              type: "checkbox"
            }, null, 512), [
              [re, p.value.auto_increment]
            ]),
            n[65] || (n[65] = y(" 停止後にラン番号を 1 増やす", -1))
          ]),
          e("label", bn, [
            v(e("input", {
              "onUpdate:modelValue": n[27] || (n[27] = (t) => p.value.stop_to_idle = t),
              type: "checkbox"
            }, null, 512), [
              [re, p.value.stop_to_idle]
            ]),
            n[66] || (n[66] = y(" 停止時に RESET TASK・RESET DEVICE まで進める（IDLE にする）", -1))
          ]),
          e("label", null, [
            n[67] || (n[67] = y("スクリプトの制限時間（秒）", -1)),
            v(e("input", {
              "onUpdate:modelValue": n[28] || (n[28] = (t) => p.value.hook_timeout = t),
              type: "number",
              min: "1",
              max: "3600"
            }, null, 512), [
              [x, p.value.hook_timeout]
            ])
          ]),
          e("div", fn, [
            e("button", {
              type: "submit",
              class: "primary",
              disabled: m.value
            }, "保存", 8, hn),
            e("button", {
              type: "button",
              onClick: n[29] || (n[29] = (t) => K.value.close())
            }, "閉じる")
          ])
        ], 32)
      ], 512)
    ]));
  }
};
function kn(te) {
  return Ge({
    setup() {
      return () => He(_n, { client: te });
    }
  });
}
export {
  kn as mount
};
