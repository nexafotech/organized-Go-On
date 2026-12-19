with open('tests/test_admin_app_updates.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = 'monkeypatch.setenv("ALLOW_NOTIFICATION_SIMULATION", "false")'
repl = 'monkeypatch.setenv("ALLOW_NOTIFICATION_SIMULATION", "false")\n    monkeypatch.setattr("app.services.fcm_service.FCMService.is_configured", lambda: False)'

if target in text:
    text = text.replace(target, repl, 1)
    with open('tests/test_admin_app_updates.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print('Patched successfully')
else:
    print('Target not found')
