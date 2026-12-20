{
const SHOP_ETSY = "https://www.etsy.com/shop/ArtMemby";
const SHOP_SHOPIER = "https://www.shopier.com/ArtMemby";
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
const safe = (u) => (/^https:\/\//.test(u || "") ? u : "");
const img = (u, size = "il_794xN") => safe(u).replace("il_fullxfull", size);
const money = (p, c) => new Intl.NumberFormat("tr-TR", { style: "currency", currency: c || "TRY", maximumFractionDigits: 0 }).format(p);

const etsyLink = (p) => safe(p.etsyUrl) || SHOP_ETSY + "?search_query=" + encodeURIComponent((p.etsyTitle || p.title).split(/[,.]/).slice(0, 3).join(" ").replace(/\s+/g, " ").trim());
const shopierLink = (p) => safe(p.shopierUrl) || SHOP_SHOPIER;
const buy = (p) => `<div class="buy">
  <a class="btn" href="${esc(shopierLink(p))}" target="_blank" rel="noopener">Shopier'den al</a>
  <a class="btn line" href="${esc(etsyLink(p))}" target="_blank" rel="noopener">Etsy'den al</a></div>`;

function gallery(p, key) {
  const ims = (p.images || []).filter(safe);
  return `<div class="gallery" data-g="${key}">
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

  const col = [["mandalina-bez-bebek", 4, "Mandalina"], ["kar-tanesi-bez-bebek", 5, "Kar Tanesi"], ["waldorf-bez-bebek", 6, "adını sen koy"]];
  document.getElementById("collage").innerHTML = col.map(([id, n, label]) => pick(id, n) ? `<a class="pol" href="#${id}"><img src="${esc(img(pick(id, n)))}" alt="${esc(label)}"><span>${esc(label)}</span></a>` : "").join("");

  document.getElementById("doll-list").innerHTML = dolls.map((p, k) => `<article class="doll" id="${esc(p.id)}">
    ${gallery(p, k)}
    <div>
      <div class="gtag"><p class="hello">${esc(p.hello || p.name)}</p><p class="meta">${esc([p.tagline, p.size].filter(Boolean).join(" · "))}</p></div>
      <p class="story">${esc(p.story)}</p>
      <ul class="chips">${(p.details || []).map((d) => `<li>${esc(d)}</li>`).join("")}</ul>
      <div class="price-row"><span class="price">${esc(money(p.price, p.currency))}</span>${buy(p)}</div>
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
    ["waldorf-bez-bebek", 7, "Küçük bir sürpriz", "Waldorf bebeğin yanında elde örülmüş mandalinalı bir lavanta kesesi geliyor."],
  ];
  document.getElementById("box-grid").innerHTML = box.map(([id, n, t, d]) => pick(id, n) ? `<figure><img src="${esc(img(pick(id, n), "il_570xN"))}" alt="${esc(t)}" loading="lazy"><figcaption>${esc(t)}<small>${esc(d)}</small></figcaption></figure>` : "").join("");

  const grid = document.getElementById("home-grid");
  grid.innerHTML = home.map((p) => `<article class="card" tabindex="0" data-id="${esc(p.id)}">
    <img src="${esc(img(p.images[0], "il_570xN"))}" alt="${esc(p.title)}" loading="lazy">
    <h3>${esc(p.title)}</h3><p class="price">${esc(money(p.price, p.currency))}</p><p class="more">yakından bak →</p></article>`).join("");
  grid.querySelectorAll(".card").forEach((c) => {
    const open = () => openDetail(products.find((p) => p.id === c.dataset.id));
    c.addEventListener("click", open);
    c.addEventListener("keydown", (e) => { if (e.key === "Enter") open(); });
  });
  wireGallery(document.getElementById("doll-list"));
}

function openDetail(p) {
  const body = document.getElementById("detail-body");
  body.innerHTML = `<div class="dbody">${gallery(p, "d")}<div><h2>${esc(p.title)}</h2>
    <span class="price">${esc(money(p.price, p.currency))}</span><p class="desc">${esc(p.description)}</p>${buy(p)}</div></div>`;
  wireGallery(body);
  document.getElementById("detail").showModal();
}

document.getElementById("close").addEventListener("click", () => document.getElementById("detail").close());
document.getElementById("detail").addEventListener("click", (e) => { if (e.target.id === "detail") e.target.close(); });
document.getElementById("year").textContent = new Date().getFullYear();
const gift = document.getElementById("gift");
document.getElementById("lid").addEventListener("click", () => gift.classList.add("open"));
fetch("products.json").then((r) => r.json()).then((d) => {
  render(d);
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce) gift.classList.add("open"); else setTimeout(() => gift.classList.add("open"), 3500);
});
}
