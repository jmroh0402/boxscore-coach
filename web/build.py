"""data/ 의 대회 데이터셋들 → web/index.html (데이터를 페이지 안에 넣는다)

데이터셋을 하나 더 넣으려면 data/<id>/box.csv, games.csv 를 같은 형식으로 만들고 아래 DATASETS에 한 줄 추가한다.
"""
import csv, json
from pathlib import Path
R = Path(__file__).resolve().parents[1]
DATASETS = [("yonsei", "2026 연세대 농구대회 (대학 동아리)", R / "data"),
            ("d3", "2026 KBA D3 디비전리그 (동호회)", R / "data" / "d3")]
S = ["pts", "fg2", "fg3", "ft", "reb", "ast", "stl", "blk", "pf"]

def pack(ds_id, name, d):
    games = [g for g in csv.DictReader(open(d / "games.csv", encoding="utf-8-sig")) if g.get("forfeit", "0") != "1"]
    box = list(csv.DictReader(open(d / "box.csv", encoding="utf-8-sig")))
    univ = {}
    for r in box:
        univ.setdefault(r["team"], r["university"])
    teams = sorted(univ.items())
    tid = {t: i for i, (t, _) in enumerate(teams)}
    gid = {g["game_id"]: i for i, g in enumerate(games)}
    G = [[g["game_id"], g["stage"], g["date"], g["weekday"], g["tipoff"], tid[g["team_a"]], int(g["score_a"]),
          tid[g["team_b"]], int(g["score_b"])] for g in games]
    rows = [[gid[r["game_id"]], tid[r["team"]], r["jersey"], r["player"], *[int(r[k]) for k in S], int(r["mvp"])] for r in box]
    return {"id": ds_id, "name": name, "teams": [list(t) for t in teams], "games": G, "rows": rows}

data = {"datasets": [pack(*x) for x in DATASETS]}
js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
html = (R / "web/template.html").read_text(encoding="utf-8").replace("/*__DATA__*/null", js)
(R / "web/index.html").write_text(html, encoding="utf-8")
print(f"index.html {len(html.encode()) // 1024} KB · " + ", ".join(f"{d['id']} {len(d['rows'])}줄" for d in data["datasets"]))
