with open("app/main.py", "r", encoding="utf-8") as f:
    content = f.read()

target = """    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response"""

replacement = """    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response"""

if target not in content:
    target = target.replace("\n", "\r\n")
    replacement = replacement.replace("\n", "\r\n")

assert target in content, "target not found"
content = content.replace(target, replacement, 1)

with open("app/main.py", "w", encoding="utf-8") as f:
    f.write(content)

print("Successfully patched app/main.py")
