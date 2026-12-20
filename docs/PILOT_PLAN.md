# GO-ON Classroom Photo Pilot & Single-Department Rollout Plan

Controlled field validation plan prior to institution-wide deployment of **GO-ON** (`v2.3.1+43`, batch photo face recognition + manual attendance).
Use ID-only logs throughout (`student_id` / numeric register IDs). **Never** store real student names, phone numbers, email addresses, or raw pilot photos inside Git.

---

## Phase 1 — Consented Classroom Photo Pilot (Recognition Accuracy & Safety Gate)

### 1. Informed Consent & Data Hygiene
- Collect signed consent from participating students and faculty before capturing any classroom photograph.
- Include explicit retention terms: pilot images live only on authorized test devices and must be permanently deleted within 7 days after pilot evaluation closes.
- Declining consent must carry zero attendance or grading penalty; manual marking remains always available.

### 2. Controlled Test Matrix
Enroll `20–30` consented students in a single pilot section, plus `2–3` **unenrolled volunteers (`UNKNOWN`)** to test negative rejection.

| Test Dimension | Scenarios Covered | Minimum Photo Count | Pass Expectation |
|---|---|---|---|
| **Lighting** | Bright front daylight, standard fluorescent, dim corner, window backlit | `3` per lighting type (`12` total) | `0` false identities; unrecognized remain `UNMARKED` |
| **Camera Angles & Seating** | Front center, left `30°`, right `30°`, front row vs rear row | `6` across positions | Match distance/occlusion drop recorded clearly |
| **Appearance Variations** | Spectacles/glasses on vs off, mild head tilt | `4` mixed shots | `0` cross-student misidentifications |
| **Occlusion / Masks** | Partial occlusion / face mask (`>= 50%` covered) | `3` shots | Either match correct student cleanly or stay `UNMARKED` (`0` wrong identity) |
| **Lookalikes / Twins (if present)** | Pair enrolled lookalike students/siblings side-by-side & solo | `3` shots (solo A, solo B, together) | **Zero (`0`) swapped identities**; hold recognition disabled for that class if ambiguous |
| **Unenrolled Subjects (`UNKNOWN`)** | Unenrolled volunteers mixed into class + empty/visitor-only shot | `3–5` shots | **`0` false accepts** against enrolled class roster |

### 3. Mismatch & False-Reject Log Template (IDs Only — Store Outside Git)

Record every pilot batch run in an untracked local CSV (compatible with `scripts/pilot_photo_eval.py`):

```csv
photo_id,student_present_in_photo_ids,system_recognised_ids,seconds_taken,notes
P01,S101;S102;S103,S101;S102,2.4,bright_front_glasses_off
P02,S101;UNKNOWN,S101,1.9,backlit_left30_1_unknown
P03,S104;S105,S104,2.8,masked_partial_occlusion
```

And maintain a dedicated **Mismatch / False-Reject Incident Log** alongside it (local only, no names):

| Timestamp | `photo_id` | Outcome Type (`FALSE_ACCEPT` / `FALSE_REJECT`) | Expected ID(s) | System Returned ID(s) | Condition (Lighting / Angle / Glasses / Mask) | Immediate Action Taken |
|---|---|---|---|---|---|---|
| `YYYY-MM-DD HH:MM` | `P__` | `FALSE_ACCEPT` / `FALSE_REJECT` | `S___` | `S___` or `NONE` | *e.g. backlit, 30°, glasses* | *Switched to manual; paused auto-match if `FALSE_ACCEPT`* |

Run automated metric scoring after each session:
```bash
python scripts/pilot_photo_eval.py \
  --csv /secure/pilot/pilot_results.csv \
  --min-recognition-rate 0.85 \
  --max-false-accepts 0 \
  --max-avg-seconds 5.0 \
  --max-p95-seconds 10.0 \
  --require-unknown-reject
```

### 4. Phase 1 Acceptance Criteria & Mandatory Stop Rule
- **Wrong-identity (False Accept) tolerance: STRICTLY `0` across ALL photos.**
- **Immediate Stop Trigger:** If **even 1 wrong student identity** occurs (`FALSE_ACCEPT >= 1`), **immediately stop using batch photo auto-match for attendance**, switch the session to manual marking, log the incident in the table above, and report `NO-GO` until diagnosed and re-tested at `0` false accepts.
- Unrecognized faces must **always** remain `UNMARKED` (never auto-marked `Absent` without explicit faculty confirmation via `"Mark All Remaining as Absent"`).

---

## Phase 2 — 1-to-2 Week Single-Department Pilot Rollout

### 1. Pilot Scope
- **Duration:** 1–2 teaching weeks (`5–10` instructional days).
- **Population:** `1` department (`2–4` class sections), `1` HOD, `3–5` teaching faculty / class advisors, opted-in student sections, monitored by `1` Principal viewer & `1` Super Admin operator.
- **Platforms:** Signed production Android APK + self-hosted Flutter Web portal against managed PostgreSQL (`ENVIRONMENT=production`).

### 2. Daily Operational Checklist
#### Faculty & Class Advisors
- [ ] Open scheduled period / My Teaching session and confirm roster loads cleanly (`< 2s`, no stuck spinners).
- [ ] Run manual marking or batch photo workflow; confirm unrecognized students stay `UNMARKED` until `"Mark All Remaining as Absent"` confirmation + submit.
- [ ] Reopen submitted session and confirm saved counts remain identical (including after portrait/landscape rotation).
- [ ] Immediately log any `FALSE_ACCEPT` (stop auto-match), timeout, or error toast with screen name & timestamp.

#### HOD & Operations Lead
- [ ] Verify HOD `Overview`, `My Teaching`, `Students`, and `Timetable` reflect submitted classes accurately and match Faculty + Student counts `100%`.
- [ ] Export daily HOD & Principal PDF/Excel reports and verify crisp `< 2s` generation with zero garbled symbols (`<`, `>`, `&`).
- [ ] Spot-check push notifications on 2 Android devices + 1 desktop browser tab.
- [ ] Run the aggregate pilot monitoring script daily (prints ID-free aggregates only):
  ```bash
  GOON_PILOT_DATABASE_URL="$PROD_READONLY_DB_URL" \
    python scripts/pilot_daily_report.py \
      --department "<PILOT_DEPT>" \
      --start-date YYYY-MM-DD \
      --end-date YYYY-MM-DD \
      --log-file /var/log/goon/app.log
  ```

### 3. End-of-Pilot Faculty Feedback Questions (Anonymous)
1. Overall speed & responsiveness vs previous attendance workflow? (`1–5`)
2. Any stuck loaders, lost attendance marks, or unexpected logouts? (`Yes/No` + screen)
3. Clarity of batch photo results, `UNMARKED` counters, and `"Mark All Remaining as Absent"` confirmation? (`1–5`)
4. Ease of use on mobile in both portrait and landscape orientations? (`1–5`)
5. Top pain point or blocker before scaling to other departments?

### 4. Institution-Wide Go / No-Go Gate

| Gate Criterion | **GO** (Approve Multi-Department Expansion) | **NO-GO** (Hold & Remediate) |
|---|---|---|
| **Wrong-identity recognitions** | **`0`** confirmed false accepts over full 1–2 week pilot | **`>= 1`** confirmed false accept |
| **Attendance integrity / sync** | **`0`** lost/corrupted marks; `100%` parity across Faculty, HOD, Principal, Student | Any cross-class write or panel mismatch |
| **Server reliability (`5xx`)** | `< 0.5%` HTTP 5xx (target `0` over final 5 consecutive teaching days) | Any recurring `500` on login, attendance submit, or PDF export |
| **Security & release readiness** | P0 secrets rotated, managed PostgreSQL verified (`backup_db.sh` tested), release keystore & SPKI pinning active | Any P0 blocker open or debug keystore used |
| **Pilot usability** | Faculty average rating `>= 4.0 / 5.0` with zero unresolved critical blockers | Unresolved blocking UX defect |
