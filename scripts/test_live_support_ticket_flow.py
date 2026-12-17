import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def run_test():
    session = requests.Session()

    print("=== STEP 1: Authenticate as Principal ===")
    res = session.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "principal",
        "password": "PrincipalPass123!"
    })
    assert res.status_code == 200, f"Principal login failed: {res.text}"
    prin_token = res.json()["access_token"]
    prin_headers = {"Authorization": f"Bearer {prin_token}"}
    print("Principal logged in successfully.")

    print("\n=== STEP 2: Principal Lists Support Tickets ===")
    res = session.get(f"{BASE_URL}/api/v1/principal/support-tickets", headers=prin_headers)
    assert res.status_code == 200, f"List failed: {res.text}"
    tickets = res.json()
    print(f"Retrieved {len(tickets)} tickets.")
    target_ticket = next((t for t in tickets if t["ticket_number"] == "PRIN-2026-00011"), None)
    assert target_ticket is not None, "PRIN-2026-00011 not found in tickets list!"
    print(f"Target ticket found: ID={target_ticket['id']}, Number={target_ticket['ticket_number']}, Status={target_ticket['status']}, Unread={target_ticket.get('unread_admin_messages')}")
    assert target_ticket["status"] == "WAITING_FOR_PRINCIPAL"

    ticket_id = target_ticket["id"]

    print("\n=== STEP 3: Principal Gets Ticket Details ===")
    res = session.get(f"{BASE_URL}/api/v1/principal/support-tickets/{ticket_id}", headers=prin_headers)
    assert res.status_code == 200, f"Detail failed: {res.text}"
    detail = res.json()
    print(f"Detail retrieved: '{detail['title']}' with {len(detail['messages'])} messages.")
    for m in detail["messages"]:
        print(f"  [{m['sender_role']}] {m['message'][:60]}... (is_read={m['is_read']})")

    # Also verify that string ticket_number lookup works
    res_str = session.get(f"{BASE_URL}/api/v1/principal/support-tickets/{target_ticket['ticket_number']}", headers=prin_headers)
    assert res_str.status_code == 200, f"Lookup by ticket_number string failed: {res_str.text}"
    print("Verified lookup by ticket_number string succeeds.")

    print("\n=== STEP 4: Principal Sends Reply ===")
    reply_payload = {"message": "Confirmed, Block B Rooms 201-205 are suitable. Thank you."}
    res = session.post(
        f"{BASE_URL}/api/v1/principal/support-tickets/{ticket_id}/reply",
        json=reply_payload,
        headers=prin_headers
    )
    assert res.status_code == 200, f"Principal reply failed: {res.text}"
    print(f"Reply response: {res.json()}")

    # Check status transitioned to IN_PROGRESS
    res = session.get(f"{BASE_URL}/api/v1/principal/support-tickets/{ticket_id}", headers=prin_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "IN_PROGRESS", f"Expected IN_PROGRESS, got {res.json()['status']}"
    print("Ticket status successfully transitioned to IN_PROGRESS.")

    print("\n=== STEP 5: Authenticate as Super Admin ===")
    res = session.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!"
    })
    assert res.status_code == 200, f"Admin login failed: {res.text}"
    admin_token = res.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    print("Super Admin logged in successfully.")

    print("\n=== STEP 6: Super Admin Views Support Inbox ===")
    res = session.get(f"{BASE_URL}/api/v1/admin/support-tickets", headers=admin_headers)
    assert res.status_code == 200, f"Admin ticket list failed: {res.text}"
    admin_tickets = res.json()
    admin_t = next((t for t in admin_tickets if t["ticket_number"] == "PRIN-2026-00011"), None)
    assert admin_t is not None, "Ticket not visible in Admin inbox!"
    print(f"Admin view: Ticket={admin_t['ticket_number']}, Status={admin_t['status']}, Unread Client Msgs={admin_t['unread_messages']}")
    assert admin_t["unread_messages"] == 1, f"Expected 1 unread message, got {admin_t['unread_messages']}"

    print("\n=== STEP 7: Super Admin Reads Detail and Replies ===")
    res = session.get(f"{BASE_URL}/api/v1/admin/support-tickets/{ticket_id}", headers=admin_headers)
    assert res.status_code == 200
    print("Admin retrieved detail; unread message should now be marked as read.")

    res_admin_reply = session.post(
        f"{BASE_URL}/api/v1/admin/support-tickets/{ticket_id}/reply",
        json={"message": "Rooms 201-205 have been officially booked for CS301. Schedule is locked."},
        headers=admin_headers
    )
    assert res_admin_reply.status_code == 200, f"Admin reply failed: {res_admin_reply.text}"
    print(f"Admin reply sent successfully: {res_admin_reply.json()}")

    print("\n=== STEP 8: Super Admin Updates Status to RESOLVED ===")
    res_status = session.put(
        f"{BASE_URL}/api/v1/admin/support-tickets/{ticket_id}/status",
        json={"status": "RESOLVED", "resolution_notes": "All exam halls allocated successfully."},
        headers=admin_headers
    )
    assert res_status.status_code == 200, f"Status update failed: {res_status.text}"
    print("Status updated to RESOLVED by Super Admin.")

    print("\n=== STEP 9: Principal Reads Resolved Ticket ===")
    res_final = session.get(f"{BASE_URL}/api/v1/principal/support-tickets/{ticket_id}", headers=prin_headers)
    assert res_final.status_code == 200
    final_data = res_final.json()
    assert final_data["status"] == "RESOLVED"
    print(f"Principal sees ticket is RESOLVED. Total messages in thread: {len(final_data['messages'])}")
    for m in final_data["messages"]:
        print(f"  - [{m['sender_role']}] {m['message']}")

    print("\n>>> ALL SUPPORT TICKET TWO-WAY MESSAGING TESTS PASSED PERFECTLY! <<<")

if __name__ == "__main__":
    run_test()
