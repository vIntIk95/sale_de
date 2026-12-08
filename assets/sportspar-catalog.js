/* Live SportSpar catalogue, populated by the GitHub Actions collector. */
(() => {
  "use strict";
  const main = document.querySelector("#sportspar main");
  if (!main) return;
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
  }[c]));
  const tr = (de,ru) => '<span data-de="' + esc(de) + '" data-ru="' + esc(ru) + '">' +
    esc(document.documentElement.lang === "ru" ? ru : de) + '</span>';
  const money = (v) => v == null ? "" : new Intl.NumberFormat(
    document.documentElement.lang === "ru" ? "ru-RU" : "de-DE",
    {style:"currency",currency:"EUR"}
  ).format(Number(v));
  const dateText = (v) => {
    const d = new Date(v);
    return v && !Number.isNaN(d.getTime()) ? new Intl.DateTimeFormat(
      document.documentElement.lang === "ru" ? "ru-RU" : "de-DE",
      {dateStyle:"medium",timeStyle:"short"}
    ).format(d) : "";
  };
  fetch("/sale_de/sportspar/sportspar-products.json?v=" + Date.now(),{cache:"no-store"})
    .then(r => { if (!r.ok) throw new Error("Catalogue JSON not available"); return r.json(); })
    .then(data => {
      const products = Array.isArray(data.products) ? data.products : [];
      if (!products.length) {
        const notice = document.createElement("div");
        notice.className = "note sportspar-live-warning";
        notice.innerHTML = "<b>" + tr("Hinweis zur Aktualisierung:","Статус обновления:") +
          "</b> " + tr(
            "Der automatische Produktabgleich hat noch keine Angebote geliefert. Die bisherige Übersicht bleibt verfügbar.",
            "Автоматический сбор пока не вернул товары. Пока доступна предыдущая подборка."
          );
        main.insertBefore(notice,main.firstChild);
        return;
      }
      const isComplete = data.collection_status === "complete";
      const categories = [...new Set(products.map(p=>p.category).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"de"));
      const partialNotice = isComplete ? "" :
        '<div class="note sportspar-live-warning"><b>' +
        tr("Unvollständige Prüfung:","Неполная проверка:") + '</b> ' +
        tr(
          "Angezeigt werden die bisher gefundenen Angebote. Weitere Kategorien oder Katalogseiten können noch fehlen.",
          "Показаны найденные на данный момент предложения. Некоторые категории или страницы каталога ещё могут отсутствовать."
        ) + '</div>';
      main.innerHTML = partialNotice +
        '<div class="sportspar-live-summary"><div class="sportspar-live-stats"><strong>' + products.length +
        '</strong><span>' + (isComplete
          ? tr("aktuelle Artikel mit mindestens 50 % Rabatt","актуальных товаров со скидкой от 50%")
          : tr("bisher gefundene Artikel mit mindestens 50 % Rabatt","найденных товаров со скидкой от 50%")) +
        '</span></div><div class="sportspar-live-meta">' +
        (isComplete ? tr("Zuletzt vollständig geprüft:","Последняя полная проверка:") : tr("Letzter Scan:","Последнее сканирование:")) +
        ' <b>' + esc(dateText(data.checked_at)) + '</b></div></div>' +
        '<div class="sportspar-live-controls"><input id="sportspar-search" type="search" placeholder="' +
        esc(document.documentElement.lang === "ru" ? "Поиск товара или бренда" : "Produkt oder Marke suchen") +
        '" aria-label="Suche"><select id="sportspar-category"><option value="">' +
        esc(document.documentElement.lang === "ru" ? "Все категории" : "Alle Kategorien") + '</option>' +
        categories.map(c=>'<option value="' + esc(c) + '">' + esc(c) + '</option>').join("") +
        '</select><select id="sportspar-sort"><option value="discount">' +
        esc(document.documentElement.lang === "ru" ? "Сначала максимальная скидка" : "Höchster Rabatt zuerst") +
        '</option><option value="price">' +
        esc(document.documentElement.lang === "ru" ? "Сначала дешевле" : "Niedrigster Preis zuerst") +
        '</option><option value="name">' +
        esc(document.documentElement.lang === "ru" ? "По названию" : "Name A–Z") +
        '</option></select></div><div id="sportspar-results-count" class="sportspar-results-count"></div>' +
        '<div id="sportspar-live-grid" class="sportspar-live-grid"></div><div id="sportspar-pagination" class="sportspar-pagination"></div>' +
        '<p class="sportspar-live-footnote">' +
        tr("Preise, Rabatte und Verfügbarkeit können sich beim Händler ändern. Vor dem Kauf bitte den Produktpreis auf SportSpar prüfen.",
           "Цены, скидки и наличие могут измениться. Перед покупкой проверьте цену на сайте SportSpar.") + '</p>';

      const search=main.querySelector("#sportspar-search");
      const category=main.querySelector("#sportspar-category");
      const sort=main.querySelector("#sportspar-sort");
      const grid=main.querySelector("#sportspar-live-grid");
      const count=main.querySelector("#sportspar-results-count");
      const pagination=main.querySelector("#sportspar-pagination");
      let pageNumber=1;
      const pageSize=48;

      const cardHtml=(p)=>{
        const image=p.image ? '<img loading="lazy" src="' + esc(p.image) + '" alt="' + esc(p.title) + '">' :
          '<div class="sportspar-image-placeholder">SportSpar</div>';
        const old=p.old_price!=null ? '<del>' + money(p.old_price) + '</del>' : "";
        return '<article class="sportspar-live-card"><a class="sportspar-live-image" href="' + esc(p.url) +
          '" target="_blank" rel="noopener noreferrer">' + image + '</a><div class="sportspar-live-card-body">' +
          '<div class="sportspar-live-card-top"><span class="sportspar-live-discount">−' + esc(p.discount) +
          '%</span><span class="sportspar-live-category">' + esc(p.category || "SportSpar") +
          '</span></div><a class="sportspar-live-title" href="' + esc(p.url) +
          '" target="_blank" rel="noopener noreferrer">' + esc(p.title) +
          '</a><div class="sportspar-live-prices"><strong>' + money(p.current_price) + '</strong>' + old +
          '</div><a class="sportspar-live-link" href="' + esc(p.url) + '" target="_blank" rel="noopener noreferrer">' +
          tr("Zum Angebot ↗","К товару ↗") + '</a></div></article>';
      };
      const render=()=>{
        const q=search.value.trim().toLocaleLowerCase();
        const cat=category.value;
        const filtered=products.filter(p=>{
          const text=(p.title || "") + " " + (p.category || "");
          return (!q || text.toLocaleLowerCase().includes(q)) && (!cat || p.category===cat);
        });
        if (sort.value==="price") filtered.sort((a,b)=>Number(a.current_price)-Number(b.current_price));
        else if (sort.value==="name") filtered.sort((a,b)=>(a.title||"").localeCompare(b.title||"","de"));
        else filtered.sort((a,b)=>Number(b.discount)-Number(a.discount));
        const pages=Math.max(1,Math.ceil(filtered.length/pageSize));
        pageNumber=Math.min(pageNumber,pages);
        const shown=filtered.slice((pageNumber-1)*pageSize,pageNumber*pageSize);
        count.textContent=document.documentElement.lang==="ru"
          ? "Показано " + shown.length + " из " + filtered.length + " товаров"
          : shown.length + " von " + filtered.length + " Artikeln angezeigt";
        grid.innerHTML=shown.map(cardHtml).join("") ||
          '<div class="note">' + tr("Keine passenden Angebote gefunden.","Подходящих предложений не найдено.") + '</div>';
        pagination.innerHTML=pages>1
          ? '<button type="button" data-page="' + Math.max(1,pageNumber-1) + '"' +
            (pageNumber===1?' disabled':'') + '>‹ ' + tr("Zurück","Назад") + '</button><span>' +
            pageNumber + ' / ' + pages + '</span><button type="button" data-page="' +
            Math.min(pages,pageNumber+1) + '"' + (pageNumber===pages?' disabled':'') + '>' +
            tr("Weiter","Вперёд") + ' ›</button>' : "";
        pagination.querySelectorAll("button[data-page]").forEach(button=>button.addEventListener("click",()=>{
          pageNumber=Number(button.dataset.page);render();
          window.scrollTo({top:main.offsetTop,behavior:"smooth"});
        }));
      };
      search.addEventListener("input",()=>{pageNumber=1;render();});
      category.addEventListener("change",()=>{pageNumber=1;render();});
      sort.addEventListener("change",()=>{pageNumber=1;render();});
      render();
      if (window.saleDeSetLanguage) window.saleDeSetLanguage(document.documentElement.lang==="ru"?"ru":"de");
    })
    .catch(error=>console.warn("SportSpar live catalogue:",error));
})();
