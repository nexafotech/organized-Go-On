#!/usr/bin/env python3
"""Force password rotation and revoke active sessions for specified GO-ON accounts.

Defaults to --dry-run (reads target users and prints count/usernames without DB commits).
Pass --apply to set:
  - force_password_change = True
  - session_token = "REVOKED"
  - password_changed_at = current UTC timestamp

Never prints passwords, hashed passwords, tokens, or secret strings.
Never writes credentials to disk.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_usernames(usernames_args: Sequence[str], file_path: Optional[str]) -> List[str]:
    ordered: List[str] = []
    seen: set[str] = set()

    def _add(raw: str) -> None:
        for part in raw.split(","):
            clean = part.strip()
            if not clean or clean.startswith("#"):
                continue
            key = clean.lower()
            if key not in seen:
                seen.add(key)
                ordered.append(clean)

    for arg in usernames_args:
        _add(arg)

    if file_path:
        p = Path(file_path)
        if not p.is_file():
            raise FileNotFoundError(f"Usernames file not found: {p}")
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            _add(line)

    return ordered


def force_password_reset(
    *,
    usernames: Iterable[str],
    apply: bool = False,
    database_url: Optional[str] = None,
    all_users: bool = False,
) -> dict:
    target_list = [u.strip() for u in usernames if u.strip()]
    if not all_users and not target_list:
        raise ValueError("Specify --usernames, --file, or --all-users")

    db_url = (database_url or os.environ.get("DATABASE_URL") or "").strip()
    if db_url:
        if db_url.startswith("postgres://"):
            db_url = db_url.replace("postgres://", "postgresql+psycopg://", 1)
        elif db_url.startswith("postgresql://") and "+psycopg" not in db_url:
            db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
        connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
        engine = create_engine(db_url, connect_args=connect_args)
        SessionMaker = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        close_engine = True
    else:
        from app.core.database import SessionLocal
        SessionMaker = SessionLocal
        engine = None
        close_engine = False

    from app.models.user import User

    session = SessionMaker()
    try:
        if all_users:
            matched_users = session.query(User).order_by(User.id.asc()).all()
            missing: List[str] = []
        else:
            lowered = [u.lower() for u in target_list]
            matched_users = (
                session.query(User)
                .filter(func.lower(User.username).in_(lowered))
                .order_by(User.id.asc())
                .all()
            )
            found_set = {u.username.lower() for u in matched_users}
            missing = [u for u in target_list if u.lower() not in found_set]

        now_utc = datetime.now(timezone.utc)
        affected_summaries = [
            {
                "id": u.id,
                "username": u.username,
                "role": u.role.value if hasattr(u.role, "value") else str(u.role),
            }
            for u in matched_users
        ]

        if apply:
            for u in matched_users:
                u.force_password_change = True
                u.session_token = "REVOKED"
                u.password_changed_at = now_utc
            session.commit()

        return {
            "mode": "APPLY" if apply else "DRY-RUN",
            "matched_count": len(matched_users),
            "updated_count": len(matched_users) if apply else 0,
            "missing_count": len(missing),
            "missing_usernames": missing,
            "accounts": affected_summaries,
        }
    finally:
        session.close()
        if close_engine and engine is not None:
            engine.dispose()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Flag listed GO-ON accounts for mandatory password change and revoke active sessions."
    )
    parser.add_argument(
        "--usernames",
        action="append",
        default=[],
        help="Username or comma-separated usernames (repeatable).",
    )
    parser.add_argument(
        "--file",
        default=None,
        help="Path to newline-separated file of usernames (blank lines and # comments ignored).",
    )
    parser.add_argument(
        "--all-users",
        action="store_true",
        help="Target every user row in the database.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply DB updates (default without --apply is --dry-run).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Explicit dry-run (default behavior).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if any requested username is missing.",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional override for DATABASE_URL env var.",
    )
    args = parser.parse_args(argv)

    apply_changes = bool(args.apply) and not bool(args.dry_run)

    try:
        usernames = [] if args.all_users else _load_usernames(args.usernames, args.file)
        summary = force_password_reset(
            usernames=usernames,
            apply=apply_changes,
            database_url=args.database_url,
            all_users=args.all_users,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(
        f"[{summary['mode']}] matched={summary['matched_count']} "
        f"updated={summary['updated_count']} missing={summary['missing_count']}"
    )
    for acct in summary["accounts"]:
        action = "revoked+reset_flagged" if apply_changes else "would_revoke+flag"
        print(f"  - id={acct['id']} username={acct['username']} role={acct['role']} status={action}")
    if summary["missing_usernames"]:
        print(f"  ! Unmatched usernames: {', '.join(summary['missing_usernames'])}")

    if args.strict and summary["missing_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
