#!/usr/bin/env python3
"""
lock.py - puts the phone app behind a passcode. The public site then only holds scrambled pages (AES-256-GCM);
they open on a phone where the passcode was typed once.

    python3 myos-web/lock.py state <folder>    before the build: bring back the saved history from the live site
    python3 myos-web/lock.py pages <folder>    after the build: scramble every page and the saved history

PHONE_PASSCODE (a GitHub secret) is the passcode, MYOS_SITE_URL the live site. Without a good passcode it stops,
so an open copy is never published.
"""
import base64
import gzip
import io
import os
import re
import shutil
import sys
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

SALT, ROUNDS, SHORTEST = b"my-os-phone-v1", 600_000, 14
KEEP = {".nojekyll", "manifest.json", "version.json", "index.html", "state.bin"}


def key():
    code = os.environ.get("PHONE_PASSCODE", "").strip()
    if len(code) < SHORTEST:
        sys.exit(f"PHONE_PASSCODE is missing or shorter than {SHORTEST} characters: nothing was published.")
    return PBKDF2HMAC(SHA256(), 32, SALT, ROUNDS).derive(code.encode())


def seal(k, data):
    nonce = os.urandom(12)
    return nonce + AESGCM(k).encrypt(nonce, gzip.compress(data), None)


def unseal(k, blob):
    return gzip.decompress(AESGCM(k).decrypt(blob[:12], blob[12:], None))


def fetch(url):
    """The file, or None when the site does not have it. Any other problem stops the run, so the history is never
    replaced with an empty one just because the site did not answer."""
    for i in range(4):
        time.sleep(3 * i)
        try:
            with urllib.request.urlopen(f"{url}?t={int(time.time())}", timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except OSError:
            pass
    sys.exit(f"The live site did not answer ({url.rsplit('/', 1)[-1]}): this run stops, the next one tries again.")


def state(out):
    k, d = key(), out / "state"
    d.mkdir(parents=True, exist_ok=True)
    blob = fetch(os.environ["MYOS_SITE_URL"] + "/state.bin")
    if blob:
        try:
            raw = unseal(k, blob)
        except InvalidTag:       # the passcode was changed: start the small history files again
            print("history was saved with another passcode, starting it again")
            return
        with tarfile.open(fileobj=io.BytesIO(raw)) as t:
            t.extractall(d, filter="data")
        print("history back:", len(list(d.iterdir())), "files")
    elif os.environ.get("OLD_SITE_URL"):      # first locked run: carry the history over from the open site
        code = "".join(p.read_text() for p in Path(__file__).parent.glob("*.py"))
        n = 0
        for name in sorted(set(re.findall(r'load_state\(\s*"([\w-]+)"', code))):
            got = fetch(f"{os.environ['OLD_SITE_URL']}/state/{name}.json")
            if got:
                (d / f"{name}.json").write_bytes(got)
                n += 1
        print("history carried over:", n, "files")


PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"></head><body><script>
(async () => {
  const raw = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), D = "__DATA__";
  let k = null; try { k = localStorage.getItem('myos-key'); } catch (e) {}
  const locked = () => { if (window.parent === window) location.replace('./'); };
  if (!k) return locked();
  try {
    const b = raw(D), key = await crypto.subtle.importKey('raw', raw(k), 'AES-GCM', false, ['decrypt']);
    const z = await crypto.subtle.decrypt({name: 'AES-GCM', iv: b.slice(0, 12)}, key, b.slice(12));
    const t = await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
    document.open(); document.write(t); document.close();
  } catch (e) { locked(); }
})();
</script></body></html>"""

GATE = """<div id="gate"><form id="gf"><b>My OS is locked</b><p>Type your passcode once. This phone remembers it.</p>
<input id="gp" type="password" autocomplete="current-password" autocapitalize="none" autocorrect="off" aria-label="Passcode" placeholder="Passcode"><button>Open</button><p id="gm" role="status"></p></form></div>
<style>#gate { position: fixed; inset: 0; z-index: 9; display: none; align-items: center; justify-content: center; padding: 24px; background: rgba(18,14,10,.72); -webkit-backdrop-filter: blur(26px); backdrop-filter: blur(26px); }
#gate form { width: min(340px, 100%); text-align: center; } #gate b { font-size: 22px; } #gate p { margin: 8px 0 16px; color: rgba(255,255,255,.75); }
#gate input, #gate button { width: 100%; height: 48px; border-radius: 14px; border: 1px solid rgba(255,255,255,.25); font: 600 16px -apple-system, sans-serif; padding: 0 14px; }
#gate input { background: rgba(0,0,0,.35); color: #fff; } #gate button { margin-top: 10px; background: #f9b862; color: #1b130b; }</style>
<script>(() => {
  const gate = document.getElementById('gate'), msg = document.getElementById('gm'), raw = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), CHECK = raw("__CHECK__");
  const good = async k => { try { const key = await crypto.subtle.importKey('raw', raw(k), 'AES-GCM', false, ['decrypt']); await crypto.subtle.decrypt({name: 'AES-GCM', iv: CHECK.slice(0, 12)}, key, CHECK.slice(12)); return true; } catch (e) { return false; } };
  (async () => { let k = null; try { k = localStorage.getItem('myos-key'); } catch (e) {} if (!k || !await good(k)) gate.style.display = 'flex'; })();
  document.getElementById('gf').onsubmit = async e => { e.preventDefault(); msg.textContent = 'Checking...';
    const p = await crypto.subtle.importKey('raw', new TextEncoder().encode(document.getElementById('gp').value.trim()), 'PBKDF2', false, ['deriveBits']);
    const bits = new Uint8Array(await crypto.subtle.deriveBits({name: 'PBKDF2', hash: 'SHA-256', salt: new TextEncoder().encode("__SALT__"), iterations: __ROUNDS__}, p, 256));
    const k = btoa(String.fromCharCode(...bits)); if (!await good(k)) { msg.textContent = 'That passcode is not right. Try again.'; return; }
    try { localStorage.setItem('myos-key', k); } catch (e) { msg.textContent = 'This phone will not save the passcode. Turn off private browsing.'; return; } location.reload(); };
})();</script>"""


def pages(out):
    k = key()

    def b64(b):
        return base64.b64encode(b).decode()

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for f in sorted((out / "state").glob("*.json")):
            t.add(f, f.name)
    (out / "state.bin").write_bytes(seal(k, buf.getvalue()))
    for f in (out / "state").iterdir():
        f.unlink()
    (out / "state").rmdir()
    n = 0
    for f in sorted(out.glob("*.html")):
        if f.name == "index.html":
            s = f.read_text()
            if s.count("</body>") != 1:
                sys.exit("index.html changed shape: nothing was published.")
            gate = GATE.replace("__CHECK__", b64(seal(k, b"ok"))).replace("__SALT__", SALT.decode()).replace("__ROUNDS__", str(ROUNDS))
            f.write_text(s.replace("</body>", gate + "</body>"))
        else:
            f.write_text(PAGE.replace("__DATA__", b64(seal(k, f.read_bytes()))))
            n += 1
    for name in (".cache", ".last-pull"):      # build leftovers the app does not use
        p = out / name
        shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
    odd = [p.name for p in out.iterdir() if p.is_file() and p.name not in KEEP and p.suffix != ".html"]
    odd += [p.name for p in out.iterdir() if p.is_dir() and p.name != "assets"]
    if odd:
        sys.exit(f"These files are not locked, so nothing was published: {odd}")
    print(f"locked {n} pages and the saved history")


if __name__ == "__main__":
    {"state": state, "pages": pages}[sys.argv[1]](Path(sys.argv[2]))
