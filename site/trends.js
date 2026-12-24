// "Trending online now": a small closed line above the news. It only reads data.trends and never touches the news lists.
(() => {
  const box = document.getElementById("trends");
  const remember = (v) => { try { if (v === undefined) return localStorage.getItem("trendsOpen") === "1"; localStorage.setItem("trendsOpen", v ? "1" : "0"); } catch { return false; } };
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
  let ready = false;
  const onNews = () => { const p = location.hash.replace(/^#\/?/, "").split(/[/?]/); return !p[0] || (p[0] === "news" && p[1] !== "innovations"); };
  const show = () => { box.hidden = !(ready && onNews()); };
  fetch("data/news.json", { cache: "no-cache" }).then((r) => r.json()).then(({ trends: t }) => {
    if (!t || !t.items || !t.items.length) return;
    box.append(el("summary", "", `📈 ${t.name} (${t.items.length})`));
    const list = el("ol");
    for (const x of t.items) {
      if (!/^https?:\/\//.test(x.link)) continue;
      const li = el("li"), a = el("a", "", x.text);
      a.href = x.link; a.target = "_blank"; a.rel = "noopener noreferrer";
      li.append(a, el("span", "", x.source)); list.append(li);
    }
    box.append(list, el("p", "", `What people are searching, sharing and discussing. Checked ${new Date(t.at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}. Found by TrendFinder; ${t.ai === false ? "headlines are shown as published" : "AI only shortens the text"}.`));
    box.open = remember(); box.addEventListener("toggle", () => remember(box.open));
    ready = true; show();
  }).catch(() => {});
  addEventListener("hashchange", show);
})();
