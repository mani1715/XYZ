"""Inspect login and role-specific pages at seven widths with Playwright and axe-core."""

from playwright.sync_api import expect
from browser_fixture import workspace, start_session, activate, sign_out

WITHIN_PAGE = """() => [...document.querySelectorAll('main .box,main button,header button,main .filters')]
    .filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+2 && !el.classList.contains('scroll'))
    .map(el=>[el.className,el.scrollWidth-el.clientWidth])"""

WCAG = """async () => (await axe.run(document,{
    runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag21a','wcag22aa']}
})).violations.map(v=>[v.id,v.nodes.length,v.nodes[0].target,v.nodes[0].failureSummary])"""

with workspace() as (browser, url, credentials):
    p = browser.new_page()
    errors = []
    p.on("pageerror", lambda err: errors.append(str(err)))
    p.set_default_timeout(12000)

    def check(route):
        if not p.evaluate("typeof window.axe === 'object'"):
            p.add_script_tag(path="node_modules/axe-core/axe.min.js")
        before = len(errors)
        p.evaluate("document.fonts.ready")
        for width in (320, 390, 430, 768, 1024, 1100, 1366):
            p.set_viewport_size({"width": width, "height": 850})
            p.wait_for_timeout(90)
            overflow = p.evaluate("document.documentElement.scrollWidth - innerWidth")
            if overflow:
                errors.append([route, width, "page overflow", overflow])
            clipped = p.evaluate(WITHIN_PAGE)
            if clipped:
                errors.append([route, width, "clipped controls", clipped])
            if width in (390, 1366):
                issues = p.evaluate(WCAG)
                if issues:
                    errors.append([route, width, "axe", issues])
        print(route, errors[before:], flush=True)

    p.goto(url)
    expect(p.get_by_role("button", name="Sign in", exact=True)).to_be_visible()
    check("login")
    start_session(p, "doctor", "doctor", credentials["doctor"])
    expect(p.get_by_role("button", name="Set password", exact=True)).to_be_visible()
    check("first password change")
    activate(p)
    expect(p.get_by_role("button", name="Sign out doctor", exact=True)).to_be_visible()
    for route in ["dashboard", "cases", "CTG-0021", "model", "new", "patients"]:
        p.goto(url + "#" + route)
        p.wait_for_selector("main h1")
        if route == "CTG-0021":
            p.wait_for_selector("#pdf")
        check(route)
        if route == "dashboard":
            p.locator(".searchLaunch").click()
            search = p.get_by_role("textbox", name="Search by ID")
            expect(search).to_be_focused()
            search.fill("ctg-0598")
            expect(p.locator(".finder a")).to_have_count(1)
            check("Record search")
            p.locator(".finder a").click()
            expect(p.locator("h1")).to_have_text("CTG-0598")
            expect(p).to_have_title("Fetal Health Risk Assessment · CTG-0598")
            expect(p.locator(".signal")).to_contain_text("Missed Pathological case")
            check("Missed Pathological case")
        if route == "CTG-0021":
            p.locator(".language").click()
            expect(p.locator(".why")).to_have_attribute("lang","te")
            check("Telugu explanation")
            p.locator(".why-open").click()
            p.locator(".why-full .why-open").click()
            p.locator(".why-full .method summary").click()
            expect(p.locator(".driver")).to_have_count(19)
            check("All index factors")
            p.locator(".language").click()
            check("English explanation")
        if route == "CTG-0021":
            p.get_by_role("button",name="Compare models",exact=True).click()
            p.wait_for_selector(".comparison-info")
            check("Model comparison")
            p.goto(url+"#reviews")
            p.wait_for_selector(".queue-box")
            check("Review desk")
        if route == "model":
            p.get_by_role("button",name="Validation",exact=True).click()
            p.wait_for_selector("#experiments")
            check("validation")
    sign_out(p, "doctor")
    start_session(p, "admin", "admin", credentials["admin"])
    activate(p)
    expect(p.get_by_role("button", name="Sign out admin", exact=True)).to_be_visible()
    p.wait_for_url(url + "#admin")
    p.wait_for_selector("table.access-table")
    check("admin")
    p.get_by_role("link", name="Access log", exact=True).click()
    p.wait_for_url(url + "#audit")
    p.wait_for_selector(".access-log table")
    check("audit")
    p.goto(url + "#trends")
    p.wait_for_selector(".trend-grid")
    check("trends")
    p.goto(url+"#usability")
    p.wait_for_selector(".sus-import")
    check("Usability")
    assert not errors, errors
