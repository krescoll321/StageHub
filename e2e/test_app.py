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
        login_error = page.get_by_role("alert")
        login_error.wait_for()
        check(
            "wrong password displays an error and stays on login",
            login_error.inner_text().strip() == "Invalid email or password."
            and page.locator("#email").is_visible(),
        )

        # --- stage manager
        sign_in("manager@stagehub.com")
        buttons = sidebar()
        check("manager sees Schedule Management and Roster", "Schedule Management" in buttons and "Roster" in buttons)
        check("manager does not see User Management", "User Management" not in buttons)
        nav("Dashboard")
        cards = {
            card.locator(".dashboard-stat-label").inner_text().strip():
            card.locator(".dashboard-stat-value").inner_text().strip()
            for card in page.locator(".dashboard-card").all()
        }
        check("dashboard counts come from the database", cards == {
            "Cast Members": "4",
            "Scenes": "3",
            "Scheduled Rehearsals": "0",
            "Recorded Conflicts": "2",
        })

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
        check("database conflict disables scheduling (P1, 12-21 18:00-19:00)", try_slot("2026-12-21", "18:00", "19:00"))
        check("conflict is shown against the performer", "Pending" not in page.locator("main").inner_text())
        check("a slot starting when the conflict ends is allowed (20:00)", not try_slot("2026-12-21", "20:00", "21:00"))
        check("a slot ending when the conflict starts is allowed (17:00)", not try_slot("2026-12-21", "17:00", "18:00"))
        check("another day is allowed", not try_slot("2026-12-02", "18:00", "19:00"))

        # attendance, reminder previews, and reports against the manual rehearsal
        nav("Attendance")
        page.get_by_label("Attendance for Test Performer 1").select_option("late")
        settle()
        att_counts = {
            card.locator("span").inner_text().strip():
            card.locator("strong").inner_text().strip()
            for card in page.locator(".attendance-summary-card").all()
        }
        check("attendance update saves and updates summary", att_counts == {
            "Total Called": "2", "Present": "0", "Late": "1",
            "Absent": "0", "Not Marked": "1",
        })
        page.reload()
        settle()
        nav("Attendance")
        check("attendance survives a reload",
              page.get_by_label("Attendance for Test Performer 1").input_value() == "late")

        nav("Reminders")
        page.get_by_role("button", name="Preview Reminders (No Sending)").click()
        settle()
        rem_body = page.locator("main").inner_text()
        check(
            "manual rehearsal populates reminder previews",
            "Reminder previews (2)" in rem_body and "Phone number available — preview only" in rem_body,
        )

        nav("Reports")
        page.get_by_role("button", name="Fill From Recorded Attendance").click()
        settle()
        check("report auto-fills late performer from attendance", page.locator("#report-late").input_value() == "Test Performer 1")
        page.fill("#report-rehearsalNotes", "Great blocking work")
        page.get_by_role("button", name="Generate and Save Report").click()
        settle()
        check(
            "report saves to the database and previews",
            "Report saved successfully." in page.locator("main").inner_text()
            and "Great blocking work" in page.locator(".report-preview").inner_text(),
        )

        saved_report_id = page.get_by_label("Select saved report").input_value()
        page.reload()
        settle()
        nav("Reports")
        page.get_by_label("Select saved report").select_option(saved_report_id)
        settle()
        check("saved report survives a reload",
              "Great blocking work" in page.locator(".report-preview").inner_text())

        # delete the rehearsal we made (cascades to calls, attendance, and report)
        nav("Schedule Management")
        page.locator("main button", has_text="Delete").first.click()
        settle()
        check("delete removes it", "No rehearsals have been scheduled yet." in page.locator("main").inner_text())
        page.reload()
        settle()
        nav("Schedule Management")
        check("deletion also survives a reload", "No rehearsals have been scheduled yet." in page.locator("main").inner_text())

        # automatic OR-Tools schedule generation and safe solver clear
        page.get_by_role("button", name="Generate Schedule").click()
        settle()
        mgmt_body = page.locator("main").inner_text()
        check(
            "solver generates 3 rehearsals in Main Stage",
            dialogs[-1] == "Schedule generated successfully!"
            and "3 rehearsals" in mgmt_body
            and "Main Stage" in mgmt_body,
        )
        page.get_by_role("button", name="Clear Solver Schedule").click()
        settle()
        check(
            "clear solver schedule removes generated rehearsals",
            dialogs[-1] == "Cleared 3 solver rehearsal(s)."
            and "No rehearsals have been scheduled yet." in page.locator("main").inner_text(),
        )

        # scenes and rehearsal slots CRUD
        nav("Scenes & Slots")
        setup_stats = [el.inner_text().strip() for el in page.locator(".setup-stat strong").all()]
        check("scenes & slots stats reflect seeded data (3 scenes, 6 slots, 1 room)", setup_stats == ["3", "6", "1"])

        page.fill("#scene-label", "2.2")
        page.fill("#scene-title", "Finale")
        page.fill("#scene-est-minutes", "50")
        page.fill("#scene-page-start", "61")
        page.fill("#scene-page-end", "75")
        page.get_by_role("button", name="Add Scene").click()
        settle()
        setup_body = page.locator("main").inner_text()
        check("manager can add a scene", "Finale" in setup_body and "61–75" in setup_body)
        page.locator("tr", has_text="Finale").get_by_role("button", name="Remove").click()
        settle()
        check("manager can remove a scene", "Finale" not in page.locator("main").inner_text())

        page.fill("#slot-date", "2026-12-28")
        page.fill("#slot-start", "18:00")
        page.fill("#slot-end", "19:30")
        page.fill("#slot-room", "Studio B")
        page.get_by_role("button", name="Add Slot").click()
        settle()
        setup_body = page.locator("main").inner_text()
        check("manager can add a rehearsal slot", "Studio B" in setup_body and "90 min" in setup_body)
        page.locator("tr", has_text="Studio B").get_by_role("button", name="Remove").click()
        settle()
        check("manager can remove a rehearsal slot", "Studio B" not in page.locator("main").inner_text())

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
        check("performer sees Conflicts but not Scenes & Slots", "Conflicts" in buttons and "Scenes & Slots" not in buttons)

        nav("Conflicts")
        conf_stats = [el.inner_text().strip() for el in page.locator(".conflicts-stat strong").all()]
        check(
            "performer sees only own conflict",
            conf_stats == ["1", "1", "0"] and "Test Performer 2" not in page.locator("main").inner_text(),
        )
        page.fill("#conflict-date", "2026-12-28")
        page.select_option("#conflict-type", "soft")
        page.fill("#conflict-start", "18:00")
        page.fill("#conflict-end", "19:30")
        page.fill("#conflict-note", "Dentist visit")
        page.get_by_role("button", name="Add Conflict").click()
        settle()
        conf_stats_after = [el.inner_text().strip() for el in page.locator(".conflicts-stat strong").all()]
        check(
            "performer can add a soft conflict",
            "Dentist visit" in page.locator("main").inner_text() and conf_stats_after == ["2", "1", "1"],
        )
        page.reload()
        settle()
        nav("Conflicts")
        check("performer conflict survives a reload", "Dentist visit" in page.locator("main").inner_text())
        page.locator("tr", has_text="Dentist visit").get_by_role("button", name="Remove").click()
        settle()
        check("performer can remove own conflict", "Dentist visit" not in page.locator("main").inner_text())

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
        # best-effort removal of anything this run created (a 404 just means it is already gone)
        for rid in created:
            page.evaluate("id => fetch('/api/rehearsals/' + id, { method: 'DELETE' })", rid)
        page.evaluate("""async () => {
            const meRes = await fetch('/api/me')
            if (!meRes.ok) return
            const me = await meRes.json()
            const can = p => Array.isArray(me.permissions) && me.permissions.includes(p)
            if (can('schedule.edit')) {
                await fetch('/api/schedule/solver', { method: 'DELETE' })
                const scenes = await (await fetch('/api/scenes')).json()
                for (const s of Array.isArray(scenes) ? scenes : []) {
                    if (s.id === '2.2' && s.sceneUuid) await fetch('/api/scenes/' + s.sceneUuid, { method: 'DELETE' })
                }
                const slots = await (await fetch('/api/slots')).json()
                for (const sl of Array.isArray(slots) ? slots : []) {
                    if (sl.room === 'Studio B') await fetch('/api/slots/' + sl.id, { method: 'DELETE' })
                }
            }
            if (can('schedule.view')) {
                const conflicts = await (await fetch('/api/conflicts/detail')).json()
                for (const c of Array.isArray(conflicts) ? conflicts : []) {
                    if (c.note === 'Dentist visit') await fetch('/api/conflicts/' + c.id, { method: 'DELETE' })
                }
            }
            if (can('users.manage')) {
                const users = await (await fetch('/api/users')).json()
                const u = Array.isArray(users) && users.find(x => x.email === 'performer@stagehub.com')
                if (u) await fetch('/api/users/' + u.id, { method: 'PATCH', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ role: 'Performer', permissions: ['dashboard.view', 'schedule.view', 'roster.view'] }) })
            }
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
