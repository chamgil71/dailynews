@AGENTS.md

# CLAUDE.md — AI News Brief 프로젝트 컨텍스트

> 세션 시작 시 이 파일을 읽고 현재 상태에서 이어서 작업합니다.
> **세션 시작 직후 반드시 `git pull origin main` 실행** — 자동 빌드 커밋(`stock_build.yml` 등)이 쌓여 있을 수 있음. 이를 건너뛰면 `publish/` 파일 충돌 발생.
> 세션 종료 전 "CLAUDE.md 업데이트해줘" 로 항상 갱신하세요.

---

## 프로젝트 개요

**레포**: `chamgil71/dailynews`  
**배포**: Vercel (메인) + GitHub Pages (백업)  
**목적**: RSS 뉴스 자동 수집 → AI 분석 → 웹사이트 + 이메일 + 텔레그램 발송

### 3채널 구조
| 채널 | 수집 | 빌드/배포 | 발송 |
|------|------|----------|---------|
| 뉴스 | `news.yml` KST 03:15 | 동일 워크플로우 | 배포 완료 후 즉시 |
| 주식 | Claude Code 루틴 21:25 | `stock_build.yml` 23:00 | `stock_send.yml` 익일 08:00 (일일 화~토) |
| 주간 주식 | Claude Code 주간 루틴 (토) | `weekly_build.yml` push 트리거 | `stock_send.yml` 일요일 08:00 |
| AI이슈 | `ai_issue.yml` 일 07:00 | 동일 워크플로우 | 배포 완료 후 즉시 |

### 핵심 파일 구조
```
core/shared/mailer.py      ← 이메일 발송 로직 (모든 채널 공통)
core/shared/telegram.py    ← 텔레그램 발송 로직 (모든 채널 공통)
scripts/send_email.py      ← 통합 이메일 발송 (--type news|stock|ai-issue)
scripts/send_telegram.py   ← 통합 텔레그램 발송 (--type news|stock|ai-issue)
scripts/run_news.py        ← 뉴스 수집·분석·MD저장 (발송 없음)
scripts/build_site.py      ← 뉴스 HTML 빌드
scripts/build_stock_site.py← 주식 HTML 빌드
scripts/build_ai_issue_site.py ← AI이슈 HTML 빌드
scripts/build_cardnews.py  ← 카드뉴스 HTML 생성 (--type news|ai-issue|stock|all)
scripts/generate_cardnews_images.py ← HTML → 1080×1080 PNG (Playwright/Pillow)
scripts/post_cardnews.py   ← 카드뉴스 SNS 발송 (--type, --platform instagram|telegram|twitter)
scripts/migrations/        ← 일회성 마이그레이션 스크립트 (init_db, migrate_*)
.github/workflows/
  news.yml                 ← 뉴스 전체 파이프라인
  stock_build.yml          ← 주식 빌드·배포
  stock_send.yml           ← 주식 발송 (이메일·Notion·텔레그램)
  ai_issue.yml             ← AI이슈 전체 파이프라인
  cardnews.yml             ← 카드뉴스 빌드+SNS 발송 (3개 채널 트리거)
```

### 카드뉴스 출력 구조
```
publish/cardnews/
  news/      YYYY-MM-DD.html + YYYY-MM-DD-{N}.png + data.json
  ai-issue/  YYYY-MM-DD.html + YYYY-MM-DD-{N}.png + data.json
  stock/     YYYY-MM-DD.html + YYYY-MM-DD-{N}.png + data.json
```

### `publish/` 폴더 — "소스 코드"가 아니라 "커밋된 빌드 산출물"

이 저장소는 별도 gh-pages 브랜치나 Vercel 빌드 스텝을 쓰지 않고, **`publish/` 폴더 자체를 git에 커밋**해서 배포한다
(`vercel.json`이 `publish/**`를 그대로 정적 서빙). 그래서 이 폴더 안에는 성격이 다른 두 종류의 파일이 섞여 있다 — 헷갈리기 쉬우므로 명확히 구분:

| 구분 | 예시 | 누가 갱신하나 |
|---|---|---|
| **소스 코드** (`themes/*.py`, `templates/*.html`, `scripts/*.py`, `vercel.json`) | `themes/layouts/editorial.py` | 사람이 직접 수정 → 커밋하면 그 즉시 반영. **워크플로우가 매일 이 코드를 실행**해서 새 HTML을 생성 |
| **날짜별 정적 페이지** (`publish/news\|ai-issue\|stock/YYYY-MM-DD.html`, `data.json` 등) | `publish/news/2026-07-22.html` | `news.yml`/`ai_issue.yml`/`stock_build.yml`이 **그날 하루치만** 생성해서 커밋. **과거 날짜 파일은 워크플로우가 다시 만들거나 고치지 않는다** — 한 번 생성되면 사람이 직접 고치지 않는 한 영구히 그 상태로 고정 |
| **루트 허브 페이지** (`index.html`=`app.html` 컴파일 산출물, `archive.html`) | `publish/index.html` | `news.yml` 실행 시마다 `build_site.py`가 `app.html`(소스)로부터 매번 새로 컴파일해서 덮어씀 |

**실무 함의**: 헤더 버튼 하나를 소스 코드(`themes/layouts/editorial.py`, `templates/header.html`, `publish/app.html`)에 추가하면 **내일부터 생성되는 새 페이지에는 자동 반영**되지만, **이미 만들어진 과거 날짜 페이지(수십~수백 개)는 자동으로 바뀌지 않는다** — 소급 반영하려면 그 정적 HTML 파일들을 직접 고쳐서 커밋해야 한다 (2026-07-23 About 페이지 작업이 이 케이스: 소스 3곳 수정 + 과거 196개 파일 스크립트 일괄 패치를 별도로 진행).

이 파일들은 로컬 git 워킹 디렉터리에서 수정한 시점에는 **로컬에만 존재** — `git push origin main`을 실행해야 GitHub 원격 저장소에 반영되고, 그 순간 Vercel Git Integration이 감지해서 프로덕션에 자동 배포된다 (별도 승인 절차 없음).

### 헤더 "우측 아이콘 링크"(구독/GitHub/소개 등) 커버리지 맵 — 테마별로 몇 개 파일을 고쳐야 하나

사이트는 서버 렌더링 경로가 테마마다 다르므로, 헤더에 아이콘 하나를 추가하려면 **"몇 개 파일을 고쳐야 전체 반영되는지"가 테마마다 다르다**:

| 렌더링 경로 | 실제 사용 파일 | 커버 범위 |
|---|---|---|
| **SPA** (`/` 홈, 클라이언트 테마 전환기) | `publish/app.html`(소스) → `build_site.py`가 `publish/index.html`로 컴파일 | 헤더 HTML 마크업은 **1벌만 존재**하고, 6개 테마(classic/minimal/ink/forest/editorial/terminal)는 `[data-theme="..."]` CSS 변수 치환으로만 색이 바뀜. **`app.html` 1곳만 고치면 SPA의 6개 테마 전부에 자동 적용** |
| **뉴스/AI이슈/아카이브 서브페이지** (editorial 테마, 현재 `SITE_THEME_DEFAULT`) | `themes/layouts/editorial.py::_layout()` | editorial 전용 커스텀 레이아웃(HTML을 Python f-string으로 직접 생성, `base.py`/`templates/*.html` 미사용). **이 파일 1곳만 고치면 news/ai-issue/archive 전체 반영** — 단, editorial 테마가 활성일 때만 (지금은 기본값이라 실질적으로 늘 적용됨) |
| **주식 서브페이지** (모든 skin 공통) | `templates/header.html` (Jinja `{% include %}`, `web_news.html`/`web_stock.html`이 공유) | `base.py`를 거치는 **classic/ink/forest/minimal 4개 스킨이 이 파일 1개를 공유**하므로 1곳만 고치면 4개 스킨 동시 반영. `editorial.py::render_stock_report()`도 내부적으로 `base.py`+`header.html` 경로를 재사용하므로 주식 페이지는 활성 테마와 무관하게 **항상 이 파일을 거침** |
| **`terminal` 테마** (현재 비활성 — `SITE_THEME`을 "terminal"로 바꿔야 서버 렌더링에 등장) | `themes/layouts/terminal.py::_layout()` | editorial과 마찬가지로 완전 독립 커스텀 레이아웃. **단, 애초에 구독·GitHub 아이콘 버튼 자체가 없는 미니멀한 상단바(topbar)라 "About 아이콘 하나만 추가"가 부자연스러움** — 2026-07-23 About 작업에서 의도적으로 손대지 않음. `SITE_THEME=terminal`로 전환할 계획이 생기면 이때 아이콘 버튼 영역을 새로 설계해야 함 |
| **이메일 템플릿** (`templates/email_*.html`) | 헤더 구조 자체가 다름(구독취소 링크만 존재) | "상단 우측 탭 링크" 개념이 적용되지 않는 별도 시스템 — 대상 아님 |

**결론**: "파일 하나만 고치면 전체 반영되냐"는 렌더링 경로에 따라 다르다 — `templates/header.html`은 **의도적으로 공유 partial**이라 여러 스킨을 한 번에 커버하도록 설계돼 있고, `editorial.py`/`terminal.py`는 **의도적으로 완전 독립**된 커스텀 레이아웃이라 서로 다른 파일을 각자 고쳐야 한다 (패턴 12 참고 — editorial/terminal은 통일 대상이 아님).

---

## 작업 브랜치 규칙

- **`main`**: 완성·검증된 것만 병합
- Claude Code 웹은 세션마다 브랜치를 자동 생성함 (삭제 가능 — CLAUDE.md가 공유 기억)
- 작업 완료 → main 머지/cherry-pick → 세션 브랜치 삭제 (GitHub UI: /branches)
- 세션 종료 전 반드시 "CLAUDE.md 업데이트해줘" 로 상태 기록

## 주식 루틴 Step 6 — main 직접 push (중요)

Claude Code 웹 환경은 세션 브랜치 제약으로 `git push origin main`이 불가.
**반드시 `mcp__github__push_files` MCP 도구를 사용해 main 브랜치에 직접 커밋한다.**

```
도구: mcp__github__push_files
파라미터:
  owner: chamgil71
  repo: dailynews
  branch: main
  message: "📊 주식 시황 YYYY-MM-DD"
  files: [{ path: "reports/stock/stock_YYYY-MM-DD.md", content: <MD 전체 내용> }]
```

- git add/commit/push 명령어 사용 금지 (세션 브랜치로 푸시되어 PR 생성됨)
- push 성공 시 stock_build.yml이 즉시 트리거 → 빌드·배포·이메일·텔레그램 자동 처리

---

## 현재 상태 (2026-09-30, 세션 28 마감)

> **다음 세션 시작 시**: 10/4(일)·10/5(월) 확인 항목(검증 필요 목록 하단) 먼저 점검. 로컬 테스트는 `PYTHONUTF8=1 python -m pytest tests/`, 로컬 curl 은 `--ssl-no-revoke` 필요.

### 사용자 조치 대기 (기록만 — 2026-09-30 결정: 별도 착수 없음)
- (보류, 2026-09-30 사용자 결정) Threads 토큰 재발급(8/10 만료, 카드뉴스 실행마다 실패 알림) / AdSense 승인 후 슬롯 ID 교체 / Twitter 키 발급
- (완료 2026-09-30) GitHub 토큰 `content_write`·`allrepo`·`obsi` 삭제(사용자). Vercel 환경변수 `GH_CONTENTS_TOKEN`·`GITHUB_REPOSITORY`는 남아 있으면 삭제 가능(api/*.py 미사용 — 필수 6개: GMAIL_USER·GMAIL_APP_PASSWORD·SITE_BASE_URL·SUPABASE_SERVICE_KEY·SUPABASE_URL·UNSUBSCRIBE_SECRET)
- (완료 2026-09-30) `OBSI_PUSH_TOKEN` 등록 — dispatch 실행으로 obsi checkout·노트 판정 성공 확인(생성 대상 0건이라 push 권한은 10/4 첫 자동 실행에서 확인)
- (확인됨 2026-09-30) Facebook `META_PAGE_ACCESS_TOKEN`은 유효 — text 모드 게시 성공 로그 확인

### 완료된 작업 (main 반영 완료)
- [x] **리포트 머리말 파싱 통합 (`core/shared/report_meta.py`) — 프론트매터 전환 대신** (2026-09-30) — 세션 28차(7)
  - 검토 결과(사용자 결정 A안): 머리말에서 실제 쓰는 값은 생성시각·뉴스 수집통계·주간 기간 3가지뿐이고 현 파서 성공률 사실상 100%(320개 중 초기 포맷 3개만 생성시각 없음). YAML 프론트매터 전환은 생산 3곳+Claude 루틴 2개+MD→HTML 렌더 4곳+읽는 곳 5곳 수정, 옵시디언 노트 프론트매터 이중화, 화면의 '생성:' 줄 소실, 과거 320개 이중 지원이 필요한 데 비해 실익이 작아 **형식은 유지하고 읽는 쪽만 통합**
  - `parse_report_meta(md) → ReportMeta(generated_at, data_as_of, period, stats)` — 검색 범위를 머리말(첫 `## ` 전, 최대 15줄)로 한정(기존 정규식 3종은 문서 전체에서 '기간:'을 찾아 본문 오매칭 위험). `report_generated_at()`은 `report_date.py`에서 이동
  - 교체: `build_site.py`(수집 통계), `build_stock_site.py::_parse_week_range`, `notify_pipeline.py`(주간 기간), `mailer.py`(주간 이메일 기간), 빌드 3종 `report_generated_at` import
  - 검증: 기존 파서 5종 vs 신규 — 과거 리포트 320개 결과 차이 0건. `tests/test_report_meta.py`(단위 4 + 과거 리포트 전체 회귀 320) — **Claude 루틴이 새 머리말 변형을 만들면 이 테스트가 실패**. 전체 372 passed
  - 프론트매터가 필요한 기능(태그 검색 등)이 생기면 `report_meta.py` 한 곳만 확장
- [x] **레거시 토큰·Secret 정리** (2026-09-30) — 세션 28차(6): `GH_CONTENTS_TOKEN`·`RECIPIENT_EMAIL`·`RESEND_API_KEY` Secret 삭제, `config/settings.py`·`.env.example`·`ai_issue_obsi.yml`(폴백 제거, `OBSI_PUSH_TOKEN`만 사용)에서 흔적 제거, `docs/env_spec.md`에 삭제 기록. 상세는 아래 환경변수 표 하단
- [x] **Vercel 구독 API 4종 500 수정 — `.vercelignore` 루트 항목 앵커** (2026-09-30) — 세션 28차(5)
  - 증상: `/api/subscribe|confirm|unsubscribe|manage` 전부 `FUNCTION_INVOCATION_FAILED`. Vercel 런타임 로그 `ModuleNotFoundError: No module named 'requests'` (`api/_supabase.py`)
  - 원인: 2026-07-25 `c91e212c`(번들 225MB 대응)에서 추가한 `.vercelignore`의 `requirements.txt`가 슬래시 없이 적혀 gitignore 규칙상 모든 깊이에 매칭 → `api/requirements.txt`까지 번들 제외 → 의존성 미설치. 7/25 이후 구독 API 전부 장애였을 것(구독 기능은 현재 미사용)
  - 수정: 루트 전용 항목 전부 `/` 앵커(`/requirements.txt`·`/main.py`·`/worklog.md`·`/scripts/` 등). `git -c core.excludesFile=.vercelignore check-ignore -v`로 `api/*`는 포함, 나머지는 기존대로 제외 확인
  - 배포 후 확인: `unsubscribe`·`manage`·`confirm` 파라미터 없이 400(정상 오류 페이지), `subscribe` GET 302 — 함수 정상 기동. (로컬 PC는 SSL 해지 확인 문제로 `curl --ssl-no-revoke` 필요)
  - **주의(재발 방지)**: `.vercelignore`에 항목을 추가할 때 루트 파일·폴더는 반드시 `/`로 시작할 것
- [x] **세션 브랜치 정리 + 누락된 8/26 주식 리포트 복구 + 검증 목록 정리** (2026-09-30) — 세션 28차(4)
  - 원격 브랜치 29개 전수 조사(병합 여부 + `git cherry`로 main에 없는 커밋 확인) → 28개 삭제(병합됐거나, 닫힌 PR·이후 재작업으로 대체된 것). 로컬 옛 브랜치 2개도 삭제(5월, main 포함)
  - **발견**: `stock_2026-08-26.md`가 main에 없고 `claude/magical-cerf-oftiub`에만 존재 — 그날 루틴이 main 대신 세션 브랜치로 push(Step 6 `mcp__github__push_files` 미사용 추정). 리포트 온전(9섹션·116줄) 확인 후 cherry-pick → `stock_build.yml` push 빌드로 `publish/stock/2026-08-26.html` 생성(`d13196b3`, 이 빌드에서 헤더 테마 버튼 변경도 전 주식 페이지에 반영). 3일 초과라 발송·카드뉴스 없음
  - 검증 목록: 라이브 사이트·저장소·Actions 로그로 21건 확인 체크, 이미지 모드 전용 3건은 "이미지 재개 시 확인" 1건으로 통합, 장애 시에만 확인 가능한 항목은 표시
  - **신규 발견**: `/api/unsubscribe`·`/api/manage`가 파라미터 없이도 500 `FUNCTION_INVOCATION_FAILED` — 검증 필요 목록에 등록(미조사)
- [x] **서브페이지 테마 버튼 → SPA 테마 패널 연결** (2026-09-30) — 세션 28차(3)
  - 확인: "테마 chip 그룹 분리" TODO는 이미 `4708f579`에서 구현·반영돼 있었음(문서만 미갱신 — 패턴 9). 주식 페이지(`templates/header.html`)의 테마 버튼은 `window.openThemePanel`이 서브페이지에 없어 **눌러도 아무 동작 없던 죽은 버튼**이었고, editorial(뉴스·AI이슈·아카이브)에는 버튼 자체가 없었음
  - 서브페이지는 독립 레이아웃이라 제자리 테마 전환이 구조상 불가 → 테마 버튼을 `index.html#theme-{탭}` 링크로: `templates/header.html`(주식, `active_tab`) + `editorial.py::_layout()`(`_SVG_THEME`, `active`). SPA(`app.html`+`index.html`) hash 라우팅이 `#theme-*`면 해당 탭 전환 + `openThemePanel()` 후 hash 제거 (기존 `#ai-issue`/`#stock` 동작 유지)
  - 반영 범위: 주식·AI이슈 페이지는 다음 빌드 때 전체 재생성으로 자동 반영, 뉴스는 이후 생성분부터(과거 뉴스 HTML은 소급 패치 안 함), `index.html`은 직접 패치
- [x] **`post_cardnews.py` 플랫폼별 모듈 분리 + GitHub Actions Node 24 전환** (2026-09-30) — 세션 28차(2)
  - `post_cardnews.py` 662→130줄(진입점: `run()`/`main()`/`PLATFORM_HANDLERS`/기본 플랫폼·날짜 결정만). 핸들러는 `scripts/sns/{instagram,threads,facebook,telegram,twitter}.py`, 공통 유틸 `scripts/sns/common.py`(env·PNG 경로·이미지 URL·사이트 URL·CDN 확인·config 로드), 캡션 `scripts/sns/caption.py` — 전 파일 200줄 이하
  - 동작 변경 없음: 실데이터 31개 날짜×링크 유무 62건 캡션 기존과 불일치 0건. Instagram 재시도 2곳은 `_post_with_retry()`로 공통화(2207027만 재시도, 횟수·간격 동일). 테스트 `tests/test_sns_modules.py` 4건 추가, 전체 48 passed
  - **Node 20 deprecation 경고 대응**: 전 워크플로우 `actions/checkout@v4→v7`, `setup-python@v5→v7`, `upload-pages-artifact@v3→v5`, `deploy-pages@v4→v5`. 호환성 확인 — upload-pages-artifact v4+ 는 점(.) 파일 제외(`publish/`에 없음), setup-python v7 은 `pip-install` 입력 제거·EOL 버전 제거(미사용, 3.11 사용)
- [x] **AI이슈 주간 → 옵시디언(obsi) → mywiki 자동 등록 + 누락분 백필** (2026-09-30) — 세션 28차
  - **사용자 결정(2026-09-30)**: ① 주간 자동 등록 + 누락 9주(08-02~09-27) 백필 진행 ② 월간은 당분간 수동(Claude 작성) 유지 ③ 토큰은 기존 PAT 사용, 안 되면 새로 발급
  - `.github/workflows/ai_issue_obsi.yml` 신설 — `AI Issue Weekly Report` 성공 시 `workflow_run`으로 실행 + `workflow_dispatch`(`date` 입력 시 그 날짜만). obsi를 `msshin/10-Projects/AI이슈`만 sparse checkout → 노트 생성 → obsi main push → obsi `publish.yml`이 mywiki 게시. 기존 `ai_issue.yml`은 수정하지 않음(발송 파이프라인과 분리, 실패해도 AI이슈 발송에 영향 없음)
  - 토큰: `secrets.OBSI_PUSH_TOKEN || secrets.GH_CONTENTS_TOKEN` — 새 PAT를 `OBSI_PUSH_TOKEN`으로 등록하면 자동으로 우선 사용. 실패 시 모니터 채널로 `AI이슈 옵시디언 등록 파이프라인 실패` 알림(`notify_pipeline.py --type obsidian`)
  - `core/ai_issue/obsidian_export.py` + `scripts/export_obsidian_notes.py` — **노트가 없는 날짜만 생성**(since `OBSI_SYNC_SINCE=2026-08-02`, 이전은 수동 구간) → 누락 주차는 다음 실행 때 자동 백필, 이미 있는 노트(옵시디언 수기 편집 포함)는 절대 덮어쓰지 않음. 생성 노트는 수동 등록분(07-12·07-26)과 **바이트 단위 동일** 확인
  - **백필 완료(2026-09-30)**: 기존 토큰 실패로 로컬 `C:\obsidian`에서 같은 스크립트로 9건(08-02~09-27) 생성 → obsi `c1481d0` push → obsi publish.yml 성공 → mywiki `90aafc2`(`content/report/AI이슈/` 9개) → Quartz Pages 배포 성공
  - 테스트: `tests/test_obsidian_export.py` 4건, 전체 `PYTHONUTF8=1 pytest tests/` 44 passed (Windows 로컬은 `PYTHONUTF8=1` 없으면 `test_stock_v6.py`가 cp949 디코드 오류로 수집 실패 — 기존 환경 문제)

- [x] **정적 페이지 "생성 시각"을 빌드 시각 → 리포트 실제 생성 시각으로 (결정적 빌드 출력)** (2026-09-29) — 세션 27차(3) — **main push 완료**
  - **문제**: 주식(`build_stock_site.py`)·AI이슈(`build_ai_issue_site.py`)는 빌드마다 과거 페이지까지 전체 재생성하는데, 하단 "생성 … KST"에 `datetime.now()`(빌드 시각)를 넣어 **내용이 같아도 매번 모든 파일이 바뀜** — 주식 빌드 커밋마다 약 100개 파일(각 1줄) 변경, AI이슈 매주 약 20개. 저장소 비대·커밋 이력 잡음 + 과거 페이지에 실제 생성 시각이 아닌 마지막 빌드 시각이 표시되는 오표기
  - `core/shared/report_date.py::report_generated_at(md_text, fallback)` 신설 — MD 머리말(앞 15줄)의 `생성일시: …`(뉴스·AI이슈) / `생성: …`(주식 일일·주간) 추출, 없으면 리포트 날짜(초기 포맷 3개: news 05-23·05-24, stock 05-18)
  - 적용: 주식·AI이슈·뉴스 페이지 ctx `now`, 아카이브 3종(`now` = 목록 중 최신 리포트 날짜), AI이슈 `data.json` `updated`(= 최신 리포트 날짜, 소비처 없음)
  - 검증: 주식 99개·AI이슈 18개 페이지 2회 렌더 비결정 0건, 주식 커밋본 대비 차이는 생성줄(84개) + 기존 (주간) 표기 변경(15개)뿐. `pytest tests/` 40 passed(신규 `tests/test_report_date.py`)
  - **다음 빌드 1회는** 생성줄이 새 값으로 바뀌며 전체 파일이 한 번 더 커밋됨(정상) → 그 이후부터 실제 바뀐 파일만 커밋
  - **원칙(주식·AI이슈)**: `publish/stock|ai-issue/*.html`은 매 빌드 재생성되는 산출물 — **내용 수정은 `reports/**/*.md`(원본)에서**. HTML 직접 수정은 다음 빌드에 덮어써짐. (뉴스는 그날 것만 생성하므로 과거 HTML이 고정되는 반대 구조)
  - 별건 발견: 로컬에서 AI이슈 페이지를 렌더하면 커밋본과 코드블록 내용 일부(144줄)가 다름 — 이번 변경 전 코드로도 동일하게 발생(무관). 로컬/CI 렌더 환경 차이로 추정, 미조사
- [x] **주식 발송 중복 제거(주간 일요일 1회·일일 화~토) + 카드뉴스는 실제 발송한 날만 + 주간 "(주간)" 표기** (2026-09-29) — 세션 27차(2) — **main push 완료**
  - **증상(실행 로그로 확인)**: 주간 시황이 **일요일+월요일 두 번** 발송(9/13·14, 9/20·21, 9/27·28), 추석 연휴에 9/23 일일 리포트가 **9/24·25·26 세 번** 발송. AI이슈는 일요일 1회로 정상(중복으로 보인 건 주간 주식)
  - **원인**: `stock_send.yml` cron이 `0 23 * * 0-6`(매일, 주석은 "월~토"로 불일치) + "3일 이내 최신 리포트"를 **보냈는지 확인 없이** 매번 선택 → 새 리포트 없는 날(월·휴장) 직전 리포트 재발송. `cardnews.yml`은 `stock_send` **성공이면 무조건** 실행돼 SNS도 매일 중복, 주간 SNS는 토(주간 빌드)·일·월 3회
  - `scripts/select_stock_send_target.py` 신설 (bash 인라인 → 테스트 가능한 Python): 일=주간 / 화~토=일일 / 월=없음, **기준일 이전 날짜만**, 3일 초과 제외, **중복 방지 = 리포트 최초 커밋 시각 < 직전 정기 실행 시작 시각이면 이미 발송된 것**(보낸 기록 커밋 불필요 — git 이력 + Actions API). 직전 실행 조회 실패 시 "어제 날짜 리포트만" 보수 규칙. `--date` 수동 재발송은 규칙 미적용
  - `stock_send.yml`: cron `0 23 * * 1-6`(KST 화~일), `permissions: actions: write`, checkout `fetch-depth: 0` + `filter: blob:none`, 마지막 스텝에서 **발송한 경우에만** `gh workflow run cardnews.yml -f type=stock -f date=…`
  - `cardnews.yml`: workflow_run 트리거에서 `Stock Briefing Send`·`Weekly Stock Build` 제거 (뉴스·AI이슈는 기존 유지)
  - 주간 표기 `YYYY-MM-DD (주간)`: `core/shared/report_date.py::weekly_label()` — 주식 아카이브(`templates/web_stock_archive.html`)·주간 페이지 제목(`build_stock_site.py`)·이메일 제목(`send_email.py`)·SNS 캡션(`post_cardnews.py`, 주간 온도계·핫 테마 형식)·SPA 사이드바/아카이브/본문 제목(`app.html`+`index.html` `weeklyLabel()`). 파일명 `weekly_YYYY-MM-DD.md`·루틴은 변경 없음. 텔레그램은 기존대로 기간(`week_range`) 표기
  - `docs/weekly_routine_v1.md`: "이메일·HTML 수동 처리"/미완 체크리스트 등 낡은 부분 현행화, 실제 실행 시각(토 15:20 KST 전후) 불일치 메모
  - 검증: `pytest tests/` 33 passed(신규 `tests/test_stock_send_target.py` 17건), **실제 9/13~9/29 이력 재현** — 일요일 주간 1회, 월 없음, 9/25·9/26 중복 차단, 나머지 전날 리포트 정상 선택. 주간 표기 렌더링(아카이브·주간 페이지·이메일 제목·SNS 캡션) 확인, SPA 인라인 스크립트 node 파싱 OK, YAML 파싱 OK
  - **이미 생성된 과거 정적 페이지**: 주식 페이지·아카이브는 `build_stock_site.py`가 매 빌드마다 전체 재생성하므로 다음 주식 빌드 때 자동 반영. `index.html`은 직접 패치함
  - **9/5 주간 리포트 누락 발견**: `reports/stock/weekly_2026-09-05.md` 없음 — 그 주 주간 루틴이 실행/push되지 않음 (원인 미확인)
- [x] **카드뉴스 이미지 생성 중단 + SNS 텍스트 전용 발송 전환 + 플랫폼별 실패 알림** (2026-09-29) — 세션 27차 — **main push 완료**
  - **배경(로그로 확인)**: 9/26~9/28 `cardnews.yml` 4회 실행 모두 Instagram·Facebook·Telegram은 ✅ 성공, **Threads만 ❌ 토큰 만료**(`OAuthException code 190`, 2026-08-10 만료). 플랫폼은 원래 서로 독립 실행이라 전체가 막힌 게 아니었는데, 한 곳 실패로 스텝 전체가 failure → 알림 내용이 "카드뉴스 SNS 파이프라인 실패"뿐이라 원인을 알 수 없었음. 이번 세션부터 로컬에 `gh` CLI가 있어 Actions 로그 직접 조회 가능(`gh run view <id> --log`)
  - **발송 모드 스위치**: `.github/workflows/cardnews.yml` job env `CARDNEWS_MODE: text` 한 줄. `text`면 폰트/Playwright 설치·카드 HTML 빌드·PNG 생성·카드 커밋·CDN 대기 스텝 전부 skip. **이미지 카드 재개 = 이 값을 `image`로 변경하는 것만으로 끝** (이미지 코드 경로는 삭제하지 않고 보존)
  - `scripts/post_cardnews.py`: `--mode text|image`(기본값 env `CARDNEWS_MODE` → 없으면 image), 모든 핸들러에 `mode` 인자. text 모드 동작 — Threads: 텍스트 강제 / Facebook: `/feed` message+link(이미지 없음) / Telegram: 캡션+버튼 1건 / Twitter: 미디어 없이 트윗 / **Instagram: API가 텍스트 단독 게시 미지원 → `PlatformSkipped`(실패로 집계 안 함)**. `--platform` 미지정 시 `config/cardnews_themes.json` `sns.default_platforms[mode]` 사용 — text: `threads,facebook`(telegram은 `send_telegram.py` 텍스트 브리핑과 완전 중복이라 제외), image: 기존 4개. 발송 로직은 `run()`으로 분리
  - `core/shared/sns_source.py` 신설: SNS 캡션을 **카드 빌드 산출물(`publish/cardnews/*/data.json`)이 아닌 원본 발행 데이터**(`publish/news/data.json`, `publish/ai-issue/YYYY-MM-DD.json`, `publish/stock/data.json`)에서 읽음 → 카드 빌드를 멈춰도 캡션·최신 날짜가 갱신됨. `build_cardnews.py`의 extra_data 추출 중복 로직 3곳도 이 모듈로 위임(기존 카드 data.json과 112/16/81건 비교 불일치 0건 확인)
  - `core/shared/sns_report.py` 신설: 플랫폼별 성공/건너뜀/실패 집계 + 사유 분류(토큰 만료 190 / 환경변수 누락 / 기타 요약) → `$GITHUB_OUTPUT`에 `failed`·`detail` 기록
  - `scripts/notify_pipeline.py`: `--detail` 인자 추가, 실패 알림 본문에 플랫폼별 결과 표시(텔레그램 Markdown 특수문자 이스케이프). `cardnews.yml` 알림 스텝은 detail을 `${{ }}` 직접 삽입이 아닌 env(`SNS_FAIL_DETAIL`)로 전달(외부 API 오류문의 셸 인젝션 방지)
  - 테스트: `tests/test_sns_text_mode.py` 15건 신규(네트워크 호출 없음, 핸들러 monkeypatch) 전부 통과 + 기존 `tests/test_stock_v6.py` 83건 통과. 실데이터로 3채널 텍스트 캡션 dry-run 확인(실발송 없음)
  - **현재 예상 동작**: text 모드 기본 발송은 threads+facebook → Threads는 토큰 재발급 전까지 계속 실패하므로 **매 실행마다 "❌ threads: 토큰 만료" 알림이 옴**(Facebook은 성공). 알림을 멈추려면 Threads 토큰 재발급 또는 `sns.default_platforms.text`에서 threads 제거
  - **알려진 부채**: `post_cardnews.py` 658줄로 200라인 규칙 초과(이번 작업 전부터 608줄). 플랫폼별 모듈 분리(`scripts/sns/{instagram,threads,facebook,telegram,twitter}.py`) 필요 — 다음 개발 TODO로 등록
- [x] **AI이슈 8/2 주간 리포트 미생성 원인 규명 + mini→full 모델 에스컬레이션 구조 수정 + 수동 백필** (2026-08-05) — 세션 26차 — **커밋 `76ff82a4`(코드 수정) + `fa9cca93`(리포트 백필) main push 완료**
  - 증상: `reports/ai-issue/`에 8/2(일)자 파일이 통째로 없음. `ai_issue.yml` cron(KST 일 07:00)은 정상 발동했고 RSS/arXiv/주식 수집도 전부 성공했으나, "TOP10 및 TOP3 심층 분석" LLM 호출이 3회 연속 JSON 파싱 실패해 `RuntimeError`로 파이프라인이 중단됨(잘린 리포트 저장 방지용 안전장치 — `core/ai_issue/analyzer.py:124-128`). 사용자가 GitHub Actions 로그를 직접 확인해줘서 원인 특정 (Claude는 `gh` CLI·API 토큰이 없어 로그에 직접 접근 불가했음 — WebFetch로 Actions 페이지를 시도했으나 JS SPA라 날짜/상태 정보를 신뢰성 있게 못 읽음)
  - **근본 원인**: `core/ai_issue/analyzer.py`가 기사를 항상 `articles[:40]`로 상한 처리하는데, `config/settings.py`의 `GEMINI_MINI_THRESHOLD=40`과 맞물려 "뉴스 건수 ≤ 40이면 mini 모델" 조건이 사실상 항상 참이 됨 — 즉 이 주만의 일회성 문제가 아니라 **주간 AI이슈의 핵심 분석(TOP10+TOP3 심층분석)은 매주 예외 없이 저비용 `gemini-3.1-flash-lite` 모델로만 실행되고 있었음**. TOP10(10개 항목)+TOP3 심층분석(항목당 4개 필드) 요구 출력량이 커서 lite 모델이 가끔 JSON을 불완전하게 반환하는 것으로 추정. 게다가 `core/news/analyzer.py`의 기존 모델 폴백 로직은 `model_name == "gemini-3.5-flash"`(=full)일 때만 동작 — mini 모델 실패 시엔 폴백 없이 동일 모델로만 3회 재시도했음
  - `core/news/analyzer.py::BaseAnalyzer._pick_model()` / `GPTAnalyzer._call()` / `ClaudeAnalyzer._call()` / `GeminiAnalyzer._call()`에 `force_full: bool = False` 파라미터 추가 — 지정 시 건수 무관 full 모델 강제
  - `core/ai_issue/analyzer.py`의 TOP10 재시도 루프: 1회차는 기존대로 mini, **2~3회차는 `force_full=True`로 full 모델 에스컬레이션**. 정상 시나리오(1회차 성공)는 비용 변화 없음, 실패 시에만 주 1회 정도 추가 full 모델 호출 발생(미미한 비용)
  - 8/2 리포트를 로컬(`python scripts/run_ai_issue.py --date 2026-08-02`)에서 재생성 — 실제로 mini 2회 실패 후(이번엔 로컬 SSL 문제) full 모델 3회차에서 성공해 에스컬레이션 동작을 실전 확인함. `reports/ai-issue/ai_issue_2026-08-02.md/json` + `publish/ai-issue/2026-08-02.html/json` + `data.json`/`archive.html`/`index.html`(ai-issue) + 루트 `archive.html`/`index.html`/`search-index.json` 커밋
  - **로컬 실행 시 주의**: `C:\ai\.venv`(워크스페이스 공용 venv)에 `feedparser` 등이 없어서 `pip install -r requirements.txt` 필요했음 — 그 과정에서 `requests`/`protobuf`/`markdown2`가 소폭 다운그레이드됨(다른 프로젝트 영향 가능성, 확인 필요). 로컬 PC의 SSL 인증서 해지 확인(OCSP/CRL)이 막혀 있어(`CRYPT_E_NO_REVOCATION_CHECK`) `google.com`조차 SSL 핸드셰이크가 실패하는 네트워크 문제도 발견 — Gmail SMTP·텔레그램 API·Supabase 전부 타임아웃/SSL 실패. GitHub Actions 클린 러너에서는 재현 안 될 로컬 환경 문제로 판단, **이메일/텔레그램 발송은 사용자 결정으로 생략** (사이트에는 정상 게시됨: `/ai-issue/2026-08-02.html`)
  - `build_site.py --from`을 실제 발행일보다 훨씬 과거 날짜로 넓게 돌리면 `publish/news/*.html`이 불필요하게 재빌드되고, 로컬 `.env`의 `SITE_BASE_URL`이 프로덕션과 달라 구독 링크가 절대경로로 바뀌는 부작용 발견 — 커밋 전 `git diff`로 걸러내고 `publish/news/*`/`reports.json`(죽은 코드) 되돌림, 구독 링크는 원래 상대경로로 수동 복원. **교훈**: 로컬에서 백필 시 `--from`은 실제 대상 날짜로 좁게, 커밋 전 반드시 diff로 의도치 않은 파일 변경 여부 확인할 것
- [x] **사이트 소개(About) 페이지 신설 — AdSense 콘텐츠 품질 심사 대응** (2026-07-23) — 세션 25차 — **커밋/푸시 전, main 반영 대기**
  - AdSense가 `ms-dailynews.vercel.app`에 "가치가 별로 없는 콘텐츠" 정책 위반 + ads.txt "찾을 수 없음"으로 사이트를 반려. ads.txt 자체는 조사 결과 파일·라우팅·도메인 모두 정상(라이브 200 확인) — Google 측 캐시된 과거 크롤링 결과로 추정. 콘텐츠 품질 쪽은 Google 품질 가이드라인이 요구하는 "About/저자 정보" 페이지 부재가 원인 중 하나로 판단해 신설
  - `themes/layouts/editorial.py::render_about()` 신규 — 새 CSS를 하드코딩하지 않고 기존 `_layout()`/`.prose`/`.kicker` 등 editorial 테마 토큰을 그대로 재사용해 렌더링 (`publish/privacy.html`처럼 별도 하드코딩 스타일 아님)
  - `publish/about.html` — 위 렌더러로 생성한 정적 페이지 (사이트 소개·제작 방식·AI 정확성/면책 안내·운영자 연락처·관련 링크)
  - 메인 탭에는 추가하지 않고 헤더 우측 아이콘 링크로만 노출 (요청: "메인으로는 말고 상단우측탭에 링크형태로")
  - `themes/layouts/editorial.py::_layout()` hdr-actions에 About 아이콘(`_SVG_INFO`) 추가 → `render_report`/`render_ai_issue_report`/`render_archive`/`render_stock_report` 전체에 자동 반영 (다음 빌드부터)
  - `templates/header.html`(classic/ink/forest 테마 공통) `.header-actions`에도 동일 아이콘 링크 추가 — 테마 전환 시에도 일관되게 노출
  - `publish/app.html`(SPA 원본) + `publish/index.html`(컴파일 산출물) 헤더에 직접 반영
  - `vercel.json`에 `/about → /publish/about.html` 라우트 추가
  - **기존 정적 페이지 일괄 패치**: `publish/news/*.html`(133개) · `publish/ai-issue/*.html`(archive 포함, index.html 리다이렉트 스텁 제외) · `publish/stock/*.html`(index/archive 포함) 총 196개 파일에 정규식 스크립트로 About 링크 일괄 삽입 (`nav_prefix="../about.html"`, 파일 위치 기준 상대경로 — `/stock/2026-07-22` 같은 클린 URL에서도 브라우저 상대경로 해석상 정상 작동 확인)
  - **알려진 예외**: `publish/stock/archive.html` 1개 파일만 미패치 — 헤더가 구버전 레거시 구조(`id="site-nav"`, header-actions div 자체가 없음)라 자동 패치 대상에서 제외됨. 우선순위 낮음(루트 `archive.html`이 실질적 아카이브 진입점)
  - **주의**: 이 커밋은 아직 main에 push되지 않음 — 사용자 승인 후 push 예정 (push 즉시 Vercel 프로덕션에 반영됨)

- [x] **뉴스 브리핑 파이프라인 실패(2026-07-06 04:43 KST) 원인 분석 및 수정** (2026-07-06) — 세션 24차 — **PR #47 머지 완료**
  - GitHub Actions run [28752605513](https://github.com/chamgil71/dailynews/actions/runs/28752605513) 조사: RSS 수집·분석·사이트 빌드·git push까지 전부 정상 완료, "Deploy to GitHub Pages" 스텝만 GitHub 측 일시 인프라 장애(`Deployment failed, try again later.`)로 실패
  - **근본 문제**: 이 스텝에 `continue-on-error`가 없어 후속 "이메일 발송"/"텔레그램 발송" 스텝까지 통째로 스킵됨. GitHub Pages는 백업 미러일 뿐이고 실제 서비스는 Vercel(이미 git push 시점에 정상 배포)인데, 백업 배포 실패가 실제 구독자 발송까지 막아버린 것
  - `news.yml`/`ai_issue.yml`의 "Deploy to GitHub Pages" 스텝에 `continue-on-error: true` 추가 — 기존 Notion 동기화·이메일·텔레그램 스텝과 동일한 패턴으로 통일
  - `stock_build.yml`은 이메일/텔레그램을 같은 job에서 발송하지 않으므로(`stock_send.yml`이 익일 별도 처리) 수정 대상에서 제외
- [x] **AI이슈 07-05 `next_week_outlook` JSON 래퍼 파싱 재발 원인 분석 및 일반화 수정** (2026-07-06) — 세션 24차 — **PR #48 머지 완료**
  - 사용자 제보: 07-05 발행분 "차주 전망" 섹션에 raw JSON(`{"monitoring_points":[...]}`)이 그대로 노출 — CLAUDE.md 기록된 "패턴 4"의 재발이지만, 원인은 **새로운 JSON 키 이름**
  - JSON→마크다운 변환 로직이 `core/ai_issue/analyzer.py`/`core/shared/telegram.py`/`scripts/build_ai_issue_site.py`/SPA JS(`app.html`·`index.html`) 4곳에 중복 구현되어 있었고, 전부 `"points"` 키 + `commentary`/`comment` 필드명만 인식하도록 하드코딩 — Gemini가 `"monitoring_points"` 키 + `description`/`analyst_comment` 필드로 응답하자 4곳 모두 인식 실패
  - `core/shared/text_utils.py` 신설 — 리스트 키 이름을 하드코딩하지 않고 **구조(리스트-오브-딕셔너리)로 감지**하도록 일반화(`unwrap_md_wrapper`, `extract_wrapped_points`). Python 3곳은 이 공통 유틸에 위임, SPA JS는 동일 로직으로 별도 구현(Python과 공유 불가)
  - 이미 발행된 `reports/ai-issue/ai_issue_2026-07-05.md`/`.json`, `publish/ai-issue/2026-07-05.html`/`.json`의 깨진 내용도 수동 정리
  - **후속 발견(06-14 등 과거 리포트)**: 기존 로직은 `"points"` 키는 인식했지만 `description`/`analyst_comment` 필드는 못 읽고 `commentary`만 읽었음 — 과거 리포트들도 포인트 제목만 표시되고 설명 문단이 조용히 누락되고 있었음(일반화 후 재빌드 시 자동 복원됨)
- [x] **AI이슈 코드블록(`pre`) 줄바꿈 누락 CSS 버그 수정** (2026-07-06) — 세션 24차 — **PR #49 머지 완료**
  - 증상: "실용 프롬프트 / 설정 템플릿" 코드블록(개행 없는 긴 문장)이 컨테이너 폭을 넘어 한 줄로 삐져나옴
  - 원인: 프롬프트 텍스트 자체는 Gemini가 원래 개행 없이 생성한 정상 출력이고 마크다운도 올바르게 ` ```text ``` ` 블록으로 감싸져 있었음 — 문제는 `themes/base.py`(`_COMMON_CSS`)/`themes/layouts/editorial.py`/`themes/layouts/terminal.py` 3곳 모두 인라인 `code` 스타일만 있고 블록 `pre` 스타일이 아예 없어 브라우저 기본값(줄바꿈 없음)이 그대로 적용된 것
  - 3개 파일 각자의 기존 CSS 토큰(`--color-code-bg`/`--paper-2`/`--bg`+`--amber`+`--line`)에 맞춰 `pre`/`pre code`에 자동 줄바꿈(`white-space:pre-wrap`, `word-break:break-word`, `overflow-wrap:anywhere`) 규칙 추가
  - `minimal.py`는 `layout_html()`을 통해 base.py `_COMMON_CSS`를 그대로 상속하므로 별도 수정 불필요
  - 이미 발행된 AI이슈 아카이브 6개 페이지(`2026-05-31`~`2026-07-05`)도 동일 CSS로 직접 패치
- [x] **카드뉴스 SNS 발송 실패 2건 수정 (세션 23차 TODO 이행)** (2026-07-03) — **PR #46 머지 완료**
  - `post_cardnews.py::post_instagram()`: 카루셀 컨테이너 생성까지는 2207027 재시도가 있었지만 최종 `media_publish` 호출은 재시도 범위 밖이라 타이밍 에러 시 그대로 실패하던 문제 — 카루셀 컨테이너의 `FINISHED` 상태 대기 후 `media_publish`도 2207027 재시도(최대 3회, 10초 간격) 범위에 포함
  - `post_cardnews.py::post_threads()`: stock 채널 캡션이 Threads TEXT 모드 500자 제한을 넘는 날 발송 실패하던 문제 — `_truncate_caption()` 신설, 500자 초과 시 자동 축약
  - **동시 작업 충돌 실사례**: PR 작업 도중 거의 같은 시각에 병합된 **PR #44**(다른 세션)가 동일 함수(`post_instagram()`)의 카루셀 생성 단계 대기시간·재시도 횟수를 강화하는 별도 수정을 먼저 main에 반영 — `git rebase origin/main` 시 충돌 발생. 두 수정을 손으로 병합(PR #44의 강화된 대기/재시도 + 본 PR의 `media_publish` 재시도)해서 해결. **동일 파일을 여러 세션이 동시에 고칠 수 있으므로, PR을 열어둔 채 시간이 지나면 병합 전 반드시 최신 main 기준으로 리베이스/충돌 확인할 것**
  - PR 병합 후 확인한 브랜치 전수조사: `claude/*`, `fix/*` 미병합 브랜치 다수 존재하나 전부 오래된 세션 잔여물(작업은 이미 다른 경로로 main에 반영됐고 브랜치 삭제만 누락됨) — `scripts/post_cardnews.py`를 건드리는 미병합 브랜치는 없어 충돌 위험 없음 확인. 브랜치 정리는 다음 세션 TODO로 유지
- [x] **뉴스 메일링 템플릿 뉴스집계표 하단 이동 & 중복 링크 정리** (2026-06-25)
  - `templates/email_news.html`에서 상단의 뉴스집계표(`STATS BAR`) 영역을 푸터 바로 위로 이동.
  - 하단 네이비 배경인 푸터와 자연스럽게 결합되도록 집계표 패딩을 `padding: 20px 28px 0`(모바일 `16px 16px 0`)으로 조정.
  - 하단 집계표 내에 `바로가기` 단추가 포함됨에 따라, 중복되던 본문 하단의 `전체 기사 보기` 카드 영역 및 푸터 내 `웹사이트 보기 ↗` 텍스트 링크를 제거하여 메일 가독성 향상.
- [x] 3채널 파이프라인 발송 순서 통일 (수집→빌드→배포→이메일→텔레그램)
- [x] `send_email.py` / `send_telegram.py` 통합 스크립트 생성 (6개→2개)
- [x] 주식 텔레그램 발송 구현 (`@msstockbrief`, `TELEGRAM_CHAT_ID_STOCK`)
- [x] **PR #18** (`claude/pipeline-fix-clean` → `main`) 병합 완료 (2026-06-03)
- [x] Gemini JSON 파싱 버그 / 주식 이메일 발송 체크 버그 / 주식 섹션 파싱 버그 수정 (2026-06-04)
- [x] **사이트 UI 통합 · 검색 고도화** (2026-06-04) — 세션 4차
- [x] **PR #19** — 카드뉴스 3채널 SNS 자동 배포 병합 (2026-06-06)
- [x] **PR #20** — `stock_build.yml` analysis_ok 필드 체크 병합 후 추가 수정 (2026-06-06)
- [x] `stock_send.yml` 스케줄 수정 — `0-4` → `0-5` (토요일 아침 금요일 데이터 발송)
- [x] **주식 파이프라인 버그 3종 수정** (2026-06-08) — 세션 7차
  - `api/requirements.txt` 생성 — Vercel Python 함수 의존성 최소화 (requests만), 빌드 실패 수정
  - `stock_build.yml` YAML 구문 오류 수정 — Python 멀티라인을 한 줄로 변경 (모든 stock_build 실패 원인)
  - `stock_2026-06-05.md` 재생성 — 정상 분석 포함 (금 -5.54% 급락 기록)
  - `send_email.py` 요일 레이블 버그 수정 — `now.weekday()` → `report_date.weekday()` (발송일 기준 → 리포트 날짜 기준)
  - `telegram.py` `send_stock_telegram()` — 요일 레이블 추가 (예: "2026-06-08 (월)")
- [x] **Gemini API 과부하 대응을 위한 백업 모델 폴백 구현** (2026-06-09)
  - `config/settings.py`에 `GEMINI_MODEL_FALLBACK` 환경변수 옵션 정의 (기본값 `gemini-2.5-flash`).
  - `core/news/analyzer.py` 및 `core/stock/analyzer.py`에 재시도 로직 강화 (`gemini-3.5-flash` 3회 실패 시 백업 모델로 3회 자동 추가 시도).
- [x] **6/8 주식/6/7 AI이슈 발송 누락 및 미수신 건 분석 완료** (2026-06-09)
  - 6/8 주식: 09:45에 뒤늦게 리포트가 머지되어 08:00에 실행된 `stock_send.yml`이 리포트를 감지하지 못하고 스킵함.
  - 6/7 AI이슈: Actions 로그상 이메일/텔레그램이 정상 송신 완료(250 OK) 되었으므로, 수신자의 스팸함/프로모션 탭 검토 필요.
- [x] **카드뉴스 이미지 구현 및 플랫폼 연동 현황 분석 완료** (2026-06-09)
  - `build_cardnews.py` (HTML), `generate_cardnews_images.py` (Playwright/Pillow 렌더러), `post_cardnews.py` (멀티 SNS 전송) 구현 상태 및 Instagram/Twitter API 토큰 설정 미비 등 확인 완료.
- [x] **주식 루틴 Step 6 push 방식 변경** (2026-06-10)
  - 세션 브랜치 제약으로 `git push origin main` 대신 `mcp__github__push_files`로 main 직접 커밋
  - CLAUDE.md에 "주식 루틴 Step 6" 섹션 추가 (반드시 MCP 도구 사용)
- [x] **이메일 섹션 누락 버그 수정** (2026-06-10)
  - `mailer.py` `_parse_md_for_stock_email()` — 주목 섹터(4), 리스크 요인(5) 파싱 추가; 정규식 룩어헤드 `^\n##` → `\n## ` 수정; 🔵 침체 온도계 색상 파란색 추가
  - `email_stock.html` — 📌 주목 섹터, ⚠️ 리스크 요인 카드 섹션 추가 (핵심 키워드 뒤, 장기투자 앞)
- [x] **이메일 본문 날짜 버그 수정** (2026-06-10) — 세션 8차
  - `mailer.py` `_render_email_template()` / `_render_stock_email_template()` / `send_email()`에 `report_date` 파라미터 추가
  - `send_email.py` `_send_stock()`에서 `report_date=date_str` 전달
  - 원인: `datetime.now()` 사용으로 실행일(발송일)이 리포트 날짜 대신 본문에 표시됨
  - 주의: 원격 커밋 `26f7586`이 `mailer.py`를 덮어써 두 번 적용 필요했음
- [x] **AI이슈 06-07 JSON 블록 렌더링 버그 수정** (2026-06-10) — 세션 8차
  - `core/ai_issue/analyzer.py` — `company_trends_md` / `outlook_md` 파싱 시 Gemini가 `{"summary":"..."}` JSON으로 반환한 경우 summary 필드 자동 추출
  - `reports/ai-issue/ai_issue_2026-06-07.md` — JSON 블록 2개(주요 기업 동향·차주 전망) → 정상 마크다운 변환
  - `publish/ai-issue/2026-06-07.html` — HTML 재빌드
- [x] **Vercel ↔ GitHub Pages 날짜 불일치 원인 수정** (2026-06-10) — 세션 8차
  - 원인: GitHub Pages는 `publish/` 전체 업로드, Vercel은 `news.yml` git add 목록만 배포
  - `news.yml` git add에 `publish/search-index.json`, `publish/news/data.json` 누락 → Vercel에 낡은 인덱스 배포
  - `.github/workflows/news.yml` git add 목록에 두 파일 추가
- [x] **환경변수 전수 조사 및 .env/.env.example 정리** (2026-06-10) — 세션 9차
  - `.env.example`에 `GEMINI_MODEL_FULL/MINI/FALLBACK` 추가, 미사용 `THEME_CARDNEWS` 제거
  - `.env` 중복 `NOTION_API_KEY` 제거, 누락 항목(`TELEGRAM_CHAT_ID_STOCK`, `NOTION_DATABASE_ID_STOCK/AI_ISSUE`, `NAVER_CLIENT_ID/SECRET`, Instagram/Twitter) 플레이스홀더로 추가
  - `NAVER_CLIENT_ID/SECRET` 사용처: `core/stock/collector.py::collect_news_ko()` (주식 국내뉴스 보완, 미설정 시 건너뜀)
  - Instagram/Twitter 키: `post_cardnews.py`에서 필수값으로 읽음 (미설정 시 `EnvironmentError`)
- [x] **빌드 스크립트 인터페이스 통일 및 카드뉴스 구조 리팩터** (2026-06-10) — 세션 9차
  - `build_ai_issue_site.py`에 `build()` 래퍼 추가 → `build_all.py` 오케스트레이터 인터페이스 통일 (build_site/build_stock 과 일관성)
  - `build_all.py` 내 `build_ai.main()` → `build_ai.build()` 변경
  - `build_cardnews.py` 리팩터: 110줄 하드코딩 CSS → `templates/cardnews_card.css` 분리, `TYPE_ACCENT/TOPBAR/LABEL` → `config/cardnews_themes.json` `channels` 섹션으로 이동
  - CSS Jinja2 `{{ accent }}` → CSS 커스텀 프로퍼티 `var(--accent)` 방식으로 변경 (VS Code CSS 린터 오류 해소)
  - `templates/*.html`의 CSS 린터 오류는 Jinja2 `{{ }}` 변수를 VS Code CSS 파서가 오인한 것 — 런타임 정상, 무시 가능
- [x] **Supabase 구독 시스템 구현** (2026-06-10) — 세션 10차
  - DB: `subscribers` (email, channels JSONB, status, is_admin) + `subscription_tokens` (confirm/manage/unsubscribe)
  - RLS 활성화 — anon 키 차단, service_role만 접근 가능
  - API: `api/subscribe.py` / `api/confirm.py` / `api/unsubscribe.py`(재작성) / `api/manage.py`
  - 공통 헬퍼: `api/_supabase.py` / `api/_smtp.py`
  - 구독 페이지: `publish/subscribe.html` (`/subscribe` 라우팅)
  - `mailer.py` `_get_recipients(channel)` → Supabase 조회, `send_admin_alert()` 추가
  - `send_email.py` 3채널 모두 `channel=` 인자 전달
  - `core/shared/mailer_resend.py` — Resend Batch API 구현 주석 보존
  - `scripts/migrate_subscribers.py` — 기존 RECIPIENT_EMAILS → Supabase 일괄 삽입
  - `vercel.json` 4개 API 라우팅 + `/subscribe` 추가
  - GitHub Secret `SUPABASE_SERVICE_KEY` 등록 완료
- [x] **Supabase 구독자 초기 데이터 등록** (2026-06-10) — 세션 10차
  - `chamgil@gmail.com` / `msshin@nipa.kr` → 3채널 + **is_admin=true** (관리자)
  - `chamg@hanmail.net` → 3채널 + is_admin=false (일반 구독자)
  - RECIPIENT_EMAILS는 Supabase 장애 시 비상 폴백으로만 유지
- [x] **상단 네비게이션 바 구조 통일** (2026-06-10) — 세션 10차
  - 문제: index.html(`.hnav-tab`, 3px, gap:2px)과 stock/news 서브페이지(`header nav a`, 2px, margin-left)가 달랐음
  - 4개 템플릿(`web_stock/news/archive/stock_archive.html`) 헤더 CSS → `index.html` 기준으로 통일
  - `.hnav-tab` 셀렉터, `flex:1` on `.header-nav`, `3px` 하단선, `gap:2px` 탭 간격으로 표준화
  - 전체 페이지 재빌드 완료
- [x] **`.claude/settings.local.json` git 추적 제거** (2026-06-10) — 세션 10차
  - 로컬 Claude Code 퍼미션 파일 — `.gitignore`의 `.claude/` 규칙에 따라 추적 제외
- [x] **SNS 카드뉴스 Threads + Facebook 발송 구현** (2026-06-10) — 세션 11차
  - `post_cardnews.py::post_threads()` — Threads 카루셀 (graph.threads.net v1.0)
  - `post_cardnews.py::post_facebook()` — Facebook Page 멀티 사진 (graph.facebook.com v21.0)
  - `post_cardnews.py::post_telegram()` — 채널 분기 추가 (stock→`TELEGRAM_CHAT_ID_STOCK`, 그 외→`TELEGRAM_CHAT_ID`)
  - `cardnews.yml` 기본 플랫폼: `instagram,threads,facebook,telegram`
  - GitHub Secrets 전체 등록 완료: Instagram/Facebook/Threads/Naver/TelegramStock
  - `.env`·`.env.example` 전체 정비 (Facebook·Threads 키 활성화)
  - `docs/sns_design_guide.md` 신규 — 5개 플랫폼 발송 방식·캡션·환경변수 명세
- [x] **docs/ 현행화 정리** (2026-06-10) — 세션 11차
  - backup/ 이동: `analysis_2026-06-09`, `chat_history_analysis`, `stock_briefing_routine_v4`, `worklog`
  - plan/ 이동: `ai_issue_report_plan` → `plan/plan_ai_issue.md`
  - 파일명 통일: `meta-sns-setup` → `sns_meta_setup`, `stock_routine_prompt_v5` → `stock_routine`
  - 신규: `docs/scripts_guide.md` — 21개 스크립트 역할·사용법·워크플로우 매핑
  - `docs/env_spec.md` 전면 재작성 — 현황 반영, Facebook/Threads 추가
  - `plan/plan_subscription_system.md` — 구현 완료 현황 표 추가
- [x] **MS News Design System 패치 P0–P4 전체 적용** (2026-06-11) — 세션 12차
  - **P0**: `email_stock.html` 섹션 헤더 색상 navy 통일, `email_news.html` ko-col 링크 blue, `terminal.py` 버그 수정(잘못된 theme 이름 참조) + 이모지 제거
  - **P1**: `themes/base.py` `_COMMON_CSS` 전면 교체 (~125줄→~230줄) — `.hnav-tab`/`.header-nav`/`.section-abbr`/`.tag-row`/`.temp-indicator` 신규, `--color-up/down` CSS 변수 별칭 추가, `web_stock.html` 37줄로 리라이트 (css_common 주입)
  - **P2**: `header.html` 이모지 제거 + SVG 테마 버튼, `web_news.html` 리라이트 (analysis-grid 2단, section-kicker, details 뉴스목록), `web_archive.html` 리라이트, `editorial.py`/`minimal.py` 이모지 전수 제거
  - **P3**: `publish/nav.js` 전면 재작성 — 탭별 active border 색상 분기(뉴스=파랑/AI이슈=보라/주식=초록), `id="site-nav"` legacy 경로와 `.header-nav` 경로 이중 처리, `_COMMON_CSS` per-tab CSS 규칙 추가
  - **P4**: `web_news.html` `.tag-row` span→a태그 전환 (날짜→`../archive.html`, KO/EN→`#앵커`), `details` id 추가, `_COMMON_CSS` `a.tag` hover(navy) + `::after` 44px 터치 타깃 확장
- [x] **구독/구독취소 링크 전체 연결** (2026-06-11) — 세션 12차 (계속)
  - `config/theme_config.py`: `SUBSCRIBE_URL` 기본값 → `SITE_BASE_URL + "/subscribe"` 자동 연동 (Google Forms placeholder 제거)
  - `templates/header.html`: 헤더 우상단 `.btn-subscribe` 구독 버튼 추가 (classic/ink/forest/editorial-stock 적용)
  - `themes/editorial.py`: masthead nav에 구독 버튼 추가 (뉴스·AI이슈·아카이브 editorial 페이지 전체 적용)
  - `themes/base.py`: `render_report`/`render_stock_report`에 `subscribe_url` 전달, `SUBSCRIBE_URL` import, `.btn-subscribe` CSS
  - `core/shared/mailer.py`: `unsubscribe_url` = HMAC 토큰 기반 실제 링크 (`/api/unsubscribe?email=...&token=...`)로 수정 (2곳)
  - `templates/email_news.html`: 푸터에 "구독 취소" 링크 추가
  - `templates/email_stock.html`: 주석 처리된 구독취소 링크 활성화 + 레이아웃 정리
  - `docs/chat_history/clauderoutine_v5`: Step4 핵심 키워드 설명(1~2문장) 복원, MD 템플릿 형식 수정 (v5 업데이트 시 축약된 부분)
- [x] **Vercel 배포 지연 원인 수정 및 앱 UI 정비** (2026-06-12) — 세션 13차
  - 원인: 모든 워크플로우 커밋 메시지에 `[skip ci]` → Vercel Git Integration도 스킵 (GitHub Actions와 동일하게 적용됨)
  - `news.yml` / `ai_issue.yml` / `cardnews.yml`: 커밋 메시지에서 `[skip ci]` 제거
  - `stock_build.yml`: `[skip ci]` 제거 + `if: github.actor != 'github-actions[bot]'` 루프 방지 (stock MD push → build → stock MD 커밋 순환 차단)
  - `publish/app.html`: 이모지 제거, 구독 버튼 + SUBSCRIBE_URL_PLACEHOLDER 추가, 날짜 리스트 7개 스크롤 제한
  - `scripts/build_site.py`: SUBSCRIBE_URL_PLACEHOLDER → 실제 URL 치환 로직 추가
  - `api/_supabase.py`: `SUPABASE_SERVICE_KEY` 누락 시 "Vercel 대시보드에서 등록 필요" 명확한 에러 메시지 추가
  - `publish/privacy.html` 신규 — 개인정보처리방침 (수집항목·목적·제3자·Supabase·Gmail 명시)
  - `publish/ads.txt` 신규 — `google.com, pub-3073080552425149, DIRECT, f08c47fec0942fa0`
  - `vercel.json`: `/ads.txt`, `/privacy` 라우팅 추가
  - `publish/subscribe.html`: 개인정보처리방침 링크 추가
  - `.env` / `.env.example`: 각 키 획득처 주석 상세화
  - `docs/env_spec.md` 전면 재작성 — GitHub Secrets vs Vercel 환경변수 구분, 키별 획득 단계 명시
- [x] **Google AdSense 삽입 (dailynews)** (2026-06-12) — 세션 13차
  - `publish/app.html`: AdSense 스크립트(`ca-pub-3073080552425149`) + 사이드바 하단 광고 `.ad-card` (228×200)
  - 메인 상단 배너 광고는 UX 저해로 제거 → 사이드바만 유지
- [x] **4개 UI 이슈 수정 + 날짜 하루 뒤처짐 근본 수정** (2026-06-12) — 세션 14차 — **PR #27 머지 완료**
  - **상단 nav 이모지 불일치**: `templates/header.html` + `publish/nav.js` + `themes/base.py` 모바일 CSS — 모든 페이지 이모지(📰🤖📈📚) 통일
  - **메인 광고 영역 제거**: `publish/index.html` 재빌드 (`app.html` 광고 없는 버전 기준)
  - **주식 키워드 설명 누락**: `scripts/build_stock_site.py` `_parse_keywords()` v6 포맷(`① 제목: 설명`) 파싱 추가 — `data.json` 21건 재생성
  - **날짜 항상 하루 뒤처짐 근본 수정**: `stock_build.yml` git add 구조 변경
    - 원인: `git add -f publish/stock/data.json 2>/dev/null || true` 한 줄 다중파일 처리 → 앞 파일 에러 시 뒤 파일 누락, 에러 숨겨짐
    - 수정: `data.json`, `index.html`, `archive.html` 각각 단독 `git add` 라인으로 분리 (no -f, no 2>/dev/null)
    - 이 패턴으로 edeed23 이후 모든 stock_build.yml 자동 실행이 data.json 업데이트 실패
  - **Facebook `META_PAGE_ACCESS_TOKEN` 만료**: 2026-06-10 PDT 만료 → Facebook Developers에서 재발급 필요
  - **cardnews.yml CDN 체크 버그**: `ls ... | sort | head -1` (가장 오래된 파일) → `sort | tail -1` (최신 파일) 수정 (PR #27 이전에 main 직접 push 완료)
- [x] **SPA·이메일·텔레그램 버그 5종 수정** (2026-06-14) — 세션 15차 — **PR #30 머지 완료**
  - **구독 버튼 아이콘 통일**: SPA `app.html` "구독" 텍스트 → SVG 메일 아이콘 (editorial/stock과 동일)
  - **헤더 높이 통일**: `editorial.py` `.site-header { height:52px }` → `58px` (SPA/stock과 통일)
  - **AI이슈 분석 실패 텔레그램 알림**: `scripts/run_ai_issue.py` — `top10` 공란 및 LLM 예외 시 `_telegram_alert()` 추가
  - **이메일 text/plain 폴백**: `core/shared/mailer.py` — `_html_to_plain()` 추가, `multipart/alternative` 구조에서 `text/plain` 먼저 첨부 (Outlook/기업 메일 호환)
  - **이메일 배지 보라색**: `templates/email_ai_issue.html` — `.badge` CSS 클래스 → 인라인 `style` 직접 지정 (Gmail CSS 스트리핑 대응)
  - **ai_issue.yml git add 경합 수정**: 다중파일 `2>/dev/null || true` 패턴 → 파일별 단독 `git add` (data.json 누락 방지)
  - **텔레그램 next_week_outlook JSON 파싱**: `core/shared/telegram.py` — LLM이 `{"points":[...]}` JSON으로 반환한 경우 `points[].point` 추출
  - **AI이슈 06-14 데이터 복구**: `reports/ai-issue/ai_issue_2026-06-14.json` 재체크아웃 (top10:10 정상 버전) + HTML 재빌드
  - **SPA 탭 경합 방지 (두개디자인 버그)** (2026-06-14):
    - 원인: SPA AI이슈/주식 탭의 `href="ai-issue/"` / `href="stock/"` 링크가 모바일에서 JS 핸들러보다 탭이 빠를 때 editorial 서브페이지로 이탈
    - 수정: `publish/index.html` — 비-archive 탭 `href` → `href="#"` (이탈 원천 차단)
    - 수정: `scripts/build_site.py` — NAV_INJECT 후 SPA 맥락 href 치환 (빌드 영구 반영) + `SECTION_DEFAULTS["ai-issue"]` 추가
- [x] **scripts 정리 — build_cardnews 중복 제거 + migrations 폴더 + post_instagram 삭제** (2026-06-14) — 세션 17차 — **PR #33 머지 완료**
  - `build_cardnews.py`: `_chg_color`/`_stat_row`/`_stat_section` 헬퍼 추출로 중복 제거 (682→648줄)
  - `scripts/migrations/` 신규 폴더: `init_db.py`, `migrate_json_sidecars.py`, `migrate_subscribers.py` 이동
  - `post_instagram.py` 삭제: `post_cardnews.py::post_instagram()`에 완전 흡수, 워크플로우 미참조
  - scripts 파일 수 22 → 18개 (migrations/ 제외)
- [x] **텔레그램 미리보기 날짜 고착 + SPA 헤더 배경색 + Instagram ImportError + cardnews 에러 알림** (2026-06-19) — 세션 19차 — **PR #37 머지 완료**
  - `notify_pipeline.py`: `disable_web_page_preview: true` 추가 — 매일 같은 URL 발송 시 텔레그램이 과거 OG 미리보기를 재캐시하는 문제 (06-16 내용인데 06-12로 표시됨)
  - `publish/app.html` / `publish/index.html`: `<header data-section="news">` + 섹션별 CSS gradient(`switchSection()` 업데이트) — 탭 전환 시 헤더 전체 배경이 뉴스(#0f2a52)/AI이슈(#2e1f57)/주식(#103a26)으로 변경
  - `scripts/post_cardnews.py`: PR #33에서 `post_instagram.py` 삭제 후 남은 dead import(`from scripts.post_instagram import ...`) 제거 → Instagram 카루셀 로직 인라인 (`_ig_post`, `_ig_get`, `_ig_wait_container` 헬퍼 추가)
  - `cardnews.yml`: SNS발송 스텝에 `id: sns` 부여 → `steps.sns.outcome == 'failure'` 조건 알림 스텝 추가 (`if: always()`)
  - `notify_pipeline.py`: `--type cardnews` 지원 추가 (`_msg_cardnews_success()` + `_msg_failure()` 레이블 "카드뉴스 SNS")
  - **Threads 18/19 누락 원인**: 06-19 Actions 로그 확인 → Threads 성공(`id: 18008775413920537`), Instagram ImportError가 `sys.exit(1)` + `continue-on-error:true`로 에러 알림 없이 묻혔던 것. Instagram 버그 수정으로 다음 실행부터 정상화
- [x] **클로드 루틴 요일 오판 방지 + 파이프라인 모니터링 알림 폴백** (2026-06-16) — 세션 18차 — **PR #34·#35 머지 완료**
  - **PR #34**: 클로드 루틴 Step 0 추가 — `stock_routine_v6.md` / `clauderoutine_v5`에 `python3 datetime.date.today().weekday()` 강제 확인 명령 삽입 (내부 계산 금지 경고 포함)
    - 원인: 2026-06-15(월요일)을 Claude AI가 "일요일"로 오판 → 루틴 조기 종료 → `stock_2026-06-15.md` 미생성 (백업 워크플로우가 복구)
  - **PR #35**: 4개 워크플로우(news/stock_build/ai_issue/weekly_build) notify 스텝 env에 `TELEGRAM_CHAT_ID` 폴백 추가
    - 원인: `TELEGRAM_CHAT_ID_MONITOR` 등록 여부에 상관없이 `TELEGRAM_CHAT_ID` 폴백이 전달되지 않아 알림 경로 누락 가능성
    - `TELEGRAM_CHAT_ID_MONITOR` Secret 등록 확인됨 → GitHub Actions 알림은 해당 채널로 정상 발송
    - 클로드 루틴 조기 종료는 GitHub Actions 외부이므로 어떤 채널로도 자동 알림 불가 (설계 한계)
  - `stock_2026-06-15.md` 수동 복구: 사용자가 v6 루틴으로 재생성 (코스피 8,545 +5.2%, 미·이란 종전합의)
    - 백업 `stock_build.yml` 스케줄이 UTC 14:00에 자동 발동 → 먼저 복구됐으나 사용자 v6 버전으로 덮어씀
- [x] **archive 탭 두개디자인 버그 근본 수정 + 6-13 오염 파일 삭제** (2026-06-14) — 세션 17차 — **PR #32 머지 완료**
  - **원인 1**: `archive.html` nav의 ai-issue/stock 탭 href가 editorial 서브페이지(`ai-issue/`, `stock/`)를 가리켜 다른 디자인으로 이탈
  - **원인 2**: 토요일 잘못 생성된 `stock_2026-06-13.md` / `2026-06-13.html/json` 오염 파일
  - `themes/layouts/editorial.py::_layout()` — `nav_hrefs` 파라미터 추가 (탭별 href 개별 재정의)
  - `themes/layouts/editorial.py::render_archive()` — ai-issue/stock 탭을 `index.html#ai-issue`, `index.html#stock`으로 재정의
  - `publish/app.html` + `publish/index.html` (SPA) — 초기화 시 `location.hash` 감지, `#ai-issue`/`#stock`이면 해당 탭 자동 활성화 후 hash 제거
  - `reports/stock/stock_2026-06-13.md` / `publish/stock/2026-06-13.html/json` 삭제
  - stock/news 사이트 재빌드
- [x] **주식 주말 실행 차단 + 루틴 날짜 규칙 명확화 + 파이프라인 점검 문서** (2026-06-14) — 세션 16차 — **PR #31 머지 완료**
  - `run_stock.py` 주말(토·일) 감지 시 경고만 출력 → `return`으로 즉시 종료 (오염 파일 생성 차단)
  - `docs/stock_routine.md` Step 5/6: 파일명·제목의 날짜는 **거래일(trading_date)** 기준 명시 (⚠️ 실행일 아님)
  - `docs/pipeline_audit.md` 신규 — 3채널 파일 생성 루틴 전체 점검: 흐름·날짜 규칙·버그 이력·재발 방지 체크리스트
  - 카드뉴스 제목: `config/cardnews_themes.json` "Stock Brief" → "AI Stock Brief", `keyword` 필드 추가(News/Issue/Stock)
  - `build_cardnews.py::_render_label()` 추가 — 채널 keyword를 accent 색으로 강조
  - `notify_pipeline.py` weekly-stock 타입 추가 — `weekly_{date}.md` 읽어 주간 총평·지수·테마 텔레그램 발송
  - `weekly_build.yml` `--type stock` → `--type weekly-stock` 변경
  - `cardnews.yml` workflow_run에 `"Weekly Stock Build"` 트리거 추가
  - **Threads 텍스트 모드**: `post_threads()`를 text/carousel 이중 모드로 분리
    - `cardnews_themes.json` 채널별 `threads_mode: "text"` 설정 추가 (설정으로 제어)
    - `_get_threads_mode(channel)` — config에서 모드 로드
    - `_post_threads_text()` — TEXT media_type 텍스트 단독 게시 (기본)
    - `_post_threads_carousel()` — 기존 카루셀 로직 함수 분리 (mode="carousel"로 전환 가능)
    - 주석: Instagram은 텍스트 단독 포스트 불가, Threads는 가능
  - **`news.yml` stock git add 수정**: 다중 파일 한 줄 → 파일별 단독 라인, `publish/stock/data.json` 누락 추가
    - 원인: Vercel에서 stock 데이터가 갱신 안 된 근본 원인 (data.json이 git add 목록에 없었음)
- [x] **Notion 주식시황 동기화 버그 수정** (2026-06-12) — 세션 13차
  - **Summary 파싱 버그**: `_parse_stock_md()`가 `- ` 리스트만 파싱 → 핵심요약(단락) 스킵 → 리스크 섹션 내용이 Summary로 기록됨
  - `scripts/sync_notion.py`: Summary를 `## 3. 핵심 키워드 TOP 5` 섹션에서 파싱으로 변경
    - 형식 A `① 키워드: 설명` → `[키워드] 설명` / 형식 B `#태그` → `[태그]` 양방향 처리
  - **시장온도 누락**: `notion.py`에 `시장온도` 컬럼 처리 자체 없었음 → 추가
    - `_parse_stock_md()`: `## 시장 온도계: 🟠 상승` 파싱 추가
    - `notion.py::sync_stock_to_notion()`: `temperature` 파라미터 + `시장온도` 컬럼 매핑 추가
  - **제목 형식 통일**: `주식 시황 YYYY-MM-DD` → `📊 주식 시황 브리핑 — YYYY-MM-DD` (MD 파일 H1과 동일)
  - 참고: 초기 레코드 형식 불일치는 v4 루틴이 Claude MCP로 직접 Notion에 썼던 것. v5부터 stock_send.yml이 담당
- [x] **카드뉴스 발송 순서 + Threads 캡션 내용 누락 수정** (2026-06-17) — 세션 20차
  - **발송 순서 버그**: `stock_build.yml` 완료 → `cardnews.yml` 트리거로 카드뉴스가 밤에 먼저 발송, 텍스트 요약은 익일 08:00으로 순서가 뒤집혀 있었음
  - `cardnews.yml` `workflow_run` 트리거: `"Stock Briefing Build"` → **`"Stock Briefing Send"`** 로 변경 (텍스트 먼저→카드뉴스 나중 순서 정렬)
  - **Threads 캡션 빈 이유**: `cardnews/{channel}/data.json`에 `issue_titles`/`summary` 필드가 없어 `_build_caption()`이 날짜+링크+해시태그만 출력 (3채널 모두 해당, 기존 버그)
  - `build_cardnews.py::_update_index()`: `extra_data: dict[str,dict]` 파라미터 추가 + 기존 index 로드→merge (이전 빌드의 extra 필드 보존)
  - `build_cardnews.py::build_stock()`: `all_entries`에서 `summary`/`keywords`/`temperature`를 `extra_data`로 수집 → `_update_index()` 전달
  - `build_cardnews.py::build_news()`: `publish/news/data.json`의 `structured.ko.issues[].title` → `issue_titles` extra_data로 저장
  - `build_cardnews.py::build_ai_issue()`: `top10[].title` → `issue_titles` extra_data로 저장
  - `post_cardnews.py::_build_caption()`: stock 채널 분기 추가 — 🌡 시장온도 / 📌 핵심요약(2줄) / 🔑 키워드(3개) 포함 캡션 생성
- [x] **반복 버그(날짜·중간생성누락·채널별 로직 불일치) 구조적 점검 및 1차 수정** (2026-06-16) — 세션 19차
  - **점검 방법**: 3개 영역(날짜 처리, 워크플로우 git add/중간생성 누락, 채널별 로직 일관성)을 서브에이전트로 병렬 조사
  - **핵심 진단**: `mailer.py`/`telegram.py`는 일찍이 통합됐지만, 실행 진입점(`run_*.py`)의 실패 알림·날짜 계산·워크플로우 git add·품질 게이트는 채널마다 복붙 후 변형되어 한쪽을 고쳐도 다른 채널엔 반영이 안 되는 게 반복 버그의 근본 원인으로 확인됨
  - **문서-코드 불일치 발견**: "PR #27에서 git add 단독 라인 분리 완료"로 기록돼 있었으나 실제로는 `ai_issue.yml`만 고쳐지고 `news.yml`/`stock_build.yml`/`weekly_build.yml`은 3파일 결합 라인이 그대로 남아있었음 — **문서의 "수정 완료" 기록을 그대로 믿지 말 것** (아래 패턴 9 참조)
  - **수정 1**: `news.yml`/`stock_build.yml`/`weekly_build.yml`의 `git add -f app.html index.html archive.html 2>/dev/null || true`(3파일 결합) → 파일별 단독 라인 분리. 죽은 코드(`reports.json`/`reports-data.json`) 제거
  - **수정 2**: `core/shared/alert.py` 신설 — `run_news.py`/`run_stock.py`/`run_ai_issue.py`가 각자 구현하던 SMTP/텔레그램 알림 함수 3종을 `send_pipeline_alert(channel, date_str, reason)` 하나로 통합. 기존 `mailer.send_admin_alert()` 재사용
  - **수정 3**: `core/shared/report_date.py` 신설 — `kst_today()`로 KST 날짜 계산을 환경변수(TZ) 의존 없이 통일. `mailer.py`/`telegram.py`의 `now()` 무음 폴백 제거(텔레그램은 `date_str` 필수 파라미터화, 메일은 폴백 시 경고 로그 추가)
  - **수정 3 부수 발견**: `run_stock.py`의 `send_email()` 호출에 `channel="stock"`이 빠져 있어 주식 이메일이 뉴스 구독자 채널로 갈 뻔한 버그, `_send_news`(`send_email.py`)의 `report_date` 누락 버그 — 둘 다 수정
  - **수정 4**: 뉴스 파이프라인 품질 게이트 추가 — 이메일·텔레그램은 이미 `analysis_ok` 플래그로 발송을 막고 있었는데 **사이트 빌드·Notion 동기화만 이 체크가 없어** 분석 실패해도 깨진 콘텐츠가 배포되는 빈틈 발견 → `news.yml`에 `분석 결과 확인` 스텝 추가해 동일 기준으로 차단
  - **검증 범위**: `actionlint`(GitHub Actions 공식 정적분석기) 전체 워크플로우 통과, `py_compile`+모듈 import 전체 통과, 신규 셸 로직 3케이스 로컬 재현 — **단, 실제 GitHub Actions 자동 실행으로의 확인은 아직 안 됨** (검증 필요 표 참조)
  - 상세 내역: `docs/pipeline_audit.md` 7번 섹션

- [x] **이메일 발송 경로 통일 및 주간주식 전용 템플릿 추가** (2026-06-22) — 세션 22차 — **PR #40 머지 완료**
  - `weekly-stock`: `_send_weekly_stock()`에 `template="weekly-stock"` 누락으로 뉴스 템플릿이 사용되어 총기사 0건으로 발송되던 버그 수정
  - `templates/email_weekly_stock.html` 신규 생성 — 총평/지수성과/핫테마/전략포인트/리스크/일정 섹션
  - `mailer.py`: `_parse_md_for_weekly_stock_email()` / `_render_weekly_stock_email_template()` / `_render_ai_issue_email_template()` 추가; `send_email()` `json_data` 파라미터 및 `weekly-stock`/`ai-issue` 디스패치 추가
  - AI이슈: `send_email.py`의 사전렌더링(`html_content=`) 경로 제거 → `template="ai-issue"` / `json_data=` 통일 경로로 변경 (수신자별 HMAC 구독취소 URL 수정)
  - `email_stock.html`: 중복 `{% endif %}` 태그 제거
- [x] **구독취소 링크 에러 근본 수정** (2026-06-18) — 세션 21차
  - 이메일 구독취소(HMAC) 요청 시 DB 조회를 건너뛰고 HMAC 검증을 우선 수행하도록 로직을 분리하여 Vercel 환경에서 환경변수(`SUPABASE_SERVICE_KEY`) 누락 시 발생하는 500 에러를 원천 차단함
  - 구독관리 페이지 하단의 "전체 구독취소" 시 넘어오는 `action="manage"` 토큰도 유효한 토큰으로 수용하도록 `api/unsubscribe.py` 내 토큰 액션 검증 로직 완화
  - ISO 날짜 만료 파싱 시 파이썬 버전별 호환성을 보장하도록 `'Z'` -> `"+00:00"` 전처리 보완
  - 워크스페이스 행동 규칙(`.agents/AGENTS.md`)을 생성하여 **Git 커밋/푸시 전 문서 최신화** 규칙 강제화

### 주식 파이프라인 완성된 흐름
```
Claude Code 루틴 (21:25 KST, 평일):
  데이터 수집(MCP) → Claude 분석 → MD 저장 → mcp__github__push_files (main 직접)
  → stock_build.yml push 트리거 → HTML 빌드·Pages 배포

stock_build.yml 23:00 스케줄 (백업, 월~금):
  TODAY MD 없음?                → stock_main.py 실행
  TODAY MD 있는데 핵심 요약 비어있음? → stock_main.py 실행 + 텔레그램/이메일 알림
  TODAY MD 있고 내용 정상?       → 건너뜀

주간 루틴 (토, Claude Code 루틴) → weekly_YYYY-MM-DD.md(토요일 날짜) push
  → weekly_build.yml push 트리거 → 주간 HTML 빌드·배포

stock_send.yml KST 화~일 08:00 (cron '0 23 * * 1-6' = UTC 월~토, 실제 도착 09~10시):
  대상 선택: scripts/select_stock_send_target.py
    화~토 → 전날 이전 최신 일일 리포트 / 일 → 주간 리포트 / 월 → 실행 안 함
    3일 초과 리포트 제외, 직전 정기 실행 전에 이미 있던 리포트는 제외(중복 방지)
  이메일 + Notion(일일만) + 텔레그램(@msstockbrief) 발송
  → 실제 발송한 경우에만 cardnews.yml 을 workflow_dispatch(type=stock,date=…)로 호출
```

### 검증 필요 (다음 실행 시 확인)
- [x] 6/8(월) 루틴 실행 → `stock_2026-06-08.md` 생성 확인
- [x] 6/9(화) KST 08:00 `stock_send.yml` 실행 및 발송 누락 원인 규명 (요일 레이블 정상 작동 확인)
- [x] 6/10(수) KST 08:00 `stock_send.yml` — 6/9 리포트 재발송 시 본문 날짜 정상 표시 확인 (report_date 버그 수정)
- [x] 6/14(일) AI이슈 발행 — 이메일 배지 보라색, 텔레그램 차주전망 정상 텍스트 확인 (PR #30 머지 후)
- [x] 6/14(일) SPA AI이슈 탭 — 항상 카드 뷰만 나오는지 확인 (두개디자인 버그 수정 검증)
- [x] PR #30 → main 머지 완료
- [x] PR #31 → main 머지 완료 (주말 차단 + Threads 텍스트 + news.yml data.json)
- [x] PR #32 → main 머지 완료 (archive 두개디자인 + 6-13 오염 파일)
- [x] `stock_2026-06-13.md` 및 `publish/stock/2026-06-13.html/json` 삭제 완료 (PR #32)
- [x] PR #34 → main 머지 완료 (클로드 루틴 Step 0 요일 확인)
- [x] PR #35 → main 머지 완료 (파이프라인 모니터링 알림 TELEGRAM_CHAT_ID 폴백)
- [x] `stock_2026-06-15.md` 수동 복구 완료 (6/16 KST 08:00 stock_send.yml 발송 대상)
- [x] 6/16(화) `stock_send.yml` KST 08:00 — `stock_2026-06-15.md` 발송 확인 (완료 추정)
- [x] PR #37 → main 머지 완료 (텔레그램 미리보기 캐시 + SPA 헤더 배경 + Instagram ImportError + cardnews 에러 알림)
- [ ] 주간주식(`weekly_build.yml`) 다음 실행 후 이메일 수신 — 주간 총평/지수/테마/전략/리스크/일정 섹션 표시 확인 (PR #40)
- [ ] AI이슈 이메일 구독취소 링크 — 수신자 본인 이메일로 HMAC 토큰 생성되는지 확인 (PR #40)
- [x] cardnews 실패 알림 — 9/29·9/30 실행에서 `카드뉴스 발송 결과 알림` 스텝 성공, 플랫폼별 상세 표시 (2026-09-30 확인)
- [x] SPA 탭 전환 시 헤더 `data-section` 전환 — 브라우저로 `#theme-stock` 진입 시 `data-section=stock` 확인 (2026-09-30 확인)
- [x] 텔레그램 알림 미리보기 고착 — `notify_pipeline.py` `disable_web_page_preview` 적용 확인 (2026-09-30 확인)
- [x] 주식 카드뉴스 순서 — 9/30 stock_send 발송 후 `workflow_dispatch`로 cardnews 실행 (세션 27 구조로 대체) (2026-09-30 확인)
- [x] 주식 SNS 캡션(온도·요약·키워드) — Facebook text 게시 성공 + 캡션 회귀 62건 동일 + 테스트 (2026-09-30 확인)
- [x] 뉴스·AI이슈 SNS 캡션 issue_titles — 캡션 회귀 비교·테스트로 확인 (2026-09-30 확인)
- [x] AI이슈 data.json 반영 — 라이브 `/ai-issue/data.json` updated=2026-09-27 (2026-09-30 확인)
- [x] 주식 data.json 최신 날짜 — 라이브 `/stock/data.json` 첫 항목 2026-09-29 (2026-09-30 확인)
- [ ] `stock_send.yml` — Notion Summary `[키워드] 설명` 형식 확인 (기록 자체·시장온도 파싱은 9/30 로그로 확인, 형식은 Notion 페이지 육안 확인 필요)
- [x] Facebook 토큰 — 9/29·9/30 text 게시 성공으로 유효 확인 (2026-09-30 확인)
- [x] news.yml Vercel 배포 — 라이브 사이트 최신 데이터 반영 (2026-09-30 확인)
- [x] ai_issue.yml 9/27 실행 — Pages 배포·이메일·텔레그램·알림 스텝 모두 success (2026-09-30 확인)
- [x] `/privacy`·`/subscribe`·`/about`·`/ads.txt` 모두 200 (2026-09-30 확인)
- [ ] AdSense 사이트 심사 승인 후 실제 슬롯 ID로 `data-ad-slot="AUTO"` 교체 필요
- [x] `SUPABASE_SERVICE_KEY` Vercel 등록 — 구독 API 수정 후 `/api/manage?token=<가짜 32자>`가 DB 조회 후 "링크가 만료되었습니다" 반환(키 없으면 조회 불가) (2026-09-30 확인)
- [x] `/subscribe` 200 (2026-09-30 확인)
- [ ] 구독 신청 → 확인 이메일 수신 → confirm 링크 클릭 → Supabase status=active 확인
- [x] Notion DB ID — 9/30 stock_send `[Notion 주식] 2026-09-29 시황 기록 완료` (2026-09-30 확인)
- [x] stock data.json Vercel 반영 — 라이브 최신 날짜 확인 (2026-09-30 확인)
- [x] weekly_build 알림 스텝 success (9/26) (2026-09-30 확인)
- [x] news.yml `분석 결과 확인` 게이트 — 9/30 실행 스텝 success, 이후 빌드·발송 정상 (2026-09-30 확인)
- [x] 단독 라인 git add — 9/30 뉴스 커밋에 `publish/index.html`·`archive.html`·`search-index.json` 포함 (2026-09-30 확인)
- [ ] (장애 시에만 확인 가능) 분석 실패 재현 시 `core/shared/alert.py::send_pipeline_alert()`가 텔레그램+이메일 둘 다 정상 발송하는지 확인 (세션 19차, 로컬 import만 확인했고 실제 발송 테스트 안 함)
- [ ] (백업 경로 동작 시에만) 주식 백업 경로(`run_stock.py` 직접 이메일 발송 분기) 다음 실행 시 `channel="stock"` 수정분이 실제로 stock 구독자에게만 가는지 확인 (세션 19차)
- [ ] (장애 시에만 확인 가능) `news.yml`/`ai_issue.yml` 다음 실행 중 GitHub Pages 배포가 실패해도 이메일/텔레그램이 정상 발송되는지 실제 재현 확인 (세션 24차, PR #47 — 재현이 GitHub 측 장애에 의존하므로 다음 발생 시 확인)
- [x] AI이슈 JSON 래퍼 — 07~09월 리포트에 raw JSON 노출 없음(09-27의 `{"` 는 프롬프트 예시 코드블록, 정상) (2026-09-30 확인)
- [x] 코드블록 줄바꿈 — 라이브 AI이슈 페이지에 `pre-wrap` 반영 (2026-09-30 확인)
- [x] Threads 500자 축약 — `tests/test_sns_modules.py::test_truncate_caption_keeps_limit` (2026-09-30 확인)
- [x] cardnews text 모드 — 9/29·9/30 Facebook 성공, 알림 상세 `❌ threads: 토큰 만료 / ✅ 성공: facebook` (2026-09-30 확인)
- [ ] Facebook text 모드 게시물에 링크 미리보기 카드가 붙는지 페이지에서 육안 확인 (세션 27차)
- [x] `stock_send.yml` 9/30(수) — `직전 정기 실행: 2026-09-29T02:26:59Z`, 9/29 일일 리포트 1회 발송, 직후 `cardnews.yml` `workflow_dispatch` 실행 확인. text 모드 Facebook 성공·Threads 토큰 만료 알림 상세 정상 표시. 주식 23:00 빌드 커밋이 `reports/history/*` 31개만 변경(publish HTML 변동 없음 = 결정적 빌드 확인) (2026-09-30)
- [ ] 카드뉴스 이미지 모드 재개 시: Instagram 카루셀(2207027 재시도 포함)·Threads 카루셀·Facebook 멀티사진 실발송 확인 (text 모드 전환으로 보류)
- [ ] 10/4(일) 주간 1회 발송 + 주간 이메일 제목 `(주간)` 표기, 10/5(월) stock_send 미실행 확인 (세션 27차(2))
- [ ] 10/4(일) AI이슈 자동 실행 후 `AI Issue → Obsidian`이 이어서 실행되어 `ai_issue_주간_2026-10-04.md`가 obsi·mywiki에 게시되는지 확인 (세션 28차)
- [ ] 다음 주식 빌드 후 사이트 주식 목록/아카이브에 `2026-09-26 (주간)` 표기 반영 확인, 다음 일요일 주간 이메일 제목 `📅 [주간 시황] YYYY-MM-DD (주간) 주식 종합 브리핑` 확인

### 다음 개발 (우선순위 순)
- [ ] **Threads 토큰 재발급** — `THREADS_ACCESS_TOKEN` 2026-08-10 만료(code 190). 재발급 전까지 cardnews 실행마다 실패 알림 발생
- [ ] **카드뉴스 이미지 재개 시** — `cardnews.yml` `CARDNEWS_MODE: image`로 변경. Instagram·Facebook Meta 토큰 유효기간(60일) 먼저 확인
- [ ] **구독 알림 이메일 템플릿 개선** — 인라인 HTML → `templates/email_confirm.html` 분리
- [ ] **SNS 카드뉴스 실제 테스트** — Instagram/Threads/Facebook/Telegram 채널별 발송 검증
- [ ] **Twitter/X 카드뉴스** — Basic 티어 결제 후 활성화

### 주요 아키텍처 메모
- **옵시디언/mywiki 게시 파이프라인 (2026-09-29 확인)**: 로컬 볼트 `C:\obsidian\msshin` = 저장소 `chamgil71/obsi`(private, git 루트 `C:\obsidian`, 저장소 내 경로 `msshin/…`). obsi main push → obsi `.github/workflows/publish.yml`(`scripts/vault_publish_build.py`+`sync_to_mywiki.py`, `MY_GITHUB_TOKEN`)이 `publish: true` 노트를 `chamgil71/mywiki`(public, Quartz) `content/`에 동기화·push → mywiki `deploy.yaml`이 GitHub Pages 배포. **즉 obsi `msshin/10-Projects/AI이슈/`에 노트를 넣으면 위키(`report/AI이슈/`)까지 자동**. 선례: obsi `gmail-clip.yml`이 `msshin/30-Resources/gmail-clips/`에 자동 커밋 중. (mywiki 로컬 `deploy.ps1`/`export_publish_notes.py`는 구 방식)
  - 주간 노트 형식: `ai_issue_주간_YYYY-MM-DD.md` = 프론트매터(`title`=파일명, `publish: true`, `type: [report]`, `tags: [AI이슈]`, `source:`, `created`/`modified`=리포트 날짜) + `reports/ai-issue/ai_issue_YYYY-MM-DD.md` 본문 그대로(07-26 본문 diff 0줄). 수동 등록은 07-26까지
  - 월간 `ai_issue_월간_YYYYMM.md`(05·06·07)는 주간 합본이 아니라 Claude가 주제 재구성+추가 출처 조사한 보고서(`source: claude`, ~58KB)
  - 자동화(2026-09-30 구현): `.github/workflows/ai_issue_obsi.yml` — 별도 워크플로우(`workflow_run`). 노트 폴더 경로·저장소·since 날짜는 워크플로우 env(`OBSI_REPO`/`OBSI_NOTE_DIR`/`OBSI_SYNC_SINCE`). 특정 주 재등록은 obsi에서 노트를 지운 뒤 dispatch(`date`) — 존재하는 노트는 덮어쓰지 않으므로
  - 월간은 수동 유지(2026-09-30 결정)
- **카드뉴스 SNS 발송 모드**: `cardnews.yml` job env `CARDNEWS_MODE`(text|image)가 단일 스위치 — 워크플로우 스텝 skip 조건과 `post_cardnews.py --mode`가 모두 이 값을 따름. 모드별 기본 플랫폼은 `config/cardnews_themes.json` `sns.default_platforms`. 캡션 원본은 `core/shared/sns_source.py`(원본 발행 데이터), 발송 결과·알림 상세는 `core/shared/sns_report.py` → `$GITHUB_OUTPUT` `detail` → `notify_pipeline.py --detail`. 플랫폼은 서로 독립(한 곳 실패가 다른 곳을 막지 않음), `PlatformSkipped`는 실패 아님
- **Actions 로그 조회**: 로컬에 `gh` CLI 설치됨 — `gh run list --workflow <file>` / `gh run view <id> --log | grep ...`로 직접 원인 확인 가능 (패턴 14의 "Claude는 로그 접근 불가" 전제는 이제 해당 없음). 단 `gh workflow disable` 등 CI 설정 변경 명령은 권한 정책상 차단됨 → 파일 수정·커밋으로 처리
- **LLM mini→full 에스컬레이션**: `core/news/analyzer.py::BaseAnalyzer._pick_model(..., force_full=False)` — 전 provider(GPT/Claude/Gemini) `_call()`에 `force_full` 파라미터 존재. `ai_issue/analyzer.py`의 TOP10 재시도 루프처럼, mini 모델 실패가 반복되는 재시도 루프에서 2회차 이후 `force_full=True`로 승격 가능(패턴 14). `news_count ≤ threshold`로 mini가 선택되는 프롬프트가 항상 같은 건수(예: 상한 slice)로 호출되면 사실상 threshold 분기가 무의미해지므로, 새 LLM 호출부를 추가할 때 이 함정을 염두에 둘 것
- `publish/archive.html`은 **`themes/editorial.py::render_archive()`** 에서 직접 생성 (Jinja2 미사용)
- **archive → SPA 탭 이동**: `archive.html`의 ai-issue/stock 탭은 `index.html#ai-issue`, `index.html#stock`으로 링크. SPA 초기화 시 `location.hash` 감지 → 해당 탭 활성화 → `history.replaceState`로 hash 제거. `editorial.py::_layout(nav_hrefs=...)` 파라미터로 탭별 href 재정의
- **SPA ↔ editorial 서브페이지 독립 설계 주의**: archive에서 탭 이동 시 SPA로 돌아오도록 설계. editorial sub-page에서는 SPA JS가 없으므로 탭 href가 직접 이동경로가 됨
- `templates/web_archive.html`은 editorial 외 테마(classic/ink 등)용
- `publish/search-index.json`: `build_site.py` 빌드 시 자동 갱신 (뉴스 전체 + AI이슈 + 주식)
- 서브페이지 nav는 `nav.js` 런타임 주입 — 탭 변경 시 `nav.js`만 수정하면 전체 반영
- 카드뉴스 `data.json`: 채널별 서브디렉터리에 위치 (`publish/cardnews/{type}/data.json`)
- 카드뉴스 GitHub raw URL: `https://raw.githubusercontent.com/chamgil71/dailynews/main/publish/cardnews/{type}/{date}-{n}.png`
- **주식 품질 게이트**: `run_stock.py`의 `_is_analysis_complete()` — summary + temperature_reason 둘 다 있어야 통과
- **백업 분析 판단**: `stock_build.yml` check_md — MD의 `## ■ 핵심 요약` 섹션 내용 파싱 (stock-data.json 미사용)
- **stock_build.yml check_md TODAY**: `TZ=Asia/Seoul date +%Y-%m-%d` 사용 → KST 기준 날짜. push 트리거 시 KST 익일이면 TODAY != push된 파일 날짜. 단, 백업 스텝은 `schedule/workflow_dispatch`에서만 실행되므로 push 이벤트에서 오발동 없음
- **GitHub Actions 스케줄 지연**: `cron: '0 14 * * 1-5'` (UTC 14:00)가 최대 4시간 이상 지연 실행될 수 있음 (GitHub 트래픽 영향). 백업 의존 시 실제 실행 시각이 크게 달라질 수 있음
- **클로드 루틴 날짜→요일 계산**: Claude AI 모델이 날짜→요일 변환을 내부 추론으로 오판 가능 (2026-06-15 월요일 → "일요일" 사례). `stock_routine_v6.md` Step 0에서 `python3 datetime.date.today().weekday()` Bash 명령으로 강제 확인
- **파이프라인 모니터링 알림 채널**: `notify_pipeline.py` — `TELEGRAM_CHAT_ID_MONITOR`(등록됨) → 전용 모니터 채널 우선, 폴백 `TELEGRAM_CHAT_ID`. 클로드 루틴 조기 종료는 GitHub Actions 외부이므로 어떤 채널로도 자동 알림 불가
- **Vercel vs GitHub Pages 배포 차이**: GitHub Pages는 `publish/` 전체 업로드, Vercel은 `news.yml` git add 목록만 배포 → `search-index.json`, `news/data.json` 반드시 git add에 포함 필요
- **Gemini 비정형 응답**: markdown 요청에 `{"summary":"..."}` JSON으로 반환하는 경우 있음 — `analyzer.py`에서 `_parse_json_block()` 후 summary 필드 추출로 대응
- **카드뉴스 구조**: `templates/cardnews_card.css` (CSS, CSS var() 사용) + `config/cardnews_themes.json` (채널별 accent/topbar/label/hashtags) → `build_cardnews.py`가 로드하여 `_render_css()`로 `:root { --accent: ...; }` 주입
- **카드뉴스 텔레그램 발송**: `post_cardnews.py::post_telegram()` — PNG `sendMediaGroup` + 인라인 버튼 `sendMessage` 후속 전송
- **빌드 스크립트 인터페이스**: `build_site.build()` / `build_stock_site.build()` / `build_ai_issue_site.build()` 모두 `build()` 함수 통일 → `build_all.py` 오케스트레이터에서 동일 방식 호출
- **`templates/*.html` CSS 린터 오류**: Jinja2 `{{ }}` 변수를 VS Code CSS 파서가 오인한 것, 런타임 정상 동작 — 무시 가능
- **Supabase 구독 시스템**: `api/_supabase.py` + service_role 키로 서버에서만 접근. RLS 활성화, anon 키 차단. 구독자 채널별 선택: `channels JSONB {"news","stock","ai_issue"}`. 관리자: `is_admin=true`
- **관리자 vs 구독자**: is_admin=true → `send_admin_alert()` 시스템 알림 수신. 일반 구독자 → 채널별 브리핑만 수신. RECIPIENT_EMAILS는 Supabase 조회 실패 시 폴백
- **헤더 CSS 통일**: `templates/web_*.html` 4개 모두 `.hnav-tab` + `flex:1` + `3px border` 구조로 통일. `index.html`(editorial SPA)이 기준
- **`CLAUDE.md` 위치**: 프로젝트 루트가 표준 위치. Claude Code가 세션 시작 시 자동 로드하는 프로젝트 컨텍스트 파일. `.claude/`(디렉터리)와는 별개 — `.claude/`는 `agents/`·`rules/`·`skills/`·`reference/`(거버넌스 프레임워크, git 추적됨)와 `settings.local.json`(개인 권한 설정, `.gitignore`로 제외)이 공존한다
- **SNS 카드뉴스 5개 플랫폼**: Instagram(카루셀), Threads(텍스트/카루셀 설정), Facebook(멀티사진), Telegram(미디어그룹+버튼), Twitter(이미지스레드) — `post_cardnews.py::PLATFORM_HANDLERS`, 핸들러 구현은 `scripts/sns/<플랫폼>.py`, 캡션은 `scripts/sns/caption.py::build_caption()` (2026-09-30 분리)
- **Threads 발송 모드**: `config/cardnews_themes.json channels[].threads_mode` — `"text"`(기본, TEXT media_type) / `"carousel"`(이미지 카루셀). Instagram은 텍스트 단독 포스트 불가. `_get_threads_mode(channel)`로 로드
- **SNS Telegram 채널 분기**: `post_cardnews.py::post_telegram()` — channel='stock'→`TELEGRAM_CHAT_ID_STOCK`, 그 외→`TELEGRAM_CHAT_ID`
- **docs/ 파일명 규칙**: `{channel}_{type}.md` 또는 `{topic}_{type}.md` (underscore, 소문자). 구버전→`docs/backup/`, 계획→`docs/plan/`
- **scripts 가이드**: `docs/scripts_guide.md` — 21개 스크립트 역할·워크플로우 매핑 문서
- **뉴스 렌더링 경로 분기**: `editorial` 테마 → `editorial.py::render_report()` 직접 생성(Jinja2 미사용). `classic/ink/forest` 테마 → `base.py::render_report()` + `templates/web_news.html`. 주식은 테마 불문 `base.py::render_stock_report()` + `web_stock.html`
- **Design System 패치 파일 위치**: `storage/MS News Design System260611/` — P0~P4 원본 명세 보존
- **`a.tag` 터치 타깃**: `::after { inset: -12px -2px }` pseudo-element로 시각 크기 유지하면서 44px tap area 확보. `web_news.html`의 `.tag-row` 링크 태그에만 적용
- **구독 버튼 적용 범위**: editorial 페이지(뉴스·AI이슈·아카이브) → `editorial.py::_layout()` masthead nav / classic-계열(주식 등) → `header.html` `.btn-subscribe` (`.header-actions` 내)
- **`SUBSCRIBE_URL` 자동 연동**: `config/theme_config.py`에서 `SITE_BASE_URL + "/subscribe"` 조합. GitHub Secret `SUBSCRIBE_URL` 별도 설정 불필요
- **구독취소 이메일 링크**: `mailer.py::_make_token(email)`로 HMAC 토큰 생성 → `/api/unsubscribe?email=...&token=...` 형식. 뉴스·주식 이메일 푸터 우하단에 표시
- **`clauderoutine_v5` 핵심 키워드**: `v4`의 `키워드: 설명 1~2문장` 형식이 v5 업데이트 시 `#해시태그` 단순 나열로 축약됨 → 복원 완료
- **Notion 주식 Summary 파싱**: `## 3. 핵심 키워드 TOP 5` 섹션에서 파싱. `① 키워드: 설명` → `[키워드] 설명` / `#태그` → `[태그]` 양방향 처리 (`sync_notion.py::_parse_stock_md()`)
- **Notion 주식 시장온도**: `## 시장 온도계: 🟠 상승` 패턴 파싱 → `notion.py::sync_stock_to_notion(temperature=...)` 전달. Notion DB `시장온도` 컬럼 select/rich_text 자동 분기
- **Notion 주식 제목**: `📊 주식 시황 브리핑 — YYYY-MM-DD` 형식 (`notion.py` 262행). 과거 v4 레코드들은 Claude MCP 직접 기록으로 형식 불일치 — 신규 레코드부터 통일
- **Notion 기록 주체**: `stock_send.yml`이 매일 KST 08:00 `sync_notion.py --type stock` 실행. 루틴 성공/실패 무관. Claude 루틴(v5)은 Notion 직접 쓰기 없음 (v4는 MCP 직접, v5에서 GitHub Actions 이관)
- **AdSense (dailynews)**: `publish/app.html` — 사이드바 `.ad-card` (228×200)만 유지. 메인 상단 배너는 제거. `build_site.py`가 `app.html` → `index.html` 빌드 시 SUBSCRIBE_URL_PLACEHOLDER 치환
- **AdSense 슬롯 ID**: 현재 `data-ad-slot="AUTO"` 플레이스홀더. 심사 승인 후 실제 슬롯 ID로 교체 필요
- **`/api/unsubscribe` 401 원인**: GitHub Secrets ≠ Vercel 환경변수 (별도 시스템). `SUPABASE_SERVICE_KEY`를 Vercel 대시보드 → Project Settings → Environment Variables에 등록해야 함
- **`[skip ci]` 주의**: Vercel Git Integration도 `[skip ci]` 커밋 메시지를 인식해 배포 스킵. news/ai_issue/cardnews/stock_build 워크플로우 모두 제거 완료
- **`stock/data.json` 미업데이트 버그**: `stock_build.yml` git add에서 다중 파일 `\` 연속 + `2>/dev/null || true` 조합이 data.json staging을 누락시킴. edeed23 이후 모든 자동 빌드에서 발생. PR #27은 `data.json`/`index.html`/`archive.html` 부분만 단독 라인 분리 — `app.html`+`index.html`+`archive.html`(루트 SPA 파일) 결합 라인은 그대로 남아있었고, 세션 19차(2026-06-16)에서 `news.yml`/`stock_build.yml`/`weekly_build.yml` 3곳 모두 마무리 분리함. **교훈**: "PR #N에서 수정 완료"라는 기록도 범위를 정확히 확인할 것 — 부분 수정이 전체 수정으로 기록된 사례
- **`_parse_keywords()` v6 포맷**: `① 제목: 설명 (볼드 없음, 한 줄)` → `build_stock_site.py`에서 최우선 처리. v5(`#해시태그`), 구 포맷(`**①**`) 순으로 폴백
- **모바일 nav 이모지**: `header.html` + `nav.js` 이모지(📰🤖📈📚) + `_COMMON_CSS` `.tab-label { display: none }` at ≤600px → 모바일에서 이모지만 표시
- **Facebook `META_PAGE_ACCESS_TOKEN`**: 60일 만료. 만료 시 Developers 콘솔 → Graph API Explorer → Page Access Token 재생성 → long-lived token 교환 → GitHub Secret 업데이트
- **SPA 탭 href 설계**: `publish/index.html`의 비-archive 탭은 `href="#"` — 모바일 탭 경합(JS 핸들러 부착 전 빠른 탭) 시 editorial 서브페이지로 이탈 방지. archive 탭만 `href="archive.html"` (의도적 페이지 이동). `build_site.py` NAV_INJECT 단계에서 자동 치환
- **SPA ↔ editorial 서브페이지 독립 설계**: SPA(`publish/index.html`)는 JSON fetch → JS 렌더. editorial 서브페이지(`publish/ai-issue/*.html`, `publish/stock/*.html`, `publish/news/*.html`)는 Python 빌드 시 정적 HTML. 두 시스템은 URL 계층으로 구분 (루트=SPA, 서브디렉터리=editorial). 탭 공유하지만 서로 다른 코드베이스
- **이메일 `template=` 디스패치 규칙**: `send_email(template=...)` — `"stock"` → `email_stock.html`, `"weekly-stock"` → `email_weekly_stock.html`, `"ai-issue"` → `email_ai_issue.html` (+ `json_data=` 필수), `None` → `email_news.html`. AI이슈는 `html_content=` 사전렌더링 경로 사용 금지 (수신자별 HMAC URL 생성 불가)
- **주간주식 MD 파싱 섹션**: `## ■ 주간 한줄 총평`, `## N. 주간 지수 성과`, `## N. 이번 주 핫 테마`, `## N. 차주 전략 포인트`, `## N. 리스크`, `## N. 차주 주요 일정`, `## 주간 온도계` — 일일 주식 MD(`## ■ 핵심 요약`, `## 시장 온도계`)와 섹션명이 다름
- **이메일 MIME 구조 필수 규칙**: `multipart/alternative`에서 반드시 `text/plain` 먼저, `text/html` 나중 첨부 (RFC 2046: 클라이언트는 마지막 파트 선택). `_html_to_plain(html)` 함수로 HTML → 가독 텍스트 변환 (`mailer.py`)
- **이메일 CSS 인라인 필수 규칙**: Gmail/모바일 클라이언트는 `<style>` 블록 스트리핑. 배지 배경색(`background-color:#7c3aed`)·헤더 그라데이션 등 시각적으로 중요한 CSS는 반드시 `style=""` 인라인으로 지정. 클래스 기반 CSS는 보조 수단만
- **`SECTION_DEFAULTS["ai-issue"]` 누락 버그**: `build_site.py` line 486 이전엔 news/stock만 포함 → `state.aiIssueTheme = undefined` → `data-theme="undefined"` 설정됨. `"ai-issue": news_theme` 추가로 수정
- **Gemini `next_week_outlook` JSON 패턴**: LLM이 `{"points":[{"point":"..."},...],"summary":"..."}` 형태의 JSON string으로 반환하는 경우 있음 → `telegram.py::send_ai_issue_telegram()`에서 파싱하여 `points[].point` 앞 3개 추출. `extractMdField()` (SPA JS)도 동일 패턴 처리
- **AI이슈 git add 순서**: `ai_issue.yml`에서 날짜별 `.html`/`.json` 먼저 add → `index.html`, `archive.html`, `data.json` 각 단독 라인으로 add. 다중파일 `2>/dev/null || true` 패턴 금지 (뒤 파일 누락 위험)
- **`news.yml` stock git add**: `publish/stock/data.json` + `index.html` + `archive.html` + `stock-data.json` 모두 파일별 단독 라인 (PR #31에서 data.json 누락 수정 + 다중파일 패턴 분리)
- **카드뉴스 keyword 색상 강조**: `config/cardnews_themes.json channels[].keyword` 필드 + `build_cardnews.py::_render_label()` — 레이블의 keyword 부분만 `<span style="color:{accent}">` 감쌈
- **주간 주식 파이프라인 알림**: `weekly_build.yml` → `notify_pipeline.py --type weekly-stock` → `weekly_{date}.md` 파싱 후 기간·주간총평·지수성과·핫테마 텔레그램 발송
- **텔레그램 링크 미리보기 캐시**: 같은 URL을 매일 보내면 텔레그램이 처음 fetch한 OG 미리보기(구 날짜)를 영구 캐시 → `disable_web_page_preview: true` 필수. `notify_pipeline.py::_send()`에 적용 완료
- **SPA 헤더 섹션별 배경**: `publish/app.html`의 `<header data-section="news">` + `switchSection()`에서 `setAttribute("data-section", section)` → CSS `header[data-section="*"]` 규칙으로 섹션별 gradient. `switchSection()`의 tab 셀렉터는 `.hnav-tab[data-section=...]`으로 스코핑 필수 (header 자체와 충돌 방지)
- **`post_cardnews.py` Instagram 카루셀**: `_ig_post()` / `_ig_get()` / `_ig_wait_container()` 헬퍼로 직접 구현. PR #33에서 `post_instagram.py` 삭제 후 dead import 잔류로 `ImportError` 발생 — 인라인으로 대체
- **`cardnews.yml` SNS 실패 알림**: SNS발송 스텝에 `id: sns`, 후속 스텝 `if: always() && steps.sns.outcome == 'failure'`로 텔레그램 알림. `continue-on-error: true`와 `steps.*.outcome` vs `steps.*.conclusion` 차이 주의 — `outcome`이 실제 결과, `conclusion`은 continue-on-error 반영 후 값
- **`notify_pipeline.py` cardnews 타입**: `--type cardnews` 지원. `_msg_failure()` 레이블 `"카드뉴스 SNS"`, `_msg_cardnews_success()` 추가
- **`core/shared/alert.py`**: 3채널 공통 실패 알림 모듈. `send_pipeline_alert(channel, date_str, reason)` — 텔레그램+관리자 이메일(`mailer.send_admin_alert()` 재사용) best-effort 발송
- **`core/shared/report_meta.py`**: 리포트 MD 머리말 파서 단일 진입점(`parse_report_meta`, `report_generated_at`). 머리말 값을 새로 읽을 땐 정규식을 따로 쓰지 말고 여기에 추가. 정적 페이지 '생성' 표기는 `report_generated_at()`(리포트 생성 시각) 사용, `datetime.now()` 금지(전체 재생성 페이지가 매 빌드 바뀜)
- **`core/shared/report_date.py`**: KST 날짜 계산 공통 모듈. `kst_today()`/`kst_now()` — 타임존을 코드에 명시. `weekly_label(date)` → `'YYYY-MM-DD (주간)'` 주간 주식 표기(사이트 목록·주간 페이지 제목·이메일 제목·SNS 캡션). SPA JS(`app.html`·`index.html`의 `weeklyLabel()`)는 같은 형식을 별도 구현 — 형식 변경 시 3곳(Python 1 + JS 2) 수정. `mailer.py`/`telegram.py`/`run_*.py`/`send_*.py` 전체 사용
- **카드뉴스 `data.json` extra 필드**: `_update_index(extra_data=)` 파라미터로 채널별 추가 데이터 저장. news/ai-issue: `issue_titles`(top3), stock: `summary`/`keywords`/`temperature`. `post_cardnews.py::_build_caption()`에서 채널 분기로 활용
- **카드뉴스 발송 순서 (stock)**: `stock_send.yml`이 **실제로 발송한 경우에만** 마지막 스텝에서 `gh workflow run cardnews.yml -f type=stock -f date=…`로 호출 (2026-09-29~). `cardnews.yml`의 workflow_run 트리거에서 `Stock Briefing Send`·`Weekly Stock Build`는 제거됨 — 발송 없는 날(월·휴장·중복) SNS 미발송, 주간 시황 SNS는 일요일 1회
- **Instagram 카루셀 타이밍 에러(2207027)**: FINISHED 후에도 카루셀 생성 즉시 시도 시 "Media ID not available" 에러 발생. `_ig_wait_container()` 완료 후 5초 추가 대기 + 10초 간격 3회 재시도로 대응 (`post_cardnews.py`)
- **`core/shared/text_utils.py`**: Gemini가 마크다운 대신 JSON 래퍼로 반환하는 응답(`next_week_outlook`/`company_trends` 등)을 텍스트로 환원하는 공통 모듈. `unwrap_md_wrapper(parsed)`(전체 마크다운 변환)/`extract_wrapped_points(parsed, limit)`(포인트 라벨만 추출, 텔레그램 요약용) — 리스트 키 이름(`points`/`monitoring_points` 등)을 하드코딩하지 않고 구조(리스트-오브-딕셔너리)로 감지. `core/ai_issue/analyzer.py`/`core/shared/telegram.py`/`scripts/build_ai_issue_site.py`가 사용. SPA JS(`app.html`·`index.html`의 `extractMdField()`)는 Python과 공유 불가하므로 동일 로직을 별도 구현 — **새 JSON 키 변형이 또 발견되면 이 Python 모듈 하나 + JS 2파일(app.html/index.html) 총 2곳만 수정하면 됨**
- **GitHub Pages 배포 스텝 `continue-on-error`**: `news.yml`/`ai_issue.yml`의 "Deploy to GitHub Pages" 스텝에 `continue-on-error: true` 적용됨(세션 24차). GitHub Pages는 백업 미러일 뿐이므로 이 스텝이 실패해도 job 전체는 success 처리되고 이메일/텔레그램은 정상 발송됨 — Pages 배포 자체의 성공 여부를 확인하려면 Actions 로그를 직접 봐야 함
- **`themes/` 3계층 구조**: `skins/{classic,ink,forest}.py`(색상 토큰만, TOKENS dict) + `layouts/{editorial,terminal}.py`(완전 독립된 커스텀 레이아웃, base.py 미사용, 자체 CSS/HTML) + `layouts/minimal.py`(이름은 layouts/에 있지만 실제로는 `base.py::layout_html()`을 호출해 `_COMMON_CSS`를 그대로 상속하는 skin에 가까운 구조). editorial/terminal은 서로 다른 디자인 언어(신문 마스트헤드 vs 터미널 다크모드)라 CSS 변수 이름이 다른 게 정상 — 통일 대상 아님

---

## 반복 에러 디버그 지침 (세션마다 참조)

> 같은 증상이 반복될 때 **이 섹션을 먼저 확인**한다. 원인 없이 코드 수정 금지.

### 패턴 1: "두 가지 디자인이 번갈아 보인다" (SPA ↔ 서브페이지 혼재)
- **원인**: 사용자가 SPA(`/`)와 editorial 서브페이지(`/ai-issue/`, `/stock/`)를 교차 탐색 중
- **진단**: 증상 발생 URL 먼저 확인 (Chrome 주소창 탭 → 전체 URL 표시). `/`이면 SPA, `/ai-issue/`이면 editorial
- **체크**: SPA의 비-archive 탭 `href`가 `#`인지 확인 (`index.html` 677-680행)
- **체크**: `build_site.py` NAV_INJECT 섹션에 `href="ai-issue/"` → `href="#"` 치환 로직 있는지 확인

### 패턴 2: "이메일이 다른 클라이언트에서 텍스트만 보인다"
- **원인A**: `multipart/alternative`에서 `text/html`이 없거나 순서가 `html` 먼저 → 일부 클라이언트가 `text/plain` 선택
- **원인B**: `text/plain` 파트 자체가 없어 오류 클라이언트가 raw HTML 표시
- **진단**: `mailer.py`의 `send_email()` / `_send_batch()` 에서 `MIMEText("plain")` 먼저, `MIMEText("html")` 나중 순서 확인
- **수정**: `_html_to_plain(html_body)` 결과를 `text/plain`으로 먼저 attach

### 패턴 3: "이메일 배지/헤더 색이 다르다" (CSS 미적용)
- **원인**: Gmail/모바일이 `<style>` 블록 스트리핑 → 클래스 기반 CSS 무효화
- **진단**: 해당 요소에 `class=` 만 있고 `style=""` 인라인이 없는지 확인
- **수정**: 배경색·텍스트색·패딩 등 시각적 핵심 속성은 반드시 인라인 `style` 직접 지정
- **참조**: `templates/email_ai_issue.html` 배지 (`style="...background-color:#7c3aed..."`)가 정상 패턴

### 패턴 4: "텔레그램/SPA/마크다운에 JSON이 그대로 출력된다"
- **원인**: Gemini LLM이 마크다운 텍스트 대신 JSON string 반환. **키 이름이 매번 다를 수 있음** — `{"summary":"..."}`, `{"points":[...]}`, `{"monitoring_points":[...]}` 등 (2026-07-05에 새 변형 발견)
- **진단**: `reports/ai-issue/ai_issue_YYYY-MM-DD.json`의 `next_week_outlook`, `company_trends` 필드 값 확인
- **세션 24차 이전의 함정**: 예전 수정은 `"points"`라는 **특정 키 이름 하나만** 하드코딩해서 인식했음 — 이후 Gemini가 다른 키 이름(`monitoring_points`)이나 다른 필드명(`description`/`analyst_comment`)으로 응답하면 다시 raw JSON이 노출됨. "한 번 고쳤다"가 "모든 변형에 안전하다"를 의미하지 않음 (패턴 9 참고)
- **수정(세션 24차, PR #48)**: `core/shared/text_utils.py::unwrap_md_wrapper()`/`extract_wrapped_points()` 신설 — 키 이름을 하드코딩하지 않고 **리스트-오브-딕셔너리 구조로 감지**, point/detail 후보 필드명도 여러 개 순차 시도. `core/ai_issue/analyzer.py`/`core/shared/telegram.py`/`scripts/build_ai_issue_site.py` 3곳이 이 공통 유틸에 위임. SPA JS(`app.html`·`index.html`의 `extractMdField()`)는 Python과 공유 불가하므로 동일 로직을 별도 구현 — **새 JS 코드도 반드시 4곳 전부(위 3개 Python + JS 2파일) 동시 수정할 것, 하나만 고치면 나머지에서 재발함**
- **예방**: `core/ai_issue/analyzer.py`에서 LLM 응답 파싱 시 JSON/markdown 양방향 처리(근본 원인 위치 — 여기서 막히면 `.md`/`.json`에 애초에 깨끗한 텍스트만 저장됨)

### 패턴 5: "Vercel에 최신 데이터가 반영이 안 된다"
- **원인A**: 워크플로우 `git add`에서 핵심 파일 누락 (다중파일 `|| true` 패턴이 에러 숨김)
- **원인B**: 커밋 메시지에 `[skip ci]` → Vercel Git Integration도 스킵
- **원인C**: GitHub Pages와 Vercel은 **별도 배포** — Pages는 `publish/` 전체, Vercel은 git add 목록만
- **진단**: 해당 워크플로우의 `git add` 목록에 `data.json`, `index.html`, `archive.html` 각각 단독 라인으로 있는지 확인
- **진단**: 최근 커밋 메시지에 `[skip ci]` 없는지 확인 (`git log --oneline -5`)
- **수정 패턴**: `git add -f publish/ai-issue/index.html 2>/dev/null || true` 금지 → `git add -f publish/ai-issue/index.html` 단독 라인

### 패턴 6: "AI이슈 분석 실패인데 텔레그램 알림이 없다"
- **원인**: `run_ai_issue.py`의 에러 핸들링에 `_telegram_alert()` 호출 누락
- **진단**: `run_ai_issue.py`에서 `sys.exit(1)` 모든 경로에 `_telegram_alert(msg)` 있는지 확인
- **진단**: 환경변수 `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` GitHub Secrets 등록 확인 (MONITOR용은 `TELEGRAM_CHAT_ID_MONITOR`)
- **체크**: `send_telegram.py`의 `_send_ai_issue()`에 `top10` 공란 가드 있는지 확인

### 패턴 7: "git add 뒤 data.json이 커밋에 포함 안 된다"
- **원인**: 아래 패턴은 앞 파일 에러 시 뒤 파일 누락 + 에러 숨김
  ```bash
  git add -f publish/ai-issue/index.html publish/ai-issue/data.json 2>/dev/null || true  # 위험
  ```
- **수정 패턴**:
  ```bash
  git add -f publish/ai-issue/index.html   2>/dev/null || true
  git add -f publish/ai-issue/data.json    2>/dev/null || true
  git add -f publish/ai-issue/archive.html 2>/dev/null || true
  ```
- **규칙**: `2>/dev/null || true`를 사용할 경우 반드시 **파일 1개당 1줄** 원칙

### 패턴 8: "에러/성공인데 모니터링 텔레그램 알림이 한 번도 안 온다"
- **원인A (가장 흔함)**: `notify_pipeline.py`의 chat_id 폴백 = `TELEGRAM_CHAT_ID_MONITOR or TELEGRAM_CHAT_ID`. 그런데 워크플로우 env 블록이 `TELEGRAM_CHAT_ID_MONITOR`만 전달하고 폴백용 `TELEGRAM_CHAT_ID`는 전달 안 함 → MONITOR Secret 미등록 시 chat_id 빈 값 → `sys.exit(0)` 조용히 종료 (성공·실패 모두 알림 안 감)
- **진단**: 4개 워크플로우(news/stock_build/ai_issue/weekly_build) notify 스텝 env에 `TELEGRAM_CHAT_ID`가 폴백으로 있는지 확인. `notify_pipeline.py`는 "미설정 — 알림 건너뜀"을 stderr로만 출력하고 exit 0 → Actions 로그에서도 눈에 안 띔
- **원인B**: 클로드 루틴 자체 실패는 **GitHub Actions가 아님** (Claude Code 웹 세션). `notify_pipeline.py`는 워크플로우 안에서만 호출되므로 루틴의 조기 종료/오판은 어떤 알림도 못 보냄. 루틴은 에러를 던지지 않고 `return`으로 정상 종료하므로 알릴 "에러"조차 없음
- **수정**: 4개 워크플로우 notify env에 `TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}` 추가 (PR — 세션 18차). MONITOR 등록 시 그게 우선, 미등록 시 기본 채널로 발송
- **주의**: `TELEGRAM_CHAT_ID_MONITOR` Secret 등록됨 (사용자 확인). GitHub Actions 실패는 해당 채널로 정상 발송. 클로드 루틴 조기 종료는 GitHub Actions가 아니므로 어떤 채널로도 알림 불가.

### 패턴 9: "CLAUDE.md/문서에 '수정 완료'라고 적혀 있는데 실제로 또 같은 버그가 난다"
- **원인**: 메모리(CLAUDE.md)의 "수정 완료" 기록은 **그 기록이 작성된 시점·범위에서만** 사실이다. 이후 코드가 되돌려졌거나, 여러 파일 중 일부에만 수정이 적용되고 나머지는 누락된 채로 "완료"라고 통째로 적힌 경우가 실제로 있었다 (세션 19차에서 발견: "PR #27에서 git add 단독 라인 분리 완료"로 기록됐지만 실제로는 `ai_issue.yml`만 고쳐지고 `news.yml`/`stock_build.yml`/`weekly_build.yml`은 그대로였음)
- **진단**: 반복되는 버그를 마주쳤을 때 CLAUDE.md의 "수정 완료" 기록을 보고 "이미 고쳐졌으니 다른 원인일 것"이라 단정하지 말 것. **반드시 해당 파일을 직접 grep/Read해서 실제 코드 상태를 확인**한 뒤 판단할 것
- **수정 원칙**: 여러 파일에 걸친 수정을 기록할 때는 "어느 파일까지 적용했는지"를 명시적으로 적는다 (예: "news.yml만 수정, stock_build.yml은 동일 패턴 남아있음 — TODO"). "전체 적용 완료"라고 적기 전에 영향받는 파일 전체를 grep으로 재확인한다
- **참조**: `docs/pipeline_audit.md` 7-1절에 이번 사례 상세 기록

### 패턴 10: "구독취소 링크 클릭 시 500/400 에러 발생"
- **원인A (500 에러)**: Vercel 환경변수 `SUPABASE_SERVICE_KEY` 누락 상태에서 이메일 HMAC 토큰 검증보다 DB 조회가 먼저 실행되어 예외 발생
- **원인B (400 에러)**: 웹페이지 하단의 "전체 구독취소" 링크 클릭 시 `manage` 액션 토큰이 전달되나, `unsubscribe.py`는 `unsubscribe` 액션 토큰만 검증하여 차단
- **진단**: `api/unsubscribe.py`에서 파라미터가 16자리 HMAC 토큰인지, 32자리 DB 토큰인지 구분하여 정상 라우팅되는지 확인
- **수정**: HMAC 토큰은 DB를 조회하지 않고 즉시 검증 처리. DB 토큰 조회 시 `action` 완화 검증

### 패턴 11: "파이프라인 실패 알림이 왔는데 실제로는 콘텐츠가 다 정상 생성됐다"
- **원인**: `news.yml`/`ai_issue.yml`은 수집→분석→빌드→git push→**GitHub Pages 배포**→이메일→텔레그램 순서로 한 job 안에서 순차 실행됨. GitHub Pages는 Vercel(메인 배포)과 무관한 **백업 미러**인데, 이 배포 스텝에 `continue-on-error`가 없으면 GitHub 측 일시 장애만 나도 뒤의 이메일/텔레그램 스텝까지 전부 스킵됨 (GitHub Actions 기본 동작: 이전 스텝 실패 시 `if: always()` 없는 후속 스텝은 스킵)
- **진단**: 실패한 run의 job 로그에서 정확히 어느 스텝이 실패했는지 확인. "Deploy to GitHub Pages"에서 `Deployment failed, try again later.` 같은 GitHub 자체 인프라 메시지가 보이고 그 앞 스텝(수집/분석/빌드/git push)이 전부 성공이면 콘텐츠 자체는 문제 없음
- **수정(세션 24차, PR #47)**: `news.yml`/`ai_issue.yml`의 "Deploy to GitHub Pages" 스텝에 `continue-on-error: true` 추가 (기존 Notion 동기화·이메일·텔레그램 스텝과 동일 패턴). `stock_build.yml`은 같은 job에서 이메일/텔레그램을 발송하지 않으므로 해당 없음
- **주의**: 이 수정 이후로는 GitHub Pages 배포만 실패해도 job 전체 상태가 success로 표시됨(continue-on-error가 conclusion을 success로 마스킹) — Pages 자체가 진짜 안 되는지 별도로 확인하려면 Actions 로그를 직접 봐야 함

### 패턴 12: "코드블록(프롬프트/설정 템플릿 등)이 줄바꿈 없이 한 줄로 삐져나온다"
- **원인**: 개행 없는 긴 문장이 마크다운 ` ```text ``` ` 코드블록으로 감싸질 때, `themes/base.py`(`_COMMON_CSS`)/`themes/layouts/editorial.py`/`themes/layouts/terminal.py` 3곳 모두 인라인 `code` 스타일만 있고 블록 `pre` 스타일이 없어서 브라우저 기본값(`white-space:pre`, 줄바꿈 없음)이 그대로 적용됨. LLM이 잘못 응답한 게 아니라 **CSS 누락**이 원인
- **진단**: 해당 섹션이 코드블록(` ``` `)으로 감싸진 자연어 텍스트인지 확인. 마크다운 소스 자체엔 문제 없고 렌더링된 HTML에서 `<pre>`가 컨테이너 폭을 벗어나면 이 패턴
- **수정(세션 24차, PR #49)**: 3개 파일 각자의 기존 CSS 토큰(`--color-code-bg`/`--paper-2`/`--bg`+`--amber`+`--line`)에 맞춰 `pre`/`pre code`에 `white-space:pre-wrap; word-break:break-word; overflow-wrap:anywhere;` 추가. `minimal.py`는 `layout_html()`로 base.py `_COMMON_CSS`를 상속하므로 별도 수정 불필요
- **주의**: `editorial`/`terminal`은 `classic`/`ink`/`forest`와 달리 **의도적으로 완전히 독립된 커스텀 레이아웃**(다른 HTML 구조·폰트·디자인 언어)이라서 CSS 변수 이름이 다름 — 통일 대상이 아님. 향후 이 3개 파일에 공통 CSS 규칙을 추가할 일이 생기면 반드시 3곳 전부 각자의 토큰에 맞게 수정할 것

### 패턴 13: "PR을 열어뒀는데 나중에 보니 다른 세션이 같은 파일을 먼저 고쳐서 main에 병합했다"
- **원인**: Claude Code 웹은 세션마다 독립된 브랜치에서 작업하므로, 같은 파일(특히 반복적으로 실패하는 `post_cardnews.py` 같은 파일)을 서로 다른 시각에 시작된 두 세션이 동시에 고칠 수 있음. 먼저 병합된 쪽이 base를 바꿔버리면 나중 PR은 `mergeable_state`가 `dirty`(진짜 충돌)로 바뀜. draft PR을 오래 열어두거나, PR을 열고 한참 뒤에 병합할수록 이 확률이 올라감
- **진단**: PR 상세 조회 시 `mergeable_state` 확인 — `clean`이면 문제 없음, `dirty`면 실제 충돌, `unstable`이면 충돌은 없고 체크(Vercel 등)만 진행 중. `dirty`면 상대 PR이 같은 파일의 같은 부분을 건드렸는지 `git show <머지커밋> --stat`으로 확인
- **수정**: `git fetch origin main && git rebase origin/main` 후 충돌 블록에서 **어느 한쪽만 선택하지 말고 두 수정의 의도를 각각 파악해서 합칠 것** (이번 사례: 상대 PR은 카루셀 생성 단계 대기시간 강화, 본 PR은 게시 단계 재시도 추가 — 서로 다른 단계를 고치고 있었으므로 둘 다 필요했음). `git push --force-with-lease`로 재푸시
- **예방**: 반복 실패 이슈(카드뉴스 SNS 등)를 고칠 때는 병합 직전에 `mergeable_state`를 한 번 더 확인. 오래된 미병합 세션 브랜치는 방치하지 말고 병합 또는 삭제로 정리(패턴 9와 연결 — "완료"라고 기록된 것도 어느 브랜치/PR 기준인지 항상 재확인)

### 패턴 14: "주간 리포트(AI이슈 등)가 그 날짜 파일 자체가 통째로 없다 — 로컬에도 원격에도"
- **원인**: 워크플로우는 정상 발동했고 데이터 수집도 성공했는데, LLM 분석 단계에서 재시도(보통 3회)가 전부 실패해 `RuntimeError`로 조기 종료된 경우. `run_ai_issue.py`/`analyzer.py`는 "잘린/불완전 보고서 저장 방지"를 위해 분석 실패 시 git commit 자체를 안 하므로 로컬 `reports/` 파일도 원격 커밋도 둘 다 존재하지 않게 됨(패턴 6·11과 달리 커밋 이전 단계에서 끊기는 케이스)
- **진단**: GitHub Actions 로그(Actions 탭 → 해당 워크플로우 → 날짜 근처 run)에서 "TOP 10 JSON 파싱 실패" 등 LLM 분석 오류 메시지 확인. Claude는 `gh` CLI·API 토큰이 기본적으로 없어 로그를 직접 못 읽으므로(WebFetch로 GitHub Actions 페이지를 시도해도 JS SPA라 날짜/상태를 신뢰성 있게 못 읽어옴), **사용자에게 Actions 로그를 직접 보고 붙여넣어 달라고 요청하는 게 가장 빠름**
- **세션 26차 사례**: `core/ai_issue/analyzer.py`가 기사를 `articles[:40]`로 상한 처리 + `GEMINI_MINI_THRESHOLD=40` 조합 때문에, 이 핵심 분석 프롬프트가 **매주 예외 없이 mini(`gemini-3.1-flash-lite`) 모델로만** 실행되고 있었음(제한 개수와 임계값이 우연히 같은 게 함정). 게다가 기존 모델 폴백 로직(`core/news/analyzer.py`)은 `model_name == "gemini-3.5-flash"`(=full)일 때만 동작해 mini 모델 실패 시엔 폴백 없이 동일 모델로 3회 재시도만 반복 — 하나가 실패하면 셋 다 같은 이유로 실패할 확률이 높은 구조였음
- **수정**: `BaseAnalyzer._pick_model()`/각 `*Analyzer._call()`에 `force_full: bool = False` 추가, `ai_issue/analyzer.py`의 재시도 루프에서 2회차부터 `force_full=True`로 승격. 정상 시(1회차 성공) 비용 변화 없음
- **백필 시 주의**: 로컬에서 `python scripts/run_ai_issue.py --date YYYY-MM-DD`로 재생성 가능하나, (1) `build_site.py --from`은 실제 대상 날짜로 좁게 지정할 것 — 과거로 넓게 잡으면 무관한 `publish/news/*.html`까지 재빌드됨, (2) 로컬 `.env`의 `SITE_BASE_URL`이 프로덕션과 다르면 구독 링크가 절대/상대경로로 어긋날 수 있으니 커밋 전 `git diff`로 의도치 않은 파일 확인, (3) `reports.json`은 죽은 코드(패턴 9 관련 세션 19차 기록)이므로 재빌드돼도 커밋 대상에서 제외

### 패턴 15: "같은 주식 리포트(주간/일일)가 이틀 이상 연속으로 온다"
- **원인(세션 27차 이전)**: `stock_send.yml`이 매일 실행되며 "최근 N일 내 최신 리포트"를 보냈는지 확인 없이 선택 → 새 리포트가 없는 날(월요일·휴장일) 직전 리포트 재발송
- **현재 구조**: `scripts/select_stock_send_target.py`가 요일 규칙(일=주간, 화~토=일일) + "리포트 최초 커밋 시각 < 직전 정기 실행 시작 시각이면 이미 발송" 규칙으로 판단
- **진단**: `stock_send` 실행 로그의 `직전 정기 실행: …`과 `✅ 발송 대상` / `⏭ 발송 안 함: …` 줄 확인 (`gh run view <id> --log | grep -v echo | grep "발송"`). `직전 정기 실행: (알 수 없음)`이면 Actions API 조회 실패 → 보수 규칙(어제 날짜만)으로 동작 중 — `permissions: actions` 확인
- **주의**: 로그 grep 시 스크립트 원문(`echo "..."`)도 로그에 찍히므로 `grep -v echo`로 걸러야 실제 출력만 보임 (세션 27차에서 오판했던 함정)
- **재발송이 필요할 때**: Actions → Stock Briefing Send → Run workflow → `date` 입력 (수동 지정은 요일·중복 규칙 미적용)

---

## 환경변수 (GitHub Secrets)

| Secret | 용도 | 상태 |
|--------|------|------|
| `GEMINI_API_KEY` | LLM (기본) | ✅ |
| `GMAIL_USER` / `GMAIL_APP_PASSWORD` | 이메일 발송 | ✅ |
| `RECIPIENT_EMAILS` | Supabase 장애 시 비상 폴백 | ✅ |
| `SITE_BASE_URL` | https://ms-dailynews.vercel.app | ✅ |
| `UNSUBSCRIBE_SECRET` | 레거시 HMAC 구독취소 링크 호환 | ✅ |
| `SUPABASE_SERVICE_KEY` | Supabase 구독 시스템 (service_role) | ✅ |
| `TELEGRAM_BOT_TOKEN` | @chamgil_news_bot 토큰 | ✅ |
| `TELEGRAM_CHAT_ID` | 뉴스·AI이슈 채널 ID | ✅ |
| `TELEGRAM_CHAT_ID_STOCK` | @msstockbrief 채널 ID | ✅ |
| `NOTION_API_KEY` | Notion 동기화 | ✅ |
| `NOTION_DATABASE_ID_NEWS` | Notion 뉴스 DB | ✅ |
| `NOTION_DATABASE_ID_STOCK` | Notion 주식 DB | ✅ |
| `NOTION_DATABASE_ID_AI_ISSUE` | Notion AI이슈 DB | ✅ |
| `NAVER_CLIENT_ID` / `NAVER_CLIENT_SECRET` | 주식 국내뉴스 수집 | ✅ |
| `OBSI_PUSH_TOKEN` | obsi 노트 push (fine-grained, obsi Contents R/W) — `ai_issue_obsi.yml` | ✅ 2026-12-31 갱신 완료 (새 만료일 미기입) |
| `INSTAGRAM_ACCESS_TOKEN` | Meta Graph API (60일 만료 주의) | ✅ |
| `INSTAGRAM_BUSINESS_ACCOUNT_ID` | Instagram Business ID | ✅ |
| `FACEBOOK_PAGE_ID` | Facebook Page ID (Ainews) | ✅ |
| `META_PAGE_ACCESS_TOKEN` | Facebook Page Access Token | ✅ |
| `THREADS_USER_ID` | Threads 사용자 ID | ✅ |
| `THREADS_ACCESS_TOKEN` | Threads API 토큰 | ✅ |
| `TWITTER_API_KEY` / `TWITTER_API_SECRET` | Twitter Developer App | ❌ 미발급 |
| `TWITTER_ACCESS_TOKEN` / `TWITTER_ACCESS_TOKEN_SECRET` | Twitter OAuth 1.0a | ❌ 미설정 |

**삭제된 Secret (2026-09-30, 기록용)** — 코드 사용처 없음 확인 후 삭제
- `GH_CONTENTS_TOKEN`: 2026-05-01 구 구독취소 방식(Vercel `api/unsubscribe.py`가 dailynews `storage/unsubscribed.txt`에 Contents API로 기록) 전용 → 06-10 Supabase 전환으로 미사용. 값은 fine-grained PAT `content_write`(dailynews 전용, 사용자가 삭제). Vercel 환경변수에도 남아 있을 수 있음(MCP 조회 권한 없어 미확인 — 대시보드에서 확인 후 삭제)
- `RECIPIENT_EMAIL`(단수, `RECIPIENT_EMAILS`로 대체) / `RESEND_API_KEY`(Gmail SMTP 전환, 재도입 시 `core/shared/mailer_resend.py` 주석 참고)

**GitHub 토큰 대응표** (Settings → Developer settings · 전체 저장소 정리: `C:\ai\docs\github_secrets_guide.md`)
- fine-grained `OBSI_PUSH_TOKEN` → dailynews Secret `OBSI_PUSH_TOKEN` (obsi 전용, 2026-12-31 갱신 완료 — 새 만료일 확인 후 기입)
- classic `REPO_SYNC_TOKEN` → **obsi** Secret `MY_GITHUB_TOKEN` (**2026-12-31 `obsi/.github/workflows/publish.yml` 실물 확인**, 2026-12-31 갱신 완료 — 새 만료일 확인 후 기입). 넓은 classic 권한이면 다음 만료 시 mywiki 전용 fine-grained로 교체 권장

---

## 자주 쓰는 명령

```bash
# 현재 브랜치 상태 확인
git status && git log --oneline -5

# main 최신화 후 새 작업 브랜치 생성
git checkout main && git pull && git checkout -b claude/작업명

# 작업 완료 후 push
git add -p && git commit -m "feat: ..." && git push -u origin HEAD

# 카드뉴스 수동 빌드 테스트
python scripts/build_cardnews.py --type news
python scripts/generate_cardnews_images.py --type news
python scripts/post_cardnews.py --type news --platform telegram
```
