"""2026 KBA D3 디비전리그 원자료 → 연대배와 같은 형식(data/d3/games.csv, data/d3/box.csv) + 무결성 검사.

원자료: data/d3/games_raw.txt  (match_id|일시|경기장|홈팀|홈점수|원정팀|원정점수)
        data/d3/box_raw_*.csv  (match_id,팀,등번호,이름,득점,2점,3점,자유투,리바,어시,스틸,블락,파울)
출처: https://www.kba-il.kr  (대회 일정 → 경기별 '종합 기록')
몰수 경기(20:0으로 처리돼 기록지가 빈 경기)는 games.csv에 forfeit=1로 남기고 박스스코어는 없다.
"""
import csv, sys
from datetime import date
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data" / "d3"
WD = "월화수목금토일"
STATS = ["pts", "fg2", "fg3", "ft", "reb", "ast", "stl", "blk", "pf"]

games = {}
for line in (D / "games_raw.txt").read_text(encoding="utf-8").splitlines():
    gid, when, venue, ta, sa, tb, sb = line.split("|")
    d, t = when.split()
    y, m, dd = map(int, d.split("-"))
    wd = WD[date(y, m, dd).weekday()]
    games[gid] = dict(game_id=gid, stage="정규리그", date=d, weekday=wd, is_weekend=int(wd in "토일"),
                      tipoff=t, hour=int(t[:2]), venue=venue, team_a=ta, score_a=int(sa), team_b=tb, score_b=int(sb))

rows = []
for p in sorted(D.glob("box_raw_*.csv")):
    for c in csv.reader(open(p, encoding="utf-8")):
        if not c:
            continue
        gid, team, no, name, *st = c
        g = games[gid]
        mine = team == g["team_a"]
        own, opp = (g["score_a"], g["score_b"]) if mine else (g["score_b"], g["score_a"])
        r = dict(game_id=gid, date=g["date"], weekday=g["weekday"], is_weekend=g["is_weekend"], tipoff=g["tipoff"],
                 hour=g["hour"], stage=g["stage"], team=team, university="D3 디비전리그", player_key=f"{team}|{name}",
                 player=name, jersey=no, opponent=g["team_b"] if mine else g["team_a"], team_score=own, opp_score=opp,
                 result="W" if own > opp else "L", mvp=0)
        r.update({k: int(v) for k, v in zip(STATS, st)})
        rows.append(r)

played = {r["game_id"] for r in rows}
for g in games.values():
    g["forfeit"] = int(g["game_id"] not in played)

errors = [f"득점 공식 불일치: {r['game_id']} {r['player_key']}" for r in rows if r["pts"] != 2 * r["fg2"] + 3 * r["fg3"] + r["ft"]]
team_sum = {}
for r in rows:
    team_sum[(r["game_id"], r["team"])] = team_sum.get((r["game_id"], r["team"]), 0) + r["pts"]
for (gid, t), s in team_sum.items():
    g = games[gid]
    want = g["score_a"] if t == g["team_a"] else g["score_b"]
    if s != want:
        errors.append(f"팀 합계 불일치: {gid} {t} {s} vs {want}")

print(f"경기 {len(games)}개 (기록 있음 {len(played)}, 몰수 {len(games) - len(played)}), 박스스코어 {len(rows)}줄, "
      f"선수 {len({r['player_key'] for r in rows})}명, 팀 {len({r['team'] for r in rows})}개")
print(f"검사 오류 {len(errors)}건")
for e in errors:
    print("  -", e)

with open(D / "games.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(next(iter(games.values())).keys())); w.writeheader(); w.writerows(games.values())
with open(D / "box.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
sys.exit(1 if errors else 0)
