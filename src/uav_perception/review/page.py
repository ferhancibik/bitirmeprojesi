"""FR_021 inceleme arayuzunun tek sayfasi.

Sayfa bilerek tek dosyada ve disaridan hicbir sey yuklemiyor (font, betik,
bicem). Sebep: arac cevrimdisi bir makinede, sunum veya degerlendirme sirasinda
acilabilmeli.

NFR_008 (renk tek basina tasiyici olmamali) bu sayfada su sekilde karsilaniyor:
her karar renkli bir rozetin YANINDA tam metniyle yaziliyor, kutularin ustune
sinif ve karar metni basiliyor, ret gerekceleri harfi harfine gosteriliyor.
Renk yalnizca ayni bilgiyi hizlandirmak icin var.
"""

PAGE_HTML = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Oturum inceleme — FR_021</title>
<style>
  :root{
    --zemin:#15161a; --panel:#1d1f25; --cizgi:#2e313a; --yazi:#e7e8ec;
    --soluk:#9aa0ad; --vurgu:#5bc8a0; --uyari:#e0a33e; --ret:#e06c6c;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--zemin);color:var(--yazi);
       font:14px/1.5 "Segoe UI",system-ui,sans-serif}
  header{padding:10px 16px;border-bottom:1px solid var(--cizgi);
         display:flex;gap:16px;align-items:baseline;flex-wrap:wrap}
  header h1{font-size:15px;margin:0;font-weight:600}
  header .alt{color:var(--soluk);font-size:12px}
  .kafes{display:grid;grid-template-columns:210px 1fr 380px;height:calc(100vh - 47px)}
  .sutun{overflow-y:auto;padding:12px}
  .sutun+.sutun{border-left:1px solid var(--cizgi)}
  h2{font-size:12px;text-transform:uppercase;letter-spacing:.08em;
     color:var(--soluk);margin:16px 0 8px;font-weight:600}
  h2:first-child{margin-top:0}
  .kare-satir{display:flex;gap:8px;align-items:center;padding:5px 7px;
              border-radius:5px;cursor:pointer;border:1px solid transparent}
  .kare-satir:hover{background:#23262e}
  .kare-satir.secili{background:#262a33;border-color:var(--vurgu)}
  .kare-satir .no{font-variant-numeric:tabular-nums;color:var(--soluk);min-width:26px}
  .kare-satir .ozet{font-size:12px;color:var(--soluk)}
  .tuval-kutu{position:relative;display:inline-block;max-width:100%}
  canvas{max-width:100%;height:auto;border:1px solid var(--cizgi);border-radius:6px;display:block}
  .gezinme{display:flex;gap:8px;align-items:center;margin-bottom:10px;flex-wrap:wrap}
  button{background:var(--panel);color:var(--yazi);border:1px solid var(--cizgi);
         border-radius:5px;padding:5px 11px;cursor:pointer;font:inherit}
  button:hover{border-color:var(--vurgu)}
  button:disabled{opacity:.4;cursor:default}
  select{background:var(--panel);color:var(--yazi);border:1px solid var(--cizgi);
         border-radius:5px;padding:4px 8px;font:inherit}
  input[type=range]{flex:1;min-width:120px}
  .kart{background:var(--panel);border:1px solid var(--cizgi);
        border-radius:6px;padding:10px 12px;margin-bottom:10px}
  .satir{display:flex;justify-content:space-between;gap:10px;padding:3px 0}
  .satir .ad{color:var(--soluk)}
  .satir .deg{text-align:right;font-variant-numeric:tabular-nums}
  .rozet{display:inline-block;padding:1px 7px;border-radius:999px;
         font-size:11px;border:1px solid currentColor;margin-right:6px}
  .iyi{color:var(--vurgu)} .orta{color:var(--uyari)} .zayif{color:var(--ret)}
  .karar{padding:7px 0;border-bottom:1px solid var(--cizgi)}
  .karar:last-child{border-bottom:none}
  .karar .bas{display:flex;justify-content:space-between;gap:8px}
  .karar .met{color:var(--soluk);font-size:12px}
  .bos{color:var(--soluk);font-style:italic}
  code{background:#000;padding:1px 5px;border-radius:3px;font-size:12px;
       word-break:break-all}
  .ham{display:grid;grid-template-columns:1fr auto;gap:1px 10px;font-size:12px}
  .ham .ad{color:var(--soluk)}
  .ham .deg{text-align:right;font-variant-numeric:tabular-nums}
  .not{font-size:12px;color:var(--soluk);margin-top:6px}
</style>
</head>
<body>
<header>
  <h1>Oturum inceleme</h1>
  <select id="oturum-sec" aria-label="Oturum"></select>
  <span class="alt" id="ust-ozet">yükleniyor…</span>
  <span class="alt">Bu arayüz yalnızca okur; kapalıyken çekirdek işleme sürer (FR_021).</span>
</header>

<div class="kafes">
  <div class="sutun" id="sol">
    <h2>Kareler</h2>
    <div id="kare-listesi"></div>
  </div>

  <div class="sutun" id="orta">
    <div class="gezinme">
      <button id="geri">‹ önceki</button>
      <button id="ileri">sonraki ›</button>
      <input type="range" id="kaydirici" min="0" value="0">
      <span id="kare-etiket" class="alt"></span>
    </div>
    <div class="tuval-kutu"><canvas id="tuval"></canvas></div>
    <div class="not" id="tuval-not"></div>
  </div>

  <div class="sutun" id="sag">
    <h2>Kare durumu</h2><div class="kart" id="kart-kare"></div>
    <h2>Nesne kararları</h2><div class="kart" id="kart-nesne"></div>
    <h2>Konum</h2><div class="kart" id="kart-konum"></div>
    <h2>Referans eşleşmesi</h2><div class="kart" id="kart-referans"></div>
    <h2>Kanıt vektörü</h2><div class="kart" id="kart-kanit"></div>
    <h2>İzlenebilirlik</h2><div class="kart" id="kart-kosu"></div>
  </div>
</div>

<script>
const S = { oturum:null, kareler:[], indeks:0, ayrinti:null, resim:new Image() };
const $ = (id) => document.getElementById(id);
const esc = (t) => String(t ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const say = (v, n=3) => (v === null || v === undefined) ? "—" : (typeof v === "number" ? v.toFixed(n) : esc(v));

function derecesinifi(d){ return d === "IYI" ? "iyi" : d === "ORTA" ? "orta" : d === "ZAYIF" ? "zayif" : ""; }

async function al(u){ const r = await fetch(u); if(!r.ok) throw new Error((await r.json()).hata || r.status); return r.json(); }

async function basla(){
  const liste = await al("/api/sessions");
  if(!liste.length){ $("ust-ozet").textContent = "veritabanında oturum yok"; return; }
  // En cok kareli oturum varsayilan: birden fazla oturum kayitliysa kullanici
  // genellikle gercek olani inceler, birim test duzenegini degil.
  liste.sort((a, b) => b.kare_sayisi - a.kare_sayisi);
  $("oturum-sec").innerHTML = liste.map(o =>
    `<option value="${esc(o.session_id)}">${esc(o.session_id)} (${o.kare_sayisi} kare)</option>`).join("");
  $("oturum-sec").onchange = (e) => yukle(e.target.value);
  await yukle(liste[0].session_id);
}

async function yukle(sid){
  S.oturum = await al("/api/session/" + encodeURIComponent(sid));
  S.kareler = await al("/api/session/" + encodeURIComponent(sid) + "/frames");
  $("ust-ozet").textContent =
    `${sid} · ${S.oturum.kare_sayisi} kare · ${S.oturum.gozlem_sayisi} gözlem · ` +
    `${S.oturum.referanslar.length} referans · ${S.oturum.cekinme_toplami} çekinme`;
  $("kaydirici").max = S.kareler.length - 1;
  cizListe();
  kosuKarti();
  await git(0);
}

function cizListe(){
  $("kare-listesi").innerHTML = S.kareler.map((k, i) => {
    const u = k.uyarilar.length ? " · " + k.uyarilar.join(", ") : "";
    return `<div class="kare-satir ${i === S.indeks ? "secili" : ""}" data-i="${i}">
      <span class="no">${k.sira_no}</span>
      <span class="ozet">${k.gozlem_sayisi} nesne${u}</span>
      <span class="rozet ${derecesinifi(k.derece)}">${esc(k.derece || "—")}</span>
    </div>`;
  }).join("");
  [...document.querySelectorAll(".kare-satir")].forEach(el =>
    el.onclick = () => git(+el.dataset.i));
}

async function git(i){
  if(i < 0 || i >= S.kareler.length) return;
  S.indeks = i;
  const k = S.kareler[i];
  S.ayrinti = await al("/api/frame/" + k.frame_id);
  $("kaydirici").value = i;
  $("kare-etiket").textContent = `${i + 1} / ${S.kareler.length} — ${S.ayrinti.frame_url}`;
  $("geri").disabled = i === 0;
  $("ileri").disabled = i === S.kareler.length - 1;
  [...document.querySelectorAll(".kare-satir")].forEach((el, j) =>
    el.classList.toggle("secili", j === i));
  document.querySelector(".kare-satir.secili")?.scrollIntoView({block:"nearest"});
  S.resim.onload = ciz;
  S.resim.src = "/api/frame/" + k.frame_id + "/image";
  paneller();
}

function ciz(){
  const d = S.ayrinti, c = $("tuval"), x = c.getContext("2d");
  c.width = d.image_width; c.height = d.image_height;
  x.drawImage(S.resim, 0, 0, c.width, c.height);
  x.lineWidth = 2; x.font = "13px Segoe UI, sans-serif"; x.textBaseline = "bottom";
  for(const g of d.gozlemler){
    const [x1, y1, x2, y2] = g.box;
    const renk = g.cls === 1 ? "#e06c6c" : g.cls === 0 ? "#5bc8a0" : "#e0a33e";
    x.strokeStyle = renk; x.strokeRect(x1, y1, x2 - x1, y2 - y1);
    // NFR_008: kutunun uzerine sinif ve karar METNI de basiliyor; renk tek
    // basina tasiyici degil.
    let et = g.cls_text.split(" ")[0];
    if(g.moving_status === 1) et += " · hareketli";
    else if(g.moving_status === 0) et += " · sabit";
    x.fillStyle = "rgba(0,0,0,.72)";
    const w = x.measureText(et).width + 8;
    x.fillRect(x1, Math.max(0, y1 - 17), w, 17);
    x.fillStyle = renk; x.fillText(et, x1 + 4, Math.max(15, y1 - 2));
  }
  // Referans eslesmesi bulunduysa kutusu kesik cizgiyle; bulunamayanin kutusu yok.
  x.setLineDash([6, 4]); x.strokeStyle = "#8ab4f8";
  for(const e of d.eslesmeler){
    if(e.found && e.box){
      const [x1, y1, x2, y2] = e.box;
      x.strokeRect(x1, y1, x2 - x1, y2 - y1);
      x.fillStyle = "rgba(0,0,0,.72)";
      const et = "referans bulundu";
      x.fillRect(x1, Math.max(0, y1 - 17), x.measureText(et).width + 8, 17);
      x.fillStyle = "#8ab4f8"; x.fillText(et, x1 + 4, Math.max(15, y1 - 2));
    }
  }
  x.setLineDash([]);
  $("tuval-not").textContent = d.gozlemler.length
    ? `${d.gozlemler.length} nesne çizildi. Kesik mavi çerçeve: bulunan referans.`
    : "Bu karede tespit yok.";
}

function sat(ad, deg){ return `<div class="satir"><span class="ad">${ad}</span><span class="deg">${deg}</span></div>`; }

function paneller(){
  const d = S.ayrinti;

  $("kart-kare").innerHTML =
    sat("Sıra", d.sira_no) +
    sat("Boyut", `${d.image_width}×${d.image_height}`) +
    sat("Kalite", d.uyarilar.length
      ? `<span class="orta">${d.uyarilar.join(", ")}</span>`
      : "sorun yok") +
    sat("İşlendi", esc((d.processed_at || "").replace("T", " ").slice(0, 19))) +
    sat("Süre", Object.keys(d.sureler_ms).length
      ? say(Object.values(d.sureler_ms).reduce((a, b) => a + b, 0), 1) + " ms"
      : "—");

  $("kart-nesne").innerHTML = d.gozlemler.length ? d.gozlemler.map(g => `
    <div class="karar">
      <div class="bas"><strong>${esc(g.cls_text)}</strong>
        <span class="deg">${say(g.confidence, 2)}</span></div>
      <div class="met">iz ${g.track_id ?? "—"} · hareket: ${esc(g.moving_status_text || "—")}</div>
      <div class="met">iniş: ${esc(g.landing_status_text || "—")}</div>
    </div>`).join("") : '<span class="bos">Bu karede tespit yok.</span>';

  const k = d.konum;
  $("kart-konum").innerHTML = k ? (
    sat("Durum", esc(k.durum_text)) +
    sat("Sağlık", esc(k.health_status_text || "—")) +
    sat("Tahmin", k.pred.map(v => say(v, 2)).join(", ")) +
    (k.gt[0] === null ? "" : sat("Gerçek", k.gt.map(v => say(v, 2)).join(", ")))
  ) : '<span class="bos">Konum kaydı yok.</span>';

  $("kart-referans").innerHTML = d.eslesmeler.length ? d.eslesmeler.map(e => `
    <div class="karar">
      <div class="bas">
        <span class="rozet ${e.found ? "iyi" : "zayif"}">${e.found ? "BULUNDU" : "REDDEDİLDİ"}</span>
        <span class="deg">${e.inlier_count} eşleşen nokta</span>
      </div>
      <div class="met"><code>${esc(e.reference_url)}</code></div>
      <div class="met">${esc(e.sonuc_text)} · destek oranı ${say(e.support_ratio, 2)}</div>
    </div>`).join("") : '<span class="bos">Bu karede aktif referans yok.</span>';

  const ka = d.kanit;
  $("kart-kanit").innerHTML = ka ? (
    `<div class="satir"><span class="ad">Derece</span><span class="deg">
      <span class="rozet ${derecesinifi(ka.derece)}">${esc(ka.derece)}</span>${esc(ka.derece_text)}
     </span></div>` +
    sat("Çekinme", ka.cekinme_sayisi) +
    sat("Görüntü / Geometri / Takip",
        [ka.goruntu_puani, ka.geometri_puani, ka.takip_puani].map(v => say(v, 2)).join(" / ")) +
    sat("Eksik ölçüm", esc(ka.eksik_text)) +
    "<h2 style='margin:12px 0 6px'>Ham ölçümler</h2><div class='ham'>" +
    Object.entries(ka.ham).map(([a, v]) => {
      // Olculemeyen gostergeye notr bir yer tutucu yaziliyor (evidence.py:
      // limits[k].neutral). Bunu olculmus bir deger gibi gostermek yaniltici
      // olurdu; METINLE isaretleniyor (NFR_008), renkle degil.
      const yer = ka.eksik.includes(a);
      return `<span class="ad">${esc(a)}${yer ? " ·ölçülemedi" : ""}</span>` +
             `<span class="deg">${say(v, 3)}${yer ? " <span class='orta'>(nötr)</span>" : ""}</span>`;
    }).join("") +
    "</div>"
  ) : '<span class="bos">Kanıt vektörü yok.</span>';
}

function kosuKarti(){
  const k = S.oturum.kosu;
  $("kart-kosu").innerHTML = k ? (
    sat("Kod sürümü", `<code>${esc((k.git_commit || "—").slice(0, 10))}</code>`) +
    sat("Çalışma ağacı", k.calisma_agaci_temiz
      ? "temiz"
      : '<span class="orta">kaydedilmemiş değişiklik vardı</span>') +
    sat("Yapılandırma", `<code>${esc((k.config_sha256 || "—").slice(0, 10))}</code>`) +
    sat("Model", `<code>${esc((k.model_path || "—").split(/[\\/]/).pop())}</code>`) +
    sat("Model özeti", `<code>${esc((k.model_sha256 || "—").slice(0, 10))}</code>`) +
    sat("Tohum", k.seed ?? "—") +
    `<div class="not">Bu kare, yukarıdaki kod, yapılandırma ve model
     sürümüyle üretildi (NFR_007).</div>`
  ) : '<span class="bos">Koşu kimliği kaydedilmemiş.</span>';
}

$("geri").onclick = () => git(S.indeks - 1);
$("ileri").onclick = () => git(S.indeks + 1);
$("kaydirici").oninput = (e) => git(+e.target.value);
document.addEventListener("keydown", (e) => {
  if(e.key === "ArrowLeft") git(S.indeks - 1);
  if(e.key === "ArrowRight") git(S.indeks + 1);
});

basla().catch(e => { $("ust-ozet").textContent = "hata: " + e.message; });
</script>
</body>
</html>
"""
