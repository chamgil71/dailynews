# core/collector.py
"""
뉴스 수집 모듈
- 카테고리별 RSS 수집 (한국어 / 영어 분리)
- URL 기준 중복 제거 (세션 내 + 전일 캐시)
- 피드별 장애 격리 — 한 피드 실패해도 나머지 계속
- RSS_TIMEOUT_SECONDS 타임아웃 적용
- 감시 키워드 포함 기사를 별도 버킷으로 분리 (AI 분석 제외)
"""

import json
import logging
import os
import socket
import time
import re
from datetime import datetime, timedelta

import feedparser

from config.rss_sources import RSS_FEEDS
from config.keywords import WATCH_KEYWORDS
from config.settings import (
    CACHE_ENABLED, CACHE_FILE, CACHE_TTL_HOURS, PUBLISH_DIR,
    MAX_ENTRIES_PER_FEED, MAX_TITLES_TO_ANALYZE,
    RSS_TIMEOUT_SECONDS,
)

logger = logging.getLogger(__name__)


def _matches_keywords(item: dict) -> bool:
    """제목 + 요약에 감시 키워드가 하나라도 포함되면 True."""
    if not WATCH_KEYWORDS:
        return False
    text = (item.get("title", "") + " " + item.get("summary", "")).lower()
    return any(kw.lower() in text for kw in WATCH_KEYWORDS)

# ── 헬퍼 ──────────────────────────────────────────────────────────────────────

def _clean_summary(raw: str) -> str:
    """RSS summary에서 HTML 태그 제거 후 150자 제한."""
    text = re.sub(r"<[^>]+>", "", raw).strip()
    return text[:150] + "..." if len(text) > 150 else text

# ── 캐시 ──────────────────────────────────────────────────────────────────────

def _load_cache() -> set:
    """전일 URL 캐시와 최근 발행 목록에서 이미 다룬 기사 URL을 모은다."""
    urls = set()
    
    # 1. 기존 .cache/last_urls.json 로컬 캐시 로드
    if CACHE_ENABLED and os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            cutoff = datetime.utcnow() - timedelta(hours=CACHE_TTL_HOURS)
            urls.update({url for url, ts in data.items()
                         if datetime.fromisoformat(ts) > cutoff})
        except Exception as e:
            logger.warning(f"[캐시 로드 실패] {e}")

    # 2. 지난 며칠 동안 발행한 뉴스 목록(publish/news/YYYY-MM-DD.json)의 URL
    # GitHub Actions는 매번 새 가상 머신이라 위 .cache 파일이 남지 않는다.
    # 그래서 git에 커밋되어 남는 날짜별 발행 목록에서 이미 보낸 기사 링크를 읽어 다시 고르지 않게 한다.
    # (예전에는 publish/reports-data.json을 읽었지만 그 파일은 만들어지지 않아 0건이었고,
    #  그 결과 매일 목록의 약 3분의 1이 전날 이미 보낸 기사였다.)
    urls.update(_load_recent_published_urls())
    return urls


RECENT_PUBLISHED_DAYS = 7


def _load_recent_published_urls(days: int = RECENT_PUBLISHED_DAYS, today: str | None = None) -> set:
    """오늘(KST) 이전 최근 `days`개 날짜의 publish/news/YYYY-MM-DD.json에서 기사 링크를 모은다.

    오늘 날짜 파일은 제외한다 — 같은 날 다시 실행할 때 오늘 목록 전체가 걸러지지 않도록.
    """
    from core.shared.report_date import kst_today

    today = today or kst_today()
    news_dir = os.path.join(PUBLISH_DIR, "news")
    urls: set = set()
    if not os.path.isdir(news_dir):
        return urls
    dated = sorted(
        f for f in os.listdir(news_dir)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", f) and f[:10] < today
    )[-days:]
    for name in dated:
        try:
            with open(os.path.join(news_dir, name), "r", encoding="utf-8") as f:
                data = json.load(f)
            for item in data.get("news_en", []) + data.get("news_ko", []):
                if item.get("link"):
                    urls.add(item["link"].strip())
        except Exception as e:
            logger.warning(f"[발행 이력 로드 실패] {name}: {e}")
    logger.info(f"[발행 이력] 최근 {len(dated)}일 목록에서 이미 보낸 기사 URL {len(urls)}개 로드")
    return urls


def _save_cache(new_urls: set):
    """신규 URL을 캐시에 추가 저장"""
    if not CACHE_ENABLED:
        return
    try:
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        existing = {}
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                existing = json.load(f)
        now = datetime.utcnow().isoformat()
        existing.update({url: now for url in new_urls})
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"[캐시 저장 실패] {e}")


# ── 단일 피드 수집 ────────────────────────────────────────────────────────────

def _fetch_feed(url: str, category: str, lang: str, label: str,
                seen_urls: set, lock = None) -> list:
    """단일 RSS 피드 파싱. 실패 시 빈 리스트 반환 (장애 격리)."""
    results = []
    old_timeout = socket.getdefaulttimeout()
    try:
        socket.setdefaulttimeout(RSS_TIMEOUT_SECONDS)
        feed = feedparser.parse(url)
        socket.setdefaulttimeout(old_timeout)

        if feed.bozo and not feed.entries:
            logger.warning(f"[RSS 오류] {url} — {feed.bozo_exception}")
            return results

        count = 0
        for entry in feed.entries:
            if count >= MAX_ENTRIES_PER_FEED:
                break
            link  = getattr(entry, "link",  "").strip()
            title = getattr(entry, "title", "").strip()
            if not link or not title:
                continue

            # seen_urls 경쟁 상태 보호 (락 동기화)
            if lock:
                with lock:
                    if link in seen_urls:
                        continue
                    seen_urls.add(link)
            else:
                if link in seen_urls:
                    continue
                seen_urls.add(link)

            results.append({
                "category":  category,
                "label":     label,
                "lang":      lang,
                "title":     title,
                "link":      link,
                "published": getattr(entry, "published", ""),
                "summary":   _clean_summary(getattr(entry, "summary", "")),
            })
            count += 1

        logger.info(f"[수집] {label} | {count}건 ← {url}")

    except Exception as e:
        socket.setdefaulttimeout(old_timeout)
        logger.error(f"[피드 실패] {url}: {e}")

    return results


# ── 전체 수집 ─────────────────────────────────────────────────────────────────

def collect_news() -> dict:
    """
    반환:
        {
          "en":    [기사...],   # 영어 전체
          "ko":    [기사...],   # 한국어 전체
          "all":   [기사...],   # 전체
          "trim":  [기사...],   # AI 분석용 (토큰 제한 적용)
          "stats": {...}
        }
    """
    cached_urls = _load_cache()
    seen_urls   = set(cached_urls)
    all_news: list = []

    # 스레드 안전성 락 및 ThreadPoolExecutor 병렬 채집
    import threading
    from concurrent.futures import ThreadPoolExecutor, as_completed
    lock = threading.Lock()

    tasks = []
    for category, meta in RSS_FEEDS.items():
        lang, label = meta["lang"], meta["label"]
        for url in meta["feeds"]:
            tasks.append((url, category, lang, label))

    logger.info(f"[병렬 수집 개시] 총 {len(tasks)}개 피드 병렬 채집 가동 (최대 8개 스레드)")

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {
            executor.submit(_fetch_feed, url, category, lang, label, seen_urls, lock): url
            for url, category, lang, label in tasks
        }
        for future in as_completed(futures):
            try:
                items = future.result()
                all_news.extend(items)
            except Exception as e:
                logger.error(f"[병렬 태스크 오류] {e}")

    # 감시 키워드 분리 (분석 제외, 리포트 별도 섹션)
    keyword_news  = [n for n in all_news if _matches_keywords(n)]
    keyword_links = {n["link"] for n in keyword_news}

    en_news = [n for n in all_news if n["lang"] == "en" and n["link"] not in keyword_links]
    ko_news = [n for n in all_news if n["lang"] == "ko" and n["link"] not in keyword_links]

    # 토큰 예산: 영어 60% + 한국어 40%
    en_cap  = min(len(en_news), int(MAX_TITLES_TO_ANALYZE * 0.6))
    ko_cap  = min(len(ko_news), MAX_TITLES_TO_ANALYZE - en_cap)
    trimmed = en_news[:en_cap] + ko_news[:ko_cap]

    stats = {
        "total":           len(all_news),
        "en":              len(en_news),
        "ko":              len(ko_news),
        "keyword_matches": len(keyword_news),
        "sent_to_ai":      len(trimmed),
        "skipped_dup":     len(cached_urls),
    }
    logger.info(f"[수집 완료] 총 {stats['total']}건 "
                f"(EN:{stats['en']} KO:{stats['ko']}) "
                f"키워드:{stats['keyword_matches']}건 → AI {stats['sent_to_ai']}건")

    _save_cache({n["link"] for n in all_news} - cached_urls)

    return {"en": en_news, "ko": ko_news, "all": all_news,
            "keyword": keyword_news, "trim": trimmed, "stats": stats}
