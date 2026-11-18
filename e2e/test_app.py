"""Browser test: opens the website in a hidden browser and clicks through it like a person.

It signs in as the demo users, schedules and deletes a rehearsal, and changes one user's
permissions. It puts things back afterwards, but it DOES change data, so it must only run
against a throwaway database. It refuses to start unless E2E_ALLOW_WRITES=1 is set.

Needs the demo data from backend/scripts/seed.py, the API on port 8000 and the website on
port 5173. See e2e/README.md.
"""
import os
import sys

from playwright.sync_api import sync_playwright

URL = os.environ.get("E2E_BASE_URL", "http://localhost:5173")
SETTLE_MS = int(os.environ.get("E2E_SETTLE_MS", "400"))  # extra wait after the page goes quiet

if os.environ.get("E2E_ALLOW_WRITES") != "1":
    print("Not running: this test creates and changes data.")
    print("Point the API at a throwaway database, then set E2E_ALLOW_WRITES=1. See e2e/README.md.")
    sys.exit(2)

failures = 0


def check(label, cond):
    global failures
    if cond:
        print(f"OK: {label}")
    else:
        failures += 1
        print(f"FAIL: {label}")


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
    api_errors = []
    page.on("response", lambda r: api_errors.append((r.status, r.request.method, r.url)) if "/api/" in r.url and r.status >= 400 and r.status != 401 else None)
    # remember what this run creates so it can always be removed, even if a check crashes
    created = []
    page.on("request", lambda q: created.append(q.post_data_json["id"]) if q.method == "POST" and q.url.endswith("/api/rehearsals") else None)

    def settle():
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(SETTLE_MS)

    def sign_in(email, password="demo123"):
        page.fill("#email", email)
        page.fill("#password", password)
        page.click("button[type=submit]")
        settle()

    def nav(name):
        page.get_by_role("button", name=name, exact=True).click()
        settle()

    def sidebar():
        # only called after a successful sign-in: wait for the app to render the sidebar first
        page.get_by_role("button", name="Log Out").wait_for()
        return [b.inner_text().strip() for b in page.locator("button").all()]

    def flow():
        page.goto(URL)
        settle()

        # --- wrong password
        sign_in("manager@stagehub.com", "wrong")
        check("wrong password alerts and stays on login", dialogs[-1:] == ["Invalid email or password."] and page.locator("#email").is_visible())

        # --- stage manager
        sign_in("manager@stagehub.com")
        buttons = sidebar()
        check("manager sees Schedule Management and Roster", "Schedule Management" in buttons and "Roster" in buttons)
        check("manager does not see User Management", "User Management" not in buttons)
        nav("Dashboard")
        cards = [c.inner_text().strip() for c in page.locator(".dashboard-card h2").all()]
        check("dashboard counts come from the database (4 cast, 3 scenes, 2 conflicts)", cards == ["4", "3", "2"])

        nav("Roster")
        body = page.locator("main").inner_text()
        check("roster shows the four seeded performers", all(f"Test Performer {i}" in body for i in (1, 2, 3, 4)) and "Evan Hansen" in body)

        nav("Schedule Management")
        if "No rehearsals have been scheduled yet." not in page.locator("main").inner_text():
            check("database starts with no rehearsals (leftover data from an earlier run?)", False)
            return
        page.select_option("#management-act", label="Act 1")
        page.select_option("#management-scene", label="Scene 1")
        page.fill("#management-date", "2026-12-01")
        page.fill("#management-start", "17:00")
        page.fill("#management-end", "18:00")
        page.get_by_role("button", name="Schedule Rehearsal").click()
        settle()
        check("scheduling succeeds", dialogs[-1] == "Rehearsal scheduled successfully!")
        check("rehearsal shows in the list", "Dec 1, 2026" in page.locator("main").inner_text())

        # the proof it is the database and not localStorage: a full reload
        page.reload()
        settle()
        page.get_by_role("button", name="Schedule Management", exact=True).wait_for()
        check("still signed in after reload", not page.locator("#email").is_visible())
        nav("Schedule Management")
        check("rehearsal survives a reload", "Dec 1, 2026" in page.locator("main").inner_text())
        keys = page.evaluate("Object.keys(localStorage)")
        check("nothing is stored in localStorage", not any(k.startswith("stagehub") for k in keys))

        # the UI disables the button while any cast member has a conflict, so test the button state
        schedule_button = page.get_by_role("button", name="Schedule Rehearsal")

        def try_slot(date, start, end):
            page.fill("#management-date", date)
            page.fill("#management-start", start)
            page.fill("#management-end", end)
            page.wait_for_timeout(200)
            return schedule_button.is_disabled()

        check("existing rehearsal blocks a double booking", try_slot("2026-12-01", "17:00", "18:00"))
        check("database conflict disables scheduling (P1, 10-05 18:00-19:00)", try_slot("2026-10-05", "18:00", "19:00"))
        check("conflict is shown against the performer", "Pending" not in page.locator("main").inner_text())
        check("a slot starting when the conflict ends is allowed (20:00)", not try_slot("2026-10-05", "20:00", "21:00"))
        check("a slot ending when the conflict starts is allowed (17:00)", not try_slot("2026-10-05", "17:00", "18:00"))
        check("another day is allowed", not try_slot("2026-12-02", "18:00", "19:00"))

        # delete the rehearsal we made
        page.locator("main button", has_text="Delete").first.click()
        settle()
        check("delete removes it", "No rehearsals have been scheduled yet." in page.locator("main").inner_text())
        page.reload()
        settle()
        nav("Schedule Management")
        check("deletion also survives a reload", "No rehearsals have been scheduled yet." in page.locator("main").inner_text())

        # manager cannot edit the roster (no roster.edit)
        nav("Roster")
        check("manager has no roster edit controls", page.locator("main button").count() == 0)

        # --- sign out / performer
        page.get_by_role("button", name="Log Out").click()
        settle()
        check("sign out returns to login", page.locator("#email").is_visible())
        page.reload()
        settle()
        check("sign out sticks across a reload", page.locator("#email").is_visible())

        sign_in("performer@stagehub.com")
        buttons = sidebar()
        check("performer sees Schedule and Roster only", "Schedule" in buttons and "Roster" in buttons and "Schedule Management" not in buttons and "User Management" not in buttons and "Attendance" not in buttons)
        page.get_by_role("button", name="Log Out").click()
        settle()

        # --- administrator
        sign_in("admin@stagehub.com")
        buttons = sidebar()
        check("admin sees User Management", "User Management" in buttons)
        nav("User Management")

        def open_performer():
            page.locator("main button", has_text="performer@stagehub.com").click()
            page.wait_for_timeout(300)

        def perm(label):
            return page.locator("main label", has_text=label).locator("input[type=checkbox]")

        check("user list comes from the database", "6 users" in page.locator("main").inner_text())
        open_performer()
        check("performer starts without View Reports", not perm("View Reports").is_checked())
        perm("View Reports").click()  # not .check(): the box only flips once the server answers
        settle()
        check("permission toggle is on", perm("View Reports").is_checked())

        page.reload()
        settle()
        nav("User Management")
        open_performer()
        check("permission toggle survives a reload", perm("View Reports").is_checked())

        page.select_option("#user-role", label="Designer")
        settle()
        check("changing the role applies its defaults", page.locator("#user-role").input_value() == "Designer" and perm("View Reports").is_checked() and not perm("Manage Roster").is_checked())
        page.select_option("#user-role", label="Performer")
        settle()
        check("role change back to Performer", page.locator("#user-role").input_value() == "Performer" and not perm("View Reports").is_checked())

        # the override must reach the person it belongs to
        perm("View Reports").click()
        settle()
        page.get_by_role("button", name="Log Out").click()
        settle()
        sign_in("performer@stagehub.com")
        check("performer now sees Reports", "Reports" in sidebar())
        page.get_by_role("button", name="Log Out").click()
        settle()

        sign_in("admin@stagehub.com")
        nav("User Management")
        open_performer()
        page.get_by_role("button", name="Reset Defaults").click()
        settle()
        check("Reset Defaults clears the override", not perm("View Reports").is_checked())
        page.reload()
        settle()
        nav("User Management")
        open_performer()
        check("reset survives a reload", not perm("View Reports").is_checked())

    try:
        flow()
    finally:
        # best-effort removal of anything this run scheduled (a 404 just means it is already gone)
        for rid in created:
            page.evaluate("id => fetch('/api/rehearsals/' + id, { method: 'DELETE' })", rid)
        # put the demo performer back on the Performer defaults (works only while signed in as admin)
        page.evaluate("""async () => {
            const users = await (await fetch('/api/users')).json()
            const u = Array.isArray(users) && users.find(x => x.email === 'performer@stagehub.com')
            if (u) await fetch('/api/users/' + u.id, { method: 'PATCH', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ role: 'Performer', permissions: ['dashboard.view', 'schedule.view', 'roster.view'] }) })
        }""")
        print("DIALOGS:", dialogs)
        print("API ERRORS (non-401):", api_errors)
        browser.close()

# expected: the deliberate bad password (400) and the cleanup DELETE finding nothing left (404)
unexpected = [e for e in api_errors if not (e[0] == 400 and e[2].endswith("/api/auth/login")) and not (e[0] == 404 and e[1] == "DELETE")]
check("no unexpected API errors", not unexpected)
if failures:
    print(f"{failures} check(s) failed")
    sys.exit(1)
print("All checks passed")
