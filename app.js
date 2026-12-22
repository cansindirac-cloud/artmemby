{
const SHOP_ETSY = "https://artmemby.etsy.com";
const SHOP_SHOPIER = "https://www.shopier.com/ArtMemby";
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
const safe = (u) => (/^(https:\/\/|images\/[\w.-]+$)/.test(u || "") ? u : "");
const img = (u, size = "il_794xN") => safe(u).replace("il_fullxfull", size);
const money = (p, c) => !p ? "Fiyatı Shopier'de" : new Intl.NumberFormat("tr-TR", { style: "currency", currency: c || "TRY", maximumFractionDigits: 0 }).format(p);
const abroad = (p) => p.etsyPrice ? `<span class="abroad">Yurt dışı (Etsy): ${esc(money(p.etsyPrice, p.currency))}</span>` : "";

const etsyLink = (p) => safe(p.etsyUrl) || SHOP_ETSY;
const shopierLink = (p) => safe(p.shopierUrl) || SHOP_SHOPIER;
const buy = (p) => p.sold ? `<p class="sold">yuvasını buldu ♡</p>` : p.etsyOnly ? `<div class="buy">
  <a class="btn" href="${esc(etsyLink(p))}" target="_blank" rel="noopener">Etsy'den al</a></div>
  <p class="find">Bu bebek yalnızca Etsy mağazamda.</p>` : `<div class="buy">
  <a class="btn" href="${esc(shopierLink(p))}" target="_blank" rel="noopener">${p.shopierUrl ? "Shopier'den al" : "Shopier'de gör"}</a>
  <a class="alt-link" href="${esc(etsyLink(p))}" target="_blank" rel="noopener">Yurt dışındaysan → Etsy</a></div>
  ${p.shopierUrl ? "" : `<p class="find">Shopier mağazama yönlendirileceksin.</p>`}`;
const IG_DM = "https://ig.me/m/artmemby";

function gallery(p, key) {
  const ims = (p.images || []).filter(safe);
  return `<div class="gallery" data-g="${key}" role="region" aria-label="${esc(p.name || p.title)} fotoğrafları">
    <div class="frame"><div class="strip">${ims.map((u, i) => `<img src="${esc(img(u))}" alt="${esc(p.name || p.title)}, fotoğraf ${i + 1}" loading="${i ? "lazy" : "eager"}">`).join("")}</div>
    ${ims.length > 1 ? `<div class="arrows"><button data-d="-1" aria-label="Önceki fotoğraf">‹</button><button data-d="1" aria-label="Sonraki fotoğraf">›</button></div>` : ""}</div>
    ${ims.length > 1 ? `<div class="thumbs">${ims.map((u, i) => `<button data-i="${i}" class="${i ? "" : "on"}" aria-label="Fotoğraf ${i + 1}"><img src="${esc(img(u, "il_170x135"))}" alt="" loading="lazy"></button>`).join("")}</div>` : ""}
  </div>`;
}

function wireGallery(root) {
  root.querySelectorAll(".gallery").forEach((g) => {
    const strip = g.querySelector(".strip"), thumbs = [...g.querySelectorAll(".thumbs button")];
    const cur = () => Math.round(strip.scrollLeft / strip.clientWidth);
    const go = (i) => { const n = strip.children.length; i = (i + n) % n; strip.children[i].scrollIntoView({ behavior: "smooth", block: "nearest", inline: "start" }); };
    g.querySelectorAll(".arrows button").forEach((b) => b.addEventListener("click", () => go(cur() + +b.dataset.d)));
    thumbs.forEach((b) => b.addEventListener("click", () => go(+b.dataset.i)));
    strip.addEventListener("scroll", () => { const i = cur(); thumbs.forEach((t, j) => t.classList.toggle("on", i === j)); }, { passive: true });
    strip.tabIndex = 0;
    strip.addEventListener("keydown", (e) => { if (e.key === "ArrowRight") go(cur() + 1); if (e.key === "ArrowLeft") go(cur() - 1); });
  });
}

function render(products) {
  const dolls = products.filter((p) => p.kind === "doll");
  const home = products.filter((p) => p.kind !== "doll");
  const pick = (id, n) => { const p = products.find((x) => x.id === id); return p && p.images[n]; };

  const col = [["mandalina-bez-bebek", 4, "Mandalina"], ["kar-tanesi-bez-bebek", 5, "Kar Tanesi"], ["waldorf-bez-bebek", 0, "Kıvırcık"]];
  document.getElementById("collage").innerHTML = col.map(([id, n, label]) => pick(id, n) ? `<a class="pol" href="#${id}"><img src="${esc(img(pick(id, n)))}" alt="${esc(label)}"><span>${esc(label)}</span></a>` : "").join("");

  const open = dolls.filter((p) => !p.sold).length;
  document.getElementById("count").textContent = open ? `Şu an ${open} bebek yuva arıyor. Her birinden dünyada yalnızca bir tane var.` : "";
  document.getElementById("doll-index").innerHTML = dolls.map((p) => `<a href="#${esc(p.id)}" class="mini${p.sold ? " is-sold" : ""}"><img src="${esc(img(p.images[0], "il_340x270"))}" alt="" loading="lazy"><b>${esc(p.name)}</b><span>${p.sold ? "yuvasını buldu" : esc(money(p.price, p.currency))}</span></a>`).join("");

  document.getElementById("doll-list").innerHTML = dolls.map((p, k) => `<article class="doll${p.sold ? " is-sold" : ""}" id="${esc(p.id)}">
    ${gallery(p, k)}
    <div>
      <div class="gtag"><p class="hello">${esc(p.hello || p.name)}</p><p class="meta">${esc([p.tagline, p.size].filter(Boolean).join(" · "))}</p></div>
      <div class="price-row"><span class="price">${esc(money(p.price, p.currency))}${abroad(p)}</span>${buy(p)}</div>
      <p class="ask"><a href="${IG_DM}" target="_blank" rel="noopener">Bu bebeği sor →</a> <button type="button" class="share" data-id="${esc(p.id)}" data-name="${esc(p.name)}">Linkini paylaş</button></p>
      <p class="story">${esc(p.story)}</p>
      <button type="button" class="more-story" aria-expanded="false">hikayesini oku</button>
      <ul class="chips">${(p.details || []).map((d) => `<li>${esc(d)}</li>`).join("")}</ul>
    </div></article>`).join("");

  const steps = [
    ["mandalina-bez-bebek", 7, "Önce baş", "Yünü sıkıca sarıp pamuklu tenle kaplıyorum. Yüz, burnu ve yanakları buradan çıkıyor."],
    ["kar-tanesi-bez-bebek", 7, "Saçlar tel tel", "Tiftik ve yün saçları başa tek tek dikiyorum. Bebeğin karakteri en çok burada ortaya çıkıyor."],
    ["mandalina-bez-bebek", 2, "Kıyafetler", "Hırka, başlık, elbise, patik. Hepsini ayrı ayrı örüp dikiyorum, çıkarıp giydirilebiliyor."],
    ["kar-tanesi-bez-bebek", 4, "Son dokunuşlar", "Yanaklarına biraz pembe, saçlarına son bir düzen. Sonra kraft kağıda sarılıp yola çıkıyor."],
  ];
  document.getElementById("steps").innerHTML = steps.map(([id, n, t, d]) => `<li>${pick(id, n) ? `<img src="${esc(img(pick(id, n), "il_570xN"))}" alt="${esc(t)}" loading="lazy">` : ""}<h3>${esc(t)}</h3><p>${esc(d)}</p></li>`).join("");

  const box = [
    ["kar-tanesi-bez-bebek", 6, "Kraft kağıt, kurdele", "Kutu elinde açılana kadar sürpriz kalsın diye özenle sarılıyor."],
    ["molly-bez-bebek", 7, "Bebek ve tüm kıyafetleri", "Kıyafetler çıkarılıp giydirilebiliyor, oyun da kutuyla birlikte başlıyor."],
    ["waldorf-bez-bebek", 5, "Puantiyeli kutu, fiyonk", "Doğrudan hediye edebileceğin şekilde, açmaya kıyamayacağın bir paket."],
    ["waldorf-bez-bebek", 7, "Küçük bir sürpriz", "Kıvırcık'ın yanında elde örülmüş mandalinalı bir lavanta kesesi geliyor."],
  ];
  document.getElementById("box-grid").innerHTML = box.map(([id, n, t, d]) => pick(id, n) ? `<figure><img src="${esc(img(pick(id, n), "il_570xN"))}" alt="${esc(t)}" loading="lazy"><figcaption>${esc(t)}<small>${esc(d)}</small></figcaption></figure>` : "").join("");

  const grid = document.getElementById("home-grid");
  grid.innerHTML = home.map((p) => `<button type="button" class="card" data-id="${esc(p.id)}">
    <img src="${esc(img(p.images[0], "il_570xN"))}" alt="${esc(p.title)}" loading="lazy">
    <span class="ct">${esc(p.title)}</span><span class="price">${esc(money(p.price, p.currency))}</span><span class="more">yakından bak →</span></button>`).join("");
  grid.querySelectorAll(".card").forEach((c) => {
    const open = () => openDetail(products.find((p) => p.id === c.dataset.id));
    c.addEventListener("click", open);
  });
  const list = document.getElementById("doll-list");
  wireGallery(list);
  list.querySelectorAll(".more-story").forEach((b) => b.addEventListener("click", () => {
    const open = b.closest(".doll").classList.toggle("story-open");
    b.setAttribute("aria-expanded", open); b.textContent = open ? "daha az" : "hikayesini oku";
  }));
  list.querySelectorAll(".share").forEach((b) => b.addEventListener("click", async () => {
    const url = location.origin + location.pathname + "#" + b.dataset.id;
    try {
      if (navigator.share) await navigator.share({ title: b.dataset.name + " | ArtMemby", url });
      else { await navigator.clipboard.writeText(url); b.textContent = "link kopyalandı ✓"; setTimeout(() => (b.textContent = "Linkini paylaş"), 2000); }
    } catch (e) {}
  }));
  setupBuybar(dolls);
}

function setupBuybar(dolls) {
  const bar = document.getElementById("buybar");
  if (!("IntersectionObserver" in window)) return;
  const vis = new Map(); let orderVisible = false;
  const update = () => {
    const id = [...vis.entries()].filter(([, v]) => v).map(([k]) => k)[0];
    const p = dolls.find((x) => x.id === id);
    if (!p || p.sold || orderVisible) { bar.hidden = true; return; }
    bar.hidden = false;
    document.getElementById("bb-name").textContent = p.name;
    document.getElementById("bb-price").textContent = money(p.price, p.currency);
    const a = document.getElementById("bb-btn"); a.href = p.etsyOnly ? etsyLink(p) : shopierLink(p); a.textContent = p.etsyOnly ? "Etsy'den al" : p.shopierUrl ? "Shopier'den al" : "Shopier'de gör";
  };
  const io = new IntersectionObserver((es) => { es.forEach((e) => vis.set(e.target.id, e.isIntersecting)); update(); }, { rootMargin: "-35% 0px -35% 0px" });
  document.querySelectorAll(".doll").forEach((el) => io.observe(el));
  const io2 = new IntersectionObserver((es) => { orderVisible = es[0].isIntersecting; update(); });
  io2.observe(document.getElementById("siparis"));
}

function openDetail(p) {
  const body = document.getElementById("detail-body");
  body.innerHTML = `<div class="dbody">${gallery(p, "d")}<div><h2>${esc(p.title)}</h2>
    <span class="price">${esc(money(p.price, p.currency))}${abroad(p)}</span><p class="desc">${esc(p.description)}</p>${buy(p)}</div></div>`;
  wireGallery(body);
  document.getElementById("detail").showModal();
}

document.getElementById("close").addEventListener("click", () => document.getElementById("detail").close());
document.getElementById("detail").addEventListener("click", (e) => { if (e.target.id === "detail") e.target.close(); });
document.getElementById("year").textContent = new Date().getFullYear();
{
  const vids = document.querySelectorAll(".reel video");
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (still || !("IntersectionObserver" in window)) vids.forEach((v) => (v.controls = true));
  else {
    const vio = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) e.target.play().catch(() => { e.target.controls = true; }); else e.target.pause(); }), { threshold: 0.4 });
    vids.forEach((v) => vio.observe(v));
  }
}
const gift = document.getElementById("gift");
document.getElementById("lid").addEventListener("click", () => gift.classList.add("open"));
fetch("products.json").then((r) => r.json()).then((d) => {
  render(d);
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce || !("IntersectionObserver" in window)) { gift.classList.add("open"); return; }
  const io = new IntersectionObserver((es) => {
    if (es.some((e) => e.isIntersecting)) { io.disconnect(); setTimeout(() => gift.classList.add("open"), matchMedia("(max-width: 860px)").matches ? 4000 : 2500); }
  }, { threshold: 0.6 });
  io.observe(gift);
});
}
