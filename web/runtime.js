// Small renderer for the canvas page templates, plus data loading and sign-in.
(function () {
  const { h, render, Component } = window.preact;

  class DCLogic {
    constructor(props) { this.props = props || {}; this.state = {}; }
    setState(patch) { Object.assign(this.state, patch); this.redraw && this.redraw(); }
  }

  const get = (scope, path) => path.trim().split(".").reduce((o, k) => (o == null ? o : o[k]), scope);
  const fill = (text, scope) => {
    const whole = /^\{\{([^}]*)\}\}$/.exec(text);
    if (whole) return get(scope, whole[1]);
    return text.replace(/\{\{([^}]*)\}\}/g, (_, p) => { const v = get(scope, p); return v == null ? "" : v; });
  };

  function nodes(list, scope) {
    const out = [];
    for (const n of list) {
      if (typeof n === "string") { out.push(fill(n, scope)); continue; }
      const [tag, attrs, kids] = n;
      if (tag === "sc-if") { if (fill(attrs.value, scope)) out.push(...nodes(kids, scope)); continue; }
      if (tag === "sc-for") {
        for (const item of fill(attrs.list, scope) || []) out.push(...nodes(kids, { ...scope, [attrs.as]: item }));
        continue;
      }
      const props = {};
      const typing = tag === "textarea" || (tag === "input" && !["checkbox", "radio"].includes(attrs.type));
      for (const name in attrs) {
        const value = fill(attrs[name], scope);
        if (name === "onchange") props[typing ? "onInput" : "onChange"] = value;
        else if (name === "onclick") props.onClick = value;
        else if (name === "onsubmit") props.onSubmit = value;
        else if (name === "viewbox") props.viewBox = value;
        else if (!name.startsWith("hint-")) props[name] = value;
      }
      out.push(h(tag, props, ...nodes(kids, scope)));
    }
    return out;
  }

  // ---------------------------------------------------------------- sign-in

  const PW = "bml-password";
  const stored = () => { try { return sessionStorage.getItem(PW) || ""; } catch { return ""; } };
  const keep = (v) => { try { v ? sessionStorage.setItem(PW, v) : sessionStorage.removeItem(PW); } catch {} };
  const headers = () => (stored() ? { "x-app-password": encodeURIComponent(stored()) } : {});

  async function loadState() {
    try {
      let res = await fetch("/api/state", { headers: headers() });
      if (res.status === 401 || res.status === 429) { keep(""); res = await fetch("/api/state"); }
      return await res.json();
    } catch {
      return { owner: false, storage: false, password: false, error: "offline", models: [], decisions: [] };
    }
  }

  async function save(kind, item) {
    try {
      const res = await fetch("/api/" + kind, { method: "POST", headers: { ...headers(), "content-type": "application/json" }, body: JSON.stringify(item) });
      if (res.ok) return true;
      alert((await res.json()).error || "Could not save.");
    } catch {
      alert("Could not reach the server. Nothing was saved.");
    }
    return false;
  }

  function accessBar(state, page) {
    const bar = document.getElementById("access");
    const say = (text) => { const s = document.createElement("span"); s.textContent = text; bar.append(s); };
    const button = (text, onclick) => { const b = document.createElement("button"); b.type = "button"; b.textContent = text; b.onclick = onclick; bar.append(b); };
    if (state.error) say("Saved entries could not be loaded (" + state.error + ").");
    if (state.owner) {
      say("Signed in. Private entries are shown.");
      button("Sign out", () => { keep(""); location.reload(); });
      return;
    }
    if (!state.password || !state.storage) { say("Read-only: saving is not set up yet."); return; }
    if (page === "add" || page === "decisions") say("Sign in to save. Nothing is kept without it.");
    const form = document.createElement("form");
    form.innerHTML = '<input type="password" aria-label="Password" placeholder="Password" required><button type="submit">Sign in</button><span role="alert"></span>';
    form.onsubmit = async (e) => {
      e.preventDefault();
      const value = form.querySelector("input").value;
      const res = await fetch("/api/state", { headers: { "x-app-password": encodeURIComponent(value) } });
      if (res.ok) { keep(value); location.reload(); }
      else form.querySelector("span").textContent = (await res.json()).error;
    };
    bar.append(form);
  }

  // ---------------------------------------------------------------- data

  const pick = (keys) => (m) => Object.fromEntries(keys.map((k) => [k, m[k]]));
  const VIEWS = {
    full: (m) => m,
    main: (m) => ({ ...pick(["id", "name", "summary", "evidence", "scope", "evidenceNote", "layer", "sectors", "involves", "valueStreams", "glyph", "verified", "reviewBy"])(m),
      sources: m.sources.length, hasNotes: Boolean(m.notes && m.notes.length) || m.cases.some((c) => c.layer === "private") }),
    matcher: pick(["id", "name", "summary", "evidence", "scope", "layer", "valueStreams", "match", "reg", "track", "works", "breaks", "sectors"]),
    premortem: pick(["id", "name", "evidence", "layer", "risks", "breaks"]),
    names: pick(["id", "name", "evidence", "layer"]),
    transplant: pick(["id", "name", "sectors", "facts", "evidence", "layer"]),
  };

  window.BML = {
    save,
    async start(page) {
      const [library, state] = await Promise.all([fetch("/library.json").then((r) => r.json()), loadState()]);
      const byId = new Map(library.models.map((m) => [m.id, m]));
      for (const m of state.models) byId.set(m.id, m);
      const models = [...byId.values()];
      const decisions = [...library.decisions, ...state.decisions];
      accessBar(state, page);
      if (!window.PAGE) return;
      const data = (kind) =>
        kind === "META" ? library.meta : kind === "TRANSPLANTS" ? library.transplants : kind === "DECISIONS" ? decisions : models.map(VIEWS[kind]);
      const Logic = window.PAGE(DCLogic, data);
      const logic = new Logic({});
      const tree = window.TEMPLATE;
      class Page extends Component {
        componentDidMount() { logic.redraw = () => this.forceUpdate(); }
        render() { return h("div", null, ...nodes(tree, logic.renderVals())); }
      }
      const root = document.getElementById("root");
      root.textContent = "";
      render(h(Page), root);
    },
  };
})();
