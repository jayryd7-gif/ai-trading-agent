# Notes for Claude Code

## Paper trading and the live Select 50K account
- The live Tradeify **Select 50K** evaluation (account …2363) started **Tue Dec 15, 2026**
  (Mon Dec 14 was a paper test day and does not count). Read
  [paper-trading/select50k-notes.md](paper-trading/select50k-notes.md) first: rules, script, alert,
  TradersPost setup, backtest numbers, decisions and reminders.
- Its dashboard is the **Automated Trading Journal** `AUTOMATED-TRADING-JOURNAL.md` (Nasdaq + the
  separate MAMBA GOLD paper script), built by `agents/select50k_dashboard.py` with
  `agents/select50k_analytics.py`; market conditions come from `agents/select50k_context.py`
  (run by `.github/workflows/paper-trading.yml`).
- Never commit webhook URLs, API keys or account passwords.
- The Select script is **Nasdaq only, Monday-Thursday, entries 9:30-11:00 AM New York**. Don't
  add gold or Friday trading to it.
