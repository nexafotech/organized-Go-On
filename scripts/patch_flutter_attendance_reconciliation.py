import os

repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 1. Patch daily_schedule_card.dart
card_path = os.path.join(repo_dir, 'mobile', 'lib', 'widgets', 'attendance', 'daily_schedule_card.dart')
with open(card_path, 'r', encoding='utf-8') as f:
    c = f.read().replace('\r\n', '\n')

old_resolve = '''    // 1. If entry has periods, construct from entry with timetable/curriculum
    if (entry != null && entry.periods.isNotEmpty) {
      final List<DailySchedulePeriodItem> items = [];
      for (int i = 0; i < entry.periods.length; i++) {
        final p = entry.periods[i];
        final num = p.periodNumber ?? (i + 1);
        final slotInfo = getSlotInfo(num,
            existingCode: p.subjectCode, existingName: p.subjectName);

        String statusStr = p.status.toUpperCase();
        if (statusStr == 'P' || statusStr == 'PRESENT') {
          statusStr = 'PRESENT';
        } else if (statusStr == 'A' || statusStr == 'ABSENT') {
          statusStr = 'ABSENT';
        } else if (statusStr == 'OD') {
          statusStr = 'OD';
        } else {
          statusStr = 'NO_RECORD';
        }

        items.add(DailySchedulePeriodItem(
          number: num,
          time: slotInfo['time']!,
          code: slotInfo['code']!,
          name: slotInfo['name']!,
          status: statusStr,
        ));
      }

      // If less than 7 periods, pad up to 7 with day's true timetable slots
      if (items.length < 7) {
        final existingNums = items.map((e) => e.number).toSet();
        for (int i = 1; i <= 7; i++) {
          if (!existingNums.contains(i)) {
            final slotInfo = getSlotInfo(i);
            items.add(DailySchedulePeriodItem(
              number: i,
              time: slotInfo['time']!,
              code: slotInfo['code']!,
              name: slotInfo['name']!,
              status: 'NO_RECORD',
            ));
          }
        }
        items.sort((a, b) => a.number.compareTo(b.number));
      }

      return items;
    }

    // 2. Fallback to full 7 periods for the target day (Canonical NO_RECORD Pending)
    return List.generate(7, (i) {
      final slotInfo = getSlotInfo(i + 1);
      return DailySchedulePeriodItem(
        number: i + 1,
        time: slotInfo['time']!,
        code: slotInfo['code']!,
        name: slotInfo['name']!,
        status: 'NO_RECORD',
      );
    });'''

new_resolve = '''    // Build map of actual attendance records by periodNumber to avoid duplicate/orphan periods
    final Map<int, PeriodEntryModel> entryMap = {};
    if (entry != null && entry.periods.isNotEmpty) {
      for (final p in entry.periods) {
        if (p.periodNumber != null && p.periodNumber! > 0) {
          entryMap[p.periodNumber!] = p;
        }
      }
    }

    // Determine target scheduled period numbers for this day from timetable
    final List<int> scheduledNumbers = [];
    if (dayTimetable.isNotEmpty) {
      for (final t in dayTimetable) {
        if (t.periodNumber != null &&
            t.periodNumber! > 0 &&
            !scheduledNumbers.contains(t.periodNumber!)) {
          scheduledNumbers.add(t.periodNumber!);
        }
      }
      scheduledNumbers.sort();
    }

    // If day timetable has no records, fallback to default day slots (1..7)
    if (scheduledNumbers.isEmpty) {
      final int slotCount = defaultDaySlots.isNotEmpty ? defaultDaySlots.length : 7;
      for (int i = 1; i <= slotCount; i++) {
        scheduledNumbers.add(i);
      }
    }

    final List<DailySchedulePeriodItem> items = [];
    for (final num in scheduledNumbers) {
      final p = entryMap[num];
      final slotInfo = getSlotInfo(
        num,
        existingCode: p?.subjectCode,
        existingName: p?.subjectName,
      );

      String statusStr = 'NO_RECORD';
      if (p != null) {
        final st = p.status.toUpperCase();
        if (st == 'P' || st == 'PRESENT') {
          statusStr = 'PRESENT';
        } else if (st == 'A' || st == 'ABSENT') {
          statusStr = 'ABSENT';
        } else if (st == 'OD') {
          statusStr = 'OD';
        }
      }

      items.add(DailySchedulePeriodItem(
        number: num,
        time: slotInfo['time']!,
        code: slotInfo['code']!,
        name: slotInfo['name']!,
        status: statusStr,
      ));
    }

    items.sort((a, b) => a.number.compareTo(b.number));
    return items;'''

assert old_resolve in c, 'old_resolve not found in daily_schedule_card.dart'
c = c.replace(old_resolve, new_resolve, 1)

with open(card_path, 'w', encoding='utf-8') as f:
    f.write(c)
print('Successfully patched daily_schedule_card.dart')

# 2. Patch student_attendance_report_screen.dart
screen_path = os.path.join(repo_dir, 'mobile', 'lib', 'student', 'screens', 'student_attendance_report_screen.dart')
with open(screen_path, 'r', encoding='utf-8') as f:
    c = f.read().replace('\r\n', '\n')

old_counts = '''    int dayPresent = 0;
    int dayAbsent = 0;
    int dayOd = 0;
    int recordedTotal = 0;

    if (activeDaily != null) {
      for (final p in activeDaily.periods) {
        final st = p.status.toUpperCase();
        if (st == 'PRESENT' || st == 'P') {
          dayPresent++;
          recordedTotal++;
        } else if (st == 'ABSENT' || st == 'A') {
          dayAbsent++;
          recordedTotal++;
        } else if (st == 'OD') {
          dayOd++;
          recordedTotal++;
        }
      }
    }'''

new_counts = '''    // Build period status map deduplicated by periodNumber
    final Map<int, String> periodStatusMap = {};
    if (activeDaily != null) {
      for (final p in activeDaily.periods) {
        if (p.periodNumber != null && p.periodNumber! > 0) {
          final st = p.status.toUpperCase();
          if (st == 'PRESENT' || st == 'P') {
            periodStatusMap[p.periodNumber!] = 'PRESENT';
          } else if (st == 'ABSENT' || st == 'A') {
            periodStatusMap[p.periodNumber!] = 'ABSENT';
          } else if (st == 'OD') {
            periodStatusMap[p.periodNumber!] = 'OD';
          }
        }
      }
    }

    final int dayPresent =
        periodStatusMap.values.where((s) => s == 'PRESENT').length;
    final int dayAbsent =
        periodStatusMap.values.where((s) => s == 'ABSENT').length;
    final int dayOd = periodStatusMap.values.where((s) => s == 'OD').length;
    final int recordedTotal = periodStatusMap.length;'''

assert old_counts in c, 'old_counts not found in student_attendance_report_screen.dart'
c = c.replace(old_counts, new_counts, 1)

with open(screen_path, 'w', encoding='utf-8') as f:
    f.write(c)
print('Successfully patched student_attendance_report_screen.dart')

# 3. Patch attendance_summary_card.dart
summary_card_path = os.path.join(repo_dir, 'mobile', 'lib', 'widgets', 'attendance', 'attendance_summary_card.dart')
with open(summary_card_path, 'r', encoding='utf-8') as f:
    c = f.read().replace('\r\n', '\n')

old_display_present = '''    final displayPresent = present;'''
new_display_present = '''    final displayPresent = total > 0 ? present.clamp(0, total) : present;
    final safeOd = total > 0 ? od.clamp(0, total - displayPresent) : od;'''

if old_display_present in c:
    c = c.replace(old_display_present, new_display_present, 1)
    c = c.replace('${displayPresent + od} / $total attended', '${displayPresent + safeOd} / $total attended')
    with open(summary_card_path, 'w', encoding='utf-8') as f:
        f.write(c)
    print('Successfully patched attendance_summary_card.dart')
else:
    print('old_display_present not found in attendance_summary_card.dart')
