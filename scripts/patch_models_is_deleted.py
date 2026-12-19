def patch_models():
    # 1. Patch user.py
    with open('app/models/user.py', 'r', encoding='utf-8') as f:
        u_code = f.read()

    u_target = "    avatar_id = Column(String(50), nullable=True)\n    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))"
    u_replace = "    avatar_id = Column(String(50), nullable=True)\n    is_deleted = Column(Boolean, default=False, nullable=False, index=True)\n    deleted_at = Column(DateTime, nullable=True)\n    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))"

    if u_target in u_code:
        u_code = u_code.replace(u_target, u_replace, 1)
        print("Patched User model in app/models/user.py")

    fac_target = "    avatar_id = Column(String(50), nullable=True)\n    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))\n\n    user = relationship(\"User\", back_populates=\"faculty_profile\")"
    fac_replace = "    avatar_id = Column(String(50), nullable=True)\n    is_deleted = Column(Boolean, default=False, nullable=False, index=True)\n    deleted_at = Column(DateTime, nullable=True)\n    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))\n\n    user = relationship(\"User\", back_populates=\"faculty_profile\")"

    if fac_target in u_code:
        u_code = u_code.replace(fac_target, fac_replace, 1)
        print("Patched Faculty model in app/models/user.py")

    with open('app/models/user.py', 'w', encoding='utf-8') as f:
        f.write(u_code)

    # 2. Patch student.py
    with open('app/models/student.py', 'r', encoding='utf-8') as f:
        s_code = f.read()

    s_target = "    avatar_id = Column(String(50), nullable=True)\n    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))"
    s_replace = "    avatar_id = Column(String(50), nullable=True)\n    is_deleted = Column(Boolean, default=False, nullable=False, index=True)\n    deleted_at = Column(DateTime, nullable=True)\n    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))"

    if s_target in s_code:
        s_code = s_code.replace(s_target, s_replace, 1)
        print("Patched Student model in app/models/student.py")

    with open('app/models/student.py', 'w', encoding='utf-8') as f:
        f.write(s_code)

if __name__ == '__main__':
    patch_models()
