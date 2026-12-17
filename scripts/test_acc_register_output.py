import httpx

def main():
    token = httpx.post(
        'http://localhost:8000/api/v1/auth/login',
        json={'username_or_email': 'admin', 'password': 'AdminPass123!'}
    ).json()['access_token']

    resp = httpx.get(
        'http://localhost:8000/api/v1/admin/accountability/register?date=2026-10-23&page_size=100',
        headers={'Authorization': f'Bearer {token}'}
    )
    data = resp.json()
    print(f"Total items returned: {data.get('total')}")
    for item in data.get('items', []):
        print(f"ID: {item['id']} | Date: {item['date']} | Period: {item['period_name']} | Class: {item['class_name']} | Subj: {item['subject_name']} | Sched: {item['scheduled_faculty_name']} | Marked: {item['marked_faculty_name']} | Status: {item['completion_status']} | Recs: {item['total_recorded_students']}/{item['total_expected_students']} | Sub: {item['is_substitute']} ({item.get('substitution_reason')})")

    # Also test overview
    resp_ov = httpx.get(
        'http://localhost:8000/api/v1/admin/accountability/overview?date=2026-10-23',
        headers={'Authorization': f'Bearer {token}'}
    )
    ov = resp_ov.json()
    print("\n=== OVERVIEW KPIS ===")
    print(f"Total Expected: {ov.get('total_classes_expected')}")
    print(f"Classes Marked: {ov.get('classes_marked')}")
    print(f"Classes Partial: {ov.get('classes_partially_marked')}")
    print(f"Classes Pending: {ov.get('classes_pending')}")

if __name__ == '__main__':
    main()
