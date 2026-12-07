"""박스스코어 코치 — 통계 계산 모듈 (웹 데모의 JS 도구와 같은 정의를 쓴다).

python3 analysis/stats.py                 → 선수/팀 요약 CSV 생성 (연대배)
python3 analysis/stats.py 노정호           → 한 선수 프로필 출력
python3 analysis/stats.py 김우진           → 동명이인이면 후보 목록 출력
python3 analysis/stats.py --data d3 노정호 → D3 디비전리그 데이터로 같은 분석
데이터셋은 data/<이름>/box.csv 형식이면 무엇이든 된다(연대배는 data/box.csv).
"""
import csv, json, sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
STATS = ["pts", "fg2", "fg3", "ft", "reb", "ast", "stl", "blk", "pf"]


def load(ds=None):
    global D
    if ds:
        D = ROOT / "data" / ds
    with open(D / "box.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in STATS + ["hour", "is_weekend", "team_score", "opp_score", "mvp"]:
            r[k] = int(r[k])
    return rows


def find_player(rows, name, team=None):
    """이름(+팀)으로 선수 찾기. 동명이인이면 후보를 모두 돌려준다."""
    keys = sorted({r["player_key"] for r in rows if r["player"] == name and (team is None or r["team"] == team)})
    return [dict(player_key=k, team=k.split("|")[0],
                 university=next(r["university"] for r in rows if r["player_key"] == k),
                 games=len({r["game_id"] for r in rows if r["player_key"] == k})) for k in keys]


def _avg(gs, k):
    return round(mean(g[k] for g in gs), 1) if gs else None


def player_profile(rows, key):
    gs = sorted([r for r in rows if r["player_key"] == key], key=lambda r: (r["date"], r["tipoff"]))
    if not gs:
        return None
    team = gs[0]["team"]
    team_pts = sum(r["team_score"] for r in gs)
    prof = dict(player_key=key, player=gs[0]["player"], team=team, university=gs[0]["university"],
                games=len(gs), jerseys=sorted({g["jersey"] for g in gs}),
                totals={k: sum(g[k] for g in gs) for k in STATS},
                per_game={k: _avg(gs, k) for k in STATS},
                high_pts=max(g["pts"] for g in gs), mvp_count=sum(g["mvp"] for g in gs),
                team_pts_share=round(100 * sum(g["pts"] for g in gs) / team_pts, 1) if team_pts else 0,
                pts_from={"2점": 2 * sum(g["fg2"] for g in gs), "3점": 3 * sum(g["fg3"] for g in gs),
                          "자유투": sum(g["ft"] for g in gs)},
                scoreless_games=sum(1 for g in gs if g["pts"] == 0 and g["reb"] == 0 and g["ast"] == 0),
                game_log=[{k: g[k] for k in ["date", "weekday", "tipoff", "stage", "opponent", "result",
                                             "team_score", "opp_score", "pts", "fg2", "fg3", "ft", "reb",
                                             "ast", "stl", "blk", "pf", "mvp"]} for g in gs])

    def split(name, cond):
        a = [g for g in gs if cond(g)]
        b = [g for g in gs if not cond(g)]
        return {name[0]: dict(games=len(a), pts=_avg(a, "pts"), reb=_avg(a, "reb")),
                name[1]: dict(games=len(b), pts=_avg(b, "pts"), reb=_avg(b, "reb"))}

    half = (len(gs) + 1) // 2
    order = {id(g): i for i, g in enumerate(gs)}
    cand = {
        "주말/평일": split(("주말", "평일"), lambda g: g["is_weekend"] == 1),
        "오전/오후(12시 기준)": split(("오전", "오후"), lambda g: g["hour"] < 12),
        "낮/저녁(19시 이후)": split(("낮", "저녁"), lambda g: g["hour"] < 19),
        "승/패": split(("승리", "패배"), lambda g: g["result"] == "W"),
        "예선/토너먼트": split(("조별 예선", "토너먼트"), lambda g: g["stage"] == "조별 예선"),
        "대회 전반/후반": split(("전반", "후반"), lambda g: order[id(g)] < half),
    }
    # 한쪽이 0경기인 비교는 의미가 없으므로 뺀다 (예: 주말에만 경기하는 리그의 주말/평일)
    prof["splits"] = {k: v for k, v in cand.items() if all(x["games"] > 0 for x in v.values())}
    # 데이터 충분성 판정 (AI가 과신하지 않도록 같이 넘긴다)
    prof["data_note"] = ("경기 수 3경기 미만: 패턴 판단 불가" if len(gs) < 3 else
                         "출전 기록은 있으나 득점·리바·어시가 거의 없음" if prof["per_game"]["pts"] < 1 and prof["per_game"]["reb"] < 1 else
                         "분할 비교는 경기 수가 적어 참고용")
    return prof


def league_context(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["player_key"]].append(r)
    ppg = sorted(((round(mean(g["pts"] for g in v), 2), k) for k, v in by.items() if len(v) >= 3), reverse=True)
    return dict(players=len(by), games=len({r["game_id"] for r in rows}),
                ppg_rank={k: i + 1 for i, (_, k) in enumerate(ppg)}, ppg_pool=len(ppg),
                avg_ppg_all=round(mean(p for p, _ in ppg), 2))


def team_profile(rows, team):
    gs = {}
    for r in rows:
        if r["team"] == team:
            gs.setdefault(r["game_id"], r)
    if not gs:
        return None
    games = sorted(gs.values(), key=lambda r: r["date"])
    scorers = defaultdict(int)
    for r in rows:
        if r["team"] == team:
            scorers[r["player"]] += r["pts"]
    total = sum(scorers.values())
    top = sorted(scorers.items(), key=lambda x: -x[1])
    return dict(team=team, games=len(games), wins=sum(g["result"] == "W" for g in games),
                ppg=round(mean(g["team_score"] for g in games), 1),
                opp_ppg=round(mean(g["opp_score"] for g in games), 1),
                top_scorers=[dict(player=p, pts=s, share=round(100 * s / total, 1)) for p, s in top[:5]],
                top2_share=round(100 * sum(s for _, s in top[:2]) / total, 1),
                results=[f"{g['date']} {g['stage']} vs {g['opponent']} {g['team_score']}-{g['opp_score']} {g['result']}" for g in games])


def write_summaries(rows):
    ctx = league_context(rows)
    out = []
    for k in sorted({r["player_key"] for r in rows}):
        p = player_profile(rows, k)
        out.append(dict(player_key=k, team=p["team"], university=p["university"], games=p["games"],
                        ppg=p["per_game"]["pts"], rpg=p["per_game"]["reb"], apg=p["per_game"]["ast"],
                        spg=p["per_game"]["stl"], bpg=p["per_game"]["blk"], high=p["high_pts"],
                        total_pts=p["totals"]["pts"], fg3_total=p["totals"]["fg3"], mvp=p["mvp_count"],
                        team_share=p["team_pts_share"], ppg_rank=ctx["ppg_rank"].get(k, "")))
    with open(D / "players_summary.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    teams = sorted({r["team"] for r in rows})
    tout = [team_profile(rows, t) for t in teams]
    with open(D / "teams_summary.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["team", "games", "wins", "ppg", "opp_ppg", "top2_share", "top_scorer"])
        for t in tout:
            w.writerow([t["team"], t["games"], t["wins"], t["ppg"], t["opp_ppg"], t["top2_share"],
                        f"{t['top_scorers'][0]['player']}({t['top_scorers'][0]['pts']})"])
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    ds = None
    if args[:1] == ["--data"]:
        ds, args = args[1], args[2:]
    sys.argv = [sys.argv[0]] + args
    rows = load(ds)
    if len(sys.argv) == 1:
        out = write_summaries(rows)
        print(f"players_summary.csv {len(out)}명, teams_summary.csv 저장")
    else:
        name = sys.argv[1]; team = sys.argv[2] if len(sys.argv) > 2 else None
        c = find_player(rows, name, team)
        if len(c) != 1:
            print(json.dumps({"candidates": c}, ensure_ascii=False, indent=1))
        else:
            p = player_profile(rows, c[0]["player_key"])
            ctx = league_context(rows)
            p["ppg_rank"] = f"{ctx['ppg_rank'].get(p['player_key'], '-')} / {ctx['ppg_pool']} (3경기 이상)"
            print(json.dumps(p, ensure_ascii=False, indent=1))
