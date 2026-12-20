"""Tests verifying scripts/hooks/pre-commit-secrets.sh blocks secret files/content and allows clean commits."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOK_SCRIPT = REPO_ROOT / "scripts" / "hooks" / "pre-commit-secrets.sh"


def _find_git_bash() -> str | None:
    for c in (r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")):
        if c and os.path.exists(c):
            return c
    return None


@pytest.mark.skipif(_find_git_bash() is None, reason="bash not available")
def test_pre_commit_secrets_hook_blocks_secrets_and_allows_clean_commit():
    bash = _find_git_bash()
    assert bash is not None

    with tempfile.TemporaryDirectory(prefix="goon_hook_test_") as tmp:
        repo = Path(tmp)
        env = os.environ.copy()
        env["MSYS_NO_PATHCONV"] = "1"

        def run_git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
            return subprocess.run(
                ["git", "-C", str(repo), *args],
                env=env,
                capture_output=True,
                text=True,
                check=check,
                timeout=20,
            )

        run_git("init")
        run_git("config", "user.email", "test@synthetic.local")
        run_git("config", "user.name", "Hook Tester")

        # Install the hook cleanly into .git/hooks/pre-commit
        hook_dest = repo / ".git" / "hooks" / "pre-commit"
        shutil.copy2(HOOK_SCRIPT, hook_dest)

        # Normalize to LF + executable via bash and commit a safe baseline file first
        normal_file = repo / "app.py"
        normal_file.write_text("print('hello safe commit')\n", encoding="utf-8")
        run_git("add", "app.py")
        ok = run_git("commit", "-m", "chore: normal clean commit", check=False)
        assert ok.returncode == 0, ok.stdout + ok.stderr

        # 1) Block fake Google API key literal added to tracked source file
        leaky_api = repo / "leaky_config.py"
        # Build token dynamically so static scans don't treat this test fixture as a real key
        fake_key = "AIza" + "SyRealLeakTestKey1234567890abcdefghij"
        leaky_api.write_text(f'API_KEY = "{fake_key}"\n', encoding="utf-8")
        run_git("add", "leaky_config.py")
        blocked_api = run_git("commit", "-m", "should block api key", check=False)
        assert blocked_api.returncode != 0
        assert "BLOCKED [google-api-key]" in blocked_api.stderr
        run_git("reset", "HEAD", "--", "leaky_config.py")
        leaky_api.unlink()

        # 2) Block PEM private key header
        leaky_pem = repo / "app.py"
        leaky_pem.write_text("KEY = '''\n-----BEGIN RSA PRIVATE KEY-----\nMIIE...\n'''\n", encoding="utf-8")
        run_git("add", "app.py")
        blocked_pem = run_git("commit", "-m", "should block private key", check=False)
        assert blocked_pem.returncode != 0
        assert "BLOCKED [private-key-header]" in blocked_pem.stderr
        run_git("reset", "HEAD", "--", "app.py")
        run_git("checkout", "--", "app.py")

        # 3) Block service-account JSON content even with benign filename
        sa_fake = repo / "config_dump.json"
        sa_fake.write_text('{\n  "type": "service_account",\n  "project_id": "demo"\n}\n', encoding="utf-8")
        run_git("add", "config_dump.json")
        blocked_sa = run_git("commit", "-m", "should block service account", check=False)
        assert blocked_sa.returncode != 0
        assert "BLOCKED [service-account-json]" in blocked_sa.stderr
        run_git("reset", "HEAD", "--", "config_dump.json")
        sa_fake.unlink()

        # 4) Block sensitive filename matching .gitignore secret patterns (.env / key.properties / .jks)
        for fname in (".env", "key.properties", "release.jks"):
            fpath = repo / fname
            fpath.write_text("placeholder=1\n", encoding="utf-8")
            run_git("add", "-f", fname)
            blocked_fn = run_git("commit", "-m", f"should block {fname}", check=False)
            assert blocked_fn.returncode != 0, f"{fname} was NOT blocked"
            assert "BLOCKED [secret-filename]" in blocked_fn.stderr
            run_git("reset", "HEAD", "--", fname)
            fpath.unlink()

        # 5) Verify normal commit STILL succeeds after rejections
        readme = repo / "README.txt"
        readme.write_text("Safe release documentation\n", encoding="utf-8")
        run_git("add", "README.txt")
        ok2 = run_git("commit", "-m", "docs: add safe readme", check=False)
        assert ok2.returncode == 0, ok2.stdout + ok2.stderr
