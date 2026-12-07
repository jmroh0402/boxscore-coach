# 박스스코어 코치

**경기 기록 분석부터 경기 전 영양·컨디션 관리까지, AI 농구 전담 코치**

인공지능을 위한 데이터 분석 (2026-2학기) 기말 프로젝트 · AI 스포츠 코치 프로젝트팀

코치가 없는 대학 동아리·동호회 농구 선수를 위한 AI 코치다. 대회 박스스코어로 선수의 강점·약점과 패턴을 분석하고, 다음 경기 시각에 맞춘 경기 전 식사·수분·수면·워밍업 플랜을 만든다. 한 대회 전용이 아니라, 같은 형식으로 바꾼 어떤 대회 데이터나 직접 붙여넣은 내 기록으로도 돌아간다.

- **데모:** https://claude.ai/artifact/EjuH4ZyHsYFeBJyg3232JL (코치 탭: 데이터셋 선택·직접 입력 / 검증 실험 탭)
- **데이터 출처:** [2026 연세대 농구대회 스코어보드](https://yonsei-scoreboard.web.app/schedule), [2026 KBA D3 디비전리그](https://www.kba-il.kr/league/league_schedule.php?champs_id=447&tabNm=schedule)

## 어떻게 동작하나

```
사용자 입력(선수, 다음 경기 시각, 메모)
  → Claude 코치 (v2)  ⇄  페이지 안 계산 도구 4종
                          find_player · get_player_profile · get_team_profile · clock_times
                          find_player_all_datasets (여러 대회 데이터셋을 함께 검색)
  → 답변(기록 분석 + 경기 전 플랜 + 타임라인 JSON)
  → 플랜 검사기 (시각 계산 + 영양 규칙 7개)
```

AI는 숫자를 직접 계산하지 않고 도구가 계산한 값만 쓴다. 이름이 같은 선수가 여러 명이면 팀을 되묻고, 기록이 부족하면 판단하지 않는다.

| | v1 원자료 직접 (개선 전) | v2 계산 도구 (개선 후) |
| --- | --- | --- |
| AI에 주는 것 | 대회 원자료 전체 CSV | 규칙 + 영양 가이드라인, 데이터는 도구로 조회 |
| 숫자 계산 | AI가 직접 | `get_player_profile` |
| 동명이인 | 규칙 없음 | 후보가 2명 이상이면 되묻기 |
| 데이터 부족 | 규칙 없음 | `data_note`가 판단 불가면 지어내지 않기 |
| 플랜 시각 | AI가 직접 | `clock_times` |
| 다른 대회 | 한 대회만 | `find_player_all_datasets`로 다른 대회 기록도 찾아 비교 |

## 데이터

| 데이터셋 | 경기 | 박스스코어 | 선수 | 팀 | 무결성 검사 |
| --- | --- | --- | --- | --- | --- |
| 2026 연세대 농구대회 (대학 동아리) · `data/` | 63 | 1,294줄 | 441 | 32 | 오류 0건 |
| 2026 KBA D3 디비전리그 (동호회) · `data/d3/` | 62 (몰수 4경기 제외) | 1,188줄 | 257 | 12 | 오류 0건 |

무결성 검사: 선수마다 득점 = 2점×2 + 3점×3 + 자유투, 경기마다 팀 선수 득점 합 = 팀 점수.
동명이인과 경기마다 바뀌는 등번호 때문에 선수는 `팀|이름`으로 구분한다.

**직접 입력:** 데모의 데이터 메뉴에서 "직접 입력"을 고르고 아래 머리말로 내 경기 기록을 붙여넣으면 같은 분석이 된다(엑셀 복사 가능, 득점 공식 자동 검사).

```
날짜,시각,상대,팀점수,상대점수,득점,2점,3점,자유투,리바,어시,스틸,블락,파울
2026-11-01,10:00,번개,58,52,14,4,2,0,6,2,1,0,2
```

## 실행

Python 3 표준 라이브러리만 쓴다.

```bash
python3 analysis/build_data.py      # 연대배 원자료 → data/games.csv, data/box.csv + 무결성 검사
python3 analysis/build_d3.py        # D3 원자료 → data/d3/games.csv, data/d3/box.csv + 무결성 검사
python3 analysis/stats.py           # data/players_summary.csv, data/teams_summary.csv
python3 analysis/stats.py 노정호     # 한 선수 프로필 (JSON)
python3 analysis/stats.py 김우진     # 동명이인이면 후보 목록
python3 analysis/stats.py --data d3 노정호   # D3 데이터로 같은 분석
python3 web/build.py                # web/template.html + 데이터 → web/index.html
```

`web/index.html`은 Claude 아티팩트로 올려야 AI 기능(`claude.use("sample")`)이 동작한다. 브라우저에서 그냥 열면 기록지는 보이지만 AI는 꺼진다.

## 폴더

| 경로 | 내용 |
| --- | --- |
| `data/` | 연대배 원자료(`box_raw_*.csv`, `games_raw.txt`, `teams.csv`)와 정리된 CSV |
| `data/d3/` | D3 디비전리그 원자료와 정리된 CSV |
| `analysis/` | 데이터 정리·검사(`build_data.py`, `build_d3.py`), 통계(`stats.py`) |
| `web/` | 웹 데모 원본(`template.html`), 빌드(`build.py`), 완성본(`index.html`) |
| `prompts/` | 실제 사용한 프롬프트 (v1, v2 시스템 규칙, 영양 가이드라인, 답변 형식) |
| `verification/` | 검증 실험 설계와 결과 |

## 영양 가이드라인 근거

- Thomas, Erdman, Burke (2016). Position of the Academy of Nutrition and Dietetics, Dietitians of Canada, and the American College of Sports Medicine: Nutrition and Athletic Performance. https://pubmed.ncbi.nlm.nih.gov/26917108/
- GSSI, Numbers vs Reality (2024). https://performancepartner.gatorade.com/content/resources/pdfs/numbers-vs-reality-2024.pdf

코치는 일반적인 권고만 제시하며, 의학적 진단·처방은 하지 않는다.
