"""Public, credential-free checks for the three sign-in scenes."""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

url = os.getenv("BONDAM_URL", "http://127.0.0.1:5080/")
output = Path("artifacts")
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    errors = []
    page = browser.new_page(viewport={"width": 1366, "height": 860}, reduced_motion="no-preference")
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.set_default_timeout(20000)
    page.goto(url)
    expect(page.locator(".identityPanel .brand strong")).to_have_text("Fetal Health Risk Assessment")
    assert page.title().startswith("Fetal Health Risk Assessment")

    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def playing(name):
        page.wait_for_selector(f".art.playing .selected.{name}")
        page.wait_for_function("""() => {
            const v = document.querySelector('.selected video')
            return v && v.readyState >= 2 && v.videoWidth >= 900 && !v.paused && v.muted
                && v.loop && v.currentTime > 0.2 && Array.from(document.querySelectorAll('.shot:not(.selected) video')).every(x => x.paused)
        }""")

    def poster(name):
        expect(page.locator(".selected img")).to_have_attribute("src", f"/static/{name}.webp")
        page.wait_for_function("document.querySelector('.selected img').naturalWidth > 0")

    playing("maternity")
    page.wait_for_function("document.querySelector('canvas').width > 320")
    page.evaluate("""() => {
        Object.defineProperty(document, 'hidden', {configurable:true, value:true})
        document.dispatchEvent(new Event('visibilitychange'))
    }""")
    page.wait_for_function("document.querySelector('.selected video').paused")
    page.evaluate("""() => {
        delete document.hidden
        document.dispatchEvent(new Event('visibilitychange'))
    }""")
    playing("maternity")
    page.mouse.move(330, 350)
    page.screenshot(path=output / "pregnancy-desktop.png")
    canvas = page.locator(".art canvas")
    before = canvas.screenshot()
    point = canvas.evaluate("c => c.toDataURL()")
    page.wait_for_timeout(350)
    assert before != canvas.screenshot()
    assert point != canvas.evaluate("c => c.toDataURL()")
    button("3D ultrasound").press("Enter")
    playing("ultrasound")
    expect(button("3D ultrasound")).to_have_attribute("aria-pressed", "true")
    page.wait_for_timeout(1200)
    page.screenshot(path=output / "ultrasound-desktop.png")
    page.set_viewport_size({"width":390, "height":844})
    page.wait_for_timeout(450)
    page.screenshot(path=output / "ultrasound-mobile.png")
    page.set_viewport_size({"width":1366, "height":860})
    button("Baby close-up").press("Enter")
    playing("nursery")
    page.wait_for_timeout(700)
    button("Pause animation").click()
    expect(page.locator(".art.playing")).to_have_count(0)
    page.wait_for_function("document.querySelector('.selected video').paused")
    paused_at = page.locator(".selected video").evaluate("v => v.currentTime")
    page.mouse.move(950, 660)
    page.wait_for_timeout(300)  # let the pause icon and last decoded frame settle
    frame = canvas.screenshot()
    assert frame != before
    page.wait_for_timeout(300)
    assert page.locator(".selected video").evaluate("v => v.currentTime") == paused_at
    assert frame == canvas.screenshot()
    assert page.evaluate("Array.from(document.querySelectorAll('video')).every(v => v.paused)")
    page.screenshot(path=output / "baby-desktop.png")
    button("Mother & baby").click()
    poster("maternity")
    page.wait_for_timeout(600)
    assert frame != canvas.screenshot()
    page.reload()
    expect(button("Play animation")).to_be_visible()
    poster("maternity")
    expect(page.locator("video[src]")).to_have_count(0)
    button("Play animation").press("Space")
    playing("maternity")
    for w, h in [(831, 768), (900, 768), (932, 720), (976, 768), (1021, 768), (1024, 768),
                 (1161, 800), (1211, 800), (1351, 900), (1461, 900), (1571, 900), (768, 1024), (390, 844), (320, 640)]:
        page.set_viewport_size({"width": w, "height": h})
        page.wait_for_timeout(300)
        logo = page.locator(".identityPanel .brand strong").bounding_box()
        controls = page.locator(".art-controls").bounding_box()
        assert logo["x"] + logo["width"] + 6 < controls["x"] or logo["y"] + logo["height"] <= controls["y"]
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if w == 390:
            page.screenshot(path=output / "pregnancy-mobile.png", full_page=True)
    page.emulate_media(reduced_motion="reduce")
    expect(button("Play animation")).to_be_visible()
    page.reload()
    poster("maternity")
    expect(page.locator(".art.playing")).to_have_count(0)
    button("Baby close-up").click()
    poster("nursery")
    button("3D ultrasound").click()
    poster("ultrasound")
    expect(page.locator("video[src]")).to_have_count(0)
    print("Motion, view change, pause, persistence, responsive layout and reduced motion passed", flush=True)
    page.emulate_media(reduced_motion="no-preference")
    page.add_init_script("""const original=HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext=function(name,...args){
        return name.startsWith('webgl') ? null : original.call(this,name,...args)
      }""")
    page.reload()
    playing("maternity")
    page.route("**/nursery.webm", lambda route: route.abort())
    button("Baby close-up").click()
    page.wait_for_selector(".motion-control", state="detached")
    poster("nursery")
    expect(page.locator(".selected video")).to_be_hidden()
    button("Mother & baby").click()
    playing("maternity")
    button("Admin").click()
    expect(button("Admin")).to_have_attribute("aria-pressed", "true")
    expect(button("Sign in")).to_be_enabled()
    assert not errors, errors
    print("No WebGL, failed video, recovery and role controls passed", flush=True)
    browser.close()



