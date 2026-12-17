"""core/shared/notion.py 뉴스 동기화: 중복 건너뛰기·출처 채우기 테스트 (네트워크 없음)."""
import importlib
from unittest import mock

import pytest


@pytest.fixture
def notion(monkeypatch):
    monkeypatch.setenv("NOTION_API_KEY", "test-key")
    monkeypatch.setenv("NOTION_DATABASE_ID_NEWS", "db-news")
    import core.shared.notion as mod
    return importlib.reload(mod)


SCHEMA = {
    "제목": {"type": "title"},
    "원문링크": {"type": "url"},
    "카테고리": {"type": "select"},
    "날짜": {"type": "date"},
    "언어": {"type": "select"},
    "출처": {"type": "select"},
}


class _Res:
    def __init__(self, status, data=None):
        self.status_code = status
        self._data = data or {}
        self.headers = {}
        self.text = ""

    def json(self):
        return self._data


def test_guess_source(notion):
    g = notion.guess_source
    assert g("삼성, AI 칩 공개 - 조선비즈", "https://news.google.com/rss/articles/abc") == "조선비즈"
    assert g("Some title", "https://www.etnews.com/2026121700001") == "전자신문"
    assert g("x", "https://stock.mk.co.kr/news/1") == "매일경제 마켓"
    assert g("x", "https://www.mk.co.kr/news/1") == "매일경제"
    assert g("x", "https://www.example.org/a") == "example.org"
    assert g("x", "9일") == ""
    assert "," not in g("A - Foo, Inc.", "https://news.google.com/x")


def test_skips_existing_and_duplicate_links(notion):
    items = [
        {"label": "국내 IT·기술", "title": "기존 기사", "link": "https://www.etnews.com/1"},
        {"label": "국내 IT·기술", "title": "새 기사 - 조선비즈", "link": "https://news.google.com/rss/articles/new"},
        {"label": "국내 IT·기술", "title": "새 기사 - 조선비즈", "link": "https://news.google.com/rss/articles/new"},
        {"label": "국내 IT·기술", "title": "깨진 링크", "link": "0"},
    ]
    existing = {"results": [{"properties": {"원문링크": {"type": "url", "url": "https://www.etnews.com/1"}}}],
                "has_more": False}
    created = []

    def fake_post(url, headers=None, json=None, timeout=None):
        if url.endswith("/query"):
            return _Res(200, existing)
        created.append(json)
        return _Res(200)

    with mock.patch.object(notion, "get_database_schema", return_value=SCHEMA), \
         mock.patch.object(notion.requests, "post", side_effect=fake_post):
        n = notion.sync_news_to_notion(items, "2026-12-17")

    assert n == 1
    assert len(created) == 1
    props = created[0]["properties"]
    assert props["원문링크"] == {"url": "https://news.google.com/rss/articles/new"}
    assert props["출처"] == {"select": {"name": "조선비즈"}}


def test_stops_when_existing_check_fails(notion):
    items = [{"label": "x", "title": "t", "link": "https://www.etnews.com/2"}]
    created = []

    def fake_post(url, headers=None, json=None, timeout=None):
        if url.endswith("/query"):
            return _Res(500)
        created.append(json)
        return _Res(200)

    with mock.patch.object(notion, "get_database_schema", return_value=SCHEMA), \
         mock.patch.object(notion.requests, "post", side_effect=fake_post):
        assert notion.sync_news_to_notion(items, "2026-12-17") == 0
    assert created == []
