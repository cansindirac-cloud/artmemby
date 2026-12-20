const fmt = (p, c) => new Intl.NumberFormat("tr-TR", { style: "currency", currency: c || "TRY" }).format(p);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
const safeUrl = (u) => (/^https:\/\//.test(u || "") ? u : "");
const SHOP_ETSY = "https://www.etsy.com/shop/ArtMemby";
const SHOP_SHOPIER = "https://www.shopier.com/ArtMemby";
let products = [], cat = "Tümü";

function buyButtons(p) {
  const etsy = safeUrl(p.etsyUrl) || SHOP_ETSY + "?search_query=" + encodeURIComponent((p.etsyTitle || p.title).split(/[,.]/).slice(0, 3).join(" ").replace(/\s+/g, " ").trim());
  const shopier = safeUrl(p.shopierUrl) || SHOP_SHOPIER;
  return `<div class="buy">
    <a class="btn" href="${esc(shopier)}" target="_blank" rel="noopener">Shopier'den al</a>
    <a class="btn alt" href="${esc(etsy)}" target="_blank" rel="noopener">Etsy'den al</a></div>`;
}

function render() {
  const cats = ["Tümü", ...new Set(products.map((p) => p.category).filter(Boolean))];
  const f = document.getElementById("filters");
  f.innerHTML = cats.length > 2 ? cats.map((c) => `<button class="${c === cat ? "on" : ""}">${esc(c)}</button>`).join("") : "";
  f.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { cat = b.textContent; render(); }));
  const list = products.filter((p) => cat === "Tümü" || p.category === cat);
  const g = document.getElementById("grid");
  let last = "";
  g.innerHTML = list.map((p) => (cat === "Tümü" && p.category !== last ? `<h2 class="cat-title">${esc((last = p.category))}</h2>` : "") + `<article class="card" data-i="${products.indexOf(p)}">
      <img loading="lazy" src="${esc(safeUrl((p.images || [])[0]))}" alt="${esc(p.title)}">
      <div class="info"><h3>${esc(p.title)}</h3>
      ${p.price ? `<span class="price">${esc(fmt(p.price, p.currency))}</span>` : ""}
      ${buyButtons(p)}</div></article>`).join("");
  g.querySelectorAll(".card").forEach((c) => c.addEventListener("click", (e) => {
    if (e.target.closest("a")) return;
    openDetail(products[c.dataset.i]);
  }));
}

function openDetail(p) {
  const imgs = (p.images || []).map(safeUrl).filter(Boolean);
  const body = document.getElementById("detail-body");
  body.innerHTML = `<div class="detail"><div><img id="main" src="${esc(imgs[0] || "")}" alt="${esc(p.title)}">
    <div class="thumbs">${imgs.map((u) => `<img src="${esc(u)}" alt="">`).join("")}</div></div>
    <div><h2>${esc(p.title)}</h2>${p.price ? `<div class="price">${esc(fmt(p.price, p.currency))}</div>` : ""}
    <p>${esc(p.description)}</p>${buyButtons(p)}</div></div>`;
  body.querySelectorAll(".thumbs img").forEach((t) => t.addEventListener("click", () => (body.querySelector("#main").src = t.src)));
  document.getElementById("detail").showModal();
}

document.getElementById("close").addEventListener("click", () => document.getElementById("detail").close());
document.getElementById("year").textContent = new Date().getFullYear();
fetch("products.json").then((r) => r.json()).then((d) => {
  products = d;
  const hero = d.find((p) => p.category === "Bez Bebekler" && p.images && p.images[0]);
  if (hero) document.getElementById("hero-img").src = safeUrl(hero.images[0]);
  render();
});
