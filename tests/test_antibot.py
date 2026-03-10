import pytest
from crawler.antibot.detector import BotDetector
from crawler.antibot.fingerprint import FingerprintManager, FINGERPRINTS
from crawler.antibot.proxy_manager import ProxyManager


class TestBotDetector:
    def setup_method(self):
        self.detector = BotDetector()

    def test_detects_cloudflare_challenge(self):
        html = '<html><head><title>Just a moment...</title></head><body>Checking your browser before accessing</body></html>'
        assert self.detector.is_blocked(html) is True

    def test_detects_cloudflare_turnstile(self):
        html = '<html><body><div class="cf-turnstile" data-sitekey="xxx"></div></body></html>'
        assert self.detector.is_blocked(html) is True

    def test_detects_datadome(self):
        html = '<html><body><script>datadome protection active</script></body></html>'
        assert self.detector.is_blocked(html) is True

    def test_detects_access_denied(self):
        html = '<html><body><h1>Access denied</h1><p>You do not have permission.</p></body></html>'
        assert self.detector.is_blocked(html) is True

    def test_detects_recaptcha(self):
        html = '<html><body>Please verify you are a human <div class="g-recaptcha"></div></body></html>'
        assert self.detector.is_blocked(html) is True

    def test_passes_normal_page(self):
        html = '<html><body><h1>Welcome to Our Site</h1>' + '<p>Content paragraph with enough text. </p>' * 30 + '</body></html>'
        assert self.detector.is_blocked(html) is False

    def test_empty_html_is_blocked(self):
        assert self.detector.is_blocked("") is True
        assert self.detector.is_blocked(None) is True

    def test_has_captcha_recaptcha(self):
        html = '<html><body><div class="g-recaptcha" data-sitekey="xxx"></div></body></html>'
        assert self.detector.has_captcha(html) is True

    def test_has_captcha_hcaptcha(self):
        html = '<html><body><div class="h-captcha" data-sitekey="xxx"></div></body></html>'
        assert self.detector.has_captcha(html) is True

    def test_no_captcha(self):
        html = '<html><body><h1>Normal page</h1></body></html>'
        assert self.detector.has_captcha(html) is False

    def test_detect_protection_returns_dict(self):
        html = '<html><body>Just a moment... Checking your browser</body></html>'
        result = self.detector.detect_protection(html)
        assert isinstance(result, dict)
        assert result["is_blocked"] is True
        assert "content_length" in result

    def test_has_honeypots(self):
        html = '<html><body><a href="/trap" style="display: none">trap</a></body></html>'
        assert self.detector.has_honeypots(html) is True

    def test_no_honeypots(self):
        html = '<html><body><a href="/real">Real link</a></body></html>'
        assert self.detector.has_honeypots(html) is False


class TestFingerprintManager:
    def test_has_profiles(self):
        manager = FingerprintManager()
        assert len(manager.profiles) >= 10

    def test_get_random_returns_valid_profile(self):
        manager = FingerprintManager()
        profile = manager.get_random()
        assert "viewport" in profile
        assert "user_agent" in profile
        assert "locale" in profile
        assert "timezone" in profile
        assert "platform" in profile
        assert "webgl_vendor" in profile
        assert "webgl_renderer" in profile

    def test_viewport_dimensions_valid(self):
        for fp in FINGERPRINTS:
            assert fp["viewport"]["width"] > 0
            assert fp["viewport"]["height"] > 0
            assert fp["viewport"]["width"] >= fp["viewport"]["height"]

    def test_all_profiles_have_required_fields(self):
        required = ["viewport", "user_agent", "locale", "timezone", "platform", "webgl_vendor", "webgl_renderer"]
        for fp in FINGERPRINTS:
            for field in required:
                assert field in fp, f"Missing {field} in fingerprint"

    def test_randomness(self):
        manager = FingerprintManager()
        profiles = [manager.get_random() for _ in range(20)]
        unique = set(p["user_agent"] for p in profiles)
        assert len(unique) > 1  # Should get at least 2 different profiles


class TestProxyManager:
    def test_empty_proxy_list(self):
        manager = ProxyManager(proxy_urls=None)
        assert manager.get_next() is None
        assert manager.total_count == 0
        assert manager.healthy_count == 0

    def test_single_proxy(self):
        manager = ProxyManager(proxy_urls="http://proxy1.example.com:8080")
        result = manager.get_next()
        assert result is not None
        assert result["server"] == "http://proxy1.example.com:8080"

    def test_multiple_proxies(self):
        manager = ProxyManager(proxy_urls="http://p1:8080,http://p2:8080,http://p3:8080")
        assert manager.total_count == 3
        assert manager.healthy_count == 3

    def test_proxy_with_auth(self):
        manager = ProxyManager(proxy_urls="http://user:pass@proxy.example.com:8080")
        proxy = manager.proxies[0]
        assert proxy.username == "user"
        assert proxy.password == "pass"

    def test_report_success(self):
        manager = ProxyManager(proxy_urls="http://p1:8080")
        manager.report_success("http://p1:8080")
        assert manager.proxies[0].success_count == 1

    def test_report_failure(self):
        manager = ProxyManager(proxy_urls="http://p1:8080")
        manager.report_failure("http://p1:8080")
        assert manager.proxies[0].fail_count == 1

    def test_unhealthy_after_many_failures(self):
        manager = ProxyManager(proxy_urls="http://p1:8080")
        for _ in range(10):
            manager.report_failure("http://p1:8080")
        assert manager.proxies[0].is_healthy is False

    def test_resets_when_all_unhealthy(self):
        manager = ProxyManager(proxy_urls="http://p1:8080")
        manager.proxies[0].is_healthy = False
        result = manager.get_next()
        assert result is not None  # Should reset and return

    def test_get_stats(self):
        manager = ProxyManager(proxy_urls="http://p1:8080,http://p2:8080")
        stats = manager.get_stats()
        assert stats["total"] == 2
        assert stats["healthy"] == 2
        assert len(stats["proxies"]) == 2

    def test_success_rate(self):
        manager = ProxyManager(proxy_urls="http://p1:8080")
        proxy = manager.proxies[0]
        assert proxy.success_rate == 1.0  # No requests yet
        proxy.success_count = 7
        proxy.fail_count = 3
        assert proxy.success_rate == 0.7
