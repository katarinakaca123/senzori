"""Ubacuje sve CSV i SSL fajlove iz foldera 'merenja' u index.html.  Pokretanje: python build.py"""
import csv, json
from pathlib import Path

def num(v):
    try:
        return float(v.strip().replace(",", "."))
    except ValueError:
        return None

here = Path(__file__).parent
SR = {"Temperature": "Temperatura", "Pressure": "Pritisak", "Sound": "Zvuk", "Light": "Svetlost", "Humidity": "Vlažnost"}

def read_ssl(path):
    """EasySense fajl (.SSL), UTF-16."""
    L = path.read_text(encoding="utf-16").splitlines()
    info = dict(l.split("=", 1) for l in L if "=" in l)
    H = [l[7:].split(",") for l in L if l.startswith("Header=")]
    rows = [[float(v) for v in l[3:].split(",")[:len(H)]] for l in L if l.startswith("AD=")]
    t = info["StartTime"].split(",")[0].zfill(6)
    t0 = int(t[:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:])
    dt = int(info["Interval"]) / 1e6  # pretpostavka: mikrosekunde
    clock = lambda q: f"{int(q // 3600 % 24):02}:{int(q // 60 % 60):02}:{int(q % 60):02}"
    names = [("Atmosferski pritisak" if h[1] == "Pressure" and float(h[3]) >= 80 else SR.get(h[1], h[1])) + f" ({h[2]})" for h in H]
    return {"name": path.stem, "time": "vreme", "names": names,
            "x": [clock(t0 + i * dt) for i in range(len(rows))], "y": [list(c) for c in zip(*rows)]}

sets = []
for path in sorted((here / "merenja").glob("*")):
    if path.suffix.lower() == ".ssl":
        sets.append(read_ssl(path))
for path in sorted((here / "merenja").glob("*.csv")):
    lines = path.read_text(encoding="utf-8-sig").strip().splitlines()
    if not lines:
        continue
    sep = next((s for s in ";\t," if s in lines[0]), ",")
    head, *rows = list(csv.reader(lines, delimiter=sep))
    rows = [r for r in rows if len(r) == len(head)]
    cols = [j for j in range(1, len(head)) if any(num(r[j]) is not None for r in rows)]
    rows = [r for r in rows if all(num(r[j]) is not None for j in cols)]
    if not cols or not rows:
        print("Preskačem (nema brojeva):", path.name)
        continue
    sets.append({"name": path.stem, "time": head[0], "names": [head[j] for j in cols],
                 "x": [r[0] for r in rows], "y": [[num(r[j]) for r in rows] for j in cols]})

html = (here / "template.html").read_text(encoding="utf-8")
for i, s in enumerate(sets, 1):
    s["name"] = f"Merenje {i}"
data = json.dumps(sets or None).replace("<", "\\u003c")
(here / "index.html").write_text(html.replace("/*DATA*/null", data), encoding="utf-8")
print(f"Gotovo: index.html, broj merenja ubačenih: {len(sets)}")
