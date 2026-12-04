/* Дашборд аналитики: данные из data/demo.json и data/nextcloud_activity.json */
(async function () {
  const blue = "#2563eb", palette = ["#2563eb", "#16a34a", "#f59e0b", "#dc2626", "#7c3aed", "#0891b2", "#db2777", "#65a30d"];
  const demo = await (await fetch("data/demo.json")).json();
  const nc = await (await fetch("data/nextcloud_activity.json")).json();
  const total = g => g[1] + g[2] + g[3] + g[4];
  const totals = demo.grades.map(total);
  const actBy = {};
  demo.activity.forEach(r => { actBy[r[0]] = (actBy[r[0]] || 0) + r[2] + r[3] + r[4] + r[5]; });
  const acts = demo.students.map(s => actBy[s]);
  const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
  const corr = (x, y) => { const mx = mean(x), my = mean(y); let n = 0, dx = 0, dy = 0;
    x.forEach((v, i) => { n += (v - mx) * (y[i] - my); dx += (v - mx) ** 2; dy += (y[i] - my) ** 2; });
    return n / Math.sqrt(dx * dy); };
  document.getElementById("k-avg").textContent = Math.round(mean(totals) / 60 * 100) + "%";
  document.getElementById("k-act").textContent = acts.reduce((a, b) => a + b, 0);
  document.getElementById("k-cor").textContent = corr(acts, totals).toFixed(2);
  document.getElementById("k-nc").textContent = nc.events;
  const opts = { responsive: true, maintainAspectRatio: false };
  new Chart(document.getElementById("c-grades"), { type: "bar",
    data: { labels: demo.students, datasets: [{ label: "Итог (из 60)", data: totals,
      backgroundColor: totals.map(t => t >= 54 ? "#16a34a" : t >= 45 ? blue : t >= 30 ? "#f59e0b" : "#dc2626") }] },
    options: { ...opts, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, max: 60 } } } });
  const metrics = ["Входы", "Загрузки", "Правки", "Комментарии"];
  new Chart(document.getElementById("c-weeks"), { type: "line",
    data: { labels: demo.weeks, datasets: metrics.map((m, k) => ({ label: m, borderColor: palette[k], backgroundColor: palette[k],
      data: demo.weeks.map(w => demo.activity.filter(r => r[1] === w).reduce((s, r) => s + r[2 + k], 0)) })) },
    options: opts });
  new Chart(document.getElementById("c-scatter"), { type: "scatter",
    data: { datasets: [{ label: "Студент: действия × итог", backgroundColor: blue,
      data: demo.students.map((s, i) => ({ x: acts[i], y: totals[i] })) }] },
    options: { ...opts, scales: { x: { title: { display: true, text: "Действий за 6 недель" } }, y: { title: { display: true, text: "Итог" } } } } });
  const types = Object.keys(nc.by_type);
  new Chart(document.getElementById("c-nc"), { type: "bar",
    data: { labels: types, datasets: [{ label: "Событий", data: types.map(t => nc.by_type[t]), backgroundColor: palette }] },
    options: { ...opts, indexAxis: "y", plugins: { legend: { display: false } } } });
})();
