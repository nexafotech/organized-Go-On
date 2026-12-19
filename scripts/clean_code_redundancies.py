with open("app/api/deps.py", "r", encoding="utf-8") as f:
    text = f.read()

dup_block = """    # 2. Check Cookie if header is missing
    elif settings.COOKIE_NAME in request.cookies:
        token = request.cookies.get(settings.COOKIE_NAME)
    elif "am_token" in request.cookies:
        token = request.cookies.get("am_token")
    # 3. Check Query Param (for authenticated media / <img> elements)
    elif "token" in request.query_params:
        token = request.query_params.get("token")
    elif "am_token" in request.cookies:
        token = request.cookies.get("am_token")
    # 3. Check Query Param (for authenticated media / <img> elements)
    elif "token" in request.query_params:
        token = request.query_params.get("token")
    elif "am_token" in request.cookies:
        token = request.cookies.get("am_token")
    # 3. Check Query Param (for authenticated media / <img> elements)
    elif "token" in request.query_params:
        token = request.query_params.get("token")
    elif "am_token" in request.cookies:
        token = request.cookies.get("am_token")
    # 3. Check Query Param (for authenticated media / <img> elements)
    elif "token" in request.query_params:
        token = request.query_params.get("token")
    elif "am_token" in request.cookies:
        token = request.cookies.get("am_token")
    # 3. Check Query Param (for authenticated media / <img> elements)
    elif "token" in request.query_params:
        token = request.query_params.get("token")"""

clean_block = """    # 2. Check Cookie if header is missing
    elif settings.COOKIE_NAME in request.cookies:
        token = request.cookies.get(settings.COOKIE_NAME)
    elif "am_token" in request.cookies:
        token = request.cookies.get("am_token")
    # 3. Check Query Param (for authenticated media / <img> elements)
    elif "token" in request.query_params:
        token = request.query_params.get("token")"""

text = text.replace(dup_block.replace("\r\n", "\n"), clean_block.replace("\r\n", "\n"))
text = text.replace(dup_block, clean_block)

with open("app/api/deps.py", "w", encoding="utf-8") as f:
    f.write(text)

# Also clean up student.py duplicate clear_student_photos_dir
with open("app/api/student.py", "r", encoding="utf-8") as f:
    stext = f.read()

dup_reset = """    clear_student_photos_dir(student.roll_number)
    clear_student_photos_dir(student.roll_number)
    clear_student_photos_dir(student.roll_number)"""

clean_reset = """    clear_student_photos_dir(student.roll_number)"""

stext = stext.replace(dup_reset.replace("\r\n", "\n"), clean_reset.replace("\r\n", "\n"))
stext = stext.replace(dup_reset, clean_reset)

with open("app/api/student.py", "w", encoding="utf-8") as f:
    f.write(stext)

print("SUCCESS: Cleaned up deps.py and student.py")
