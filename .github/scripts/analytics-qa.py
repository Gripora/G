"""Local-only browser QA; Google tag is mocked, no real tracking requests."""
import os
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8765"
MEASUREMENT = "G-2NQPK0PF58"
with sync_playwright() as p:
    launcher = {"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
    if os.environ.get("GRIPORA_LOCAL_CHROMIUM"):
        launcher["executable_path"] = os.environ["GRIPORA_LOCAL_CHROMIUM"]
    browser = p.chromium.launch(**launcher)
    for width in [360, 1440]:
        context = browser.new_context(viewport={"width":width,"height":800})
        page = context.new_page()
        requests, errors = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        def mock(route):
            requests.append(route.request.url)
            route.fulfill(status=200, content_type="application/javascript", body="/* local QA stub */")
        context.route("https://www.googletagmanager.com/**", mock)
        context.route("https://*.google-analytics.com/**", mock)
        page.goto(BASE + "/?utm_source=facebook&utm_medium=social&private=never-send", wait_until="domcontentloaded")
        panel = page.locator("#gripora-privacy-control")
        accept = panel.get_by_role("button", name="Accept analytics")
        reject = panel.get_by_role("button", name="Reject analytics")
        prefs = panel.get_by_role("button", name="Change privacy and analytics preferences")
        assert accept.is_visible() and reject.is_visible()
        bounds = accept.bounding_box()
        assert bounds["x"] >= 0 and bounds["x"]+bounds["width"] <= width
        assert not requests and page.evaluate("typeof window.gtag") == "undefined"
        reject.click()
        assert prefs.is_visible() and not requests
        page.reload(wait_until="domcontentloaded")
        assert prefs.is_visible() and not requests
        prefs.click()
        accept.click()
        page.wait_for_function("document.querySelector('script[src*=\"googletagmanager.com/gtag/js\"]') !== null")
        page.wait_for_timeout(150)
        assert any(MEASUREMENT in r for r in requests)
        commands = page.evaluate("window.dataLayer.map(a => Array.from(a))")
        config = next(c[2] for c in commands if c[0]=="config")
        assert "utm_source=facebook" in config["page_location"] and "never-send" not in config["page_location"]
        assert config["send_page_view"] is False and config["allow_google_signals"] is False
        assert sum(c[0]=="event" and c[1]=="page_view" for c in commands)==1
        # Prevent opening a mail client, but inspect the href after the tracking listener.
        page.evaluate("""() => {
          document.addEventListener('click', e => {
            const a=e.target.closest('a[href^="mailto:"]');
            if(a){e.preventDefault();window.clickedMail=a.getAttribute('href');}
          });
        }""")
        mail = page.locator('a[href^="mailto:"][href*="@griporagloves.com"]').first
        original = mail.get_attribute("href")
        mail.click()
        commands = page.evaluate("window.dataLayer.map(a => Array.from(a))")
        event = next(c for c in commands if c[0]=="event" and c[1]=="email_inquiry_click")
        ref = event[2]["inquiry_ref"]
        assert ref.startswith("GP-") and len(ref)==19 and ref in page.evaluate("window.clickedMail")
        assert "@" not in str(event[2])
        page.wait_for_timeout(1100)
        assert mail.get_attribute("href")==original
        prefs.click()
        reject.click()
        assert page.evaluate("window['ga-disable-"+MEASUREMENT+"']") is True
        mail.click()
        assert page.evaluate("window.clickedMail")==original
        assert sum(c[0]=="event" and c[1]=="email_inquiry_click" for c in page.evaluate("window.dataLayer.map(a=>Array.from(a))"))==1
        assert not errors, errors
        context.close()
    browser.close()
print("GRIPORA_ANALYTICS_QA_PASS: opt-in, refusal, persistence, mobile/desktop, sanitized campaign, email ref, withdrawal; Google mocked")
