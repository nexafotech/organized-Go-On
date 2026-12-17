"""
Live verification script for Super Admin Account Management & Safe Deletion.
"""
import requests
import time
from app.core.database import SessionLocal
from app.models.hod import SupportTicket, TicketMessage

def main():
    s = requests.Session()
    r = s.post('http://127.0.0.1:8000/api/v1/auth/login', json={'username_or_email': 'admin_master_audit', 'password': 'AdminPass123!'})
    assert r.status_code == 200, f'Login failed: {r.text}'
    tok = r.json()['access_token']
    h = {'Authorization': f'Bearer {tok}'}

    ts = int(time.time())
    print('[1] Creating test HOD account...')
    create_res = s.post('http://127.0.0.1:8000/api/v1/admin/hod-accounts', headers=h, json={
        'username': f'hod_live_{ts}',
        'employee_id': f'HL_{ts}',
        'full_name': 'Dr. Live HOD Tester',
        'department': 'Mechanical Engineering',
        'password': 'LiveHodPass123!'
    })
    assert create_res.status_code == 200, f'Create HOD failed: {create_res.text}'
    uid = create_res.json()['user_id']
    print(f'    HOD created with User ID: {uid}')

    print('[2] Fetching deletion diagnostics for fresh HOD...')
    diag_clean = s.get(f'http://127.0.0.1:8000/api/v1/admin/hod-accounts/{uid}/deletion-check', headers=h).json()
    print(f'    can_delete: {diag_clean["can_delete"]}, action_type: {diag_clean["action_type"]}, recommended: {diag_clean["recommended_action"]}')
    assert diag_clean['can_delete'] is True

    print('[3] Updating HOD profile details via PUT...')
    edit_res = s.put(f'http://127.0.0.1:8000/api/v1/admin/hod-accounts/{uid}', headers=h, json={
        'full_name': 'Dr. Live HOD Tester (Senior)',
        'department': 'Robotics & Automation',
        'phone': '+91 9998887770'
    })
    assert edit_res.status_code == 200
    get_hod = s.get(f'http://127.0.0.1:8000/api/v1/admin/hod-accounts/{uid}', headers=h).json()
    print(f'    Updated full_name: {get_hod["full_name"]}, dept: {get_hod["department"]}')
    assert get_hod['full_name'] == 'Dr. Live HOD Tester (Senior)'

    print('[4] Deactivating HOD account...')
    deact = s.post(f'http://127.0.0.1:8000/api/v1/admin/hod-accounts/{uid}/deactivate', headers=h).json()
    print(f'    is_active: {deact["is_active"]}')
    assert deact['is_active'] is False

    print('[5] Reactivating HOD account...')
    ena = s.post(f'http://127.0.0.1:8000/api/v1/admin/hod-accounts/{uid}/enable', headers=h).json()
    print(f'    is_active: {ena["is_active"]}')
    assert ena['is_active'] is True

    print('[6] Simulating institutional dependency (Support Ticket)...')
    hod_login = s.post('http://127.0.0.1:8000/api/v1/auth/login', json={'username_or_email': f'hod_live_{ts}', 'password': 'LiveHodPass123!'}).json()
    hod_tok = hod_login['access_token']
    hod_h = {'Authorization': f'Bearer {hod_tok}'}
    tkt_res = s.post('http://127.0.0.1:8000/api/v1/hod/support/tickets', headers=hod_h, data={
        'title': 'Robotics Lab 3D Printer Fault',
        'description': 'Filament feeder mechanism jammed in lab unit 2.',
        'category': 'HARDWARE',
        'priority': 'HIGH'
    })
    assert tkt_res.status_code == 200, f'Create ticket failed: {tkt_res.text}'
    ticket_data = tkt_res.json()['ticket']
    tkt_num = ticket_data['ticket_number']
    print(f'    Created ticket: {tkt_num}')

    print('[7] Auditing deletion diagnostics with active institutional record...')
    diag_blocked = s.get(f'http://127.0.0.1:8000/api/v1/admin/hod-accounts/{uid}/deletion-check', headers=h).json()
    print(f'    can_delete: {diag_blocked["can_delete"]}, action_type: {diag_blocked["action_type"]}')
    print(f'    dependencies: {diag_blocked["dependencies"]}')
    assert diag_blocked['can_delete'] is False
    assert diag_blocked['action_type'] == 'DEACTIVATE_REQUIRED'

    print('[8] Attempting permanent deletion of HOD with active records...')
    del_blocked = s.delete(f'http://127.0.0.1:8000/api/v1/admin/hod-accounts/{uid}', headers=h)
    print(f'    Status: {del_blocked.status_code}, Detail: {del_blocked.json().get("detail")[:80]}...')
    assert del_blocked.status_code == 400

    print('[9] Cleaning up ticket and testing safe permanent deletion...')
    db = SessionLocal()
    db.query(TicketMessage).filter(TicketMessage.sender_user_id == uid).delete()
    db.query(SupportTicket).filter(SupportTicket.created_by_user_id == uid).delete()
    db.commit()
    db.close()

    del_ok = s.delete(f'http://127.0.0.1:8000/api/v1/admin/hod-accounts/{uid}', headers=h)
    print(f'    Status: {del_ok.status_code}, Message: {del_ok.json().get("message")}')
    assert del_ok.status_code == 200

    print('[10] Testing diagnostics for Faculty, Student, Super Admin...')
    fac_diag = s.get('http://127.0.0.1:8000/api/v1/admin/faculty/3/deletion-check', headers=h).json()
    print(f'    Faculty 3 (FAC01): can_delete={fac_diag["can_delete"]}, deps={fac_diag["dependencies"]}')
    assert fac_diag['can_delete'] is False

    st_diag = s.get('http://127.0.0.1:8000/api/v1/admin/students/1/deletion-check', headers=h).json()
    print(f'    Student 1: can_delete={st_diag["can_delete"]}, deps={st_diag["dependencies"]}')
    assert st_diag['can_delete'] is False

    self_diag = s.get(f'http://127.0.0.1:8000/api/v1/admin/users/{uid}/deletion-check', headers=h)
    assert self_diag.status_code == 404

    print('\n========================================')
    print(' ALL LIVE SERVER VERIFICATIONS PASSED! ')
    print('========================================')

if __name__ == '__main__':
    main()
