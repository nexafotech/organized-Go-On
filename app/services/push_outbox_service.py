import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence
from sqlalchemy import and_, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.notification import (
    NotificationDeliveryStatus,
    NotificationLog,
    PushDeliveryJob,
    WebPushSubscription,
)
from app.services.web_push_service import WebPushService

logger = logging.getLogger(__name__)


class PushOutboxService:
    """
    Persistent DB-backed outbox for Web Push delivery.
    Guarantees:
    - Idempotent enqueueing via unique `idempotency_key` (`wp:{log_id}:{sub_id}`)
    - Non-blocking HTTP request handling (jobs execute in FastAPI BackgroundTasks + lifespan worker)
    - Exponential backoff retries on transient failures (429 / 5xx / timeout)
    - Scoped deactivation of only 404/410 expired endpoints without affecting other active devices
    """

    DEFAULT_MAX_ATTEMPTS = 4
    BACKOFF_BASE_SECONDS = 15
    BACKOFF_MAX_SECONDS = 300

    @staticmethod
    def build_idempotency_key(log_id: Optional[int], subscription_id: int, batch_key: Optional[str] = None) -> str:
        prefix = str(log_id) if log_id else (batch_key or uuid.uuid4().hex[:12])
        return f"wp:{prefix}:{subscription_id}"

    @staticmethod
    def compute_backoff_seconds(attempt_number: int) -> int:
        step = max(0, attempt_number - 1)
        return min(PushOutboxService.BACKOFF_MAX_SECONDS, PushOutboxService.BACKOFF_BASE_SECONDS * (2 ** step))

    @classmethod
    def enqueue_web_push_jobs(
        cls,
        db: Session,
        entries: Sequence[Dict[str, Any]],
        batch_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Idempotently inserts PENDING PushDeliveryJob rows.
        Each entry dict requires: user_id, subscription_id, title, body, and optional notification_log_id, data, tag, ttl, idempotency_key.
        """
        if not entries:
            return {"batch_id": batch_id, "enqueued": 0, "duplicates_skipped": 0, "job_ids": []}

        resolved_batch_id = batch_id or f"wpb_{uuid.uuid4().hex[:16]}"
        candidate_keys = []
        prepared = []
        now_utc = datetime.now(timezone.utc)

        for entry in entries:
            sub_id = int(entry["subscription_id"])
            log_id = entry.get("notification_log_id")
            idem_key = entry.get("idempotency_key") or cls.build_idempotency_key(
                log_id, sub_id, batch_key=resolved_batch_id
            )
            candidate_keys.append(idem_key)
            payload_obj = {
                "title": (entry.get("title") or "").strip(),
                "body": (entry.get("body") or "").strip(),
                "data": entry.get("data") or {},
                "tag": entry.get("tag"),
                "ttl": int(entry.get("ttl") or 86400),
            }
            prepared.append(
                {
                    "idempotency_key": idem_key[:128],
                    "batch_id": resolved_batch_id,
                    "notification_log_id": log_id,
                    "user_id": int(entry["user_id"]),
                    "channel": "web_push",
                    "subscription_id": sub_id,
                    "payload_json": json.dumps(payload_obj),
                    "max_attempts": int(entry.get("max_attempts") or cls.DEFAULT_MAX_ATTEMPTS),
                    "next_attempt_at": now_utc,
                }
            )

        existing_keys = set()
        if candidate_keys:
            rows = (
                db.query(PushDeliveryJob.idempotency_key)
                .filter(PushDeliveryJob.idempotency_key.in_(candidate_keys))
                .all()
            )
            existing_keys = {r[0] for r in rows}

        created_jobs: List[PushDeliveryJob] = []
        duplicates = 0
        seen_in_batch = set()

        for item in prepared:
            key = item["idempotency_key"]
            if key in existing_keys or key in seen_in_batch:
                duplicates += 1
                continue
            seen_in_batch.add(key)
            job = PushDeliveryJob(
                idempotency_key=key,
                batch_id=item["batch_id"],
                notification_log_id=item["notification_log_id"],
                user_id=item["user_id"],
                channel=item["channel"],
                subscription_id=item["subscription_id"],
                payload_json=item["payload_json"],
                status="PENDING",
                attempt_count=0,
                max_attempts=item["max_attempts"],
                next_attempt_at=item["next_attempt_at"],
                created_at=now_utc,
                updated_at=now_utc,
            )
            db.add(job)
            created_jobs.append(job)

        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            # Concurrent enqueue race: insert individually cleanly ignoring duplicates
            created_jobs = []
            for item in prepared:
                key = item["idempotency_key"]
                exists = db.query(PushDeliveryJob.id).filter(PushDeliveryJob.idempotency_key == key).first()
                if exists:
                    duplicates += 1
                    continue
                job = PushDeliveryJob(
                    idempotency_key=key,
                    batch_id=item["batch_id"],
                    notification_log_id=item["notification_log_id"],
                    user_id=item["user_id"],
                    channel=item["channel"],
                    subscription_id=item["subscription_id"],
                    payload_json=item["payload_json"],
                    status="PENDING",
                    attempt_count=0,
                    max_attempts=item["max_attempts"],
                    next_attempt_at=item["next_attempt_at"],
                    created_at=now_utc,
                    updated_at=now_utc,
                )
                db.add(job)
                try:
                    db.commit()
                    created_jobs.append(job)
                except IntegrityError:
                    db.rollback()
                    duplicates += 1

        for j in created_jobs:
            db.refresh(j)

        return {
            "batch_id": resolved_batch_id,
            "enqueued": len(created_jobs),
            "duplicates_skipped": duplicates,
            "job_ids": [j.id for j in created_jobs],
        }

    @classmethod
    def enqueue_for_notification_log(
        cls,
        db: Session,
        log: NotificationLog,
        title: str,
        body: str,
        data: Optional[Dict[str, Any]] = None,
        tag: Optional[str] = None,
        batch_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        subs = (
            db.query(WebPushSubscription)
            .filter(
                WebPushSubscription.user_id == log.user_id,
                WebPushSubscription.is_active == True,
            )
            .all()
        )
        if not subs:
            return {"batch_id": batch_id, "enqueued": 0, "duplicates_skipped": 0, "job_ids": [], "subscriptions_found": 0}
        entries = [
            {
                "notification_log_id": log.id,
                "user_id": log.user_id,
                "subscription_id": sub.id,
                "title": title,
                "body": body,
                "data": data or {},
                "tag": tag or f"goon-{log.id}",
            }
            for sub in subs
        ]
        res = cls.enqueue_web_push_jobs(db=db, entries=entries, batch_id=batch_id)
        res["subscriptions_found"] = len(subs)
        return res

    @staticmethod
    def _is_transient_failure(status_code: Optional[int], error_msg: str) -> bool:
        if status_code in (404, 410):
            return False
        if status_code in (408, 425, 429, 500, 502, 503, 504):
            return True
        if status_code is not None and 400 <= status_code < 500:
            return False
        low = (error_msg or "").lower()
        if "title and body must not be empty" in low or "invalid subscription" in low:
            return False
        return True

    @classmethod
    def process_pending_jobs(
        cls,
        db: Session,
        batch_size: int = 50,
        batch_id: Optional[str] = None,
        job_ids: Optional[Sequence[int]] = None,
    ) -> Dict[str, Any]:
        now_utc = datetime.now(timezone.utc)
        stale_cutoff = now_utc - timedelta(seconds=120)
        eligible_filter = or_(
            and_(
                PushDeliveryJob.status.in_(["PENDING", "RETRYING"]),
                PushDeliveryJob.next_attempt_at <= now_utc,
            ),
            and_(
                PushDeliveryJob.status == "PROCESSING",
                PushDeliveryJob.updated_at <= stale_cutoff,
            ),
        )
        q = db.query(PushDeliveryJob.id).filter(eligible_filter)
        if batch_id:
            q = q.filter(PushDeliveryJob.batch_id == batch_id)
        if job_ids:
            q = q.filter(PushDeliveryJob.id.in_(list(job_ids)))

        candidate_ids = [
            row[0]
            for row in q.order_by(PushDeliveryJob.next_attempt_at.asc(), PushDeliveryJob.id.asc())
            .limit(batch_size)
            .all()
        ]

        attempted = 0
        accepted = 0
        expired = 0
        retrying = 0
        failed = 0

        for jid in candidate_ids:
            claim_now = datetime.now(timezone.utc)
            claim_stale = claim_now - timedelta(seconds=120)
            claimed = (
                db.query(PushDeliveryJob)
                .filter(
                    PushDeliveryJob.id == jid,
                    or_(
                        and_(
                            PushDeliveryJob.status.in_(["PENDING", "RETRYING"]),
                            PushDeliveryJob.next_attempt_at <= claim_now,
                        ),
                        and_(
                            PushDeliveryJob.status == "PROCESSING",
                            PushDeliveryJob.updated_at <= claim_stale,
                        ),
                    ),
                )
                .update(
                    {"status": "PROCESSING", "updated_at": claim_now},
                    synchronize_session=False,
                )
            )
            db.commit()
            if claimed != 1:
                continue

            job = db.query(PushDeliveryJob).filter(PushDeliveryJob.id == jid).first()
            if not job:
                continue

            attempted += 1
            job.attempt_count = int(job.attempt_count or 0) + 1
            job.updated_at = datetime.now(timezone.utc)

            try:
                payload = json.loads(job.payload_json or "{}")
            except Exception:
                payload = {}

            sub = (
                db.query(WebPushSubscription)
                .filter(WebPushSubscription.id == job.subscription_id)
                .first()
                if job.subscription_id
                else None
            )
            if not sub or not sub.is_active:
                job.status = "EXPIRED"
                job.last_error = "Subscription missing or inactive"
                expired += 1
                db.commit()
                continue

            res = WebPushService.send_web_push(
                subscription=sub,
                title=payload.get("title") or "",
                body=payload.get("body") or "",
                data=payload.get("data") or {},
                tag=payload.get("tag"),
                ttl=int(payload.get("ttl") or 86400),
                db=db,
            )

            status_code = res.get("status_code")
            job.last_http_status = status_code

            if res.get("success"):
                now_done = datetime.now(timezone.utc)
                job.status = "ACCEPTED"
                job.accepted_at = now_done
                job.last_error = None
                job.updated_at = now_done
                accepted += 1
                if job.notification_log_id:
                    log = db.query(NotificationLog).filter(NotificationLog.id == job.notification_log_id).first()
                    if log and log.status in (
                        NotificationDeliveryStatus.STORED.value,
                        NotificationDeliveryStatus.NO_TOKEN.value,
                        NotificationDeliveryStatus.FAILED.value,
                    ):
                        log.status = NotificationDeliveryStatus.PROVIDER_ACCEPTED.value
                        log.error_message = None
            elif res.get("expired"):
                job.status = "EXPIRED"
                job.last_error = str(res.get("error") or "Subscription expired")[:500]
                expired += 1
            else:
                err_str = str(res.get("error") or "Web push dispatch failed")
                job.last_error = err_str[:500]
                if cls._is_transient_failure(status_code, err_str) and job.attempt_count < int(job.max_attempts or cls.DEFAULT_MAX_ATTEMPTS):
                    backoff = cls.compute_backoff_seconds(job.attempt_count)
                    job.status = "RETRYING"
                    job.next_attempt_at = datetime.now(timezone.utc) + timedelta(seconds=backoff)
                    retrying += 1
                else:
                    job.status = "FAILED"
                    failed += 1

            db.commit()

        return {
            "attempted": attempted,
            "accepted": accepted,
            "expired": expired,
            "retrying": retrying,
            "failed": failed,
        }

    @classmethod
    def drain_batch_in_background(cls, batch_id: str) -> Dict[str, Any]:
        """Safe background runner opening its own SQLAlchemy session."""
        from app.core.database import SessionLocal

        db = SessionLocal()
        try:
            return cls.process_pending_jobs(db=db, batch_size=500, batch_id=batch_id)
        except Exception as exc:
            logger.warning("[PushOutbox] Background batch %s failed: %s", batch_id, exc)
            return {"attempted": 0, "accepted": 0, "expired": 0, "retrying": 0, "failed": 0}
        finally:
            db.close()

    @staticmethod
    def get_batch_status(db: Session, batch_id: str) -> Dict[str, Any]:
        jobs = db.query(PushDeliveryJob).filter(PushDeliveryJob.batch_id == batch_id).all()
        counts = {"PENDING": 0, "RETRYING": 0, "PROCESSING": 0, "ACCEPTED": 0, "EXPIRED": 0, "FAILED": 0}
        for j in jobs:
            counts[j.status] = counts.get(j.status, 0) + 1
        total = len(jobs)
        pending_total = counts["PENDING"] + counts["RETRYING"] + counts["PROCESSING"]
        attempted = sum(1 for j in jobs if int(j.attempt_count or 0) > 0)
        return {
            "batch_id": batch_id,
            "total_jobs": total,
            "pending": counts["PENDING"],
            "retrying": counts["RETRYING"],
            "push_attempted": attempted,
            "push_service_accepted": counts["ACCEPTED"],
            "expired": counts["EXPIRED"],
            "failed": counts["FAILED"] + counts["EXPIRED"],
            "done": pending_total == 0,
        }
