"""Exercise both 3D dashboard scenes on a disposable workspace."""

from browser_fixture import workspace, start_session, activate, sign_out
from playwright.sync_api import expect

with workspace() as (browser, url, credentials):
    page = browser.new_page(viewport={"width": 1366, "height": 900}, reduced_motion="reduce")
    page.set_default_timeout(18000)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(url)
    for role in ("doctor", "admin"):
        start_session(page, role, role, credentials[role])
        activate(page)
        page.wait_for_selector(".workspace-banner." + role)
        page.wait_for_selector(".stat")
        image = page.locator(".banner-sky img")
        expect(image).to_have_attribute("src", f"/static/{role}-scene.webp")
        page.wait_for_function("document.querySelector('.banner-sky img').naturalWidth > 0")
        expect(page.locator(".banner-sky video[src]")).to_have_count(0)
        assert page.locator(".banner-sky video").evaluate("v => v.paused && v.poster.endsWith('.webp')")
        for w in [1366, 1100, 870, 768, 610, 430, 390, 375, 360, 320]:
            page.set_viewport_size({"width": w, "height": 900})
            page.evaluate("document.fonts.ready")
            if w in (1366, 390, 320):
                page.screenshot(path=f"artifacts/{role}-{w}.png")
            bounds = page.locator(".animation-switch").bounding_box()
            buttons = page.locator(".workspace-banner .btn,.workspace-banner select").all()
            for el in buttons:
                b = el.bounding_box()
                if not (
                    b["x"] + b["width"] + 3 <= bounds["x"] or b["y"] > bounds["y"] + bounds["height"]
                ):
                    errors.append((role, w, b, bounds))
        page.set_viewport_size({"width": 1366, "height": 900})
        page.emulate_media(reduced_motion="no-preference")
        if role == "admin":
            # The doctor's pause choice persists in this browser even after sign-out.
            page.get_by_role("button", name="Play animation").click()
        page.wait_for_selector(".is-playing canvas")
        canvas = page.locator(".banner-sky canvas")
        page.wait_for_function("document.querySelector('.banner-sky canvas').width > 300")
        page.wait_for_function("""() => {
          const v = document.querySelector('.banner-sky video')
          return v.muted && v.loop && v.currentTime > .25 && v.videoWidth === 1024 && !v.paused
        }""")
        assert page.locator(".banner-sky video").evaluate("v => v.src").endswith(f"/{role}-scene.webm")
        before = canvas.screenshot()
        page.wait_for_timeout(450)
        assert before != canvas.screenshot()
        page.screenshot(path=f"artifacts/{role}-dashboard.png")
        if role == "doctor":
            page.evaluate("window.scrollTo(0,document.body.scrollHeight)")
            page.wait_for_selector(".workspace-banner:not(.is-playing)")
            page.wait_for_function("document.querySelector('.banner-sky video').paused")
            page.evaluate("window.scrollTo(0,0)")
            page.wait_for_selector(".workspace-banner.is-playing")
        page.locator(".animation-switch").press("Space")
        expect(page.locator(".animation-switch")).to_have_attribute("aria-label", "Play animation")
        page.wait_for_function("document.querySelector('.banner-sky video').paused")
        frame = canvas.screenshot()
        page.wait_for_timeout(300)
        assert frame == canvas.screenshot()
        page.reload()
        page.wait_for_selector(".banner-sky img")
        expect(page.locator(".animation-switch")).to_have_attribute("aria-label", "Play animation")
        print(role, "animation, keyboard pause and reload passed", flush=True)
        page.emulate_media(reduced_motion="reduce")
        sign_out(page, role)
        expect(page.get_by_role("button", name="Play animation")).to_be_visible()
    assert not errors, errors
    print("All dashboard scene checks passed")
