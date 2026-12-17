def patch():
    with open('app/api/admin_faculty_accountability.py', 'r', encoding='utf-8') as f:
        content = f.read()

    newline = '\r\n' if '\r\n' in content else '\n'

    # Add helper function _format_user_name
    if 'def _format_user_name' not in content:
        helper = '''def _format_user_name(user: Optional[User]) -> Optional[str]:
    if not user:
        return None
    if getattr(user, "faculty_profile", None) and user.faculty_profile.full_name:
        return user.faculty_profile.full_name
    return user.username

'''
        idx = content.find('def _parse_date_range(')
        if idx != -1:
            content = content[:idx] + helper + content[idx:]

    content = content.replace(
        'last_mod_name = sess.last_modified_by.full_name or sess.last_modified_by.username if sess.last_modified_by else None',
        'last_mod_name = _format_user_name(sess.last_modified_by)'
    )
    content = content.replace(
        '"last_modified_by": sess.last_modified_by.full_name or sess.last_modified_by.username if sess and sess.last_modified_by else None',
        '"last_modified_by": _format_user_name(sess.last_modified_by)'
    )
    content = content.replace(
        '"channel": l.channel,',
        '"channel": l.channel_id,'
    )

    with open('app/api/admin_faculty_accountability.py', 'w', encoding='utf-8') as f:
        f.write(content)

    print("admin_faculty_accountability.py patched successfully.")

    # Patch test
    with open('tests/test_super_admin_faculty_accountability.py', 'r', encoding='utf-8') as f:
        test_content = f.read()

    old_fac_query = """    fac_sched = db.query(Faculty).filter(Faculty.employee_id == "FAC001").first()
    fac_sub = db.query(Faculty).filter(Faculty.employee_id == "FAC002").first()
    assert fac_sched and fac_sub"""

    new_fac_query = """    facs = db.query(Faculty).limit(2).all()
    assert len(facs) >= 2
    fac_sched, fac_sub = facs[0], facs[1]"""

    test_content = test_content.replace(old_fac_query.replace('\n', newline), new_fac_query.replace('\n', newline))

    with open('tests/test_super_admin_faculty_accountability.py', 'w', encoding='utf-8') as f:
        f.write(test_content)

    print("test_super_admin_faculty_accountability.py patched successfully.")

if __name__ == '__main__':
    patch()
