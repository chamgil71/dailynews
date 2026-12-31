# worklog — dailynews

> AI 에이전트 세션 누적 작업 로그. 기존 이력을 삭제·덮어쓰지 않고 날짜·세션별로 **아래로 누적**합니다.
> 형식: 날짜 / 수행 성과 / 테스트·검증 결과 / 다음 계획.

---

## 2026-07-02 — 거버넌스 스캐폴드 이식
- `AGENTS.md`(SSOT 진입점) 및 `agent/` 거버넌스 엔진(orchestration·prompts·knowledge·profiles·templates) 이식.
- 적용 프로필: 레포 성격에 맞게 AGENTS.md에 선언.
- 다음 계획: 실제 개발 세션에서 프로필·오케스트레이션 규칙 적용 개시.

## 2026-07-02 — 세션 2: docs/spec.md 앵커 전개 + 실제 값 채움
- SPEC_TEMPLATE 기반 `docs/spec.md` 신규 생성, `AGENTS.md` Facts를 spec.md 1차 앵커로 연결.
- 코드 정밀 분석으로 요구사항·스키마 TODO를 **실제 값**으로 채움(파이프라인 단계·산출물·JSON 스키마·config/env).
- 남은 TODO: 성능/품질 목표치(baseline) — 사용자 결정 대기.
- 커밋·푸시 완료(origin main).

## 2026-09-29 — 세션 27: 카드뉴스 이미지 생성 중단 + SNS 텍스트 전용 발송 + 플랫폼별 실패 알림
- **원인 확인(gh 로그)**: 9/26~9/28 cardnews 실행 4회 모두 Instagram·Facebook·Telegram 성공, Threads만 토큰 만료(OAuth 190, 2026-08-10 만료). 한 플랫폼 실패로 스텝 전체 failure → 원인 없는 "파이프라인 실패" 알림 반복.
- **변경**:
  - `cardnews.yml`: job env `CARDNEWS_MODE: text` 스위치 신설 → 폰트/Playwright/카드 HTML·PNG 빌드/카드 커밋/CDN 대기 skip. 재개 시 `image`로 변경만 하면 됨. 알림 스텝에 플랫폼별 detail 전달(env 경유).
  - `scripts/post_cardnews.py`: `--mode text|image`, 핸들러별 텍스트 경로(Threads 텍스트, Facebook feed+link, Telegram 메시지, Twitter 무미디어), Instagram은 text 모드에서 skip. `run()` 분리, 기본 플랫폼은 config.
  - `core/shared/sns_source.py`(신규): 원본 발행 데이터 기반 캡션·최신 날짜. `build_cardnews.py` 중복 추출 로직 위임.
  - `core/shared/sns_report.py`(신규): 플랫폼별 결과 집계·사유 분류·GITHUB_OUTPUT 기록.
  - `scripts/notify_pipeline.py`: `--detail` 인자 + Markdown 이스케이프.
  - `config/cardnews_themes.json`: `sns.default_platforms` (text: threads,facebook / image: 기존 4개).
- **테스트·검증**: `pytest tests/test_sns_text_mode.py` 15 passed, `tests/test_stock_v6.py` 83건 통과, py_compile·YAML 파싱 OK, 3채널 캡션 dry-run(실발송 없음), 카드 data.json extra 필드 동일성 112/16/81건 불일치 0.
- **다음 계획**: Threads 토큰 재발급(전까지 매 실행 실패 알림), `post_cardnews.py` 658줄 → 플랫폼별 모듈 분리, 다음 자동 실행에서 Facebook 텍스트 게시·알림 형식 확인.

## 2026-09-29 — 세션 27(2): 주식 발송 중복 제거 + 주간 일요일 1회 + 카드뉴스 발송일 한정 + "(주간)" 표기
- **원인 확인(gh 로그)**: 주간 시황 일·월 2회 발송(9/13·14, 9/20·21, 9/27·28), 추석 연휴 9/23 리포트 3회 발송(9/24~26). `stock_send.yml` 매일 실행 + "3일 내 최신 리포트"를 보냈는지 확인 없이 선택. AI이슈는 일요일 1회로 정상.
- **변경**:
  - `scripts/select_stock_send_target.py`(신규): 일=주간/화~토=일일/월=없음, 기준일 이전만, 3일 초과 제외, 최초 커밋 시각 < 직전 정기 실행 시각이면 중복으로 건너뜀(기록 커밋 불필요). 직전 실행 미상 시 어제 날짜만.
  - `stock_send.yml`: cron `0 23 * * 1-6`(KST 화~일), actions:write, fetch-depth 0(blob:none), 발송한 경우에만 `cardnews.yml` workflow_dispatch 호출.
  - `cardnews.yml`: `Stock Briefing Send`·`Weekly Stock Build` workflow_run 트리거 제거.
  - "YYYY-MM-DD (주간)" 표기: `report_date.weekly_label()` → 주식 아카이브·주간 페이지 제목·이메일 제목·SNS 캡션, SPA `weeklyLabel()`(app.html·index.html).
  - 문서: `docs/weekly_routine_v1.md` 현행화, `docs/scripts_guide.md`, `CLAUDE.md`(흐름도·패턴 15).
- **테스트·검증**: `pytest tests/` 33 passed. 실제 9/13~9/29 이력 재현 — 일요일 주간 1회·월 없음·9/25·9/26 중복 차단. 표기 렌더링·SPA 스크립트 파싱·YAML 파싱 OK.
- **다음 계획**: 다음 stock_send 실행 로그로 직전 실행 조회·cardnews 호출 확인. 9/5 주간 리포트 누락 원인(루틴) 확인. 주간 루틴 실제 실행 시각(문서 09:00 vs 실제 15:20) 루틴 설정 확인.

## 2026-09-29 — 세션 27(3): 결정적 빌드 출력 (생성 시각 = 리포트 생성 시각)
- **문제**: 주식·AI이슈 전체 재생성 빌드가 페이지 하단 생성 시각에 빌드 시각을 넣어, 내용이 같아도 매 빌드 약 100개(주식)·20개(AI이슈) 파일이 바뀌어 커밋됨.
- **변경**: `report_date.report_generated_at()` 신설(MD 머리말 `생성일시:`/`생성:` 추출), 주식·AI이슈·뉴스 페이지/아카이브 ctx `now`와 AI이슈 data.json `updated` 적용.
- **테스트·검증**: `pytest tests/` 40 passed. 주식 99·AI이슈 18 페이지 2회 렌더 동일, 주식 커밋본 대비 차이는 생성줄·(주간) 표기뿐.
- **다음 계획**: 다음 빌드 1회 전체 커밋 후 파일 변경 수 감소 확인. MD 머리말(프론트매터) 형식 통일은 별도 작업으로 검토.

## 2026-09-29 — 세션 27(4): AI이슈 옵시디언/mywiki 연동 검토 (코드 변경 없음) + 세션 마감
- **확인**: obsi(`chamgil71/obsi`) main push → obsi `publish.yml`이 `publish: true` 노트를 mywiki에 동기화 → mywiki GitHub Pages 배포. 따라서 obsi `msshin/10-Projects/AI이슈/`에 노트만 넣으면 위키까지 자동.
- 기존 주간 노트 = 원본 MD + 프론트매터(본문 diff 0줄). 수동 등록은 07-26까지 → 08-02~09-27 9주 누락. 월간(05~07)은 Claude 재구성 보고서라 단순 합본 불가.
- **제안(결정 대기)**: ai_issue.yml에서 주간 노트 자동 push(기존 파일 덮어쓰기 금지, 실패 알림) + 9주 백필. 월간은 수동/자동 종합/초안 중 선택. 사용자 PAT(`OBSI_PUSH_TOKEN`) 등록 필요.
- **오늘 세션 전체 요약**: 카드뉴스 이미지 중단·SNS 텍스트 전환·플랫폼별 실패 알림(`2a18370c`) / 주식 발송 중복 제거·주간 일요일 1회·카드뉴스 발송일 한정·(주간) 표기(`9a6f57d6`) / 결정적 빌드 출력(`0d4e64ee`) / 머리말 통일 보류 TODO(`ba3dc52f`).
- **다음 계획**: 9/30 stock_send 로그 확인(직전 실행 조회·cardnews 호출), 10/4(일) 주간 1회·10/5(월) 미발송 확인, 옵시디언 연동 결정 후 구현, Threads 토큰 재발급.

## 2026-09-30 — 세션 28: 미완료 작업 점검 + AI이슈 옵시디언 자동 등록
- **점검(로그 확인)**: 9/30 stock_send — 직전 실행 조회 정상, 9/29 리포트 1회 발송, cardnews `workflow_dispatch` 호출 확인. text 모드 Facebook 성공·Threads 토큰 만료 알림 정상. 23:00 주식 빌드는 `reports/history/*`만 변경(결정적 빌드 확인). Facebook 토큰 유효 확인.
- **사용자 결정**: 조치 필요 항목(Threads 토큰·Vercel Supabase 키·AdSense 슬롯·Twitter/레거시 Secrets)은 기록만. 옵시디언 — 주간 자동 등록 + 누락분 백필, 월간 수동 유지, 토큰은 기존 PAT(`GH_CONTENTS_TOKEN`) 우선 사용.
- **변경**: `.github/workflows/ai_issue_obsi.yml`(AI이슈 성공 시 workflow_run + dispatch), `core/ai_issue/obsidian_export.py`, `scripts/export_obsidian_notes.py`(없는 노트만 생성·덮어쓰기 금지), `notify_pipeline.py --type obsidian`.
- **테스트·검증**: `PYTHONUTF8=1 pytest tests/` 44 passed(신규 4). 생성 노트가 수동 등록분(07-12·07-26)과 바이트 동일. 로컬 dry-run 대상 9건(08-02~09-27).
- **백필 결과**: dispatch 실행 → `GH_CONTENTS_TOKEN` obsi 접근 불가(Not Found)로 실패(모니터 알림). 로컬 obsi에서 9건 생성·push(`c1481d0`) → mywiki `90aafc2` 게시·Pages 배포 성공.
- **다음 계획**: 사용자가 `OBSI_PUSH_TOKEN` 발급·등록(절차 `.env.example`) 후 dispatch로 확인. 10/4 자동 연동 확인.

## 2026-09-30 — 세션 28(2~4): 백로그 처리
- **post_cardnews.py 분리**: 662→130줄, `scripts/sns/` 7개 모듈(전부 200줄 이하). 캡션 62건 기존과 동일, 테스트 48 passed.
- **Actions Node 24**: checkout@v7·setup-python@v7·upload-pages-artifact@v5·deploy-pages@v5. obsidian dispatch로 경고 0건 확인.
- **테마 버튼**: chip 그룹 분리는 기존 구현 확인. 서브페이지 테마 버튼 → `index.html#theme-{탭}` → SPA 탭 전환+패널 열기. 라이브에서 브라우저 확인.
- **브랜치 정리**: 원격 28개·로컬 2개 삭제. 8/26 주식 리포트가 세션 브랜치에만 있던 것 발견 → main 병합, 페이지 생성.
- **검증 목록 정리**: 21건 근거 확인 체크. 신규 발견 — `/api/unsubscribe`·`/api/manage` 500(FUNCTION_INVOCATION_FAILED).
- **다음 계획**: 구독취소 API 500 원인 조사(Vercel 런타임 로그), 10/4 주간·옵시디언 자동 연동 확인.

## 2026-09-30 — 세션 28(5): Vercel 구독 API 500 수정
- 원인: `.vercelignore`의 `requirements.txt`(슬래시 없음)가 `api/requirements.txt`까지 제외 → requests 미설치 → /api/* 전부 FUNCTION_INVOCATION_FAILED(7/25~).
- 수정: 루트 전용 항목 `/` 앵커(`218b9396`). 배포 후 unsubscribe·manage·confirm 400, subscribe 302 확인.

## 2026-09-30 — 세션 28(6): 레거시 토큰·Secret 정리
- `GH_CONTENTS_TOKEN`(5/1 구 구독취소 파일 기록용, 6/10 이후 미사용)·`RECIPIENT_EMAIL`·`RESEND_API_KEY` Secret 삭제. 코드(settings.py·.env.example·ai_issue_obsi.yml 폴백) 정리, env_spec.md·CLAUDE.md에 삭제 기록.
- Vercel 환경변수는 MCP 권한 부족으로 미확인 → 사용자 대시보드 확인 필요.

## 2026-09-30 — 세션 28(7): 리포트 머리말 파싱 통합
- 프론트매터 전환 검토 → 비용 대비 실익 작아 A안(형식 유지, 읽는 쪽 통합) 결정.
- `core/shared/report_meta.py` 신설, 흩어진 머리말 정규식 5곳 교체(검색 범위 머리말로 한정). 기존 대비 320개 결과 차이 0건.
- `tests/test_report_meta.py` — 과거 리포트 전체 회귀. 전체 372 passed.

## 2026-09-30 — 세션 28 마감
- **오늘 반영(main)**: 옵시디언 자동 등록+9주 백필(`160d623c`) / post_cardnews 모듈 분리+Actions Node 24(`05d34a30`) / 서브페이지 테마 버튼→SPA 패널(`3e281f2d`) / 브랜치 29개 정리+8/26 주식 리포트 복구(`9fc3c18c`) / Vercel 구독 API 500 수정(`218b9396`) / 레거시 Secret 정리(`e243ac8f`) / 머리말 파싱 통합(`0e183758`).
- **세션 종료 점검**: 스펙 변경 없음(docs/spec.md 미수정) · `PYTHONUTF8=1 pytest tests/` 372 passed · 오늘 변경 파일 자격증명 패턴 스캔 CLEAN · worklog/CLAUDE.md 갱신.
- **다음 세션**: 10/4(일) 주간 주식 1회·`(주간)` 제목·옵시디언 첫 자동 등록(push 권한) 확인, 10/5(월) stock_send 미실행 확인. 보류: Threads 토큰, AdSense·Twitter. 토큰 만료 12/29(OBSI_PUSH_TOKEN)·2027-01-01(REPO_SYNC_TOKEN→obsi MY_GITHUB_TOKEN).

## 2026-12-17 — Notion 뉴스 DB 중복 방지 + 출처 채우기
- **원인 확인**: `sync_news_to_notion()`이 매일 그날 목록(약 150건)을 확인 없이 모두 새 페이지로 넣음. RSS 피드가 지난 기사를 계속 내보내므로 같은 원문링크가 수백 번 쌓임(DB 2.9만 행 중 약 1만 행이 중복). `출처` 컬럼은 코드가 전혀 채우지 않았고, `publish/news/*.json`에도 매체명이 없음.
- **변경**(`core/shared/notion.py`):
  - 넣기 전에 DB를 원문링크로 조회(50개씩 `or` 필터)해 이미 있는 기사는 건너뜀. 같은 날 목록 안의 중복과 `http(s)`가 아닌 깨진 링크도 제외. 조회가 실패하면 중복을 막기 위해 그날 동기화를 중단.
  - `guess_source()` 신설: Google News는 제목 끝 " - 매체명", 그 밖에는 도메인 표로 매체명 추정 → `출처`(select/rich_text) 컬럼에 기록. 새 매체명은 Notion이 select 옵션을 자동 추가.
  - 4xx 응답은 재시도하지 않음(같은 요청 반복 방지), 5xx·429만 재시도.
- **테스트·검증**: `tests/test_notion_news_sync.py` 3건 추가(출처 추정, 중복·깨진 링크 제외, 조회 실패 시 중단) 통과. 전체 `pytest`는 이 환경에 `markdown2`가 없어 `test_stock_v6.py`를 빼고 521건 통과. 실제 Notion API 호출은 하지 않음.
- **수집 단계 중복(근본 원인)**: `collector._load_cache()`가 전날 기사를 거르려고 `publish/reports-data.json`을 읽었지만 그 파일은 만들어지지 않고(목록도 빠져 있음), `.cache/last_urls.json`은 Actions에서 남지 않아 **며칠 간 거르는 기능이 사실상 꺼져 있었음**. 2026-03-10~12-17 발행 목록 276일치 37,478건 중 12,114건(32%)이 이전에 이미 보낸 기사였고, 대부분 바로 전날 기사. AI 분석(하루 40건)과 웹·이메일·텔레그램 목록에 같은 기사가 반복됨.
  - `_load_recent_published_urls()` 신설: 오늘(KST) 이전 최근 7일의 `publish/news/YYYY-MM-DD.json` 링크를 읽어 이미 보낸 기사는 고르지 않음. 피드별 8건 상한은 거른 뒤에 적용되므로 그 자리를 새 기사가 채움.
  - `tests/test_collector_recent_urls.py` 2건 추가. 전체 `pytest` 523건 통과.
- **다음 계획**: 기존 노션 중복 행 정리(사용자 승인됨), `AI요약`·`발행일시` 채우기는 별도 검토.

## 2026-12-31 — GitHub PAT 갱신 반영 및 전 저장소 Secret 가이드 정리
- **확인 결과**: `gh secret list` 및 `chamgil71/obsi`의 `publish.yml` 실물 조회로 `MY_GITHUB_TOKEN`(`REPO_SYNC_TOKEN`) 사용처를 확정(기존 "추정" 해소).
- **갱신 확인**: `chamgil71/dailynews`의 `OBSI_PUSH_TOKEN`, `chamgil71/obsi`의 `MY_GITHUB_TOKEN` 모두 `2026-12-31` 갱신 반영됨.
- **문서 정리**: 전체 5개 저장소 Secret 가이드 `C:\ai\docs\github_secrets_guide.md` 신설(비밀값 미포함), `CLAUDE.md`·`docs/env_spec.md` 토큰 매핑·갱신 상태 반영.
- **남은 확인**: 갱신한 두 토큰의 새 만료일 기입, `dailynews` `AI Issue → Obsidian`·`obsi` `publish.yml` 실제 동작 및 토큰 `Last used` 확인, Meta 토큰 3종(`2026-06-12` 갱신) 만료 점검, `tips/api_key.txt` 평문 메모 및 `mywiki` 미사용 `MY_GITHUB_TOKEN` 정리 검토.
