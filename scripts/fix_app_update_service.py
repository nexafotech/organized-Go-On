with open('app/services/app_update_service.py', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace(
    'title = "A new go-On update is ready" if not release.is_mandatory else f"Critical go-On update required (v{release.version_name})"',
    'title = "A new Go-On update is ready" if not release.is_mandatory else f"Critical Go-On update required (v{release.version_name})"'
)
text = text.replace(
    'f"go-On version {release.version_name} is available. Update now to get the latest improvements and fixes."',
    'f"Go-On version {release.version_name} is available. Update now to get the latest improvements and fixes."'
)
text = text.replace(
    'else f"go-On version {release.version_name} is required to continue using the application. Tap to install now."',
    'else f"Go-On version {release.version_name} is required to continue using the application. Tap to install now."'
)

with open('app/services/app_update_service.py', 'w', encoding='utf-8', newline='') as f:
    f.write(text)
print("Updated app_update_service.py successfully.")
