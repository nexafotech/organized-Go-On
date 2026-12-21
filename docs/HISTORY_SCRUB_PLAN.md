# GO-ON Git History Secret Scrub Plan

**Important:** No Git history has been rewritten and no commits or files were deleted by automated hardening. Run this plan **only on a fresh mirror clone**, **strictly AFTER rotating every exposed secret**.

---

## 1. Exposed Commits & Files Identified

| Commit | Git Action | Exposed Path(s) | Remote Reachability Observed Locally |
|---|---|---|---|
| `6778995` | Added (`A`) | `ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS.xlsx` | **Pushed** — reachable from `origin/main`, `organized-go-on/main`, `organized-go-on/fix/ios-ipa-signing` |
| `7c2e16b` | Deleted (`D`) *(blob persists in parent `6778995`)* | `ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS.xlsx` | **Pushed** — reachable from `organized-go-on/main`, `organized-go-on/fix/ios-ipa-signing` |
| `99a051a` | Added (`A`) | `GO_ON_MASTER_CREDENTIALS_2026.csv`, `GO_ON_MASTER_CREDENTIALS_2026.xlsx`, `secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json`, `secrets/vapid_public_key.txt` | Local branches/tags only in cached tracking refs *(verify live remotes via Section 2)* |
| `bc6499d` | Deleted (`D`) *(blobs persist in `99a051a`)* | `GO_ON_MASTER_CREDENTIALS_2026.csv`, `GO_ON_MASTER_CREDENTIALS_2026.xlsx`, `secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json`, `secrets/vapid_public_key.txt` | Local audit branch only |
| `bcc6a59` | Deleted (`D`) *(blobs persist in `99a051a`)* | `GO_ON_MASTER_CREDENTIALS_2026.csv`, `GO_ON_MASTER_CREDENTIALS_2026.xlsx`, `secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json`, `secrets/vapid_public_key.txt` | Local release branch only |

| `99a051a` | Added (`A`) *(hardcoded Dev admin credential on line 9)* | `scripts/publish_release_live.py` | Local branches/tags only in cached tracking refs *(verify live remotes via Section 2)* |
| `c153f07` | Added (`A`) *(hardcoded Dev admin credential on line 9)* | `scripts/publish_release_live.py` | Local branches/tags only in cached tracking refs *(verify live remotes via Section 2)* |

*(Note: `HEAD` has already removed the credential files from tracking and replaced the hardcoded Dev admin credential in `scripts/publish_release_live.py` with required environment variables, and `.gitignore` ignores the credential files, but the historical Git object database still retains those blobs inside the commits listed above.)*

---

## 2. Confirm Remote Exposure Before Scrubbing (Do Not Assume — Verify)

> **CRITICAL:** If `main` or any `v2.3.1*` / `audit-complete-v2.3.1` tag has **ever** been pushed or shared outside this local machine (to GitHub, a fork, CI, a zip/bundle, or a collaborator clone), a local `git filter-repo` rewrite **cannot** erase the exposure on external copies. Rotation (Section 3, Step 1) is mandatory either way, and any externally pushed ref also requires force-pushing rewritten refs, purging GitHub PR/cache refs, and collaborator re-cloning.

**Baseline verified locally on `2026-12-21` (read-only `git ls-remote` + `git merge-base --is-ancestor` + reflogs):**
- `origin` (`https://github.com/nexafotech/go-on-app.git`): `refs/heads/main` @ `449cff3` (`10/20/2026`), **0 tags**.
- `organized-go-on` (`https://github.com/nexafotech/organized-Go-On.git`): `refs/heads/main` @ `f9e1508` (`10/24/2026`), `refs/heads/fix/ios-ipa-signing` @ `51b7550`, and only 2 tags (`v2.2.2-ios`, `v2.2.6`).
- **Confirmed NOT pushed to `origin` or `organized-go-on`:** local `main` (`082d7ca`), commits `99a051a` and `c153f07`, `scripts/publish_release_live.py`, and all `audit-complete-v2.3.1`, `v2.3.1-rc1..rc4`, `v2.3.1..v2.3.1-final7`, and `v2.3.1-release` tags. *(Commits `6778995` and `7c2e16b` in Section 1 were pushed earlier to `449cff3` / `f9e1508`.)*

Before running `git filter-repo`, re-run these read-only checks and confirm with the owner/team that **no one** has pushed `main` or these tags to any other remote, mirror, archive, or CI cache:

```bash
# 1. List configured remotes and query live remote refs directly (read-only)
git remote -v
git ls-remote origin
git ls-remote organized-go-on

# 2. Refresh remote-tracking metadata without altering local branches
git fetch --all --prune

# 3. Check which remote branches/tags contain each historical commit (expect empty for 99a051a, c153f07, 082d7ca)
for sha in 6778995 7c2e16b 99a051a bc6499d bcc6a59 c153f07 082d7ca; do
  echo "=== $sha ==="
  git branch -r --contains "$sha"
  git tag --contains "$sha"
done

# 4. Inspect every local ref (including non-standard refs like refs/codex/* or refs/original/*)
git show-ref
```

Also inspect GitHub **Settings -> Webhooks / Forks / Deploy Keys / GitHub Actions artifacts** if commits reached a remote, because forks or cached CI artifacts survive history rewrites.

---

## 3. Mandatory Execution Order

**ALWAYS execute in this exact order:**

1. **STEP 1 — ROTATE FIRST:** Rewriting Git history does **not** revoke secrets already copied, pulled, cached by mirrors/CDNs, or cloned by collaborators. Before touching Git history:
   - Revoke & delete Firebase Admin SDK service account key (`secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json`) in Firebase Console and generate a fresh key stored outside Git.
   - Regenerate the Web Push VAPID keypair (`VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY`) and set the new pair in Catalyst production env vars.
   - Force password rotation for every real account listed in `ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS.xlsx` and `GO_ON_MASTER_CREDENTIALS_2026.*`.
   - Rotate the Development backend `admin` account password hardcoded in historical `scripts/publish_release_live.py` (commits `99a051a` and `c153f07`, line 9) and revoke active `admin` sessions before scrubbing Git history.
   - Set a new production `SECRET_KEY` (`>= 32` chars) to invalidate all historical JWTs.
2. **STEP 2 — SCRUB SECOND:** Once all exposed credentials are dead, purge the blobs from Git history using `git filter-repo` (never `git filter-branch`) on a fresh `--mirror` clone, then force-push all branches/tags if shared on GitHub.

---

## 4. Exact `git filter-repo` Commands (Run on a Fresh Mirror Clone)

Install `git-filter-repo` (outside the app repo, e.g. `pipx install git-filter-repo` or `pip install git-filter-repo`), then run against a **fresh mirror clone** (back up your workspace folder first!):

```bash
# 1. Create a fresh mirror clone from the upstream or local bare repo into a temporary folder
git clone --mirror "E:/Go-On project" /tmp/goon-scrub.git
# (Or if scrubbing an existing remote directly: git clone --mirror https://github.com/nexafotech/go-on-app.git /tmp/goon-scrub.git)

cd /tmp/goon-scrub.git

# 2. Keep a pre-scrub local backup bundle outside the workspace
git bundle create /tmp/goon-pre-scrub-backup.bundle --all

# 3. Create the path removal list
cat > /tmp/paths-to-purge.txt <<'EOF'
ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS.xlsx
GO_ON_MASTER_CREDENTIALS_2026.csv
GO_ON_MASTER_CREDENTIALS_2026.xlsx
secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json
secrets/vapid_public_key.txt
secrets/
EOF

# 4. Run git filter-repo to purge those paths from all commits, branches, and tags
git filter-repo --invert-paths --paths-from-file /tmp/paths-to-purge.txt --force

# Note on scripts/publish_release_live.py:
# HEAD removes the hardcoded Dev admin password in favor of env vars, so do NOT
# delete scripts/publish_release_live.py from HEAD; instead scrub the rotated-out
# historical password literal using --replace-text on a fresh mirror clone:
#   printf '%s==>REMOVED_ROTATED_SECRET\n' '<OLD_ROTATED_DEV_ADMIN_PASSWORD>' > /tmp/replace-secrets.txt
#   git filter-repo --replace-text /tmp/replace-secrets.txt --force
#   rm -f /tmp/replace-secrets.txt
# (Or add scripts/publish_release_live.py to paths-to-purge.txt and re-commit the clean HEAD version.)

# 5. Verify tags after rewrite (CRITICAL for v2.3.1-rc1..rc4, audit-complete-v2.3.1, v2.3.1..v2.3.1-final7, v2.3.1-release)
# - `v2.3.1-rc1`..`v2.3.1-rc4`, `audit-complete-v2.3.1`, `v2.3.1`, `v2.3.1-final`..`v2.3.1-final6`,
#   and `v2.3.1-release` are annotated tag objects; `v2.3.1-final7` is a lightweight tag.
# - Running `git filter-repo` across the full mirror clone (WITHOUT restricting `--refs` to branches)
#   automatically rewrites tag targets to the new commit SHAs (and strips GPG signatures if signed).
# - If `--refs` was restricted or any tag still resolves to an old pre-scrub commit SHA, that tag
#   keeps the unrewritten history alive! Verify every tag against `filter-repo/commit-map` and
#   re-create any unmapped/dangling tag onto its rewritten commit SHA before running `git gc`:
git for-each-ref --format='%(refname:short) | type=%(objecttype) | target=%(*objectname) | obj=%(objectname)' refs/tags
# Confirm NO tag (and NO branch/custom ref such as refs/codex/*) still contains the purged paths/secrets:
git log --all --name-only --pretty=format: \
  -- ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS.xlsx \
     GO_ON_MASTER_CREDENTIALS_2026.csv \
     GO_ON_MASTER_CREDENTIALS_2026.xlsx \
     secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json \
     secrets/vapid_public_key.txt | sort -u
# If any tag still points to an old pre-scrub commit <old_sha> mapped to <new_sha> in .git/filter-repo/commit-map:
#   Annotated tag:   git tag -fa <tag_name> <new_sha> -m "<preserve original tag message>"
#   Lightweight tag: git tag -f <tag_name> <new_sha>
# Also verify `git rev-parse --verify main` and `git show --no-patch v2.3.1-release` point to rewritten SHAs.

# 6. Run aggressive garbage collection locally (only after verifying zero tags/refs point to pre-scrub SHAs)
git reflog expire --expire=now --all
git gc --prune=now --aggressive
```

### Pushing Rewritten History to Remotes (Only When Ready & Collaborators Coordinated)
*(Note: `git filter-repo` removes `origin` automatically as a safety guard.)*

```bash
cd /tmp/goon-scrub.git
git remote add origin https://github.com/nexafotech/go-on-app.git
git remote add organized-go-on https://github.com/nexafotech/organized-Go-On.git

# Force-push rewritten branches and tags (repeat for any remote containing those commits)
git push --force --all origin
git push --force --tags origin

git push --force --all organized-go-on
git push --force --tags organized-go-on
```

Also ask GitHub Support (or delete/recreate closed PR refs `refs/pull/*` if PRs referenced those commits) if GitHub cached unreachable blobs.

---

## 5. Collaborator Re-Clone Instructions (Copy & Send After Force-Push)

After force-pushing rewritten history, **nobody should run `git pull` or merge** from an old clone — doing so re-introduces the purged secret commits into the rewritten tree. Send this notice to every developer/CI runner:

> **Action Required — Git History Cleaned (Do Not `git pull`)**
> We rewrote Git history to permanently purge legacy credential/secret files after rotating all keys.
> Do **not** pull, rebase, or merge from any old local clone.
> 1. Back up any local uncommitted work (`git diff > ~/wip.patch`) from your old folder, then rename/archive the old clone.
> 2. Take a fresh clone:
>    `git clone <REPO_URL>`
> 3. Re-install the secret-blocking pre-commit hook:
>    `git config core.hooksPath scripts/hooks` *(or copy `scripts/hooks/pre-commit-secrets.sh` to `.git/hooks/pre-commit`)*
> 4. Delete old local clones and reset any CI build caches.

---

## 6. Ongoing Prevention

Enable the pre-commit secret guard in every developer clone (see [`scripts/hooks/pre-commit-secrets.sh`](../scripts/hooks/pre-commit-secrets.sh)):

```bash
cp scripts/hooks/pre-commit-secrets.sh .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```
