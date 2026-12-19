path = 'tests/test_principal_admin_complete.py'
with open(path, 'r', encoding='utf-8') as f:
    code = f.read()

target = "client = TestClient(app)\n\n\n@pytest.fixture\ndef db_session():"
replacement = """client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def cleanup_after_suite():
    yield
    from scripts.clean_test_db_artifacts import clean
    clean()
    from scripts.seed_official_admin_roles import seed_official
    seed_official()


@pytest.fixture
def db_session():"""

code_norm = code.replace('\r\n', '\n')
if target in code_norm:
    code_norm = code_norm.replace(target, replacement, 1)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(code_norm)
    print("Patched test_principal_admin_complete.py successfully!")
else:
    print("Target not found")
