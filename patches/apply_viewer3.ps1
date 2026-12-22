$ErrorActionPreference = "Stop"
function Write-File($p,$c){ $d=Split-Path $p; if($d -and !(Test-Path $d)){New-Item -ItemType Directory -Force $d|Out-Null}; [IO.File]::WriteAllText((Join-Path $PWD $p),$c,(New-Object Text.UTF8Encoding $true)) }
Write-File 'src/atlas/web/index.html' @'
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atlas slice viewer</title>
<style>
  :root { --bg:#fafaf7; --fg:#1d1d1b; --muted:#6b6b66; --card:#fff; --line:#dedcd4; --accent:#1f5eff; --ok:#1a7f4b; --warn:#b45309; --bad:#b42318; }
  @media (prefers-color-scheme: dark) { :root { --bg:#161614; --fg:#ecebe6; --muted:#9a9a93; --card:#1f1f1c; --line:#33332f; --accent:#7aa2ff; --ok:#4cc38a; --warn:#f0a35b; --bad:#ff7b72; } }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--bg); color:var(--fg); font:15px/1.5 system-ui, sans-serif; }
  main { max-width:1100px; margin:0 auto; padding:20px 16px 48px; }
  h1 { font-size:20px; margin:0 0 4px; } .sub { color:var(--muted); margin:0 0 16px; }
  form { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px; }
  input[type=text] { flex:1 1 320px; padding:10px 12px; border:1px solid var(--line); border-radius:8px; background:var(--card); color:var(--fg); font:inherit; }
  select, button { padding:10px 12px; border:1px solid var(--line); border-radius:8px; background:var(--card); color:var(--fg); font:inherit; }
  button.primary { background:var(--accent); color:#fff; border-color:var(--accent); cursor:pointer; }
  .grid { display:grid; grid-template-columns: minmax(0,1fr) minmax(0,1fr); gap:16px; }
  @media (max-width:800px) { .grid { grid-template-columns:1fr; } }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; margin-bottom:16px; }
  .card h2 { font-size:13px; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); margin:0 0 8px; }
  .answer { font-size:22px; font-weight:600; } .abstain { color:var(--warn); }
  .badge { display:inline-block; padding:2px 8px; border-radius:99px; font-size:12px; border:1px solid var(--line); margin-right:6px; }
  .ok { color:var(--ok); border-color:var(--ok); } .bad { color:var(--bad); border-color:var(--bad); }
  .stage { position:relative; display:inline-block; max-width:100%; }
  .stage img { max-width:100%; height:auto; display:block; border:1px solid var(--line); border-radius:6px; }
  .box { position:absolute; border:2px solid var(--accent); background:rgba(31,94,255,.14); pointer-events:none; }
  .box.cite { border-color:var(--ok); background:rgba(26,127,75,.18); }
  .ev { border-top:1px solid var(--line); padding:8px 0; cursor:pointer; } .ev:first-of-type { border-top:0; }
  .ev small { color:var(--muted); display:block; } .ev:hover { background:rgba(127,127,127,.08); }
  table { border-collapse:collapse; width:100%; font-size:13px; } td, th { text-align:left; padding:3px 6px; border-bottom:1px solid var(--line); }
  .legend { font-size:12px; color:var(--muted); margin-top:6px; }
</style>
</head>
<body>
<main>
  <h1 id="title">Atlas</h1>
  <p class="sub" id="subtitle"></p>
  <form id="f">
    <input type="text" id="q" placeholder="Ask about a document, e.g. What is the total amount due on invoice INV-…?" required>
    <select id="groups" title="Caller scope (demonstration only: the browser declares its scope)"></select>
    <button class="primary" type="submit">Ask</button>
  </form>
  <div id="out" hidden>
    <div class="grid">
      <div>
        <div class="card"><h2>Answer</h2><div id="answer"></div><div id="badges" style="margin-top:8px"></div></div>
        <div class="card"><h2 id="evtitle">Evidence (click to show on page)</h2><div id="evidence"></div></div>
        <div class="card"><h2>Trace</h2><div id="trace"></div></div>
      </div>
      <div class="card"><h2 id="pagetitle">Page</h2><div class="stage" id="stage"></div>
        <div class="legend"><span style="color:var(--accent)">■</span> retrieved region &nbsp; <span style="color:var(--ok)">■</span> cited line</div></div>
    </div>
  </div>
</main>
<script>
const $ = id => document.getElementById(id);
let current = null, groups = "demo";
const FALLBACK = {title:"Atlas slice viewer", subtitle:"", placeholder:"Ask a question", scopes:["demo","demo,restricted"], default_scope:"demo"};
async function initUi() {
  let ui = FALLBACK;
  try { const r = await fetch("/ui-config"); if (r.ok) ui = await r.json(); } catch (e) {}
  $("title").textContent = ui.title; document.title = ui.title; $("subtitle").textContent = ui.subtitle;
  $("q").placeholder = ui.placeholder;
  $("groups").innerHTML = ui.scopes.map(s => `<option value="${esc(s)}">scope: ${esc(s.split(",").join(" + "))}</option>`).join("");
  let pick = ui.default_scope;
  try { const s = new URLSearchParams(location.search).get("scope"); if (s && ui.scopes.includes(s.replace(/ /g, "+"))) pick = s.replace(/ /g, "+"); } catch (e) {}
  $("groups").value = pick; groups = pick;
}
initUi();

function esc(s){ return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

function showPage(doc, page, regions) {
  $("pagetitle").textContent = `${doc} · page ${page}`;
  const stage = $("stage");
  stage.innerHTML = "";
  const img = new Image();
  img.alt = `Page ${page} of ${doc}`;
  img.onerror = () => { stage.textContent = "Page image unavailable for this scope."; };
  img.onload = () => {
    for (const r of regions) {
      const d = document.createElement("div");
      d.className = "box" + (r.cite ? " cite" : "");
      d.style.left = r.bbox[0]*100 + "%"; d.style.top = r.bbox[1]*100 + "%";
      d.style.width = (r.bbox[2]-r.bbox[0])*100 + "%"; d.style.height = (r.bbox[3]-r.bbox[1])*100 + "%";
      stage.appendChild(d);
    }
  };
  stage.appendChild(img);
  fetch(`/pages/${doc}/${page}.png`, {headers:{"X-Atlas-Groups":groups}})
    .then(r => { if (!r.ok) throw 0; return r.blob(); })
    .then(b => { img.src = URL.createObjectURL(b); })
    .catch(() => { stage.textContent = "Page image unavailable for this scope."; });
}

function regionsFor(doc, page) {
  const out = current.evidence.filter(e => e.doc_id === doc && e.page === page && e.role !== "parent").map(e => ({bbox:e.bbox}));
  for (const c of current.citations) if (c.doc_id === doc && c.page === page) out.push({bbox:c.bbox, cite:true});
  return out;
}

$("f").addEventListener("submit", async ev => {
  ev.preventDefault();
  groups = $("groups").value;
  const res = await fetch("/query", {method:"POST", headers:{"Content-Type":"application/json","X-Atlas-Groups":groups},
    body: JSON.stringify({question:$("q").value, mode:"hybrid", use_cache:false})});
  if (!res.ok) { alert("Request failed: " + res.status); return; }
  const r = current = await res.json();
  $("out").hidden = false;
  $("answer").innerHTML = r.abstained
    ? `<span class="abstain">No answer</span> <small>(${esc(r.abstain_reason)})</small>`
    : `<span class="answer">${esc(r.answer)}</span>`;
  const v = r.validation;
  $("badges").innerHTML =
    `<span class="badge ${v.structural_ok?'ok':'bad'}">citation structure ${v.structural_ok?'ok':'—'}</span>` +
    `<span class="badge ${v.semantic_ok?'ok':'bad'}">citation supports answer ${v.semantic_ok?'ok':'—'}</span>` +
    `<span class="badge">${esc(r.mode)}</span><span class="badge">${esc(r.answerer)}</span>`;
  $("evtitle").textContent = r.abstained
    ? "Closest text found (not used: nothing supported an answer)" : "Evidence (click to show on page)";
  const shown = r.evidence.map((e,i) => [e,i]).filter(([e]) => e.role !== "parent");
  const extra = r.evidence.length - shown.length;
  $("evidence").innerHTML = shown.length ? shown.map(([e,i]) =>
    `<div class="ev" data-i="${i}"><b>${esc(e.doc_id)} · p${e.page}</b> · page rank ${e.page_rank}
     <small>${esc(Object.entries(e.branch_ranks).map(([k,v]) => k+' #'+v).join(' · '))}</small>${esc(e.text.slice(0,160))}…</div>`).join("") + (extra ? `<small>+ ${extra} neighbouring text chunks read for context</small>` : "")
    : "<small>No authorized evidence retrieved.</small>";
  document.querySelectorAll(".ev").forEach(el => el.addEventListener("click", () => {
    const e = r.evidence[+el.dataset.i]; showPage(e.doc_id, e.page, regionsFor(e.doc_id, e.page));
  }));
  const t = r.timings_ms;
  $("trace").innerHTML = "<table>" + Object.entries(t).map(([k,v]) => `<tr><td>${esc(k)}</td><td>${v} ms</td></tr>`).join("") +
    `<tr><td>support coverage</td><td>${r.support_coverage}</td></tr><tr><td>corpus version</td><td>${esc(r.corpus_version.slice(0,12))}</td></tr></table>`;
  if (r.citations.length) showPage(r.citations[0].doc_id, r.citations[0].page, regionsFor(r.citations[0].doc_id, r.citations[0].page));
  else if (r.evidence.length && !r.abstained) showPage(r.evidence[0].doc_id, r.evidence[0].page, regionsFor(r.evidence[0].doc_id, r.evidence[0].page));
  else { $("stage").textContent = ""; $("pagetitle").textContent = "Page"; }
});
</script>
</body>
</html>

'@
Write-Host "Viewer: refused answers now label their evidence as unused. Done."
