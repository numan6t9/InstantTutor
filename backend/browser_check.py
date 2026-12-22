import os
import secrets
from pathlib import Path

from playwright.sync_api import sync_playwright

origin = os.getenv("ORIGIN", "http://localhost:3000")
out = Path(os.getenv("SCREEN_DIR", "/tmp"))
with sync_playwright() as w:
    browser = w.chromium.launch()
    page = browser.new_page(viewport={"width": 1366, "height": 900})
    page.set_default_timeout(18000)
    page.on("pageerror", lambda e: print("Browser error", e))
    page.on("response", lambda r: print(r.status, r.url) if r.status >= 400 else None)
    page.goto(origin + "/", wait_until="domcontentloaded")
    page.get_by_text("No matching tutors yet").or_(
        page.get_by_text("View profile")
    ).first.wait_for()
    page.locator('img[alt="Student taking an online lesson"]').evaluate(
        "(image) => image.decode()"
    )
    for width in [1366, 390]:
        page.set_viewport_size({"width": width, "height": 900})
        page.screenshot(path=out / f"home{width}.png")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_text("Physics", exact=True).first.click()
    page.get_by_text("No matching tutors yet").wait_for()
    page.goto(origin + "/#register")
    pw = secrets.token_urlsafe(15)
    email = secrets.token_hex(6) + "@example.org"

    def fill(**kw):
        for key, v in kw.items():
            page.locator(f'[name="{key}"]').fill(v)

    def submit():
        page.locator("form.fields button").last.click()

    fill(
        name="Browser Check",
        email=email,
        phone="017" + str(secrets.randbelow(10**8)).zfill(8),
        institution="Test College",
        password=pw,
        confirm=pw,
    )
    submit()
    page.get_by_text("Open local email").click()
    page.get_by_role("button", name="Verify email").click()
    page.get_by_text("Log in as Student", exact=True).first.wait_for()
    fill(email=email, password=pw)
    submit()
    page.get_by_role("heading", name="Active bookings").wait_for()
    page.reload(wait_until="domcontentloaded")
    page.get_by_role("heading", name="Active bookings").wait_for()
    page.on("dialog", lambda d: d.accept())
    page.get_by_text("Log out", exact=True).click()
    page.wait_for_url("**/#home")
    page.goto(origin + "/admin")
    page.get_by_role("heading", name="Log in as Admin").wait_for()
    print(
        "Desktop, mobile, search, registration, verification, login, persistence, logout and admin route passed"
    )
    browser.close()
