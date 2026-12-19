with open('tests/test_admin_app_updates.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = 'monkeypatch.setattr("app.services.fcm_service.FCMService.is_configured", lambda: False)'
repl = 'monkeypatch.setattr("app.services.fcm_service.get_firebase_app", lambda: None)'

if target in text:
    text = text.replace(target, repl, 1)
    with open('tests/test_admin_app_updates.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print('Updated monkeypatch to get_firebase_app')
else:
    print('Target not found')
