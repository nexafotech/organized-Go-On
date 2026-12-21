# GO-ON `v2.3.3` (`2.3.3+45`) — `main` Branch Status, Review, Fast-Forward & Rollback Commands

> **Status:**
> - `main` remains untouched at **`082d7ca`** (local tag **`v2.3.1-release`**; pre-merge backup tag **`backup-before-v2.3.1-merge`** at **`f9e1508`**).
> - Release candidate branch **`release/v2.3.3-final`** carries WP1–WP4 (`fix/web-notifications-bulkimport-ui` @ `d3295a5`), the `2.3.3+45` version bump & CDN-free rebuilt `client/` bundle (`95/95` SHA-256 matched), the PostgreSQL INT4 login guard & institutional snapshot verification (`4b8d39d`), the hardened runtime tracked-file Secrets preflight scan (`30f674b`), and the aligned [`release_artifacts/v2.3.3/`](./release_artifacts/v2.3.3/) release package.
> - Nothing has been pushed, deployed, published, rotated, or rewritten in Git history.

---

## 1. Verify Current Local Refs (Before Merging)

```powershell
git rev-parse --short main                                   # expect 082d7ca
git rev-parse --short 'v2.3.1-release^{commit}'              # expect 082d7ca
git rev-parse --short 'backup-before-v2.3.1-merge^{commit}'  # expect f9e1508
git rev-parse --short release/v2.3.2-hardening               # expect 58f2bbf
git rev-parse --short release/v2.3.4-ops                     # expect b94b365
git rev-parse --short release/v2.3.4-final                   # expect ca834a3
git rev-parse --short release/v2.3.5-readiness               # expect 1e7bbb4
git rev-parse --short fix/web-notifications-bulkimport-ui      # expect d3295a5
git rev-parse --short release/v2.3.3-final
```

---

## 2. Review Changes Before Fast-Forwarding `main`

```powershell
git log --oneline main..release/v2.3.3-final
git diff --stat main..release/v2.3.3-final
git diff main..release/v2.3.3-final
```

---

## 3. Fast-Forward `main` to `release/v2.3.3-final` & Create Annotated Tag `v2.3.3`

> **Safety rule:** Never run `git checkout main`, `git reset --hard`, or `git clean` inside `E:\originalam` if uncommitted owner workspace files (`client/*`, `release/*.apk`, etc.) are present there. Use a temporary dedicated worktree:

```powershell
# 1. Open main in a temporary worktree
git worktree add E:\originalam_main_ff main

# 2. Fast-forward main to release/v2.3.3-final (fails safely if non-FF)
git -C E:\originalam_main_ff merge --ff-only release/v2.3.3-final

# 3. Verify main points to release/v2.3.3-final
git -C E:\originalam_main_ff rev-parse main
git rev-parse release/v2.3.3-final

# 4. Create the annotated release tag v2.3.3 on main
git tag -a v2.3.3 -m "GO-ON v2.3.3 (build 45) hardened + web notifications/outbox/UI release" main

# 5. Clean up the temporary worktree
git worktree remove E:\originalam_main_ff

# 6. Verify tag and branch locally
git show --no-patch v2.3.3
```

---

## 4. Roll Back `main` Safely (If Needed Locally)

```powershell
# Option A — Roll back main to v2.3.1-release (082d7ca):
git branch -f main 'v2.3.1-release^{commit}'
git rev-parse --short main

# Option B — Roll back main to pre-v2.3.1 backup (f9e1508):
git branch -f main 'backup-before-v2.3.1-merge^{commit}'
git rev-parse --short main
```

---

## 5. Next Steps Before Publishing

Follow [`docs/GO_NO_GO.md`](./docs/GO_NO_GO.md), [`docs/DEPLOY_RUNBOOK.md`](./docs/DEPLOY_RUNBOOK.md), and [`docs/OWNER_ACTIONS.md`](./docs/OWNER_ACTIONS.md).
