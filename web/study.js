// Match Python's Beijing calendar even when the reader lives in another time zone.
(() => {
  const raw = document.getElementById("study-data");
  const dateLabel = document.getElementById("study-date");
  if (!raw || !dateLabel) return;
  const bank = JSON.parse(raw.textContent);
  const tiles = [...document.querySelectorAll(".study-card")];
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit"
  });
  const oneDay = 86_400_000;

  function refresh() {
    const parts = formatter.formatToParts(new Date());
    const key = ["year", "month", "day"].map(type => parts.find(part => part.type === type).value).join("-");
    if (key === dateLabel.dateTime) return;
    const calendarDay = new Date(key + "T00:00:00Z");
    const n = Math.round((calendarDay.getTime() - Date.parse(bank.start + "T00:00:00Z")) / oneDay);
    const selected = bank.sets[((n % bank.sets.length) + bank.sets.length) % bank.sets.length];
    for (const [i, tile] of tiles.entries()) {
      for (const field of ["topic", "question", "answer", "explanation"]) {
        tile.querySelector("[data-" + field + "]").textContent = selected[i][field];
      }
      tile.querySelector("details").open = false;
    }
    dateLabel.dateTime = key;
    dateLabel.textContent = `${calendarDay.getUTCMonth() + 1}月${calendarDay.getUTCDate()}日 · 星期${"日一二三四五六"[calendarDay.getUTCDay()]}`;
  }

  refresh();
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
  window.setInterval(refresh, 60_000);
})();
