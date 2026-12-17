"""collector: 최근 발행 목록의 기사를 다음 날 다시 고르지 않는지 테스트."""
import json

import core.news.collector as collector


def _write(news_dir, date, links):
    data = {"date": date, "news_en": [{"link": l, "title": l} for l in links], "news_ko": []}
    (news_dir / f"{date}.json").write_text(json.dumps(data), encoding="utf-8")


def test_loads_recent_days_but_not_today(tmp_path, monkeypatch):
    news_dir = tmp_path / "news"
    news_dir.mkdir()
    _write(news_dir, "2026-12-01", ["https://a/old"])
    _write(news_dir, "2026-12-15", ["https://a/1"])
    _write(news_dir, "2026-12-16", ["https://a/2 "])
    _write(news_dir, "2026-12-17", ["https://a/today"])
    (news_dir / "data.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(collector, "PUBLISH_DIR", str(tmp_path))

    urls = collector._load_recent_published_urls(days=2, today="2026-12-17")

    assert urls == {"https://a/1", "https://a/2"}


def test_fetch_feed_skips_already_sent(monkeypatch):
    class E:
        def __init__(self, link):
            self.link, self.title, self.summary, self.published = link, "t " + link, "", ""

    class F:
        bozo = False
        entries = [E("https://a/sent"), E("https://a/new")]

    monkeypatch.setattr(collector.feedparser, "parse", lambda url: F())
    out = collector._fetch_feed("u", "c", "en", "l", {"https://a/sent"})
    assert [x["link"] for x in out] == ["https://a/new"]
