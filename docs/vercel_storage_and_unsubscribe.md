# Vercel 함수 저장공간 정리와 이메일 구독 취소 방법

작성일: 2026-12-19

## 1. 결론

Vercel 무료 플랜의 함수 저장공간 10GB를 채운 것은 dailynews의 이메일 구독 함수 4개였다. 이 함수들을 모두 없애서, 앞으로 dailynews 배포는 함수 저장공간을 쓰지 않는다. 사이트의 뉴스·주식·AI 이슈 페이지와 매일 자동 발행, 이메일·텔레그램 발송은 그대로 동작한다.

이메일 구독 신청은 더 받지 않는다. 메일을 그만 받으려는 사람은 메일에 회신하고, 운영자가 아래 4장의 방법으로 직접 명단에서 뺀다.

## 2. 원인

구독 함수 4개(subscribe, confirm, unsubscribe, manage)는 각자 저장소 파일을 통째로 함께 싣고 배포되었다. 함수 코드는 `api/` 폴더와 `requests` 라이브러리만 쓰는데, `publish/`의 뉴스 HTML(약 40MB), 검색 색인(약 9MB), 주식 페이지(약 6MB) 등 약 61MB가 함수마다 들어갔다. 그래서 배포 한 번에 함수 저장공간이 약 245MB씩 쌓였고, 하루 평균 3.5번 배포되면서 한도를 넘었다.

> 참고 : 빌드 로그에서 함수마다 저장소 루트 파일(`.antigravitycli/…`)을 번들 크기 계산에 넣으려다 경고가 났다. 루트 파일이 함수에 실렸다는 근거다. `excludeFiles`로 사이트 파일을 뺀 미리보기 배포에서는 이 경고가 사라졌다.

> 참고 : NIRIS 프로젝트의 PDF용 Chromium은 사내 서버에서만 쓰고 Vercel 함수에는 들어가지 않으므로 원인이 아니었다. NIRIS 함수는 1개, 약 30MB대(대부분 규정 데이터 27.8MB)이고 배포가 드물다.

> [!tip] 함수 저장공간과 배포 저장공간
> Vercel은 배포할 때마다 결과물을 한 벌씩 저장한다. 화면에 보이는 HTML·이미지 같은 정적 파일은 배포 저장공간(Deployment Storage)에, 서버에서 실행되는 함수 묶음은 함수 저장공간(Functions Storage)에 쌓인다. 무료 플랜은 각각 10GB까지 쓸 수 있고, 넘으면 새 배포가 막힐 수 있으며 보호되지 않는 옛 배포가 바로 지워진다.

> [!tip] 저장공간 계산 방식(GB-month)
> Vercel은 프로젝트마다 하루 중 가장 많이 저장된 양을 기록하고, 이를 결제 기간 동안 더한다. 1GB를 30일 동안 두면 1 GB-month다. 그래서 배포를 지워도 이미 지나간 날의 기록은 줄지 않고, 늘어나는 속도만 줄어든다. 함수 75% 경고가 2026-11-22과 2026-12-06에 따로 온 것으로 보아, 결제 주기마다 다시 0부터 쌓이는 것으로 보인다.

## 3. 바뀐 내용

| 구분 | 바뀐 내용 |
|---|---|
| 구독 함수 | `api/` 폴더(함수 4개와 공통 모듈) 삭제, `vercel.json`의 `@vercel/python` 빌드와 `/api/*` 라우트 삭제 |
| 옛 링크 | `/subscribe`와 옛 메일의 `/api/subscribe·confirm·unsubscribe·manage` 링크는 안내 페이지(`publish/subscribe.html`)로 연결 |
| 사이트 | 상단 구독 버튼, 구독 카드, 사이트 소개의 구독 링크 제거(`SUBSCRIBE_URL` 기본값을 빈 값으로) |
| 이메일 | 뉴스·주식·주간 주식·AI 이슈 메일 하단의 "구독 취소" 링크를 "받지 않으려면 이 메일에 회신해 주세요" 문구로 교체 |

> 참고 : 이미 만들어진 옛 페이지(`publish/` 안의 날짜별 HTML 약 470개)에는 구독 버튼이 남아 있다. 이 버튼은 안내 페이지로 열리므로 깨진 링크가 되지 않는다. 새로 만들어지는 페이지부터는 버튼이 보이지 않는다.

> 참고 : 다시 구독 기능을 쓰려면 이 변경을 되돌리면 된다. 함수 코드는 git 이력에 남아 있다. 되살릴 때는 함수에 사이트 파일이 실리지 않도록 각 `@vercel/python` 빌드에 `"config": { "excludeFiles": "{publish/**,.github/**,.claude/**,.antigravitycli/**,*.md}" }`를 함께 넣는다.

## 4. 이메일 수신자를 직접 빼는 방법

메일 발송 대상은 Supabase의 `subscribers` 테이블에서 고른다(`core/shared/mailer.py`의 `_get_recipients`). `status`가 `active`이고, `channels` 안의 해당 채널 값이 `true`인 주소에만 보낸다. 채널은 `news`(뉴스), `stock`(일일·주간 주식), `ai_issue`(AI 이슈) 세 가지다.

### 4-1. 특정 메일만 끊기

1. Supabase 대시보드에서 dailynews가 쓰는 프로젝트를 연다.
2. Table Editor에서 `subscribers` 테이블을 연다.
3. 해당 주소 행의 `channels` 칸을 열어, 끊을 채널 값을 `false`로 바꾸고 저장한다. 예: 주식 메일만 끊기 → `{"news": true, "stock": false, "ai_issue": true}`

### 4-2. 모든 메일 끊기

1. 위와 같이 `subscribers` 테이블을 연다.
2. 해당 행의 `status`를 `unsubscribed`로 바꾸고 저장한다. 행을 지워도 결과는 같다.

> 참고 : `status`를 바꾸는 쪽이 기록이 남아 나중에 다시 켜기 쉽다. 다시 받게 하려면 `status`를 `active`로 되돌린다.

### 4-3. 새 수신자 추가

`subscribers` 테이블에 행을 하나 추가한다. `email`에 주소, `status`에 `active`, `channels`에 받을 채널(예: `{"news": true, "stock": true, "ai_issue": true}`)을 넣는다. 관리자 알림(발송 실패 경고 등)도 받게 하려면 `is_admin`을 `true`로 둔다.

### 4-4. 예외: 환경변수 명단으로 보내는 경우

Supabase 키가 없거나 Supabase 조회가 실패하면, 메일은 GitHub 저장소의 Secret `RECIPIENT_EMAILS`(쉼표로 구분한 주소 목록)로 대신 보낸다. 수동 재발송 워크플로우(`news_send.yml`)는 Supabase 키를 넘기지 않으므로 항상 이 목록을 쓴다. 여기서 빼려면 GitHub 저장소의 Settings → Secrets and variables → Actions에서 `RECIPIENT_EMAILS` 값을 고친다.

> 참고 : 2026-12-19 기준 `subscribers`의 활성 수신자는 3명이고, 모두 운영자 본인의 테스트 주소(앞부분 msshin, chamg, chamgil)다. 이 중 2개는 관리자(`is_admin`)로 표시되어 있다.

> 참고 : `subscription_tokens` 테이블은 구독 확인·관리 링크용이었으므로 이제 쓰지 않는다. 남겨 둬도 발송에는 영향이 없다. GitHub Secret `UNSUBSCRIBE_SECRET`도 메일 링크에 더는 쓰이지 않는다.
