with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    text = f.read()

old_str = "if (statusText) statusText.innerHTML = `<span class=\"text-danger\"><i class=\"fa-solid fa-circle-xmark mr-1\"></i> ${escapeHtml(err.message || 'APK upload failed')}</span>`;"
new_str = """const errMsg = err.message || 'APK upload failed';
        let displayMsg = errMsg;
        if (errMsg.includes('413') || errMsg.includes('Entity Too Large') || errMsg.includes('Failed to fetch') || (file && file.size > 25 * 1024 * 1024)) {
            displayMsg = 'Upload failed (Cloud gateway size limit for direct upload). Click \"Use Latest Workspace Build\" below instead.';
        }
        if (statusText) statusText.innerHTML = `<span class=\"text-danger\"><i class=\"fa-solid fa-circle-xmark mr-1\"></i> ${escapeHtml(displayMsg)}</span>`;"""

if old_str in text:
    text = text.replace(old_str, new_str, 1)
    with open('app/static/js/admin_app.js', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Patched admin_app.js successfully!")
else:
    print("old_str not found in admin_app.js")
