import re


class BotDetector:
    BOT_SIGNALS = [
        r"cf-browser-verification",
        r"challenge-platform",
        r"_cf_chl_opt",
        r"Checking your browser",
        r"Please wait while we verify",
        r"Access denied",
        r"Just a moment\.\.\.",
        r"Attention Required!.*Cloudflare",
        r"Pardon Our Interruption",
        r"Please verify you are a human",
        r"captcha",
        r"recaptcha",
        r"hcaptcha",
        r"turnstile",
        r"blocked by.*security",
        r"ray ID",
        r"datadome",
    ]

    HONEYPOT_SIGNALS = [
        r'style="display:\s*none".*<a\s+href',
        r'visibility:\s*hidden.*<a\s+href',
        r'position:\s*absolute;\s*left:\s*-\d+',
    ]

    def __init__(self):
        self._bot_patterns = [re.compile(p, re.IGNORECASE) for p in self.BOT_SIGNALS]
        self._honeypot_patterns = [re.compile(p, re.IGNORECASE | re.DOTALL) for p in self.HONEYPOT_SIGNALS]

    def is_blocked(self, html: str) -> bool:
        if not html:
            return True
        for pattern in self._bot_patterns:
            if pattern.search(html[:5000]):
                return True
        return False

    def has_captcha(self, html: str) -> bool:
        captcha_patterns = [r"g-recaptcha", r"h-captcha", r"cf-turnstile", r"captcha-container"]
        for p in captcha_patterns:
            if re.search(p, html[:10000], re.IGNORECASE):
                return True
        return False

    def has_honeypots(self, html: str) -> bool:
        for pattern in self._honeypot_patterns:
            if pattern.search(html):
                return True
        return False

    def detect_protection(self, html: str) -> dict:
        return {
            "is_blocked": self.is_blocked(html),
            "has_captcha": self.has_captcha(html),
            "has_honeypots": self.has_honeypots(html),
            "content_length": len(html) if html else 0,
        }
