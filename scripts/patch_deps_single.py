with open('app/api/deps.py', 'r', encoding='utf-8') as f:
    c = f.read()

target = """    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )"""

replace = """    if getattr(user, 'is_deleted', False) or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled or has been removed",
        )"""

if target in c:
    c = c.replace(target, replace, 1)
    with open('app/api/deps.py', 'w', encoding='utf-8') as f:
        f.write(c)
    print("deps.py updated successfully!")
else:
    print("Target not found in deps.py!")
