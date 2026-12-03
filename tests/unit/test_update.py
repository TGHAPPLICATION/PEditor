"""ADR-0036：檢查更新（不實際連網；以假的回應測試）。"""

import io
import json
import urllib.error

import pytest

from lumicat import update
from lumicat.core import settings as user_settings

GOOD = {"tag_name": "v0.2.0", "html_url": "https://github.com/TGHAPPLICATION/LUMICAT/releases/tag/v0.2.0",
        "body": "修正\r\n- 一\x07二", "draft": False, "prerelease": False}  # fmt: skip


class FakeResponse(io.BytesIO):
    status = 200


def opener_returning(data: bytes, status: int = 200):
    def opener(request):
        assert request.full_url == update.LATEST_URL
        assert request.get_header("User-agent").startswith("LUMICAT/")
        response = FakeResponse(data)
        response.status = status
        return response

    return opener


def test_parse_version():
    assert update.parse_version("v1.2.3") == (1, 2, 3)
    assert update.parse_version("0.0.1") == (0, 0, 1)
    for bad in ("v1.2", "1.2.3-beta", "v1.2.3.4", "", None, "v99999.0.0"):
        assert update.parse_version(bad) is None


def test_parse_release_cleans_and_validates():
    release = update.parse_release(GOOD)
    assert release.version == (0, 2, 0) and release.tag == "v0.2.0"
    assert release.notes == "修正\n- 一二"  # 換行統一、控制字元移除
    for change in ({"html_url": "https://evil.example/TGHAPPLICATION/x"},
                   {"html_url": "http://github.com/TGHAPPLICATION/x"},
                   {"html_url": "https://github.com/TGHAPPLICATION/x\"onclick"},
                   {"tag_name": "latest"}, {"draft": True}, {"prerelease": True},
                   {"body": 3}):  # fmt: skip
        with pytest.raises(update.UpdateError):
            update.parse_release({**GOOD, **change})
    with pytest.raises(update.UpdateError):
        update.parse_release(["not", "a", "dict"])
    long = update.parse_release({**GOOD, "body": "字" * 10_000})
    assert len(long.notes) < update.MAX_NOTES + 40 and long.notes.endswith("下載頁查看）")


def test_is_newer_and_skip():
    release = update.parse_release(GOOD)
    assert update.is_newer(release, current="0.0.1")
    assert not update.is_newer(release, current="0.2.0")
    assert not update.is_newer(release, current="1.0.0")
    assert not update.is_newer(release, current="0.0.1", skipped="v0.2.0")
    assert update.is_newer(release, current="0.0.1", skipped="v0.1.9")


def test_fetch_latest_with_fake_responses():
    assert update.fetch_latest(opener_returning(json.dumps(GOOD).encode())).tag == "v0.2.0"
    with pytest.raises(update.UpdateError, match="過大"):
        update.fetch_latest(opener_returning(b" " * (update.MAX_BYTES + 10)))
    with pytest.raises(update.UpdateError, match="格式"):
        update.fetch_latest(opener_returning(b"<html>"))
    with pytest.raises(update.UpdateError):
        update.fetch_latest(opener_returning(b"{}", status=500))

    def offline(_request):
        raise urllib.error.URLError("no route")

    with pytest.raises(update.UpdateError, match="無法連線"):
        update.fetch_latest(offline)

    def missing(request):
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)

    with pytest.raises(update.UpdateError, match="沒有可下載"):
        update.fetch_latest(missing)

    for code in (403, 429):  # P15-01：未登入查詢次數用完

        def limited(request, code=code):
            raise urllib.error.HTTPError(request.full_url, code, "Limited", {}, None)

        with pytest.raises(update.UpdateError, match="限制查詢次數"):
            update.fetch_latest(limited)


def test_redirects_are_not_followed():
    handler = update._NoRedirect()
    assert handler.redirect_request(None, None, 301, "Moved", {}, "https://evil.example/") is None


def test_settings_roundtrip_and_defaults(tmp_path):
    path = tmp_path / "LUMICAT" / "settings.json"
    assert user_settings.load(path) == user_settings.Settings(True, None)
    assert user_settings.save(path, user_settings.Settings(False, "v0.2.0"))
    assert user_settings.load(path) == user_settings.Settings(False, "v0.2.0")
    path.write_text("{broken", encoding="utf-8")
    assert user_settings.load(path).auto_update_check is True
    path.write_text(json.dumps({"auto_update_check": "no", "skipped_version": 5}), encoding="utf-8")
    assert user_settings.load(path) == user_settings.Settings()
    assert not list(path.parent.glob("*.tmp"))
