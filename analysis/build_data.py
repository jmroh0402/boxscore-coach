"""대회 원자료(box_raw_*.csv, games_raw.txt, teams.csv)를 정리해 분석용 CSV를 만들고 무결성을 검사한다.

출력
- data/games.csv : 경기 단위 (일시, 요일, 단계, 양 팀, 점수, 승패)
- data/box.csv   : 선수-경기 단위 박스스코어 (+ 경기 맥락)
검사
1) 선수 득점 = 2점×2 + 3점×3 + 자유투 인지
2) 팀 선수 득점 합 = 스코어보드 팀 점수 인지
"""
import csv, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"

teams = {}
with open(D / "teams.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        teams[int(r["team_id"])] = (r["team"], r["university"])

WEEK = {"월": 0, "화": 1, "수": 2, "목": 3, "금": 4, "토": 5, "일": 6}
games = {}
for line in (D / "games_raw.txt").read_text(encoding="utf-8").splitlines():
    gid, meta, a, b = line.split("|")
    m = re.match(r"(.+?) · (\d+)월 (\d+)일 \((.)\) (\d+):(\d+)", meta)
    stage, mon, day, wd, hh, mm = m.groups()
    ta, sa = map(int, a.split(":"))
    tb, sb = map(int, b.split(":"))
    games[gid] = dict(game_id=gid, stage=stage, date=f"2026-{int(mon):02d}-{int(day):02d}",
                      weekday=wd, is_weekend=int(WEEK[wd] >= 5), tipoff=f"{int(hh):02d}:{mm}",
                      hour=int(hh), team_a=ta, score_a=sa, team_b=tb, score_b=sb)

STATS = ["pts", "fg2", "fg3", "ft", "reb", "ast", "stl", "blk", "pf"]
rows = []
for p in sorted(D.glob("box_raw_*.csv")):
    with open(p, encoding="utf-8") as f:
        for c in csv.reader(f):
            if not c:
                continue
            gid, tid, no, name, *st = c
            tid = int(tid)
            mvp = name.endswith("*")
            name = name.rstrip("*").strip()
            g = games[gid]
            opp = g["team_b"] if tid == g["team_a"] else g["team_a"]
            own_s = g["score_a"] if tid == g["team_a"] else g["score_b"]
            opp_s = g["score_b"] if tid == g["team_a"] else g["score_a"]
            row = dict(game_id=gid, date=g["date"], weekday=g["weekday"], is_weekend=g["is_weekend"],
                       tipoff=g["tipoff"], hour=g["hour"], stage=g["stage"],
                       team=teams[tid][0], university=teams[tid][1],
                       player_key=f"{teams[tid][0]}|{name}", player=name, jersey=no,
                       opponent=teams[opp][0], team_score=own_s, opp_score=opp_s,
                       result="W" if own_s > opp_s else "L", mvp=int(mvp))
            row.update({k: int(v) for k, v in zip(STATS, st)})
            rows.append(row)

# --- 검사 ---
errors = []
for r in rows:
    if r["pts"] != 2 * r["fg2"] + 3 * r["fg3"] + r["ft"]:
        errors.append(f"득점 공식 불일치: {r['game_id']} {r['player_key']}")
team_sum = {}
for r in rows:
    team_sum[(r["game_id"], r["team"])] = team_sum.get((r["game_id"], r["team"]), 0) + r["pts"]
for (gid, t), s in team_sum.items():
    g = games[gid]
    want = g["score_a"] if teams[g["team_a"]][0] == t else g["score_b"]
    if s != want:
        errors.append(f"팀 합계 불일치: {gid} {t} 선수합 {s} vs 스코어 {want}")
missing = [g for g in games if not any(r["game_id"] == g for r in rows)]

print(f"경기 {len(games)}개, 박스스코어 {len(rows)}줄, 선수 {len({r['player_key'] for r in rows})}명")
print(f"누락 경기: {missing or '없음'}")
print(f"검사 오류 {len(errors)}건")
for e in errors:
    print("  -", e)

with open(D / "games.csv", "w", encoding="utf-8-sig", newline="") as f:
    out = []
    for g in games.values():
        out.append(dict(g, team_a=teams[g["team_a"]][0], team_b=teams[g["team_b"]][0]))
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader(); w.writerows(out)
with open(D / "box.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
sys.exit(1 if errors or missing else 0)
