import { ref as b, computed as C, onMounted as tt, onUnmounted as lt, openBlock as o, createElementBlock as u, createBlock as nt, resolveDynamicComponent as at, withCtx as st, createTextVNode as f, toDisplayString as a, unref as ot, createElementVNode as e, createCommentVNode as y, withDirectives as p, vModelText as k, withModifiers as z, Fragment as _, renderList as h, vModelSelect as M, vModelCheckbox as ce, defineComponent as ut, h as rt } from "vue";
const dt = '.nestdaq{--surface:#f5f8fb;--raised:#e6edf3;--line:#b9c8d4;--text:#152532;--muted:#566b7b;--accent:#1d5f8c;--run:#1e7a46;--ready:#2a6fb0;--idle:#8a5a12;--error:#b3261e;--none:#7b8792;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:.6rem;padding:.8rem 1rem;display:grid;gap:1rem}.nestdaq h2,.nestdaq h3{margin:0}.nestdaq h3{font-size:1.05rem;margin-bottom:.4rem}.nestdaq section{background:#fff;border:1px solid var(--line);border-radius:.5rem;padding:.7rem .85rem}.nestdaq button{padding:.35rem .7rem;border-radius:.35rem;border:1px solid var(--line);background:var(--raised);color:var(--text);cursor:pointer}.nestdaq button:disabled{opacity:.5;cursor:default}.nestdaq button.primary{background:var(--run);border-color:var(--run);color:#fff}.nestdaq button.danger{background:var(--error);border-color:var(--error);color:#fff}.nestdaq input,.nestdaq select{padding:.3rem .4rem;border:1px solid var(--line);border-radius:.3rem;font:inherit}.nestdaq table{border-collapse:collapse;width:100%;font-size:.9rem}.nestdaq th,.nestdaq td{text-align:left;padding:.25rem .45rem;border-bottom:1px solid var(--raised);white-space:nowrap}.nestdaq td.num,.nestdaq th.num{text-align:right;font-variant-numeric:tabular-nums}.nestdaq-header{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;justify-content:space-between}.nestdaq-header p{margin:0;color:var(--muted);font-size:.9rem}.nestdaq-badge{display:inline-block;padding:.1rem .5rem;border-radius:1rem;font-size:.85rem;font-weight:600;color:#fff;background:var(--none)}.nestdaq-badge[data-state=RUNNING]{background:var(--run)}.nestdaq-badge[data-state=READY],.nestdaq-badge[data-state="DEVICE READY"]{background:var(--ready)}.nestdaq-badge[data-state=IDLE],.nestdaq-badge[data-state=MIXED]{background:var(--idle)}.nestdaq-badge[data-state=ERROR]{background:var(--error)}.nestdaq-run{display:grid;grid-template-columns:auto 1fr;gap:1rem 2rem;align-items:start}.nestdaq-run .numbers{display:grid;gap:.3rem}.nestdaq-run .big{font-size:2rem;font-weight:700;font-variant-numeric:tabular-nums}.nestdaq-run .controls{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center}.nestdaq-run .controls button{font-size:1.05rem;padding:.5rem 1.2rem}.nestdaq-job{margin:.5rem 0 0;padding:.4rem .6rem;border-radius:.35rem;background:var(--raised)}.nestdaq-job[data-status=failed]{background:#fbe3e1;color:var(--error)}.nestdaq-job[data-status=succeeded]{background:#e1f3e8}.nestdaq-message{margin:0;color:var(--accent)}.nestdaq-error{margin:0;color:var(--error)}.nestdaq-row{display:flex;flex-wrap:wrap;gap:.45rem;align-items:center;margin:.35rem 0}.nestdaq-graph{width:100%;overflow-x:auto}.nestdaq-graph svg{display:block}.nestdaq-graph .node rect{fill:#fff;stroke:var(--line);stroke-width:1.5}.nestdaq-graph .node[data-state=RUNNING] rect{stroke:var(--run);fill:#e8f5ed}.nestdaq-graph .node[data-state=READY] rect,.nestdaq-graph .node[data-state="DEVICE READY"] rect{stroke:var(--ready);fill:#e7f0fa}.nestdaq-graph .node[data-state=ERROR] rect{stroke:var(--error);fill:#fbe3e1}.nestdaq-graph .node[data-state=MIXED] rect,.nestdaq-graph .node[data-state=IDLE] rect{stroke:var(--idle);fill:#fbf1e1}.nestdaq-graph .node[data-selected=true] rect{stroke-width:3}.nestdaq-graph .node text{font-size:13px;fill:var(--text)}.nestdaq-graph .node text.sub{font-size:11px;fill:var(--muted)}.nestdaq-graph .edge path{fill:none;stroke:var(--muted);stroke-width:1.5}.nestdaq-graph .edge text{font-size:11px;fill:var(--muted)}.nestdaq details summary{cursor:pointer;font-weight:600}.nestdaq dialog{border:1px solid var(--line);border-radius:.6rem;padding:1rem;max-width:32rem}.nestdaq dialog label{display:grid;gap:.2rem;margin:.4rem 0}.nestdaq .events{max-height:14rem;overflow:auto;font-size:.85rem}.nestdaq .events td{white-space:normal}.nestdaq .events tr[data-outcome=failed] td,.nestdaq .events tr[data-outcome=cancelled] td{color:var(--error)}@media(max-width:700px){.nestdaq-run{grid-template-columns:1fr}}.nestdaq{box-sizing:border-box;max-width:100%;min-width:0}.nestdaq section{min-width:0;overflow-x:auto}.nestdaq-job strong{font-size:1rem}.nestdaq td[data-level=warn]{color:#b3261e}.nestdaq td[data-level=ok]{color:#1e6b34}', it = { class: "nestdaq" }, vt = { class: "nestdaq-header" }, pt = ["data-state"], mt = {
  key: 0,
  class: "nestdaq-error"
}, ct = {
  key: 1,
  class: "nestdaq-error"
}, bt = {
  key: 2,
  class: "nestdaq-error",
  role: "alert"
}, ft = {
  key: 3,
  class: "nestdaq-message",
  role: "status"
}, _t = {
  key: 4,
  class: "nestdaq-error",
  role: "alert"
}, ht = {
  class: "nestdaq-run",
  "aria-label": "ラン制御"
}, gt = { class: "numbers" }, yt = { class: "big" }, kt = { class: "controls" }, qt = ["disabled"], xt = ["disabled"], wt = ["disabled"], $t = ["disabled"], Et = ["disabled"], Ct = ["data-enabled"], Nt = ["placeholder"], It = ["disabled"], Rt = ["disabled"], Dt = { class: "nestdaq-row" }, St = ["disabled"], Ut = ["disabled"], Tt = {
  key: 0,
  class: "nestdaq-error"
}, Vt = { class: "nestdaq-row" }, zt = ["data-status"], Mt = { key: 0 }, At = { key: 1 }, jt = ["disabled"], Ot = {
  key: 2,
  class: "nestdaq-row"
}, Bt = ["disabled"], Lt = { "aria-label": "プロセス" }, Kt = { class: "num" }, Yt = ["data-state"], Ht = ["onClick"], Gt = { key: 0 }, Ft = {
  key: 0,
  style: { "margin-top": ".6rem" }
}, Pt = ["data-state"], Qt = { class: "num" }, Xt = { class: "num" }, Wt = { class: "num" }, Jt = { class: "num" }, Zt = { class: "num" }, el = { class: "num" }, tl = { "aria-label": "トポロジー" }, ll = { class: "nestdaq-graph" }, nl = ["width", "height"], al = ["d"], sl = ["x", "y"], ol = ["data-state", "data-selected", "onClick"], ul = ["x", "y", "width", "height"], rl = ["x", "y"], dl = ["x", "y"], il = ["disabled", "onClick"], vl = ["disabled", "onClick"], pl = ["disabled"], ml = { style: { "margin-top": ".6rem" } }, cl = ["disabled", "onClick"], bl = ["disabled"], fl = { "aria-label": "デバイスパラメータ" }, _l = {
  key: 0,
  class: "nestdaq-error"
}, hl = {
  key: 1,
  class: "nestdaq-error"
}, gl = ["disabled"], yl = { key: 2 }, kl = { key: 3 }, ql = { key: 0 }, xl = { colspan: "4" }, wl = ["value", "onInput"], $l = ["data-level"], El = ["disabled", "onClick"], Cl = ["disabled", "onClick"], Nl = { id: "nestdaq-parameter-targets" }, Il = ["value"], Rl = ["disabled"], Dl = {
  key: 0,
  style: { "font-size": ".85em" }
}, Sl = { "aria-label": "開始・停止の前後に実行するスクリプト" }, Ul = { style: { "white-space": "normal" } }, Tl = ["value", "onInput"], Vl = { style: { "white-space": "normal" } }, zl = ["disabled", "onClick"], Ml = ["disabled", "onClick"], Al = ["disabled", "onClick"], jl = { "aria-label": "開始・停止時のスケーラー記録" }, Ol = { class: "nestdaq-row" }, Bl = ["disabled"], Ll = ["disabled"], Kl = ["value"], Yl = { class: "nestdaq-row" }, Hl = ["disabled"], Gl = { key: 1 }, Fl = { style: { "white-space": "normal" } }, Pl = { style: { "white-space": "normal" } }, Ql = ["disabled", "onClick"], Xl = {
  key: 2,
  style: { "max-height": "16rem", overflow: "auto", "font-size": ".8rem" }
}, Wl = { "aria-label": "個別コマンド" }, Jl = ["disabled"], Zl = { "aria-label": "操作の記録" }, en = { class: "events" }, tn = ["data-outcome"], ln = { style: { display: "flex", gap: ".4rem", "align-items": "center" } }, nn = { style: { display: "flex", gap: ".4rem", "align-items": "center" } }, an = { class: "nestdaq-row" }, sn = ["disabled"], on = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(ue) {
    const be = ue, s = b({}), F = b(!1), v = b(!1), P = b(""), L = b(""), S = b(""), A = b(""), Q = b("CONNECT"), K = b("all"), X = b(null), g = b({}), q = b(ge()), E = b({ from_service: "", from_channel: "", to_service: "", to_channel: "" }), W = b(""), J = b({}), Y = { pre_start: "開始前 (pre-start)", post_start: "開始後 (post-start)", pre_stop: "停止前 (pre-stop)", post_stop: "停止後 (post-stop)" }, N = b(null), re = b(""), Ee = { start_run: "ラン開始", stop_run: "ラン停止", run_hook: "スクリプト実行", auto_run_change: "auto run（ラン切り替え）", reset_to_idle: "IDLE に戻す" }, H = b(""), j = b(null), fe = b(Date.now() / 1e3);
    let _e, he;
    function ge() {
      return { service: "", channel: "", type: "push", method: "bind", address: "", transport: "", extra: "" };
    }
    const m = C(() => F.value && !!s.value.online), I = C(() => s.value.services ?? []), R = C(() => s.value.job), U = C(() => R.value?.status === "running"), Z = C(() => I.value.some((n) => (n.counts?.RUNNING ?? 0) > 0)), T = C(() => s.value.topology ?? { endpoints: [], links: [] }), de = C(() => {
      const n = new Set(I.value.map((l) => l.service));
      for (const l of T.value.endpoints) n.add(l.service);
      for (const l of T.value.links)
        n.add(l.from_service), n.add(l.to_service);
      return [...n].sort();
    }), Ce = C(() => {
      const n = Number(s.value.run_start_unix_time);
      return Z.value && n > 0 ? Math.max(0, Math.floor(fe.value - n)) : null;
    });
    function ie(n) {
      if (n == null) return "–";
      const l = Math.floor(n / 3600), t = Math.floor(n % 3600 / 60), r = n % 60;
      return [l && `${l}時間`, t && `${t}分`, (r || !(l || t)) && `${r}秒`].filter(Boolean).join("");
    }
    function ye(n) {
      const l = { auto_run_enabled: n };
      H.value !== "" && (l.auto_run_seconds = Math.round(Number(H.value) * 60)), c("configure", l, (t) => t.auto_run_enabled ? `auto run を有効にしました（${ie(t.auto_run_seconds)}ごと）。` : "auto run を止めました。").then((t) => {
        t && (H.value = "");
      });
    }
    function Ne() {
      c(
        "configure",
        { hbf_devices: j.value.split(",").map((n) => n.trim()).filter(Boolean) },
        () => "heartbeat frame を切り替える機器を保存しました。"
      ).then((n) => {
        n && (j.value = null);
      });
    }
    const $ = b({ name: "", field: "", value: "" }), G = b({}), Ie = C(() => {
      const n = /* @__PURE__ */ new Set();
      for (const l of I.value) {
        n.add(l.service);
        for (const t of l.instances) n.add(t.instance);
      }
      for (const l of s.value.parameters ?? []) l.type === "hash" && n.add(l.name);
      return [...n].sort();
    });
    function Re(n) {
      return I.value.flatMap((l) => l.instances.filter((t) => l.service === n || t.instance === n));
    }
    function ee(n) {
      if (s.value.parameter_notifications === !1) return { level: "warn", text: "keyspace 通知が無効のため、プロセスを再起動するまで取り込まれません" };
      const l = new Set(Re(n).map((t) => t.state));
      return l.size ? l.has("READY") || l.has("RUNNING") ? s.value.stop_to_idle ? { level: "info", text: "今のランを停止した後、次のラン開始（INIT TASK）から" } : { level: "warn", text: "停止後も READY のまま INIT TASK を通らないため、RESET TASK を経るまで使われません" } : { level: "ok", text: "次のラン開始（INIT TASK）から" } : { level: "info", text: "該当プロセスなし（次に起動したときに読み込みます）" };
    }
    function ke(n, l, t) {
      c("set_parameter", { name: n, field: l, value: t }, (r) => `${r.key} の ${r.field} を${r.created ? "追加" : "変更"}しました。${ee(n).text}使われます。`).then((r) => {
        r && (delete G.value[`${n}\0${l}`], n === $.value.name && l === $.value.field && ($.value = { name: n, field: "", value: "" }));
      });
    }
    function De(n, l) {
      confirm(`parameters:${n} の ${l} を削除しますか？（プロセスに取り込み済みの値は再起動まで残ります）`) && c("delete_parameter", { name: n, field: l }, (t) => `${t.key} の ${t.field} を削除しました。`);
    }
    function Se() {
      confirm("パラメータ用 Redis の notify-keyspace-events を AKE にしますか？（daq-webctl と同じ設定です）") && c("enable_keyspace_notifications", {}, (n) => n.notifications ? "keyspace 通知を有効にしました。" : "設定しましたが、通知の有効を確認できません。");
    }
    const qe = C(() => I.value.reduce((n, l) => n + l.instances.length, 0));
    function Ue(n) {
      const l = I.value.find((r) => r.service === n);
      if (!l || !l.instances.length) return "NONE";
      const t = Object.keys(l.counts);
      return t.length === 1 ? t[0] : t.includes("ERROR") ? "ERROR" : "MIXED";
    }
    function xe(n, l) {
      return T.value.endpoints.find((t) => t.service === n && t.channel === l)?.options?.type;
    }
    const te = C(() => {
      const n = de.value, l = T.value.links.map((i) => ["pull", "sub"].includes(xe(i.from_service, i.from_channel)) && ["push", "pub"].includes(xe(i.to_service, i.to_channel)) ? { from: i.to_service, to: i.from_service, label: `${i.to_channel} → ${i.from_channel}`, link: i } : { from: i.from_service, to: i.to_service, label: `${i.from_channel} → ${i.to_channel}`, link: i }), t = Object.fromEntries(n.map((i) => [i, 0]));
      for (let i = 0; i < n.length; i += 1) {
        let D = !1;
        for (const w of l)
          w.from !== w.to && t[w.to] < t[w.from] + 1 && t[w.from] + 1 < n.length && (t[w.to] = t[w.from] + 1, D = !0);
        if (!D) break;
      }
      const r = {};
      for (const i of n) (r[t[i]] ??= []).push(i);
      const d = 170, x = 54, O = 110, ne = 26, ae = {};
      let ve = 0;
      for (const [i, D] of Object.entries(r))
        D.forEach((w, V) => {
          ae[w] = { x: 10 + i * (d + O), y: 10 + V * (x + ne) };
        }), ve = Math.max(ve, 10 + D.length * (x + ne));
      const Je = 20 + (Math.max(0, ...Object.keys(r).map(Number)) + 1) * (d + O) - O, Ze = l.map((i, D) => {
        const w = ae[i.from], V = ae[i.to];
        if (!w || !V) return null;
        const se = w.x + d, pe = w.y + x / 2, oe = V.x, me = V.y + x / 2, et = oe <= se ? `M${w.x + d / 2},${w.y + x} C${w.x + d / 2},${w.y + x + 40} ${V.x + d / 2},${V.y + x + 40} ${V.x + d / 2},${V.y + x}` : `M${se},${pe} C${se + O / 2},${pe} ${oe - O / 2},${me} ${oe},${me}`;
        return { key: D, d: et, label: i.label, lx: (se + oe) / 2, ly: (pe + me) / 2 - 4 };
      }).filter(Boolean);
      return {
        nodes: n.map((i) => ({
          name: i,
          ...ae[i],
          W: d,
          H: x,
          state: Ue(i),
          count: I.value.find((D) => D.service === i)?.instances.length ?? 0
        })),
        paths: Ze,
        width: Math.max(Je, 200),
        height: Math.max(ve, 80)
      };
    }), Te = C(() => I.value.find((n) => n.service === A.value)?.instances ?? []);
    async function c(n, l = {}, t) {
      v.value = !0, P.value = "", L.value = "";
      try {
        const r = await be.client.request(n, l);
        return P.value = t ? t(r) : "受け付けました。", r;
      } catch (r) {
        return L.value = r.message, null;
      } finally {
        v.value = !1;
      }
    }
    function Ve() {
      const n = {};
      S.value !== "" && S.value !== null && (n.run_number = Number(S.value));
      const l = n.run_number ?? s.value.run_number ?? "（未設定）";
      confirm(`ラン ${l} を開始しますか？`) && (c("start_run", n, () => "ラン開始を受け付けました。進捗は下に表示します。"), S.value = "");
    }
    function ze() {
      confirm(`ラン ${s.value.latest_run_number ?? ""} を停止しますか？`) && c("stop_run", {}, () => "ラン停止を受け付けました。");
    }
    function Me() {
      const n = Number(S.value);
      if (!Number.isInteger(n) || n < 0) {
        L.value = "ラン番号は 0 以上の整数です";
        return;
      }
      c("set_run_number", { run_number: n }, (l) => `次のラン番号を ${l.run_number} にしました。`), S.value = "";
    }
    function Ae() {
      const n = K.value === "all" ? ["all"] : [K.value];
      confirm(`${Q.value} を ${K.value} に送りますか？`) && c(
        "change_state",
        { command: Q.value, services: n },
        (l) => `${l.command} を送りました（受信プロセス数 ${l.receivers}）。`
      );
    }
    function je() {
      confirm("READY のプロセスに RESET TASK、DEVICE READY・BOUND・INITIALIZED のプロセスに RESET DEVICE を送って IDLE に戻しますか？遷移の途中で止まっているプロセスには送りません。") && c("reset_to_idle", {}, () => "受け付けました。結果はジョブ欄に出ます。");
    }
    function Oe() {
      c("set_run_comment", { comment: W.value }, () => "ランコメントを設定しました。").then((n) => {
        n && (W.value = "");
      });
    }
    function we(n, l) {
      c("set_hook", { name: n, command: l }, (t) => t.command ? `${Y[n]} を設定しました。` : `${Y[n]} を解除しました。`).then((t) => {
        t && delete J.value[n];
      });
    }
    function Be(n) {
      confirm(`${Y[n]} のスクリプトを今すぐ実行しますか？`) && c("run_hook", { name: n }, () => "実行を受け付けました。結果は下の操作記録に出ます。");
    }
    function Le() {
      N.value = {
        devices: (s.value.snapshot_devices ?? []).join(", "),
        dir: s.value.snapshot_dir ?? "",
        stages: [...s.value.snapshot_stages ?? []]
      };
    }
    async function Ke() {
      const n = N.value;
      await c("configure", {
        snapshot_devices: n.devices.split(",").map((t) => t.trim()).filter(Boolean),
        snapshot_dir: n.dir.trim(),
        snapshot_stages: n.stages
      }, () => "スケーラー記録の設定を保存しました。") && (N.value = null);
    }
    async function Ye(n) {
      const l = { limit: 50 }, t = Number(n.run_number);
      n.run_number !== "" && n.run_number !== null && Number.isInteger(t) && (l.run_number = t);
      const d = (await c("list_snapshots", l, () => ""))?.snapshots.find((x) => x.id === n.id);
      re.value = d ? JSON.stringify(d.content, null, 1) : "見つかりません";
    }
    function He() {
      g.value = {
        registry_url: s.value.registry_url ?? "",
        metrics_url: s.value.metrics_url ?? "",
        parameters_url: s.value.parameters_url ?? "",
        separator: s.value.separator ?? ":",
        step_timeout: s.value.step_timeout ?? 60,
        auto_increment: s.value.auto_increment ?? !0,
        hook_timeout: s.value.hook_timeout ?? 60,
        stop_to_idle: s.value.stop_to_idle ?? !0
      }, X.value?.showModal();
    }
    async function Ge() {
      await c(
        "configure",
        { ...g.value, step_timeout: Number(g.value.step_timeout), hook_timeout: Number(g.value.hook_timeout) },
        () => "接続設定を保存しました。"
      ) && X.value?.close();
    }
    function Fe(n) {
      const { type: l = "", method: t = "", address: r = "", transport: d = "", ...x } = n.options;
      q.value = {
        service: n.service,
        channel: n.channel,
        type: l,
        method: t,
        address: r,
        transport: d,
        extra: Object.entries(x).map(([O, ne]) => `${O}=${ne}`).join(" ")
      };
    }
    function Pe() {
      const n = q.value, l = { type: n.type, method: n.method };
      n.address.trim() && (l.address = n.address.trim()), n.transport.trim() && (l.transport = n.transport.trim());
      for (const t of n.extra.split(/\s+/).filter(Boolean)) {
        const [r, ...d] = t.split("=");
        l[r] = d.join("=");
      }
      c(
        "set_endpoint",
        { service: n.service.trim(), channel: n.channel.trim(), options: l },
        () => `エンドポイント ${n.service}:${n.channel} を保存しました。次の CONNECT から有効です。`
      ).then((t) => {
        t && (q.value = ge());
      });
    }
    function Qe(n) {
      confirm(`エンドポイント ${n.service}:${n.channel} を削除しますか？`) && c("delete_endpoint", { service: n.service, channel: n.channel }, () => "削除しました。");
    }
    function Xe() {
      c("add_link", { ...E.value }, () => "リンクを追加しました。次の CONNECT から有効です。").then((n) => {
        n && (E.value = { from_service: "", from_channel: "", to_service: "", to_channel: "" });
      });
    }
    function We(n) {
      confirm(`リンク ${n.from_service}:${n.from_channel} → ${n.to_service}:${n.to_channel} を削除しますか？`) && c("delete_link", { ...n }, () => "リンクを削除しました。");
    }
    function $e(n) {
      return T.value.endpoints.filter((l) => l.service === n).map((l) => l.channel);
    }
    function B(n, l = 1) {
      return typeof n == "number" ? n.toFixed(l) : "–";
    }
    function le(n) {
      if (!n) return "";
      const l = new Date(n);
      return Number.isNaN(l.getTime()) ? n : l.toLocaleString();
    }
    return tt(() => {
      _e = be.client.subscribe("nestdaq", (n) => {
        F.value = !!n.connected, "online" in n && (s.value = n);
      }), he = setInterval(() => {
        fe.value = Date.now() / 1e3;
      }, 1e3);
    }), lt(() => {
      _e?.(), clearInterval(he);
    }), (n, l) => (o(), u("article", it, [
      (o(), nt(at("style"), null, {
        default: st(() => [
          f(a(ot(dt)), 1)
        ]),
        _: 1
      })),
      e("header", vt, [
        e("div", null, [
          e("h2", null, [
            l[41] || (l[41] = f("NestDAQ ", -1)),
            e("span", {
              class: "nestdaq-badge",
              "data-state": m.value ? s.value.summary : "NONE"
            }, a(m.value ? s.value.summary : F.value ? "Redis 未接続" : "ノード未接続"), 9, pt)
          ]),
          e("p", null, a(s.value.registry_url || "接続先未設定") + " · プロセス " + a(qe.value) + " 個 · 更新 " + a(le(s.value.polled_at)), 1)
        ]),
        e("button", {
          type: "button",
          onClick: He
        }, "接続設定")
      ]),
      s.value.error ? (o(), u("p", mt, a(s.value.error), 1)) : y("", !0),
      s.value.metrics_error ? (o(), u("p", ct, a(s.value.metrics_error), 1)) : y("", !0),
      m.value && s.value.without_ip?.length ? (o(), u("p", bt, " IP アドレスが Redis から消えているプロセスがあります: " + a(s.value.without_ip.join(", ")) + "。METIS は消える前の値を控えていないため、自動で書き戻せません。このままでは次のランを開始できません。ランを止めたあとで、これらのプロセスを再起動してください。 ", 1)) : y("", !0),
      P.value ? (o(), u("p", ft, a(P.value), 1)) : y("", !0),
      L.value ? (o(), u("p", _t, a(L.value), 1)) : y("", !0),
      e("section", ht, [
        e("div", gt, [
          l[42] || (l[42] = e("span", null, "次のラン番号", -1)),
          e("span", yt, a(s.value.run_number ?? "–"), 1),
          e("span", null, "最後に開始したラン: " + a(s.value.latest_run_number ?? "–"), 1)
        ]),
        e("div", null, [
          e("div", kt, [
            e("button", {
              type: "button",
              class: "primary",
              disabled: !m.value || v.value || U.value || Z.value,
              onClick: Ve
            }, "ラン開始", 8, qt),
            e("button", {
              type: "button",
              class: "danger",
              disabled: !m.value || v.value || U.value || !Z.value,
              onClick: ze
            }, "ラン停止", 8, xt),
            e("label", null, [
              l[43] || (l[43] = f("番号 ", -1)),
              p(e("input", {
                "onUpdate:modelValue": l[0] || (l[0] = (t) => S.value = t),
                type: "number",
                min: "0",
                step: "1",
                style: { width: "7rem" },
                placeholder: "次の番号"
              }, null, 512), [
                [k, S.value]
              ])
            ]),
            e("button", {
              type: "button",
              disabled: !m.value || v.value || S.value === "",
              onClick: Me
            }, "設定", 8, wt),
            e("button", {
              type: "button",
              disabled: !m.value || v.value,
              onClick: l[1] || (l[1] = (t) => c("increment_run_number", {}, (r) => `次のラン番号を ${r.run_number} にしました。`))
            }, "+1", 8, $t)
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: z(Oe, ["prevent"])
          }, [
            e("span", null, "コメント: " + a(s.value.run_comment || "（なし）"), 1),
            p(e("input", {
              "onUpdate:modelValue": l[2] || (l[2] = (t) => W.value = t),
              size: "30",
              maxlength: "1000",
              placeholder: "ランコメント"
            }, null, 512), [
              [k, W.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !m.value || v.value
            }, "設定", 8, Et)
          ], 32),
          e("div", {
            class: "nestdaq-row nestdaq-autorun",
            "data-enabled": s.value.auto_run_enabled
          }, [
            e("span", null, [
              l[44] || (l[44] = f("auto run: ", -1)),
              e("b", null, a(s.value.auto_run_enabled ? "有効" : "無効"), 1),
              f(" · " + a(ie(s.value.auto_run_seconds)) + "ごとに切り替え · 経過 " + a(ie(Ce.value)), 1)
            ]),
            e("label", null, [
              l[45] || (l[45] = f("間隔（分） ", -1)),
              p(e("input", {
                "onUpdate:modelValue": l[3] || (l[3] = (t) => H.value = t),
                type: "number",
                min: "1",
                max: "10080",
                step: "any",
                style: { width: "5rem" },
                placeholder: String((s.value.auto_run_seconds ?? 3600) / 60)
              }, null, 8, Nt), [
                [k, H.value]
              ])
            ]),
            e("button", {
              type: "button",
              disabled: !m.value || v.value || U.value,
              onClick: l[4] || (l[4] = (t) => ye(!0))
            }, a(s.value.auto_run_enabled ? "間隔を変更" : "有効にする"), 9, It),
            e("button", {
              type: "button",
              disabled: !m.value || v.value || U.value || !s.value.auto_run_enabled,
              onClick: l[5] || (l[5] = (t) => ye(!1))
            }, "止める", 8, Rt)
          ], 8, Ct),
          e("div", Dt, [
            e("span", null, "heartbeat frame を切り替える AMANEQ: " + a(s.value.hbf_devices?.length ? s.value.hbf_devices.join(", ") : "（なし）"), 1),
            j.value === null ? (o(), u("button", {
              key: 0,
              type: "button",
              disabled: !m.value || v.value || U.value,
              onClick: l[6] || (l[6] = (t) => j.value = (s.value.hbf_devices ?? []).join(", "))
            }, "変更", 8, St)) : (o(), u("form", {
              key: 1,
              class: "nestdaq-row",
              onSubmit: z(Ne, ["prevent"])
            }, [
              p(e("input", {
                "onUpdate:modelValue": l[7] || (l[7] = (t) => j.value = t),
                size: "30",
                placeholder: "RCNP:clockroot"
              }, null, 512), [
                [k, j.value]
              ]),
              e("button", {
                type: "submit",
                disabled: v.value
              }, "保存", 8, Ut),
              e("button", {
                type: "button",
                onClick: l[8] || (l[8] = (t) => j.value = null)
              }, "取り消し")
            ], 32))
          ]),
          s.value.daq_error_status ? (o(), u("p", Tt, "エラー状態（run_info:daq_error_status）: " + a(s.value.daq_error_status), 1)) : y("", !0),
          e("p", Vt, "開始: pre-start → INIT DEVICE → BIND → CONNECT → INIT TASK → RUN" + a(s.value.hbf_devices?.length ? " → HBF ON" : "") + " → post-start。停止: pre-stop" + a(s.value.hbf_devices?.length ? " → HBF OFF" : "") + " → STOP" + a(s.value.stop_to_idle ? " → RESET TASK → RESET DEVICE" : "") + " → post-stop。各段階で全プロセスがそろうまで、最大 " + a(s.value.step_timeout) + " 秒待ちます。停止後に番号を 1 増やす: " + a(s.value.auto_increment ? "する" : "しない") + "（接続設定で変更）。", 1),
          R.value ? (o(), u("div", {
            key: 1,
            class: "nestdaq-job",
            "data-status": R.value.status,
            role: "status"
          }, [
            e("strong", null, a(Ee[R.value.operation] ?? R.value.operation), 1),
            f(": " + a({ running: "実行中", succeeded: "完了", failed: "失敗", cancelled: "中止" }[R.value.status]) + " ", 1),
            R.value.status === "running" ? (o(), u("span", Mt, " — " + a(R.value.step), 1)) : y("", !0),
            R.value.message ? (o(), u("span", At, " — " + a(R.value.message), 1)) : y("", !0),
            e("small", null, " (" + a(le(R.value.started_at)) + ")", 1),
            U.value ? (o(), u("button", {
              key: 2,
              type: "button",
              disabled: v.value,
              onClick: l[9] || (l[9] = (t) => c("cancel_job", {}, () => "待機を中止しました。"))
            }, "待機を中止", 8, jt)) : y("", !0)
          ], 8, zt)) : y("", !0),
          !U.value && !Z.value && m.value && s.value.summary !== "IDLE" && qe.value ? (o(), u("div", Ot, [
            l[46] || (l[46] = e("span", null, "IDLE 以外のプロセスがあります。", -1)),
            e("button", {
              type: "button",
              disabled: v.value,
              onClick: je
            }, "IDLE に戻す", 8, Bt)
          ])) : y("", !0)
        ])
      ]),
      e("section", Lt, [
        l[50] || (l[50] = e("h3", null, "サービスとプロセス", -1)),
        e("table", null, [
          l[48] || (l[48] = e("thead", null, [
            e("tr", null, [
              e("th", null, "サービス"),
              e("th", { class: "num" }, "数"),
              e("th", null, "状態"),
              e("th")
            ])
          ], -1)),
          e("tbody", null, [
            (o(!0), u(_, null, h(I.value, (t) => (o(), u("tr", {
              key: t.service
            }, [
              e("td", null, a(t.service), 1),
              e("td", Kt, a(t.instances.length), 1),
              e("td", null, [
                (o(!0), u(_, null, h(t.counts, (r, d) => (o(), u("span", {
                  key: d,
                  class: "nestdaq-badge",
                  "data-state": d,
                  style: { "margin-right": ".25rem" }
                }, a(d) + " " + a(r), 9, Yt))), 128))
              ]),
              e("td", null, [
                e("button", {
                  type: "button",
                  onClick: (r) => A.value = A.value === t.service ? "" : t.service
                }, a(A.value === t.service ? "閉じる" : "詳細"), 9, Ht)
              ])
            ]))), 128)),
            I.value.length ? y("", !0) : (o(), u("tr", Gt, [...l[47] || (l[47] = [
              e("td", { colspan: "4" }, "登録されているプロセスはありません。", -1)
            ])]))
          ])
        ]),
        A.value ? (o(), u("table", Ft, [
          l[49] || (l[49] = e("thead", null, [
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
            (o(!0), u(_, null, h(Te.value, (t) => (o(), u("tr", {
              key: t.instance
            }, [
              e("td", null, a(t.instance), 1),
              e("td", null, [
                e("span", {
                  class: "nestdaq-badge",
                  "data-state": t.state
                }, a(t.state), 9, Pt)
              ]),
              e("td", null, a(t.host || "") + " " + a(t.ip ? `(${t.ip})` : ""), 1),
              e("td", Qt, a(B(t.cpu)), 1),
              e("td", Xt, a(B(t.ram)), 1),
              e("td", Wt, a(B(t.msg_in, 0)), 1),
              e("td", Jt, a(B(t.msg_out, 0)), 1),
              e("td", Zt, a(B(t.mb_in, 3)), 1),
              e("td", el, a(B(t.mb_out, 3)), 1),
              e("td", null, a(t.updated), 1)
            ]))), 128))
          ])
        ])) : y("", !0)
      ]),
      e("section", tl, [
        l[61] || (l[61] = e("h3", null, "トポロジー", -1)),
        e("div", ll, [
          (o(), u("svg", {
            width: te.value.width,
            height: te.value.height + 40,
            role: "img",
            "aria-label": "サービス間の接続"
          }, [
            l[51] || (l[51] = e("defs", null, [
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
            (o(!0), u(_, null, h(te.value.paths, (t) => (o(), u("g", {
              key: t.key,
              class: "edge"
            }, [
              e("path", {
                d: t.d,
                "marker-end": "url(#nestdaq-arrow)"
              }, null, 8, al),
              e("text", {
                x: t.lx,
                y: t.ly,
                "text-anchor": "middle"
              }, a(t.label), 9, sl)
            ]))), 128)),
            (o(!0), u(_, null, h(te.value.nodes, (t) => (o(), u("g", {
              key: t.name,
              class: "node",
              "data-state": t.state,
              "data-selected": A.value === t.name,
              style: { cursor: "pointer" },
              onClick: (r) => A.value = t.name
            }, [
              e("rect", {
                x: t.x,
                y: t.y,
                width: t.W,
                height: t.H,
                rx: "8"
              }, null, 8, ul),
              e("text", {
                x: t.x + 10,
                y: t.y + 21
              }, a(t.name), 9, rl),
              e("text", {
                class: "sub",
                x: t.x + 10,
                y: t.y + 40
              }, a(t.count) + " プロセス · " + a(t.state === "NONE" ? "未起動" : t.state), 9, dl)
            ], 8, ol))), 128))
          ], 8, nl))
        ]),
        e("details", null, [
          e("summary", null, "接続情報を編集（エンドポイント " + a(T.value.endpoints.length) + "・リンク " + a(T.value.links.length) + "）", 1),
          l[60] || (l[60] = e("p", null, "変更は Redis の daq_service:topology に書き込まれ、各プロセスが次に CONNECT するときに使われます。", -1)),
          e("table", null, [
            l[52] || (l[52] = e("thead", null, [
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
              (o(!0), u(_, null, h(T.value.endpoints, (t) => (o(), u("tr", {
                key: t.service + ":" + t.channel
              }, [
                e("td", null, a(t.service), 1),
                e("td", null, a(t.channel), 1),
                e("td", null, a(t.options.type), 1),
                e("td", null, a(t.options.method), 1),
                e("td", null, a(t.options.address), 1),
                e("td", null, a(Object.entries(t.options).filter(([r]) => !["type", "method", "address"].includes(r)).map(([r, d]) => `${r}=${d}`).join(" ")), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: v.value,
                    onClick: (r) => Fe(t)
                  }, "編集", 8, il),
                  e("button", {
                    type: "button",
                    disabled: v.value,
                    onClick: (r) => Qe(t)
                  }, "削除", 8, vl)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: z(Pe, ["prevent"])
          }, [
            p(e("input", {
              "onUpdate:modelValue": l[10] || (l[10] = (t) => q.value.service = t),
              placeholder: "サービス",
              required: "",
              size: "10"
            }, null, 512), [
              [k, q.value.service]
            ]),
            p(e("input", {
              "onUpdate:modelValue": l[11] || (l[11] = (t) => q.value.channel = t),
              placeholder: "チャネル",
              required: "",
              size: "8"
            }, null, 512), [
              [k, q.value.channel]
            ]),
            p(e("select", {
              "onUpdate:modelValue": l[12] || (l[12] = (t) => q.value.type = t)
            }, [
              (o(), u(_, null, h(["push", "pull", "pub", "sub", "req", "rep", "dealer", "router", "pair"], (t) => e("option", { key: t }, a(t), 1)), 64))
            ], 512), [
              [M, q.value.type]
            ]),
            p(e("select", {
              "onUpdate:modelValue": l[13] || (l[13] = (t) => q.value.method = t)
            }, [...l[53] || (l[53] = [
              e("option", null, "bind", -1),
              e("option", null, "connect", -1)
            ])], 512), [
              [M, q.value.method]
            ]),
            p(e("input", {
              "onUpdate:modelValue": l[14] || (l[14] = (t) => q.value.address = t),
              placeholder: "address（任意）",
              size: "14"
            }, null, 512), [
              [k, q.value.address]
            ]),
            p(e("input", {
              "onUpdate:modelValue": l[15] || (l[15] = (t) => q.value.transport = t),
              placeholder: "transport（任意）",
              size: "8"
            }, null, 512), [
              [k, q.value.transport]
            ]),
            p(e("input", {
              "onUpdate:modelValue": l[16] || (l[16] = (t) => q.value.extra = t),
              placeholder: "その他 例: autoSubChannel=true",
              size: "24"
            }, null, 512), [
              [k, q.value.extra]
            ]),
            e("button", {
              type: "submit",
              disabled: !m.value || v.value
            }, "エンドポイントを保存", 8, pl)
          ], 32),
          e("table", ml, [
            l[54] || (l[54] = e("thead", null, [
              e("tr", null, [
                e("th", null, "接続元"),
                e("th", null, "接続先"),
                e("th")
              ])
            ], -1)),
            e("tbody", null, [
              (o(!0), u(_, null, h(T.value.links, (t) => (o(), u("tr", {
                key: `${t.from_service}:${t.from_channel},${t.to_service}:${t.to_channel}`
              }, [
                e("td", null, a(t.from_service) + ":" + a(t.from_channel), 1),
                e("td", null, a(t.to_service) + ":" + a(t.to_channel), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: v.value,
                    onClick: (r) => We(t)
                  }, "削除", 8, cl)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: z(Xe, ["prevent"])
          }, [
            p(e("select", {
              "onUpdate:modelValue": l[17] || (l[17] = (t) => E.value.from_service = t),
              required: ""
            }, [
              l[55] || (l[55] = e("option", {
                value: "",
                disabled: ""
              }, "接続元サービス", -1)),
              (o(!0), u(_, null, h(de.value, (t) => (o(), u("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [M, E.value.from_service]
            ]),
            p(e("select", {
              "onUpdate:modelValue": l[18] || (l[18] = (t) => E.value.from_channel = t),
              required: ""
            }, [
              l[56] || (l[56] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (o(!0), u(_, null, h($e(E.value.from_service), (t) => (o(), u("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [M, E.value.from_channel]
            ]),
            l[59] || (l[59] = f(" → ", -1)),
            p(e("select", {
              "onUpdate:modelValue": l[19] || (l[19] = (t) => E.value.to_service = t),
              required: ""
            }, [
              l[57] || (l[57] = e("option", {
                value: "",
                disabled: ""
              }, "接続先サービス", -1)),
              (o(!0), u(_, null, h(de.value, (t) => (o(), u("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [M, E.value.to_service]
            ]),
            p(e("select", {
              "onUpdate:modelValue": l[20] || (l[20] = (t) => E.value.to_channel = t),
              required: ""
            }, [
              l[58] || (l[58] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (o(!0), u(_, null, h($e(E.value.to_service), (t) => (o(), u("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [M, E.value.to_channel]
            ]),
            e("button", {
              type: "submit",
              disabled: !m.value || v.value
            }, "リンクを追加", 8, bl)
          ], 32)
        ])
      ]),
      e("section", fl, [
        e("details", null, [
          e("summary", null, "デバイスパラメータ（parameters:* · " + a((s.value.parameters ?? []).length) + " 件）", 1),
          e("p", null, "各プロセスは起動時に Redis の parameters:<サービス名>（全インスタンス共通）と parameters:<インスタンス ID>（個別、こちらが優先）を読み込みます。 変更は keyspace 通知ですぐプロセスに取り込まれますが、多くのデバイスは INIT TASK で値を読むため、実際に使われるのは次の INIT TASK からです。反映の時期は各行の「反映」に出します。 Redis: " + a(s.value.parameters_url || s.value.registry_url), 1),
          s.value.parameters_error ? (o(), u("p", _l, a(s.value.parameters_error), 1)) : y("", !0),
          s.value.parameter_notifications === !1 ? (o(), u("p", hl, [
            l[62] || (l[62] = f(" notify-keyspace-events が無効です。このままでは変更がプロセスの再起動まで取り込まれません。 ", -1)),
            e("button", {
              type: "button",
              disabled: !m.value || v.value,
              onClick: Se
            }, "有効にする（AKE）", 8, gl)
          ])) : s.value.parameter_notifications == null && !s.value.parameters_error ? (o(), u("p", yl, "keyspace 通知の設定を確認できません（CONFIG が使えない Redis）。")) : y("", !0),
          (s.value.parameters ?? []).length ? (o(), u("table", kl, [
            l[63] || (l[63] = e("thead", null, [
              e("tr", null, [
                e("th", null, "対象"),
                e("th", null, "フィールド"),
                e("th", null, "値"),
                e("th", null, "反映"),
                e("th")
              ])
            ], -1)),
            e("tbody", null, [
              (o(!0), u(_, null, h(s.value.parameters, (t) => (o(), u(_, {
                key: t.key
              }, [
                t.type !== "hash" ? (o(), u("tr", ql, [
                  e("td", null, a(t.name), 1),
                  e("td", xl, a(t.type) + " 型のキーです（この画面では編集できません）" + a(t.value != null ? ": " + t.value : ""), 1)
                ])) : (o(!0), u(_, { key: 1 }, h(t.fields, (r, d) => (o(), u("tr", {
                  key: t.key + d
                }, [
                  e("td", null, a(t.name), 1),
                  e("td", null, [
                    e("code", null, a(d), 1)
                  ]),
                  e("td", null, [
                    e("input", {
                      value: G.value[t.name + "\0" + d] ?? r,
                      size: "18",
                      onInput: (x) => G.value[t.name + "\0" + d] = x.target.value
                    }, null, 40, wl)
                  ]),
                  e("td", {
                    "data-level": ee(t.name).level,
                    style: { "white-space": "normal", "font-size": ".85em" }
                  }, a(ee(t.name).text), 9, $l),
                  e("td", null, [
                    e("button", {
                      type: "button",
                      disabled: !m.value || v.value || (G.value[t.name + "\0" + d] ?? r) === r,
                      onClick: (x) => ke(t.name, d, G.value[t.name + "\0" + d])
                    }, "変更", 8, El),
                    e("button", {
                      type: "button",
                      disabled: !m.value || v.value,
                      onClick: (x) => De(t.name, d)
                    }, "削除", 8, Cl)
                  ])
                ]))), 128))
              ], 64))), 128))
            ])
          ])) : y("", !0),
          e("form", {
            class: "nestdaq-row",
            onSubmit: l[24] || (l[24] = z((t) => ke($.value.name, $.value.field, $.value.value), ["prevent"]))
          }, [
            p(e("input", {
              "onUpdate:modelValue": l[21] || (l[21] = (t) => $.value.name = t),
              list: "nestdaq-parameter-targets",
              placeholder: "サービス名 / インスタンス ID",
              size: "22",
              required: ""
            }, null, 512), [
              [
                k,
                $.value.name,
                void 0,
                { trim: !0 }
              ]
            ]),
            e("datalist", Nl, [
              (o(!0), u(_, null, h(Ie.value, (t) => (o(), u("option", {
                key: t,
                value: t
              }, null, 8, Il))), 128))
            ]),
            p(e("input", {
              "onUpdate:modelValue": l[22] || (l[22] = (t) => $.value.field = t),
              placeholder: "フィールド",
              size: "14",
              required: ""
            }, null, 512), [
              [
                k,
                $.value.field,
                void 0,
                { trim: !0 }
              ]
            ]),
            p(e("input", {
              "onUpdate:modelValue": l[23] || (l[23] = (t) => $.value.value = t),
              placeholder: "値",
              size: "18"
            }, null, 512), [
              [k, $.value.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !m.value || v.value || !$.value.name || !$.value.field
            }, "追加・変更", 8, Rl),
            $.value.name ? (o(), u("span", Dl, "反映: " + a(ee($.value.name).text), 1)) : y("", !0)
          ], 32)
        ])
      ]),
      e("section", Sl, [
        e("details", null, [
          l[64] || (l[64] = e("summary", null, "開始・停止の前後に実行するスクリプト", -1)),
          e("p", null, "設定は Redis の run_info:*_script に保存され、以前の metis_vue と共通です。実行ファイルは絶対パスで書き、引数を続けられます（シェルは通しません）。 実行できるのは " + a(s.value.allowed_dirs?.length ? s.value.allowed_dirs.join(", ") : "（未設定：このプラグインを担当するノードの /setup で「プログラムを実行できるディレクトリ」を設定してください）") + " の中のファイルだけです。 環境変数 METIS_HOOK、METIS_RUN_NUMBER、NESTDAQ_REGISTRY_URL を渡します。制限時間は " + a(s.value.hook_timeout) + " 秒です。pre-start が失敗すると開始を中止し、その他の失敗は報告して続けます。", 1),
          e("table", null, [
            e("tbody", null, [
              (o(), u(_, null, h(Y, (t, r) => e("tr", { key: r }, [
                e("th", null, a(t), 1),
                e("td", Ul, [
                  e("code", null, a(s.value.hooks?.[r] || "（なし）"), 1)
                ]),
                e("td", null, [
                  e("input", {
                    value: J.value[r] ?? s.value.hooks?.[r] ?? "",
                    size: "28",
                    placeholder: "/path/to/script.sh 引数",
                    onInput: (d) => J.value[r] = d.target.value
                  }, null, 40, Tl)
                ]),
                e("td", Vl, [
                  e("button", {
                    type: "button",
                    disabled: !m.value || v.value,
                    onClick: (d) => we(r, J.value[r] ?? s.value.hooks?.[r] ?? "")
                  }, "設定", 8, zl),
                  e("button", {
                    type: "button",
                    disabled: !m.value || v.value || !s.value.hooks?.[r],
                    onClick: (d) => we(r, "")
                  }, "解除", 8, Ml),
                  e("button", {
                    type: "button",
                    disabled: !m.value || v.value || U.value || !s.value.hooks?.[r],
                    onClick: (d) => Be(r)
                  }, "今すぐ実行", 8, Al)
                ])
              ])), 64))
            ])
          ])
        ])
      ]),
      e("section", jl, [
        e("details", null, [
          e("summary", null, "開始・停止時のスケーラー記録（" + a(s.value.snapshot_devices?.length ? s.value.snapshot_devices.join(", ") : "未設定") + "）", 1),
          l[71] || (l[71] = e("p", null, "設定したデバイス（AMANEQ など）のスケーラーを、各段階で読み直して記録します。旧 metis_fastapi の /scaler/read/data と同じ形式で、ノードの記録に残し、保存先を指定すれば scaler.txt.run<番号>.<段階>.<日時> のファイルにも書きます。記録に失敗しても開始・停止は続けます。", -1)),
          e("p", null, "段階: " + a((s.value.snapshot_stages ?? []).join(", ") || "なし") + " · 保存先: " + a(s.value.snapshot_dir || "（ファイルは書かない）"), 1),
          e("div", Ol, [
            e("button", {
              type: "button",
              disabled: !m.value || v.value,
              onClick: Le
            }, "設定を変更", 8, Bl),
            e("button", {
              type: "button",
              disabled: !F.value || v.value || !s.value.snapshot_devices?.length,
              onClick: l[25] || (l[25] = (t) => c("take_snapshot", {}, (r) => r.error || "記録しました。"))
            }, "今すぐ記録", 8, Ll)
          ]),
          N.value ? (o(), u("form", {
            key: 0,
            onSubmit: z(Ke, ["prevent"])
          }, [
            e("label", null, [
              l[65] || (l[65] = f("デバイス ID（カンマ区切り） ", -1)),
              p(e("input", {
                "onUpdate:modelValue": l[26] || (l[26] = (t) => N.value.devices = t),
                size: "40",
                placeholder: "Akeno:amaneq"
              }, null, 512), [
                [k, N.value.devices]
              ])
            ]),
            l[67] || (l[67] = e("br", null, null, -1)),
            e("label", null, [
              l[66] || (l[66] = f("ファイルの保存先 ", -1)),
              p(e("input", {
                "onUpdate:modelValue": l[27] || (l[27] = (t) => N.value.dir = t),
                size: "40",
                placeholder: "/home/polarize/data/scrdata"
              }, null, 512), [
                [k, N.value.dir]
              ])
            ]),
            l[68] || (l[68] = e("br", null, null, -1)),
            l[69] || (l[69] = e("span", null, "段階:", -1)),
            (o(), u(_, null, h(Y, (t, r) => e("label", {
              key: r,
              style: { "margin-right": ".6rem" }
            }, [
              p(e("input", {
                "onUpdate:modelValue": l[28] || (l[28] = (d) => N.value.stages = d),
                type: "checkbox",
                value: r
              }, null, 8, Kl), [
                [ce, N.value.stages]
              ]),
              f(" " + a(t), 1)
            ])), 64)),
            e("div", Yl, [
              e("button", {
                type: "submit",
                disabled: v.value
              }, "保存", 8, Hl),
              e("button", {
                type: "button",
                onClick: l[29] || (l[29] = (t) => N.value = null)
              }, "取り消し")
            ])
          ], 32)) : y("", !0),
          s.value.recent_snapshots?.length ? (o(), u("table", Gl, [
            l[70] || (l[70] = e("thead", null, [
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
              (o(!0), u(_, null, h(s.value.recent_snapshots, (t) => (o(), u("tr", {
                key: t.id
              }, [
                e("td", null, a(le(t.at)), 1),
                e("td", null, a(t.run_number), 1),
                e("td", null, a(t.stage), 1),
                e("td", Fl, a(t.status === 0 ? "OK" : t.message), 1),
                e("td", Pl, [
                  e("code", null, a(t.file), 1)
                ]),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: v.value,
                    onClick: (r) => Ye(t)
                  }, "内容", 8, Ql)
                ])
              ]))), 128))
            ])
          ])) : y("", !0),
          re.value ? (o(), u("pre", Xl, a(re.value), 1)) : y("", !0)
        ])
      ]),
      e("section", Wl, [
        e("details", null, [
          l[73] || (l[73] = e("summary", null, "状態遷移コマンドを個別に送る", -1)),
          e("form", {
            class: "nestdaq-row",
            onSubmit: z(Ae, ["prevent"])
          }, [
            p(e("select", {
              "onUpdate:modelValue": l[30] || (l[30] = (t) => Q.value = t)
            }, [
              (o(!0), u(_, null, h(s.value.commands ?? [], (t) => (o(), u("option", { key: t }, a(t), 1))), 128))
            ], 512), [
              [M, Q.value]
            ]),
            p(e("select", {
              "onUpdate:modelValue": l[31] || (l[31] = (t) => K.value = t)
            }, [
              l[72] || (l[72] = e("option", { value: "all" }, "all", -1)),
              (o(!0), u(_, null, h(I.value, (t) => (o(), u("option", {
                key: t.service
              }, a(t.service), 1))), 128))
            ], 512), [
              [M, K.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !m.value || v.value || U.value
            }, "送信", 8, Jl)
          ], 32),
          l[74] || (l[74] = e("p", null, "END はプロセスを終了させます。待機はしないので、結果は上の状態表で確認してください。", -1))
        ])
      ]),
      e("section", Zl, [
        l[75] || (l[75] = e("h3", null, "このプラグインが行った操作", -1)),
        e("div", en, [
          e("table", null, [
            e("tbody", null, [
              (o(!0), u(_, null, h(s.value.events ?? [], (t, r) => (o(), u("tr", {
                key: r,
                "data-outcome": t.outcome
              }, [
                e("td", null, a(le(t.at)), 1),
                e("td", null, a(t.action), 1),
                e("td", null, a(t.outcome), 1),
                e("td", null, a(t.detail), 1)
              ], 8, tn))), 128))
            ])
          ])
        ]),
        l[76] || (l[76] = e("p", null, [
          f("誰が操作したかを含む全記録は、このページを開いたノードの "),
          e("a", {
            href: "/api/operation-log",
            target: "_blank"
          }, "操作ログ"),
          f(" にあります。")
        ], -1))
      ]),
      e("dialog", {
        ref_key: "settingsDialog",
        ref: X,
        "aria-label": "NestDAQ 接続設定"
      }, [
        e("form", {
          onSubmit: z(Ge, ["prevent"])
        }, [
          e("label", null, [
            l[77] || (l[77] = f("daq_service の Redis", -1)),
            p(e("input", {
              "onUpdate:modelValue": l[32] || (l[32] = (t) => g.value.registry_url = t),
              required: "",
              placeholder: "redis://127.0.0.1:6379/0"
            }, null, 512), [
              [k, g.value.registry_url]
            ])
          ]),
          e("label", null, [
            l[78] || (l[78] = f("メトリクスの Redis（空欄で読まない）", -1)),
            p(e("input", {
              "onUpdate:modelValue": l[33] || (l[33] = (t) => g.value.metrics_url = t),
              placeholder: "redis://127.0.0.1:6379/1"
            }, null, 512), [
              [k, g.value.metrics_url]
            ])
          ]),
          e("label", null, [
            l[79] || (l[79] = f("パラメータの Redis（start_device.sh の --parameter-config-uri と同じ URL。nestdaq の既定は DB 2。空欄だと上の daq_service の Redis をそのまま読みます）", -1)),
            p(e("input", {
              "onUpdate:modelValue": l[34] || (l[34] = (t) => g.value.parameters_url = t),
              placeholder: "redis://127.0.0.1:6379/2"
            }, null, 512), [
              [k, g.value.parameters_url]
            ])
          ]),
          e("label", null, [
            l[80] || (l[80] = f("区切り文字", -1)),
            p(e("input", {
              "onUpdate:modelValue": l[35] || (l[35] = (t) => g.value.separator = t),
              maxlength: "3",
              size: "3"
            }, null, 512), [
              [k, g.value.separator]
            ])
          ]),
          e("label", null, [
            l[81] || (l[81] = f("各段階の待ち時間（秒）", -1)),
            p(e("input", {
              "onUpdate:modelValue": l[36] || (l[36] = (t) => g.value.step_timeout = t),
              type: "number",
              min: "1",
              max: "3600"
            }, null, 512), [
              [k, g.value.step_timeout]
            ])
          ]),
          e("label", ln, [
            p(e("input", {
              "onUpdate:modelValue": l[37] || (l[37] = (t) => g.value.auto_increment = t),
              type: "checkbox"
            }, null, 512), [
              [ce, g.value.auto_increment]
            ]),
            l[82] || (l[82] = f(" 停止後にラン番号を 1 増やす", -1))
          ]),
          e("label", nn, [
            p(e("input", {
              "onUpdate:modelValue": l[38] || (l[38] = (t) => g.value.stop_to_idle = t),
              type: "checkbox"
            }, null, 512), [
              [ce, g.value.stop_to_idle]
            ]),
            l[83] || (l[83] = f(" 停止時に RESET TASK・RESET DEVICE まで進める（IDLE にする）", -1))
          ]),
          e("label", null, [
            l[84] || (l[84] = f("スクリプトの制限時間（秒）", -1)),
            p(e("input", {
              "onUpdate:modelValue": l[39] || (l[39] = (t) => g.value.hook_timeout = t),
              type: "number",
              min: "1",
              max: "3600"
            }, null, 512), [
              [k, g.value.hook_timeout]
            ])
          ]),
          e("div", an, [
            e("button", {
              type: "submit",
              class: "primary",
              disabled: v.value
            }, "保存", 8, sn),
            e("button", {
              type: "button",
              onClick: l[40] || (l[40] = (t) => X.value.close())
            }, "閉じる")
          ])
        ], 32)
      ], 512)
    ]));
  }
};
function dn(ue) {
  return ut({
    setup() {
      return () => rt(on, { client: ue });
    }
  });
}
export {
  dn as mount
};
