// Trade pictures for the Obsidian "Trading Records" (Dec 30, 2026). Run in the TradingView chart page (built-in
// browser, layout RNccOxP2, MGC1! for gold / MNQ1! for Nasdaq). First scroll back so the day is loaded:
//   m.timeScale().scrollToFirstBar() until the first bar is older than the day.
// Then: 'SNAP:' + await window.__shot('2026-12-29T19:15:00-05:00', '2026-12-30T01:00:00-05:00')
// The returned text (saved to a tool-results file because it is large) goes to:
//   python3 -I tradingview/tools/save_snapshot.py <that file> 2026-12-29-gold
// which writes ~/Documents/Obsidian Vault/Trading Records/pictures/tradingview/2026-12-29-gold.jpg (~100 KB).
// Gold window 7:15 PM - 1:00 AM (to 4:05 AM if the runner ran); Nasdaq 9:00 AM - 12:00 PM. Viewport 1500x850.
// Afterwards: put the chart back on COMEX_MINI:MGC1! 5m and run python3 agents/trade_records.py.
window.__shot = async (fromIso, toIso) => {
  const w = window._exposed_chartWidgetCollection.activeChartWidget.value(); const m = w.model();
  const b = m.mainSeries().bars(); const from = Date.parse(fromIso) / 1000, to = Date.parse(toIso) / 1000;
  let a = null, z = null;
  for (let i = b.firstIndex(); i <= b.lastIndex(); i++) { const v = b.valueAt(i); if (!v) continue;
    if (v[0] >= from && v[0] <= to) { if (a === null) a = i; z = i; } }
  if (a === null) return 'no bars';
  m.timeScale().zoomToBarsRange(a, z); m.mainSeries().priceScale().setMode({autoScale: true});
  await new Promise(x => setTimeout(x, 2500));
  const cv = await window._exposed_chartWidgetCollection.clientSnapshot(); const k = Math.min(1, 1400 / cv.width);
  const c2 = document.createElement('canvas'); c2.width = Math.round(cv.width * k); c2.height = Math.round(cv.height * k);
  c2.getContext('2d').drawImage(cv, 0, 0, c2.width, c2.height); return c2.toDataURL('image/jpeg', 0.7);
};
