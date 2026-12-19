# GO-ON Classroom Photo Pilot Protocol (1-Page Field Sheet)

Use this protocol for the **controlled real-face classroom pilot** before enabling batch photo attendance college-wide. Store photos only on approved devices and delete pilot copies once evaluation is signed off.

---

## 1. Consent Wording Template (Collect Before Any Photo)

> **GO-ON Classroom Attendance Pilot — Informed Consent**
> I voluntarily agree to participate in a limited internal pilot testing the GO-ON classroom photo attendance feature for **[Department / Class]**, held from **[Start Date]** to **[End Date]**. I understand that:
> 1. Classroom photos are used solely to measure recognition accuracy and speed during this pilot.
> 2. Evaluation logs record **only numeric student IDs** (no names or personal contact details).
> 3. Participation is optional; declining does **not** affect my attendance or grades (manual marking remains available).
> 4. Pilot photos will be deleted from test devices within **[7 days]** after the pilot concludes.
>
> Student ID: `____________` &nbsp;|&nbsp; Signature: `________________` &nbsp;|&nbsp; Date: `__________`

---

## 2. Recommended Sample Size & Variations

| Parameter | Minimum Target | Notes |
|---|---|---|
| **Consented students** | `20–30` students (1 section) | Include `2–3` **non-enrolled/unknown** volunteers for negative testing. |
| **Total test photos** | `15–25` photos | Mix `12–20` enrolled group shots + `3–5` shots containing `UNKNOWN` faces. |
| **Lighting conditions** | Bright daylight, indoor fluorescent, dim/backlit window | Test at least `3` photos per condition. |
| **Angles & distance** | Front center, left `30°`, right `30°`, front row & back row | Include natural classroom variations (glasses, slight head turn, partial occlusion). |
| **Batch size check** | Single photo + `3–5` photo batch | Measure per-photo wall-clock seconds from tap to roster update. |

---

## 3. How to Fill the Evaluation CSV (IDs Only — NO Real Names)

Create `pilot_results.csv` with these exact headers (keep the file outside Git):

```csv
photo_id,student_present_in_photo_ids,system_recognised_ids,seconds_taken,notes
P01,S101;S102;S103,S101;S102,2.4,bright daylight front
P02,S101;UNKNOWN,S101,1.9,backlit with 1 unenrolled visitor
P03,UNKNOWN,,1.6,only unenrolled visitors
```

- Separate multiple IDs with `;` (semicolon).
- Use `UNKNOWN` for any person in the photo who is **not** enrolled in the class.
- Leave `system_recognised_ids` blank if the system recognised nobody.
- Record `notes` strictly as technical context (`lighting`, `angle`, `blur`) — **never write names, phone numbers, or emails**.

Run the evaluator:

```powershell
python scripts/pilot_photo_eval.py --csv pilot_results.csv --min-recognition-rate 0.85 --max-false-accepts 0 --max-avg-seconds 5.0 --max-p95-seconds 10.0 --require-unknown-reject
```

*(Set `--min-recognition-rate` to the minimum rate approved by the college owner. `--max-false-accepts 0` is mandatory by default.)*

---

## 4. What to Do If a Wrong Identity (False Accept) Occurs

1. **STOP** using batch auto-match for live attendance immediately; switch the class back to **manual marking** (`Present` / `Absent` / `OD`).
2. **RECORD** the `photo_id`, expected ID vs wrong recognised ID (numeric IDs only), lighting/angle condition, and timestamp in the incident notes. Do **not** paste raw student photos or names into chat/email.
3. **REPORT** immediately to the project owner / technical lead and mark the pilot **`NO-GO`**. Do not resume auto-match until the root cause is diagnosed and the pilot passes with **zero (`0`) false accepts**.
