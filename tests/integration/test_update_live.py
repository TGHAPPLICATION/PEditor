"""ADR-0036：實際連到 GitHub API 檢查更新（只在 CI 設 LUMICAT_LIVE_UPDATE=1 時執行）。
驗證 Windows／macOS 上以系統憑證庫（truststore）完成 HTTPS 驗證；
尚未發布正式版時 GitHub 回 404；CI 共用 IP 可能用完未登入查詢次數而回 403／429。
這兩種都是收到 GitHub 經 TLS 驗證後的 HTTP 回應，算連線與驗證成功；
連線或憑證失敗會是「無法連線到 GitHub」，測試仍失敗。"""

import os

import pytest

from lumicat import update

pytestmark = pytest.mark.skipif(os.environ.get("LUMICAT_LIVE_UPDATE") != "1",
                                reason="只在 CI 實際連網")  # fmt: skip


def test_github_api_reachable_with_system_trust_store():
    try:
        release = update.fetch_latest()
    except update.UpdateError as exc:
        assert str(exc) in ("目前沒有可下載的正式版", update.RATE_LIMITED), str(exc)
        return
    assert release.url.startswith(update.RELEASE_PAGE_PREFIX)
