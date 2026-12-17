# Trade Journal
One entry per trade. Copy the template below for each new trade.

## Template

### Trade #__ | YYYY-MM-DD
- **Session:** New York / Asia
- **Instrument:**
- **Direction:** Long / Short
- **Entry time:**
- **Entry price:**
- **Stop loss:**
- **Take profit:**
- **Exit time:**
- **Exit price:**
- **Profit / Loss:** $
- **Why I took the trade:**
- **How it went:**
- **What could have gone better:**

---

## Trades

(Add entries below this line)

### Trade #1 | 2026-12-16
- **Session:** New York
- **Instrument:** MNQ (Micro Nasdaq), MNQH2027. Tradeify Select 50K evaluation (account …2363), automated: TradingView → TradersPost → Tradovate
- **Direction:** Short, 6 micros
- **Entry time:** 9:55 AM New York
- **Entry price:** 26,200.25
- **Stop loss:** about 26,260 (59.75 points; planned risk about $717)
- **Take profit:** +30 / +60 / +90 points (2 / 2 / 1) + 1 runner
- **Exit time:** 10:02 AM (the stop), then 11:09:55 AM (Tradeify closed the accidental long)
- **Exit price:** short covered at 26,260.96; accidental long 4 bought at 26,260.75 and liquidated at 26,103.19
- **Profit / Loss:** $-2,007.80 (short −$728.52, accidental long −$1,260.48, fees about $18.80). **Account FAILED:** net liquidation $47,992.20, $7.80 under the $48,000 floor.
- **Why I took the trade:** MAMBA's 5-minute breakout short in the 9:30-11:00 window, sent automatically by the script.
- **How it went:** The trade itself lost the planned amount (the script's own result was −$717). When the stop hit, the script sent 4 exit alerts in the same second. TradersPost processed them at the same time: the "flat" alert closed all 6 contracts, and two "buy 2" partial exits were then filled after the account was already flat, which OPENED a long of 4 contracts the script never asked for. That long had no stop, and Tradeify liquidated it at the floor about an hour later.
- **Account status:** Blown **because of TradersPost, not the strategy.** The strategy's trade was the planned −$717 stop. Without TradersPost opening the extra 4 contracts, the account would still be open today at about $49,260 ($1,260 above the floor). **In talks with Tradeify's support team** (since Dec 16) to reinstate it at the −$717 result.
- **What could have gone better:** The full order path (TradersPost subscription to a real account) was never tested before going live, only the connection. Fixed the same day: script v7/v8 sends ONE exit signal per stop-out ("exit" can never open a position), TradersPost trade locking is on, and the setup now runs on a $50K TradersPost paper account from Dec 17 until it follows the script with no errors. Then a new account. Dispute email to Tradeify drafted (tradeify-dispute-2026-12-16/).

---
