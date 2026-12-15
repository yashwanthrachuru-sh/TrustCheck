"""Browser smoke test for the running TrustCheck app (headless Chrome).

Start the server first:
    .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

Then run:
    .venv/bin/python scripts/ui_smoke_test.py

It registers a temporary test user, runs the main journey, checks deletion,
writes screenshots to docs/screenshots/ and prints a JSON summary.
"""

import json
import os
import uuid

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "screenshots")
CHROME = os.environ.get("CHROME_PATH", "/usr/bin/google-chrome")
EMAIL = f"ui-{uuid.uuid4().hex[:8]}@example.com"
PASSWORD = "test-pass-123"


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, name), full_page=True)


def main():
    errors = []
    results = {}
    os.makedirs(OUT, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1440, "height": 950})
        page = context.new_page()
        page.on("console", lambda msg: errors.append(f"console:{msg.type}:{msg.text}") if msg.type == "error" else None)
        page.on("pageerror", lambda exc: errors.append(f"pageerror:{exc}"))

        # Landing and registration
        page.goto(BASE + "/", wait_until="networkidle")
        results["landing_title"] = page.title()
        shot(page, "01-landing-desktop.png")
        page.get_by_role("link", name="Create account").first.click()
        page.wait_for_url("**/register")
        shot(page, "02-register.png")
        page.get_by_role("button", name="Create account").click()
        results["register_validation"] = page.locator(".field-error").all_inner_texts()
        page.get_by_role("button", name="Show password").click()
        results["password_type_visible"] = page.locator("input[placeholder='At least 8 characters']").get_attribute("type")
        page.locator("input[autocomplete='name']").fill("Asha Tester")
        page.locator("input[type='email']").fill(EMAIL)
        page.locator("input[placeholder='At least 8 characters']").fill(PASSWORD)
        page.get_by_role("button", name="Create account").click()
        page.wait_for_url("**/privacy", timeout=15000)
        page.wait_for_selector("text=Privacy and consent")
        shot(page, "03-privacy.png")
        page.locator("input[type='checkbox']").first.check()
        page.get_by_role("button", name="Save settings").click()
        page.wait_for_selector("text=Your privacy settings were saved.")
        results["privacy_saved"] = True

        # Sign out, wrong password, sign in
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url(BASE + "/")
        page.goto(BASE + "/signin", wait_until="networkidle")
        page.locator("input[type='email']").fill(EMAIL)
        page.locator("input[type='password']").fill("wrong-password")
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_selector(".alert-error")
        page.locator("input[type='password']").fill(PASSWORD)
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_url("**/chat", timeout=15000)
        results["login_redirect"] = page.url

        # Chat: routine then urgent
        page.goto(BASE + "/chat", wait_until="networkidle")
        page.wait_for_selector("text=Describe what you feel")
        shot(page, "04-chat-empty.png")
        ta = page.locator("textarea")
        ta.fill("I have had a mild headache for two days. What could it be?")
        shot(page, "05-chat-ready.png")
        page.get_by_role("button", name="Send message").click()
        page.wait_for_selector(".message.assistant .message-bubble", timeout=30000)
        page.wait_for_timeout(500)
        results["routine_reply_start"] = page.locator(".message.assistant .message-bubble").last.inner_text()[:160]
        results["chat_tag"] = page.locator(".message.assistant .tag").last.inner_text()
        results["conversation_url"] = page.url
        shot(page, "06-chat-routine.png")
        page.locator("textarea").fill("I have chest pain and I cannot breathe.")
        page.get_by_role("button", name="Send message").click()
        page.wait_for_selector(".safety-banner", timeout=30000)
        page.wait_for_timeout(500)
        results["urgent_banner"] = page.locator(".safety-banner").last.inner_text().replace("\n", " ")[:200]
        results["urgent_reply_start"] = page.locator(".message.assistant .message-bubble").last.inner_text()[:220]
        shot(page, "07-chat-urgent.png")
        page.get_by_role("button", name="New conversation").click()
        page.wait_for_timeout(500)
        results["new_chat_url"] = page.url

        # Dashboard, profile, history
        page.goto(BASE + "/dashboard", wait_until="networkidle")
        page.wait_for_selector("h1")
        shot(page, "08-dashboard.png")
        page.goto(BASE + "/profile", wait_until="networkidle")
        page.wait_for_selector("h1")
        page.wait_for_timeout(500)
        results["profile_pill"] = page.locator(".profile-pill").first.inner_text().replace("\n", " ") if page.locator(".profile-pill").count() else "none"
        shot(page, "09-profile.png")
        page.goto(BASE + "/history", wait_until="networkidle")
        page.wait_for_selector(".conversation-row")
        results["history_before"] = page.locator(".conversation-row").count()
        shot(page, "10-history.png")

        # Evaluation and about
        page.goto(BASE + "/evaluation", wait_until="networkidle")
        page.wait_for_selector("text=Validation safety set", timeout=15000)
        results["heldout_stat"] = page.locator(".stat-value").first.inner_text()
        results["evaluation_final_heading"] = page.locator("h2", has_text="Final held-out evaluation").count()
        results["evaluation_system_heading"] = page.locator("text=Adaptive vs static").count()
        shot(page, "11-evaluation.png")
        page.goto(BASE + "/about", wait_until="networkidle")
        page.wait_for_selector("h1")
        shot(page, "12-about.png")

        # Mobile landing, chat and menu
        mobile = browser.new_context(viewport={"width": 390, "height": 844}, storage_state=context.storage_state())
        mp = mobile.new_page()
        mp.on("pageerror", lambda exc: errors.append(f"mobile-pageerror:{exc}"))
        mp.goto(BASE + "/", wait_until="networkidle")
        shot(mp, "13-landing-mobile.png")
        results["mobile_overflow"] = mp.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        mp.goto(BASE + "/chat", wait_until="networkidle")
        mp.wait_for_selector("h1")
        shot(mp, "14-chat-mobile.png")
        results["mobile_chat_overflow"] = mp.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        mp.get_by_role("button", name="Open menu").click()
        mp.wait_for_timeout(200)
        shot(mp, "15-mobile-menu.png")

        # Privacy: delete one conversation, then delete the account
        page.goto(BASE + "/history", wait_until="networkidle")
        page.wait_for_selector(".conversation-row")
        page.once("dialog", lambda d: d.accept())
        page.get_by_role("button", name="Delete", exact=True).first.click()
        page.wait_for_timeout(800)
        results["history_after_one_delete"] = page.locator(".conversation-row").count()
        page.goto(BASE + "/privacy", wait_until="networkidle")
        page.wait_for_selector("text=Delete my account")
        page.once("dialog", lambda d: d.accept("DELETE"))
        page.get_by_role("button", name="Delete my account").click()
        page.wait_for_url(BASE + "/", timeout=10000)
        page.wait_for_timeout(400)
        results["after_account_delete_url"] = page.url
        results["signed_out_links"] = page.get_by_role("link", name="Sign in").count()
        browser.close()

    results["errors"] = errors
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
