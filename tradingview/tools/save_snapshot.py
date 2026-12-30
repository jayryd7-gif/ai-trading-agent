import sys, re, base64, json, pathlib
src, name = sys.argv[1], sys.argv[2]
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}-(gold|nasdaq)(-\d)?", name)
t = open(src).read()
m = re.search(r"SNAP:data:image/jpeg;base64,([A-Za-z0-9+/=]+)", t)
data = base64.b64decode(m.group(1))
assert data[:3] == b"\xff\xd8\xff"
out = pathlib.Path.home() / "Documents/Obsidian Vault/Trading Records/pictures/tradingview" / f"{name}.jpg"
out.write_bytes(data); print(out, len(data)//1024, "KB")
