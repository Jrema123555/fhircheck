"""Load the site in Chromium and check that both examples give the right verdict."""

import sys

from playwright.sync_api import expect, sync_playwright

url = sys.argv[1]
with sync_playwright() as p:
    page = p.chromium.launch().new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    expect(page.locator("#check")).to_be_enabled(timeout=120_000)

    page.click("#example-bad")
    expect(page.locator("#bundle")).not_to_be_empty()
    page.click("#check")
    expect(page.locator("#verdict")).to_have_text("Not valid")
    expect(page.locator("#issues")).to_contain_text("Modulus 11")

    page.click("#example-ok")
    page.wait_for_function("document.getElementById('bundle').value.includes('example-valid')")
    page.click("#check")
    expect(page.locator("#verdict")).to_have_text("Passed the quick checks")

    page.fill("#bundle", "{not json")
    page.click("#check")
    expect(page.locator("#issues")).to_contain_text("Not valid JSON")

    assert not errors, errors
    print("site OK")
