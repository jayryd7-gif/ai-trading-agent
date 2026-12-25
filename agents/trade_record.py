"""
trade_record.py - a trade record nobody can quietly edit, including us.

Every finished trade gets a line with its facts and a fingerprint (SHA-256) made from those facts plus the line before it, so changing
any old line breaks every fingerprint after it. If a trade's facts are corrected later, the old line stays and a "corrected" line is added.
The newest fingerprint is then stamped with OpenTimestamps, a free public service that ties it to the Bitcoin blockchain. Only the
fingerprint is sent, never a trade. That proves the record existed by that date. It does not prove a trade was real money.

Run: python agents/trade_record.py            adds new trades (every night, .github/workflows/overnight-researcher.yml)
     python agents/trade_record.py --check    checks every fingerprint
Saved in paper-trading/trade-record.json and paper-trading/proofs/; My OS shows it (Journal, Proof).
"""
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "myos-web")]

FILE = ROOT / "paper-trading" / "trade-record.json"
PROOFS = ROOT / "paper-trading" / "proofs"
START = "0" * 64


def text(data):
    """One exact way to write a trade down, so anyone gets the same fingerprint."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def finger(prev, at, kind, data):
    return hashlib.sha256(f"{prev}|{at}|{kind}|{text(data)}".encode()).hexdigest()


def facts():
    """Every trade in the journal as plain text facts: {id: {...}}"""
    import panels as P
    import tradejournal as J
    J.P = P
    out = {}
    n = lambda v, k=2: None if v is None else f"{float(v):.{k}f}"
    for t in J.load():
        if t.get("side"):
            out[f'{t["day"]}|{t["mk"]}|{t["no"]}'] = {"account": t["kind"], "side": t["side"], "contracts": str(t["contracts"]), "time": str(t["time"]), "entry": n(t["entry"]), "result": n(t["net"])}
    return out


def broken(rows):
    """The first line that doesn't add up, or None."""
    prev = START
    for i, r in enumerate(rows):
        if r["prev"] != prev or finger(prev, r["at"], r["type"], dict(r["data"], id=r["id"])) != r["hash"]:
            return i + 1
        prev = r["hash"]
    return None


def add(rows, now, seen):
    """New lines for new, corrected and removed trades. Old lines are never touched."""
    last, new = {}, 0
    for r in rows:
        last[r["id"]] = r
    at = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    def line(kind, k, data):
        nonlocal new
        prev = rows[-1]["hash"] if rows else START
        rows.append({"at": at, "type": kind, "id": k, "data": data, "prev": prev, "hash": finger(prev, at, kind, dict(data, id=k))})
        new += 1
    for k in sorted(seen):
        if k not in last or last[k]["type"] == "removed":
            line("trade", k, seen[k])
        elif last[k]["data"] != seen[k]:
            line("corrected", k, seen[k])
    for k in sorted(set(last) - set(seen)):
        if last[k]["type"] != "removed":
            line("removed", k, last[k]["data"])
    return new


def stamp(head):
    """Ties the newest fingerprint to the Bitcoin blockchain. A stamp is complete a few hours later, so older ones are finished here too."""
    ots = shutil.which("ots")
    if not ots:
        print("no timestamp tool here: skipped")
        return
    PROOFS.mkdir(parents=True, exist_ok=True)
    run = lambda *a: subprocess.run([ots, *a], capture_output=True, text=True, timeout=90)
    f = PROOFS / f"{head[:16]}.txt"
    if not f.with_suffix(".txt.ots").exists():
        f.write_text(head + "\n")
        r = run("stamp", str(f))
        print("stamped" if r.returncode == 0 else "stamp failed: " + r.stderr[-160:])
        if r.returncode:
            f.unlink()
    for p in sorted(PROOFS.glob("*.ots"))[-30:]:
        if p.name != f.name + ".ots" and "PendingAttestation" in run("info", str(p)).stdout:
            run("upgrade", str(p))
            p.with_name(p.name + ".bak").unlink(missing_ok=True)


def stamps():
    """[{fingerprint start, finished}]"""
    ots, out = shutil.which("ots"), []
    for p in sorted(PROOFS.glob("*.ots")) if ots else []:
        r = subprocess.run([ots, "info", str(p)], capture_output=True, text=True, timeout=30).stdout
        out.append({"id": p.name[:16], "done": "BitcoinBlockHeaderAttestation" in r})
    return out


def main():
    book = json.loads(FILE.read_text()) if FILE.exists() else {"rows": []}
    rows = book["rows"]
    bad = broken(rows)
    if "--check" in sys.argv:
        print(f"{len(rows)} lines, " + ("every fingerprint matches" if not bad else f"line {bad} was changed"))
        sys.exit(bool(bad))
    if bad:
        raise SystemExit(f"line {bad} of the record was changed: nothing added")
    new = add(rows, datetime.now(timezone.utc), facts())
    print("new lines", new, "| total", len(rows))
    if rows:
        FILE.write_text(json.dumps(book, separators=(",", ":")))
        try:
            stamp(rows[-1]["hash"])
            book["stamps"] = stamps() or book.get("stamps", [])
            FILE.write_text(json.dumps(book, separators=(",", ":")))
        except Exception as e:
            print("timestamp", type(e).__name__, str(e)[:120])


if __name__ == "__main__":
    main()
