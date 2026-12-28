import os
from playwright.sync_api import sync_playwright

if os.environ.get("ALLOW_TEST_WRITES") != "yes":
    raise SystemExit("Set ALLOW_TEST_WRITES=yes only against the local demo")
with sync_playwright() as p:
    b = p.chromium.launch()

    def login(name, width):
        page = b.new_page(viewport=dict(width=width, height=900))
        page.set_default_timeout(18000)
        page.on("pageerror", lambda err: print("page error", err))
        page.goto("http://localhost:5173/")
        page.locator("[name=email]").fill(name + "@campus.edu")
        page.locator("[name=password]").fill("CampusDemo!26")
        page.get_by_text("Sign in", exact=True).click()
        page.wait_for_selector(".hero")
        page.wait_for_timeout(400)
        print(
            name,
            page.locator(".live").text_content(),
            page.evaluate("document.body.scrollWidth"),
        )
        return page

    a = login("s1", 1280)
    v = login("s2", 390)
    for page in (a, v):
        page.locator(".hero a").click()
        page.locator(".block").first.click()
        page.locator(".room").first.wait_for()
    a.locator(".room").first.click()
    a.locator(".seat").first.click()
    a.get_by_text("Confirm reservation").click()
    a.locator(".timer").wait_for()
    v.locator(".room").first.get_by_text("2 of 3 free").wait_for()
    print("PASS live update")
    w = login("warden", 1280)
    w.get_by_text("Pending Verification", exact=True).first.click()
    w.on("dialog", lambda d: d.accept())
    w.get_by_text("Confirm allocation", exact=True).click()
    a.get_by_text("Confirmed", exact=True).wait_for()
    root = login("admin", 1280)
    for url in ["students", "wardens", "reports", "analytics", "settings", "logs"]:
        root.locator('nav a[href="/' + url + '"]').click()
        root.wait_for_timeout(400)
        print(url, root.locator(".content").inner_text()[:60])
    b.close()
