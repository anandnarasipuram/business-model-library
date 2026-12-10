window.TEMPLATE = [];
(async () => {
  const rows = await fetch("/companies.json").then((r) => r.json());
  const q = document.getElementById("cq"), seg = document.getElementById("cseg"), map = document.getElementById("cmap");
  for (const s of [...new Set(rows.map((r) => r.Segment).filter(Boolean))].sort()) seg.add(new Option(s, s));
  const cols = ["Company", "Country", "Segment", "Catalogue model", "Profit evidence", "Products or offering", "Business model (as stated in the source)", "Why it is listed", "Source"];
  const head = document.querySelector("#ctable thead tr");
  for (const c of cols) { const th = document.createElement("th"); th.textContent = c; head.append(th); }
  function draw() {
    const needle = q.value.trim().toLowerCase();
    const shown = rows.filter((r) => {
      const unmapped = r["Catalogue model"].startsWith("Not mapped");
      return (!needle || Object.values(r).join(" ").toLowerCase().includes(needle)) &&
        (!seg.value || r.Segment === seg.value) && (!map.value || (map.value === "no") === unmapped);
    });
    document.getElementById("ccount").textContent = shown.length + " of " + rows.length + " companies";
    const body = document.querySelector("#ctable tbody");
    body.textContent = "";
    for (const r of shown) {
      const tr = body.insertRow();
      for (const c of cols) {
        const td = tr.insertCell();
        if (c === "Source" && /^https?:\/\//.test(r[c])) {
          const a = document.createElement("a"); a.href = r[c]; a.textContent = "open"; a.target = "_blank"; a.rel = "noopener"; td.append(a);
        } else td.textContent = r[c];
      }
    }
  }
  for (const el of [q, seg, map]) el.addEventListener("input", draw);
  draw();
})();
