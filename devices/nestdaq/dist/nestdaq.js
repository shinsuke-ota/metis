import { ref as h, computed as $, onMounted as $e, onUnmounted as Ne, openBlock as s, createElementBlock as r, createBlock as Ce, resolveDynamicComponent as Ee, withCtx as Re, createTextVNode as _, toDisplayString as l, unref as Ue, createElementVNode as e, createCommentVNode as N, withDirectives as i, vModelText as C, Fragment as p, renderList as b, withModifiers as F, vModelSelect as j, vModelCheckbox as Ve, defineComponent as De, h as je } from "vue";
const Me = '.nestdaq{--surface:#f5f8fb;--raised:#e6edf3;--line:#b9c8d4;--text:#152532;--muted:#566b7b;--accent:#1d5f8c;--run:#1e7a46;--ready:#2a6fb0;--idle:#8a5a12;--error:#b3261e;--none:#7b8792;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:.6rem;padding:.8rem 1rem;display:grid;gap:1rem}.nestdaq h2,.nestdaq h3{margin:0}.nestdaq h3{font-size:1.05rem;margin-bottom:.4rem}.nestdaq section{background:#fff;border:1px solid var(--line);border-radius:.5rem;padding:.7rem .85rem}.nestdaq button{padding:.35rem .7rem;border-radius:.35rem;border:1px solid var(--line);background:var(--raised);color:var(--text);cursor:pointer}.nestdaq button:disabled{opacity:.5;cursor:default}.nestdaq button.primary{background:var(--run);border-color:var(--run);color:#fff}.nestdaq button.danger{background:var(--error);border-color:var(--error);color:#fff}.nestdaq input,.nestdaq select{padding:.3rem .4rem;border:1px solid var(--line);border-radius:.3rem;font:inherit}.nestdaq table{border-collapse:collapse;width:100%;font-size:.9rem}.nestdaq th,.nestdaq td{text-align:left;padding:.25rem .45rem;border-bottom:1px solid var(--raised);white-space:nowrap}.nestdaq td.num,.nestdaq th.num{text-align:right;font-variant-numeric:tabular-nums}.nestdaq-header{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;justify-content:space-between}.nestdaq-header p{margin:0;color:var(--muted);font-size:.9rem}.nestdaq-badge{display:inline-block;padding:.1rem .5rem;border-radius:1rem;font-size:.85rem;font-weight:600;color:#fff;background:var(--none)}.nestdaq-badge[data-state=RUNNING]{background:var(--run)}.nestdaq-badge[data-state=READY],.nestdaq-badge[data-state="DEVICE READY"]{background:var(--ready)}.nestdaq-badge[data-state=IDLE],.nestdaq-badge[data-state=MIXED]{background:var(--idle)}.nestdaq-badge[data-state=ERROR]{background:var(--error)}.nestdaq-run{display:grid;grid-template-columns:auto 1fr;gap:1rem 2rem;align-items:start}.nestdaq-run .numbers{display:grid;gap:.3rem}.nestdaq-run .big{font-size:2rem;font-weight:700;font-variant-numeric:tabular-nums}.nestdaq-run .controls{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center}.nestdaq-run .controls button{font-size:1.05rem;padding:.5rem 1.2rem}.nestdaq-job{margin:.5rem 0 0;padding:.4rem .6rem;border-radius:.35rem;background:var(--raised)}.nestdaq-job[data-status=failed]{background:#fbe3e1;color:var(--error)}.nestdaq-job[data-status=succeeded]{background:#e1f3e8}.nestdaq-message{margin:0;color:var(--accent)}.nestdaq-error{margin:0;color:var(--error)}.nestdaq-row{display:flex;flex-wrap:wrap;gap:.45rem;align-items:center;margin:.35rem 0}.nestdaq-graph{width:100%;overflow-x:auto}.nestdaq-graph svg{display:block}.nestdaq-graph .node rect{fill:#fff;stroke:var(--line);stroke-width:1.5}.nestdaq-graph .node[data-state=RUNNING] rect{stroke:var(--run);fill:#e8f5ed}.nestdaq-graph .node[data-state=READY] rect,.nestdaq-graph .node[data-state="DEVICE READY"] rect{stroke:var(--ready);fill:#e7f0fa}.nestdaq-graph .node[data-state=ERROR] rect{stroke:var(--error);fill:#fbe3e1}.nestdaq-graph .node[data-state=MIXED] rect,.nestdaq-graph .node[data-state=IDLE] rect{stroke:var(--idle);fill:#fbf1e1}.nestdaq-graph .node[data-selected=true] rect{stroke-width:3}.nestdaq-graph .node text{font-size:13px;fill:var(--text)}.nestdaq-graph .node text.sub{font-size:11px;fill:var(--muted)}.nestdaq-graph .edge path{fill:none;stroke:var(--muted);stroke-width:1.5}.nestdaq-graph .edge text{font-size:11px;fill:var(--muted)}.nestdaq details summary{cursor:pointer;font-weight:600}.nestdaq dialog{border:1px solid var(--line);border-radius:.6rem;padding:1rem;max-width:32rem}.nestdaq dialog label{display:grid;gap:.2rem;margin:.4rem 0}.nestdaq .events{max-height:14rem;overflow:auto;font-size:.85rem}.nestdaq .events td{white-space:normal}.nestdaq .events tr[data-outcome=failed] td,.nestdaq .events tr[data-outcome=cancelled] td{color:var(--error)}@media(max-width:700px){.nestdaq-run{grid-template-columns:1fr}}.nestdaq{box-sizing:border-box;max-width:100%;min-width:0}.nestdaq section{min-width:0;overflow-x:auto}.nestdaq-job strong{font-size:1rem}', Oe = { class: "nestdaq" }, ze = { class: "nestdaq-header" }, Se = ["data-state"], Ie = {
  key: 0,
  class: "nestdaq-error"
}, Be = {
  key: 1,
  class: "nestdaq-error"
}, Te = {
  key: 2,
  class: "nestdaq-message",
  role: "status"
}, Ae = {
  key: 3,
  class: "nestdaq-error",
  role: "alert"
}, Le = {
  class: "nestdaq-run",
  "aria-label": "ラン制御"
}, Ye = { class: "numbers" }, Ge = { class: "big" }, Xe = { class: "controls" }, He = ["disabled"], We = ["disabled"], Fe = ["disabled"], Qe = ["disabled"], Ke = { class: "nestdaq-row" }, Pe = ["data-status"], Je = { key: 0 }, Ze = { key: 1 }, et = ["disabled"], tt = { "aria-label": "プロセス" }, nt = { class: "num" }, at = ["data-state"], lt = ["onClick"], st = { key: 0 }, rt = {
  key: 0,
  style: { "margin-top": ".6rem" }
}, ot = ["data-state"], ut = { class: "num" }, dt = { class: "num" }, it = { class: "num" }, mt = { class: "num" }, vt = { class: "num" }, ct = { class: "num" }, pt = { "aria-label": "トポロジー" }, bt = { class: "nestdaq-graph" }, ft = ["width", "height"], gt = ["d"], ht = ["x", "y"], yt = ["data-state", "data-selected", "onClick"], _t = ["x", "y", "width", "height"], qt = ["x", "y"], xt = ["x", "y"], kt = ["disabled", "onClick"], wt = ["disabled", "onClick"], $t = ["disabled"], Nt = { style: { "margin-top": ".6rem" } }, Ct = ["disabled", "onClick"], Et = ["disabled"], Rt = { "aria-label": "個別コマンド" }, Ut = ["disabled"], Vt = { "aria-label": "操作の記録" }, Dt = { class: "events" }, jt = ["data-outcome"], Mt = { style: { display: "flex", gap: ".4rem", "align-items": "center" } }, Ot = { class: "nestdaq-row" }, zt = ["disabled"], St = {
  __name: "Contents",
  props: { client: { type: Object, required: !0 } },
  setup(Q) {
    const ne = Q, d = h({}), K = h(!1), f = h(!1), B = h(""), S = h(""), E = h(""), M = h(""), T = h("CONNECT"), I = h("all"), A = h(null), g = h({}), v = h(le()), y = h({ from_service: "", from_channel: "", to_service: "", to_channel: "" });
    let ae;
    function le() {
      return { service: "", channel: "", type: "push", method: "bind", address: "", transport: "", extra: "" };
    }
    const R = $(() => K.value && !!d.value.online), U = $(() => d.value.services ?? []), k = $(() => d.value.job), L = $(() => k.value?.status === "running"), se = $(() => U.value.some((a) => (a.counts?.RUNNING ?? 0) > 0)), V = $(() => d.value.topology ?? { endpoints: [], links: [] }), P = $(() => {
      const a = new Set(U.value.map((n) => n.service));
      for (const n of V.value.endpoints) a.add(n.service);
      for (const n of V.value.links)
        a.add(n.from_service), a.add(n.to_service);
      return [...a].sort();
    }), ue = $(() => U.value.reduce((a, n) => a + n.instances.length, 0));
    function de(a) {
      const n = U.value.find((u) => u.service === a);
      if (!n || !n.instances.length) return "NONE";
      const t = Object.keys(n.counts);
      return t.length === 1 ? t[0] : t.includes("ERROR") ? "ERROR" : "MIXED";
    }
    function re(a, n) {
      return V.value.endpoints.find((t) => t.service === a && t.channel === n)?.options?.type;
    }
    const Y = $(() => {
      const a = P.value, n = V.value.links.map((o) => ["pull", "sub"].includes(re(o.from_service, o.from_channel)) && ["push", "pub"].includes(re(o.to_service, o.to_channel)) ? { from: o.to_service, to: o.from_service, label: `${o.to_channel} → ${o.from_channel}`, link: o } : { from: o.from_service, to: o.to_service, label: `${o.from_channel} → ${o.to_channel}`, link: o }), t = Object.fromEntries(a.map((o) => [o, 0]));
      for (let o = 0; o < a.length; o += 1) {
        let w = !1;
        for (const c of n)
          c.from !== c.to && t[c.to] < t[c.from] + 1 && t[c.from] + 1 < a.length && (t[c.to] = t[c.from] + 1, w = !0);
        if (!w) break;
      }
      const u = {};
      for (const o of a) (u[t[o]] ??= []).push(o);
      const m = 170, x = 54, O = 110, G = 26, X = {};
      let Z = 0;
      for (const [o, w] of Object.entries(u))
        w.forEach((c, D) => {
          X[c] = { x: 10 + o * (m + O), y: 10 + D * (x + G) };
        }), Z = Math.max(Z, 10 + w.length * (x + G));
      const xe = 20 + (Math.max(0, ...Object.keys(u).map(Number)) + 1) * (m + O) - O, ke = n.map((o, w) => {
        const c = X[o.from], D = X[o.to];
        if (!c || !D) return null;
        const H = c.x + m, ee = c.y + x / 2, W = D.x, te = D.y + x / 2, we = W <= H ? `M${c.x + m / 2},${c.y + x} C${c.x + m / 2},${c.y + x + 40} ${D.x + m / 2},${D.y + x + 40} ${D.x + m / 2},${D.y + x}` : `M${H},${ee} C${H + O / 2},${ee} ${W - O / 2},${te} ${W},${te}`;
        return { key: w, d: we, label: o.label, lx: (H + W) / 2, ly: (ee + te) / 2 - 4 };
      }).filter(Boolean);
      return {
        nodes: a.map((o) => ({
          name: o,
          ...X[o],
          W: m,
          H: x,
          state: de(o),
          count: U.value.find((w) => w.service === o)?.instances.length ?? 0
        })),
        paths: ke,
        width: Math.max(xe, 200),
        height: Math.max(Z, 80)
      };
    }), ie = $(() => U.value.find((a) => a.service === M.value)?.instances ?? []);
    async function q(a, n = {}, t) {
      f.value = !0, B.value = "", S.value = "";
      try {
        const u = await ne.client.request(a, n);
        return B.value = t ? t(u) : "受け付けました。", u;
      } catch (u) {
        return S.value = u.message, null;
      } finally {
        f.value = !1;
      }
    }
    function me() {
      const a = {};
      E.value !== "" && E.value !== null && (a.run_number = Number(E.value));
      const n = a.run_number ?? d.value.run_number ?? "（未設定）";
      confirm(`ラン ${n} を開始しますか？`) && (q("start_run", a, () => "ラン開始を受け付けました。進捗は下に表示します。"), E.value = "");
    }
    function ve() {
      confirm(`ラン ${d.value.latest_run_number ?? ""} を停止しますか？`) && q("stop_run", {}, () => "ラン停止を受け付けました。");
    }
    function ce() {
      const a = Number(E.value);
      if (!Number.isInteger(a) || a < 0) {
        S.value = "ラン番号は 0 以上の整数です";
        return;
      }
      q("set_run_number", { run_number: a }, (n) => `次のラン番号を ${n.run_number} にしました。`), E.value = "";
    }
    function pe() {
      const a = I.value === "all" ? ["all"] : [I.value];
      confirm(`${T.value} を ${I.value} に送りますか？`) && q(
        "change_state",
        { command: T.value, services: a },
        (n) => `${n.command} を送りました（受信プロセス数 ${n.receivers}）。`
      );
    }
    function be() {
      g.value = {
        registry_url: d.value.registry_url ?? "",
        metrics_url: d.value.metrics_url ?? "",
        separator: d.value.separator ?? ":",
        step_timeout: d.value.step_timeout ?? 60,
        auto_increment: d.value.auto_increment ?? !0
      }, A.value?.showModal();
    }
    async function fe() {
      await q(
        "configure",
        { ...g.value, step_timeout: Number(g.value.step_timeout) },
        () => "接続設定を保存しました。"
      ) && A.value?.close();
    }
    function ge(a) {
      const { type: n = "", method: t = "", address: u = "", transport: m = "", ...x } = a.options;
      v.value = {
        service: a.service,
        channel: a.channel,
        type: n,
        method: t,
        address: u,
        transport: m,
        extra: Object.entries(x).map(([O, G]) => `${O}=${G}`).join(" ")
      };
    }
    function he() {
      const a = v.value, n = { type: a.type, method: a.method };
      a.address.trim() && (n.address = a.address.trim()), a.transport.trim() && (n.transport = a.transport.trim());
      for (const t of a.extra.split(/\s+/).filter(Boolean)) {
        const [u, ...m] = t.split("=");
        n[u] = m.join("=");
      }
      q(
        "set_endpoint",
        { service: a.service.trim(), channel: a.channel.trim(), options: n },
        () => `エンドポイント ${a.service}:${a.channel} を保存しました。次の CONNECT から有効です。`
      ).then((t) => {
        t && (v.value = le());
      });
    }
    function ye(a) {
      confirm(`エンドポイント ${a.service}:${a.channel} を削除しますか？`) && q("delete_endpoint", { service: a.service, channel: a.channel }, () => "削除しました。");
    }
    function _e() {
      q("add_link", { ...y.value }, () => "リンクを追加しました。次の CONNECT から有効です。").then((a) => {
        a && (y.value = { from_service: "", from_channel: "", to_service: "", to_channel: "" });
      });
    }
    function qe(a) {
      confirm(`リンク ${a.from_service}:${a.from_channel} → ${a.to_service}:${a.to_channel} を削除しますか？`) && q("delete_link", { ...a }, () => "リンクを削除しました。");
    }
    function oe(a) {
      return V.value.endpoints.filter((n) => n.service === a).map((n) => n.channel);
    }
    function z(a, n = 1) {
      return typeof a == "number" ? a.toFixed(n) : "–";
    }
    function J(a) {
      if (!a) return "";
      const n = new Date(a);
      return Number.isNaN(n.getTime()) ? a : n.toLocaleString();
    }
    return $e(() => {
      ae = ne.client.subscribe("nestdaq", (a) => {
        K.value = !!a.connected, "online" in a && (d.value = a);
      });
    }), Ne(() => ae?.()), (a, n) => (s(), r("article", Oe, [
      (s(), Ce(Ee("style"), null, {
        default: Re(() => [
          _(l(Ue(Me)), 1)
        ]),
        _: 1
      })),
      e("header", ze, [
        e("div", null, [
          e("h2", null, [
            n[22] || (n[22] = _("NestDAQ ", -1)),
            e("span", {
              class: "nestdaq-badge",
              "data-state": R.value ? d.value.summary : "NONE"
            }, l(R.value ? d.value.summary : K.value ? "Redis 未接続" : "ノード未接続"), 9, Se)
          ]),
          e("p", null, l(d.value.registry_url || "接続先未設定") + " · プロセス " + l(ue.value) + " 個 · 更新 " + l(J(d.value.polled_at)), 1)
        ]),
        e("button", {
          type: "button",
          onClick: be
        }, "接続設定")
      ]),
      d.value.error ? (s(), r("p", Ie, l(d.value.error), 1)) : N("", !0),
      d.value.metrics_error ? (s(), r("p", Be, l(d.value.metrics_error), 1)) : N("", !0),
      B.value ? (s(), r("p", Te, l(B.value), 1)) : N("", !0),
      S.value ? (s(), r("p", Ae, l(S.value), 1)) : N("", !0),
      e("section", Le, [
        e("div", Ye, [
          n[23] || (n[23] = e("span", null, "次のラン番号", -1)),
          e("span", Ge, l(d.value.run_number ?? "–"), 1),
          e("span", null, "最後に開始したラン: " + l(d.value.latest_run_number ?? "–"), 1)
        ]),
        e("div", null, [
          e("div", Xe, [
            e("button", {
              type: "button",
              class: "primary",
              disabled: !R.value || f.value || L.value || se.value,
              onClick: me
            }, "ラン開始", 8, He),
            e("button", {
              type: "button",
              class: "danger",
              disabled: !R.value || f.value || L.value || !se.value,
              onClick: ve
            }, "ラン停止", 8, We),
            e("label", null, [
              n[24] || (n[24] = _("番号 ", -1)),
              i(e("input", {
                "onUpdate:modelValue": n[0] || (n[0] = (t) => E.value = t),
                type: "number",
                min: "0",
                step: "1",
                style: { width: "7rem" },
                placeholder: "次の番号"
              }, null, 512), [
                [C, E.value]
              ])
            ]),
            e("button", {
              type: "button",
              disabled: !R.value || f.value || E.value === "",
              onClick: ce
            }, "設定", 8, Fe),
            e("button", {
              type: "button",
              disabled: !R.value || f.value,
              onClick: n[1] || (n[1] = (t) => q("increment_run_number", {}, (u) => `次のラン番号を ${u.run_number} にしました。`))
            }, "+1", 8, Qe)
          ]),
          e("p", Ke, "停止後に番号を 1 増やす: " + l(d.value.auto_increment ? "する" : "しない") + "（接続設定で変更）。開始は CONNECT → INIT TASK → RUN を順に送り、各段階を最大 " + l(d.value.step_timeout) + " 秒待ちます。", 1),
          k.value ? (s(), r("div", {
            key: 0,
            class: "nestdaq-job",
            "data-status": k.value.status,
            role: "status"
          }, [
            e("strong", null, l(k.value.operation === "start_run" ? "ラン開始" : "ラン停止"), 1),
            _(": " + l({ running: "実行中", succeeded: "完了", failed: "失敗", cancelled: "中止" }[k.value.status]) + " ", 1),
            k.value.status === "running" ? (s(), r("span", Je, " — " + l(k.value.step), 1)) : N("", !0),
            k.value.message ? (s(), r("span", Ze, " — " + l(k.value.message), 1)) : N("", !0),
            e("small", null, " (" + l(J(k.value.started_at)) + ")", 1),
            L.value ? (s(), r("button", {
              key: 2,
              type: "button",
              disabled: f.value,
              onClick: n[2] || (n[2] = (t) => q("cancel_job", {}, () => "待機を中止しました。"))
            }, "待機を中止", 8, et)) : N("", !0)
          ], 8, Pe)) : N("", !0)
        ])
      ]),
      e("section", tt, [
        n[28] || (n[28] = e("h3", null, "サービスとプロセス", -1)),
        e("table", null, [
          n[26] || (n[26] = e("thead", null, [
            e("tr", null, [
              e("th", null, "サービス"),
              e("th", { class: "num" }, "数"),
              e("th", null, "状態"),
              e("th")
            ])
          ], -1)),
          e("tbody", null, [
            (s(!0), r(p, null, b(U.value, (t) => (s(), r("tr", {
              key: t.service
            }, [
              e("td", null, l(t.service), 1),
              e("td", nt, l(t.instances.length), 1),
              e("td", null, [
                (s(!0), r(p, null, b(t.counts, (u, m) => (s(), r("span", {
                  key: m,
                  class: "nestdaq-badge",
                  "data-state": m,
                  style: { "margin-right": ".25rem" }
                }, l(m) + " " + l(u), 9, at))), 128))
              ]),
              e("td", null, [
                e("button", {
                  type: "button",
                  onClick: (u) => M.value = M.value === t.service ? "" : t.service
                }, l(M.value === t.service ? "閉じる" : "詳細"), 9, lt)
              ])
            ]))), 128)),
            U.value.length ? N("", !0) : (s(), r("tr", st, [...n[25] || (n[25] = [
              e("td", { colspan: "4" }, "登録されているプロセスはありません。", -1)
            ])]))
          ])
        ]),
        M.value ? (s(), r("table", rt, [
          n[27] || (n[27] = e("thead", null, [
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
            (s(!0), r(p, null, b(ie.value, (t) => (s(), r("tr", {
              key: t.instance
            }, [
              e("td", null, l(t.instance), 1),
              e("td", null, [
                e("span", {
                  class: "nestdaq-badge",
                  "data-state": t.state
                }, l(t.state), 9, ot)
              ]),
              e("td", null, l(t.host || "") + " " + l(t.ip ? `(${t.ip})` : ""), 1),
              e("td", ut, l(z(t.cpu)), 1),
              e("td", dt, l(z(t.ram)), 1),
              e("td", it, l(z(t.msg_in, 0)), 1),
              e("td", mt, l(z(t.msg_out, 0)), 1),
              e("td", vt, l(z(t.mb_in, 3)), 1),
              e("td", ct, l(z(t.mb_out, 3)), 1),
              e("td", null, l(t.updated), 1)
            ]))), 128))
          ])
        ])) : N("", !0)
      ]),
      e("section", pt, [
        n[39] || (n[39] = e("h3", null, "トポロジー", -1)),
        e("div", bt, [
          (s(), r("svg", {
            width: Y.value.width,
            height: Y.value.height + 40,
            role: "img",
            "aria-label": "サービス間の接続"
          }, [
            n[29] || (n[29] = e("defs", null, [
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
            (s(!0), r(p, null, b(Y.value.paths, (t) => (s(), r("g", {
              key: t.key,
              class: "edge"
            }, [
              e("path", {
                d: t.d,
                "marker-end": "url(#nestdaq-arrow)"
              }, null, 8, gt),
              e("text", {
                x: t.lx,
                y: t.ly,
                "text-anchor": "middle"
              }, l(t.label), 9, ht)
            ]))), 128)),
            (s(!0), r(p, null, b(Y.value.nodes, (t) => (s(), r("g", {
              key: t.name,
              class: "node",
              "data-state": t.state,
              "data-selected": M.value === t.name,
              style: { cursor: "pointer" },
              onClick: (u) => M.value = t.name
            }, [
              e("rect", {
                x: t.x,
                y: t.y,
                width: t.W,
                height: t.H,
                rx: "8"
              }, null, 8, _t),
              e("text", {
                x: t.x + 10,
                y: t.y + 21
              }, l(t.name), 9, qt),
              e("text", {
                class: "sub",
                x: t.x + 10,
                y: t.y + 40
              }, l(t.count) + " プロセス · " + l(t.state === "NONE" ? "未起動" : t.state), 9, xt)
            ], 8, yt))), 128))
          ], 8, ft))
        ]),
        e("details", null, [
          e("summary", null, "接続情報を編集（エンドポイント " + l(V.value.endpoints.length) + "・リンク " + l(V.value.links.length) + "）", 1),
          n[38] || (n[38] = e("p", null, "変更は Redis の daq_service:topology に書き込まれ、各プロセスが次に CONNECT するときに使われます。", -1)),
          e("table", null, [
            n[30] || (n[30] = e("thead", null, [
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
              (s(!0), r(p, null, b(V.value.endpoints, (t) => (s(), r("tr", {
                key: t.service + ":" + t.channel
              }, [
                e("td", null, l(t.service), 1),
                e("td", null, l(t.channel), 1),
                e("td", null, l(t.options.type), 1),
                e("td", null, l(t.options.method), 1),
                e("td", null, l(t.options.address), 1),
                e("td", null, l(Object.entries(t.options).filter(([u]) => !["type", "method", "address"].includes(u)).map(([u, m]) => `${u}=${m}`).join(" ")), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: f.value,
                    onClick: (u) => ge(t)
                  }, "編集", 8, kt),
                  e("button", {
                    type: "button",
                    disabled: f.value,
                    onClick: (u) => ye(t)
                  }, "削除", 8, wt)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: F(he, ["prevent"])
          }, [
            i(e("input", {
              "onUpdate:modelValue": n[3] || (n[3] = (t) => v.value.service = t),
              placeholder: "サービス",
              required: "",
              size: "10"
            }, null, 512), [
              [C, v.value.service]
            ]),
            i(e("input", {
              "onUpdate:modelValue": n[4] || (n[4] = (t) => v.value.channel = t),
              placeholder: "チャネル",
              required: "",
              size: "8"
            }, null, 512), [
              [C, v.value.channel]
            ]),
            i(e("select", {
              "onUpdate:modelValue": n[5] || (n[5] = (t) => v.value.type = t)
            }, [
              (s(), r(p, null, b(["push", "pull", "pub", "sub", "req", "rep", "dealer", "router", "pair"], (t) => e("option", { key: t }, l(t), 1)), 64))
            ], 512), [
              [j, v.value.type]
            ]),
            i(e("select", {
              "onUpdate:modelValue": n[6] || (n[6] = (t) => v.value.method = t)
            }, [...n[31] || (n[31] = [
              e("option", null, "bind", -1),
              e("option", null, "connect", -1)
            ])], 512), [
              [j, v.value.method]
            ]),
            i(e("input", {
              "onUpdate:modelValue": n[7] || (n[7] = (t) => v.value.address = t),
              placeholder: "address（任意）",
              size: "14"
            }, null, 512), [
              [C, v.value.address]
            ]),
            i(e("input", {
              "onUpdate:modelValue": n[8] || (n[8] = (t) => v.value.transport = t),
              placeholder: "transport（任意）",
              size: "8"
            }, null, 512), [
              [C, v.value.transport]
            ]),
            i(e("input", {
              "onUpdate:modelValue": n[9] || (n[9] = (t) => v.value.extra = t),
              placeholder: "その他 例: autoSubChannel=true",
              size: "24"
            }, null, 512), [
              [C, v.value.extra]
            ]),
            e("button", {
              type: "submit",
              disabled: !R.value || f.value
            }, "エンドポイントを保存", 8, $t)
          ], 32),
          e("table", Nt, [
            n[32] || (n[32] = e("thead", null, [
              e("tr", null, [
                e("th", null, "接続元"),
                e("th", null, "接続先"),
                e("th")
              ])
            ], -1)),
            e("tbody", null, [
              (s(!0), r(p, null, b(V.value.links, (t) => (s(), r("tr", {
                key: `${t.from_service}:${t.from_channel},${t.to_service}:${t.to_channel}`
              }, [
                e("td", null, l(t.from_service) + ":" + l(t.from_channel), 1),
                e("td", null, l(t.to_service) + ":" + l(t.to_channel), 1),
                e("td", null, [
                  e("button", {
                    type: "button",
                    disabled: f.value,
                    onClick: (u) => qe(t)
                  }, "削除", 8, Ct)
                ])
              ]))), 128))
            ])
          ]),
          e("form", {
            class: "nestdaq-row",
            onSubmit: F(_e, ["prevent"])
          }, [
            i(e("select", {
              "onUpdate:modelValue": n[10] || (n[10] = (t) => y.value.from_service = t),
              required: ""
            }, [
              n[33] || (n[33] = e("option", {
                value: "",
                disabled: ""
              }, "接続元サービス", -1)),
              (s(!0), r(p, null, b(P.value, (t) => (s(), r("option", { key: t }, l(t), 1))), 128))
            ], 512), [
              [j, y.value.from_service]
            ]),
            i(e("select", {
              "onUpdate:modelValue": n[11] || (n[11] = (t) => y.value.from_channel = t),
              required: ""
            }, [
              n[34] || (n[34] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (s(!0), r(p, null, b(oe(y.value.from_service), (t) => (s(), r("option", { key: t }, l(t), 1))), 128))
            ], 512), [
              [j, y.value.from_channel]
            ]),
            n[37] || (n[37] = _(" → ", -1)),
            i(e("select", {
              "onUpdate:modelValue": n[12] || (n[12] = (t) => y.value.to_service = t),
              required: ""
            }, [
              n[35] || (n[35] = e("option", {
                value: "",
                disabled: ""
              }, "接続先サービス", -1)),
              (s(!0), r(p, null, b(P.value, (t) => (s(), r("option", { key: t }, l(t), 1))), 128))
            ], 512), [
              [j, y.value.to_service]
            ]),
            i(e("select", {
              "onUpdate:modelValue": n[13] || (n[13] = (t) => y.value.to_channel = t),
              required: ""
            }, [
              n[36] || (n[36] = e("option", {
                value: "",
                disabled: ""
              }, "チャネル", -1)),
              (s(!0), r(p, null, b(oe(y.value.to_service), (t) => (s(), r("option", { key: t }, l(t), 1))), 128))
            ], 512), [
              [j, y.value.to_channel]
            ]),
            e("button", {
              type: "submit",
              disabled: !R.value || f.value
            }, "リンクを追加", 8, Et)
          ], 32)
        ])
      ]),
      e("section", Rt, [
        e("details", null, [
          n[41] || (n[41] = e("summary", null, "状態遷移コマンドを個別に送る", -1)),
          e("form", {
            class: "nestdaq-row",
            onSubmit: F(pe, ["prevent"])
          }, [
            i(e("select", {
              "onUpdate:modelValue": n[14] || (n[14] = (t) => T.value = t)
            }, [
              (s(!0), r(p, null, b(d.value.commands ?? [], (t) => (s(), r("option", { key: t }, l(t), 1))), 128))
            ], 512), [
              [j, T.value]
            ]),
            i(e("select", {
              "onUpdate:modelValue": n[15] || (n[15] = (t) => I.value = t)
            }, [
              n[40] || (n[40] = e("option", { value: "all" }, "all", -1)),
              (s(!0), r(p, null, b(U.value, (t) => (s(), r("option", {
                key: t.service
              }, l(t.service), 1))), 128))
            ], 512), [
              [j, I.value]
            ]),
            e("button", {
              type: "submit",
              disabled: !R.value || f.value || L.value
            }, "送信", 8, Ut)
          ], 32),
          n[42] || (n[42] = e("p", null, "END はプロセスを終了させます。待機はしないので、結果は上の状態表で確認してください。", -1))
        ])
      ]),
      e("section", Vt, [
        n[43] || (n[43] = e("h3", null, "このプラグインが行った操作", -1)),
        e("div", Dt, [
          e("table", null, [
            e("tbody", null, [
              (s(!0), r(p, null, b(d.value.events ?? [], (t, u) => (s(), r("tr", {
                key: u,
                "data-outcome": t.outcome
              }, [
                e("td", null, l(J(t.at)), 1),
                e("td", null, l(t.action), 1),
                e("td", null, l(t.outcome), 1),
                e("td", null, l(t.detail), 1)
              ], 8, jt))), 128))
            ])
          ])
        ]),
        n[44] || (n[44] = e("p", null, [
          _("誰が操作したかを含む全記録は、このページを開いたノードの "),
          e("a", {
            href: "/api/operation-log",
            target: "_blank"
          }, "操作ログ"),
          _(" にあります。")
        ], -1))
      ]),
      e("dialog", {
        ref_key: "settingsDialog",
        ref: A,
        "aria-label": "NestDAQ 接続設定"
      }, [
        e("form", {
          onSubmit: F(fe, ["prevent"])
        }, [
          e("label", null, [
            n[45] || (n[45] = _("daq_service の Redis", -1)),
            i(e("input", {
              "onUpdate:modelValue": n[16] || (n[16] = (t) => g.value.registry_url = t),
              required: "",
              placeholder: "redis://127.0.0.1:6379/0"
            }, null, 512), [
              [C, g.value.registry_url]
            ])
          ]),
          e("label", null, [
            n[46] || (n[46] = _("メトリクスの Redis（空欄で読まない）", -1)),
            i(e("input", {
              "onUpdate:modelValue": n[17] || (n[17] = (t) => g.value.metrics_url = t),
              placeholder: "redis://127.0.0.1:6379/1"
            }, null, 512), [
              [C, g.value.metrics_url]
            ])
          ]),
          e("label", null, [
            n[47] || (n[47] = _("区切り文字", -1)),
            i(e("input", {
              "onUpdate:modelValue": n[18] || (n[18] = (t) => g.value.separator = t),
              maxlength: "3",
              size: "3"
            }, null, 512), [
              [C, g.value.separator]
            ])
          ]),
          e("label", null, [
            n[48] || (n[48] = _("各段階の待ち時間（秒）", -1)),
            i(e("input", {
              "onUpdate:modelValue": n[19] || (n[19] = (t) => g.value.step_timeout = t),
              type: "number",
              min: "1",
              max: "3600"
            }, null, 512), [
              [C, g.value.step_timeout]
            ])
          ]),
          e("label", Mt, [
            i(e("input", {
              "onUpdate:modelValue": n[20] || (n[20] = (t) => g.value.auto_increment = t),
              type: "checkbox"
            }, null, 512), [
              [Ve, g.value.auto_increment]
            ]),
            n[49] || (n[49] = _(" 停止後にラン番号を 1 増やす", -1))
          ]),
          e("div", Ot, [
            e("button", {
              type: "submit",
              class: "primary",
              disabled: f.value
            }, "保存", 8, zt),
            e("button", {
              type: "button",
              onClick: n[21] || (n[21] = (t) => A.value.close())
            }, "閉じる")
          ])
        ], 32)
      ], 512)
    ]));
  }
};
function Tt(Q) {
  return De({
    setup() {
      return () => je(St, { client: Q });
    }
  });
}
export {
  Tt as mount
};
