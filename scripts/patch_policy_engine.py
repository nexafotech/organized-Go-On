import os

file_path = "app/engines/policy_engine.py"
with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

lines = text.splitlines(keepends=True)
idx = -1
for i, line in enumerate(lines):
    if "# Overall Daily Result" in line and "m_stat = m_eval[\"status\"]" in lines[i+1]:
        idx = i
        break

if idx != -1:
    print(f"Found block at line {idx}")
    end_idx = -1
    for j in range(idx, idx + 25):
        if 'daily_result = "PARTIAL / MIXED"' in lines[j]:
            end_idx = j
            break
    if end_idx != -1:
        print(f"Found end at line {end_idx}")
        new_block = [
            "    # Overall Daily Result\n",
            "    m_stat = m_eval[\"status\"]\n",
            "    a_stat = a_eval[\"status\"]\n",
            "\n",
            "    if m_stat == \"NOT ENTERED\" and a_stat == \"NOT ENTERED\":\n",
            "        daily_result = \"NOT ENTERED\"\n",
            "    elif m_stat == \"OD\" and a_stat == \"OD\":\n",
            "        daily_result = \"FULL DAY ON-DUTY\"\n",
            "    elif (m_stat == \"OD\" and a_stat == \"PRESENT\") or (m_stat == \"PRESENT\" and a_stat == \"OD\"):\n",
            "        daily_result = \"FULL DAY PRESENT (ON-DUTY)\"\n",
            "    elif m_stat == \"PRESENT\" and a_stat == \"PRESENT\":\n",
            "        daily_result = \"FULL DAY PRESENT\"\n",
            "    elif m_stat == \"ABSENT\" and a_stat == \"ABSENT\":\n",
            "        daily_result = \"FULL DAY ABSENT\"\n",
            "    elif m_stat == \"PRESENT\" and a_stat == \"NOT ENTERED\":\n",
            "        daily_result = \"HALF DAY PRESENT (MORNING)\"\n",
            "    elif m_stat == \"NOT ENTERED\" and a_stat == \"PRESENT\":\n",
            "        daily_result = \"HALF DAY PRESENT (AFTERNOON)\"\n",
            "    elif m_stat == \"OD\" and a_stat == \"NOT ENTERED\":\n",
            "        daily_result = \"HALF DAY ON-DUTY (MORNING)\"\n",
            "    elif m_stat == \"NOT ENTERED\" and a_stat == \"OD\":\n",
            "        daily_result = \"HALF DAY ON-DUTY (AFTERNOON)\"\n",
            "    elif m_stat == \"ABSENT\" and a_stat == \"NOT ENTERED\":\n",
            "        daily_result = \"HALF DAY ABSENT (MORNING)\"\n",
            "    elif m_stat == \"NOT ENTERED\" and a_stat == \"ABSENT\":\n",
            "        daily_result = \"HALF DAY ABSENT (AFTERNOON)\"\n",
            "    elif (m_stat == \"PRESENT\" and a_stat == \"ABSENT\") or (m_stat == \"ABSENT\" and a_stat == \"PRESENT\"):\n",
            "        daily_result = \"HALF DAY PRESENT\"\n",
            "    elif (m_stat == \"OD\" and a_stat == \"ABSENT\") or (m_stat == \"ABSENT\" and a_stat == \"OD\"):\n",
            "        daily_result = \"HALF DAY ON-DUTY\"\n",
            "    elif m_stat == \"PARTIAL\" or a_stat == \"PARTIAL\":\n",
            "        daily_result = \"PARTIAL ATTENDANCE\"\n",
            "    else:\n",
            "        daily_result = \"PARTIAL / MIXED\"\n",
        ]
        lines = lines[:idx] + new_block + lines[end_idx+1:]
        text = "".join(lines)

target2 = """        for d, d_recs in records_by_date.items():
            d_summary = derive_daily_half_day_status(d_recs, self.policy)
            res = d_summary["daily_result"]
            if res == "FULL DAY PRESENT":
                full_day_present += 1
            elif res == "FULL DAY ABSENT":
                full_day_absent += 1"""

replacement2 = """        for d, d_recs in records_by_date.items():
            d_summary = derive_daily_half_day_status(d_recs, self.policy)
            res = d_summary["daily_result"]
            if res.startswith("FULL DAY PRESENT"):
                full_day_present += 1
            elif res == "FULL DAY ABSENT":
                full_day_absent += 1
            elif res.startswith("HALF DAY PRESENT") or res.startswith("HALF DAY ON-DUTY"):
                half_day_present += 1
            elif res.startswith("HALF DAY ABSENT"):
                half_day_absent += 1"""

if target2 in text:
    text = text.replace(target2, replacement2, 1)
    print("Replaced target2 successfully")
else:
    target2_crlf = target2.replace("\n", "\r\n")
    replacement2_crlf = replacement2.replace("\n", "\r\n")
    if target2_crlf in text:
        text = text.replace(target2_crlf, replacement2_crlf, 1)
        print("Replaced target2 (CRLF) successfully")

with open(file_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Patching finished!")
