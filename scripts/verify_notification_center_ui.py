import asyncio
import os
import sys
from PIL import Image
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
BASE_URL = "http://127.0.0.1:3000/admin"

def crop_image(src_path, dest_path, box):
    with Image.open(src_path) as img:
        cropped = img.crop(box)
        cropped.save(dest_path)
    print(f"  Cropped saved: {dest_path}")

async def main():
    print("=== LIVE E2E: SUPER ADMIN NOTIFICATION CENTER, PINNING & DELETE-READ VERIFICATION ===")
    os.makedirs(ARTIFACT_DIR, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 960},
            device_scale_factor=1,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        page.on("console", lambda msg: print(f"  [Console] {msg.type}: {msg.text}"))
        page.on("dialog", lambda dialog: dialog.accept())

        # Step 1: Open Super Admin Portal & Log in
        print("\n[Step 1] Navigating to Super Admin Portal...")
        await page.goto(BASE_URL, wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)

        if await page.locator("#adminLoginModal").is_visible():
            print("  Logging in as Super Admin...")
            await page.fill("#adminUsername", "admin")
            await page.fill("#adminPassword", "AdminPass123!")
            await page.click("#adminLoginSubmitBtn")
            await page.wait_for_selector("#adminLoginModal", state="hidden", timeout=8000)
            print("  Admin logged in successfully.")
            await page.wait_for_timeout(1500)

        # Step 2: Open Notification Bell Dropdown in Header
        print("\n[Step 2] Testing Header Bell & Dropdown...")
        bell_btn = page.locator("#headerNotifBellBtn")
        await bell_btn.wait_for(state="visible", timeout=5000)
        await bell_btn.click()
        await page.wait_for_timeout(600)

        dropdown = page.locator("#headerNotifDropdown")
        await dropdown.wait_for(state="visible", timeout=5000)
        print("  Header Notification dropdown is visible!")

        # Screenshot 1: Header Bell Dropdown
        shot1_path = os.path.join(ARTIFACT_DIR, "01_header_notification_bell_dropdown.png")
        await page.screenshot(path=shot1_path)
        print(f"  Screenshot 1 saved: {shot1_path}")

        # Crop dropdown
        box1 = await dropdown.bounding_box()
        if box1:
            crop1_path = os.path.join(ARTIFACT_DIR, "crop_01_header_bell_dropdown.png")
            # add some padding around dropdown
            pad = 20
            crop_image(shot1_path, crop1_path, (
                max(0, int(box1["x"]) - pad),
                max(0, int(box1["y"]) - pad),
                min(1440, int(box1["x"] + box1["width"]) + pad),
                min(960, int(box1["y"] + box1["height"]) + pad)
            ))

        # Step 3: Click "View Notification Center" in Dropdown
        print("\n[Step 3] Clicking 'View Notification Center' link...")
        view_nc_link = page.locator("#headerNotifDropdown a:has-text('View Notification Center')")
        await view_nc_link.click()
        await page.wait_for_timeout(1200)

        # Verify #tab-notifications is active and #adminNotificationCenterCard is visible
        notif_tab = page.locator("#tab-notifications.active")
        await notif_tab.wait_for(state="visible", timeout=6000)
        inbox_card = page.locator("#adminNotificationCenterCard")
        await inbox_card.wait_for(state="visible", timeout=6000)
        print("  Notification Center tab and Messages & Alerts Inbox card are active!")

        # Wait for notifications to load into inbox
        await page.wait_for_selector("#adminInboxList .inbox-item-card", timeout=8000)
        items_count = await page.locator("#adminInboxList .inbox-item-card").count()
        print(f"  Loaded {items_count} notifications in the inbox!")

        # Screenshot 2: Notification Center Inbox
        shot2_path = os.path.join(ARTIFACT_DIR, "02_notification_center_inbox_loaded.png")
        await page.screenshot(path=shot2_path)
        print(f"  Screenshot 2 saved: {shot2_path}")

        box2 = await inbox_card.bounding_box()
        if box2:
            crop2_path = os.path.join(ARTIFACT_DIR, "crop_02_notification_center_card.png")
            crop_image(shot2_path, crop2_path, (
                max(0, int(box2["x"]) - 10),
                max(0, int(box2["y"]) - 10),
                min(1440, int(box2["x"] + box2["width"]) + 10),
                min(960, int(box2["y"] + min(box2["height"], 600)) + 10)
            ))

        # Step 4: Test Pinning a Notification
        print("\n[Step 4] Pinning the second notification to the top...")
        # Get second item info
        second_item = page.locator("#adminInboxList .inbox-item-card").nth(1)
        second_item_id = await second_item.get_attribute("id")
        second_title = await second_item.locator(".inbox-item-title").inner_text()
        print(f"  Target notification to pin: {second_item_id} ('{second_title}')")

        pin_btn = second_item.locator("button:has-text('Pin')")
        await pin_btn.click()
        await page.wait_for_timeout(1500)

        # Verify that the pinned item is now the 1st card in the list
        first_item = page.locator("#adminInboxList .inbox-item-card").first
        first_item_id = await first_item.get_attribute("id")
        first_title = await first_item.locator(".inbox-item-title").inner_text()
        assert first_item_id == second_item_id, f"Expected {second_item_id} at top, got {first_item_id}"
        print(f"  SUCCESS: Notification '{first_title}' is now pinned at the very top!")

        # Verify pinned visual badge
        pinned_badge = first_item.locator(".badge-gold:has-text('Pinned')")
        assert await pinned_badge.is_visible(), "Pinned golden badge not visible on item"
        unpin_btn = first_item.locator("button:has-text('Unpin')")
        assert await unpin_btn.is_visible(), "Unpin button should now be visible"

        # Screenshot 3: Pinned notification at top
        shot3_path = os.path.join(ARTIFACT_DIR, "03_notification_pinned_to_top.png")
        await page.screenshot(path=shot3_path)
        print(f"  Screenshot 3 saved: {shot3_path}")

        first_box = await first_item.bounding_box()
        if first_box:
            crop3_path = os.path.join(ARTIFACT_DIR, "crop_03_pinned_notification.png")
            crop_image(shot3_path, crop3_path, (
                max(0, int(first_box["x"]) - 10),
                max(0, int(first_box["y"]) - 10),
                min(1440, int(first_box["x"] + first_box["width"]) + 10),
                min(960, int(first_box["y"] + first_box["height"]) + 10)
            ))

        # Step 5: Test Pinned filter tab
        print("\n[Step 5] Testing 'Pinned' filter pill...")
        await page.click("#btnFilterPinned")
        await page.wait_for_timeout(500)
        pinned_count = await page.locator("#adminInboxList .inbox-item-card").count()
        print(f"  Pinned tab displays {pinned_count} notification(s).")
        assert pinned_count >= 1, "Pinned tab should show at least 1 pinned item"

        # Return to 'All'
        await page.click("#btnFilterAll")
        await page.wait_for_timeout(500)

        # Step 6: Mark notification as read
        print("\n[Step 6] Testing Mark Read on unpinned unread item...")
        unread_items = page.locator("#adminInboxList .inbox-item-card.unread:not(.pinned)")
        unread_count = await unread_items.count()
        if unread_count > 0:
            target_unread = unread_items.first
            mark_read_btn = target_unread.locator("button:has-text('Mark Read')")
            if await mark_read_btn.is_visible():
                await mark_read_btn.click()
                await page.wait_for_timeout(1000)
                print("  Marked notification as read.")

        # Step 7: Test Delete Read button
        print("\n[Step 7] Testing 'Delete Read' button...")
        # Also mark the pinned notification as read to prove pinned items are NEVER deleted by Delete Read
        pinned_mark_read_btn = first_item.locator("button:has-text('Mark Read')")
        if await pinned_mark_read_btn.is_visible():
            await pinned_mark_read_btn.click()
            await page.wait_for_timeout(1000)

        delete_read_btn = page.locator("#btnDeleteReadNotifs")
        await delete_read_btn.click()
        await page.wait_for_timeout(1500)
        print("  'Delete Read' executed.")

        # Verify that the pinned item is STILL present and safely preserved!
        preserved_first = page.locator("#adminInboxList .inbox-item-card").first
        preserved_id = await preserved_first.get_attribute("id")
        assert preserved_id == first_item_id, f"Pinned item {first_item_id} was improperly deleted! Got {preserved_id}"
        print(f"  SUCCESS: Pinned item {preserved_id} was strictly preserved by 'Delete Read'!")

        # Screenshot 4: Delete Read completed with pinned item preserved
        shot4_path = os.path.join(ARTIFACT_DIR, "04_delete_read_preserves_pinned.png")
        await page.screenshot(path=shot4_path)
        print(f"  Screenshot 4 saved: {shot4_path}")

        if box2:
            crop4_path = os.path.join(ARTIFACT_DIR, "crop_04_delete_read_success.png")
            crop_image(shot4_path, crop4_path, (
                max(0, int(box2["x"]) - 10),
                max(0, int(box2["y"]) - 10),
                min(1440, int(box2["x"] + box2["width"]) + 10),
                min(960, int(box2["y"] + min(box2["height"], 500)) + 10)
            ))

        # Step 8: Test Search Filter
        print("\n[Step 8] Testing Search Filter...")
        search_input = page.locator("#adminInboxSearchInput")
        await search_input.fill("Infrastructure")
        await page.wait_for_timeout(500)
        filtered_count = await page.locator("#adminInboxList .inbox-item-card").count()
        print(f"  Search for 'Infrastructure' returned {filtered_count} item(s).")
        await search_input.fill("")
        await page.wait_for_timeout(500)

        # Step 9: Test Unpinning
        print("\n[Step 9] Testing Unpinning...")
        unpin_btn_action = page.locator(f"#{first_item_id} button:has-text('Unpin')")
        await unpin_btn_action.click()
        await page.wait_for_timeout(1500)

        unpinned_item = page.locator(f"#{first_item_id}")
        assert not await unpinned_item.locator(".badge-gold:has-text('Pinned')").is_visible(), "Item should not have pinned badge"
        print(f"  SUCCESS: Item {first_item_id} unpinned successfully.")

        # Step 10: Delete individual unpinned notification
        print("\n[Step 10] Deleting individual unpinned notification...")
        del_btn = unpinned_item.locator("button:has-text('Delete')")
        await del_btn.click()
        await page.wait_for_timeout(1500)

        # Verify item is removed from DOM
        assert await page.locator(f"#{first_item_id}").count() == 0, "Deleted item still found in DOM"
        print(f"  SUCCESS: Item {first_item_id} deleted cleanly.")

        # Screenshot 5: Final Clean State
        shot5_path = os.path.join(ARTIFACT_DIR, "05_notification_center_final_state.png")
        await page.screenshot(path=shot5_path)
        print(f"  Screenshot 5 saved: {shot5_path}")

        print("\n=== ALL E2E UI VERIFICATION TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    asyncio.run(main())
