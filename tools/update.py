#!/usr/bin/env python3
"""Дописывает новые данные в index.html. Тексты страницы не трогает.

Запуск:  python3 tools/update.py tools/new.json          (проверка, без записи)
         python3 tools/update.py tools/new.json --write  (записать)

new.json:
{"gold": [["2026-12-23", открытие, максимум, минимум, закрытие], ...],   # GC=F, по дням
 "ry":   [["2026-12-22", 2.85], ...],                                      # DFII10, %
 "cot":  [["2026-12-22", чистая_позиция_контрактов], ...]}                 # Managed Money, длинные минус короткие
Строки с датами, которые уже есть на странице, пропускаются.
"""
import sys, re, json, datetime as dt

# Данные лежат в двух страницах: открытой и полной. Обновляются обе.
FILES = ["index.html", "razbor-w43vmezn8z/index.html"]
BASE = dt.date(2025, 12, 15)
MN = ["янв","фев","мар","апр","мая","июн","июл","авг","сен","окт","ноя","дек"]
def dn(iso): return (dt.date.fromisoformat(iso) - BASE).days
def die(m): sys.exit("ОШИБКА: " + m)

def main():
    if len(sys.argv) < 2: die("нужен путь к new.json")
    new = json.load(open(sys.argv[1], encoding="utf-8"))
    write = "--write" in sys.argv
    path = FILES[0]
    s = open(path, encoding="utf-8").read()
    m = re.search(r"var D=(\[\[.*?\]\]),RY=(\[\[.*?\]\]),COT=(\[\[.*?\]\]);", s)
    if not m: die("не нашёл блок данных в index.html")
    D, RY, COT = (json.loads(m.group(i)) for i in (1, 2, 3))
    today = dn(dt.date.today().isoformat())
    added = {"gold": 0, "ry": 0, "cot": 0}

    for iso, o, h, l, c in sorted(new.get("gold", [])):
        d = dn(iso)
        if d <= D[-1][0]: continue
        if d > today: die(f"золото {iso}: дата в будущем")
        if dt.date.fromisoformat(iso).weekday() > 4: die(f"золото {iso}: выходной день")
        o, h, l, c = (round(float(v), 1) for v in (o, h, l, c))
        if not (l <= min(o, c) and h >= max(o, c)): die(f"золото {iso}: максимум/минимум не сходятся с открытием/закрытием")
        prev = D[-1][4]
        if abs(c / prev - 1) > 0.15: die(f"золото {iso}: закрытие {c} отличается от предыдущего {prev} больше чем на 15% — проверьте источник")
        if (h - l) / c > 0.2: die(f"золото {iso}: слишком широкий день")
        D.append([d, o, h, l, c]); added["gold"] += 1

    for iso, v in sorted(new.get("ry", [])):
        d = dn(iso)
        if d <= RY[-1][0]: continue
        if d > today: die(f"доходность {iso}: дата в будущем")
        v = round(float(v), 2)
        if not (-2 < v < 6) or abs(v - RY[-1][1]) > 0.4: die(f"доходность {iso}: значение {v} выглядит ошибкой")
        RY.append([d, v]); added["ry"] += 1

    close = {r[0]: r[4] for r in D}
    for iso, net in sorted(new.get("cot", [])):
        d = dn(iso)
        if d <= COT[-1][0] + 3: continue
        if d > today: die(f"спекулянты {iso}: дата в будущем")
        net = int(net)
        if abs(net) > 400000 or abs(net - COT[-1][1]) > 80000: die(f"спекулянты {iso}: значение {net} выглядит ошибкой")
        days = [k for k in close if k <= d]
        if not days: die("нет цены на дату отчёта")
        px = close[max(days)]
        t = dt.date.fromisoformat(iso)
        COT.append([d, net, f"{t.day} {MN[t.month-1]} {t.year}", round(net * 100 * px / 1e9, 1), round(net * 100 * 31.1035 / 1e6)])
        added["cot"] += 1

    print("добавлено:", added, "| последний день цены:", (BASE + dt.timedelta(days=D[-1][0])).isoformat(), "закрытие", D[-1][4])
    if not any(added.values()): print("новых данных нет, файл не меняю"); return
    block = "var D=" + json.dumps(D) + ",RY=" + json.dumps(RY) + ",COT=" + json.dumps(COT, ensure_ascii=False) + ";"
    out = {}
    for f in FILES:
        t = open(f, encoding="utf-8").read()
        mm = re.search(r"var D=(\[\[.*?\]\]),RY=(\[\[.*?\]\]),COT=(\[\[.*?\]\]);", t)
        if not mm: die("не нашёл блок данных в " + f)
        if mm.group(0) != m.group(0): die("данные в " + f + " отличаются от " + FILES[0] + " — остановитесь и сообщите")
        t2 = t[:mm.start()] + block + t[mm.end():]
        if len(t2) < len(t): die("файл стал короче — что-то не так: " + f)
        out[f] = t2
    if write:
        for f, t2 in out.items():
            open(f, "w", encoding="utf-8").write(t2); print(f, "записан")
    else:
        print("проверка пройдена; для записи добавьте --write")

main()
