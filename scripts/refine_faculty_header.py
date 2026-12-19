path = 'mobile/lib/faculty/screens/faculty_dashboard_screen.dart'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

old_block = """            Expanded(
              child: Row(
                children: [
                  Icon(Icons.calendar_today_rounded,
                      size: 18, color: colors.primary),
                  const SizedBox(width: 8),
                  Flexible(
                    child: Text(
                      "Today's Schedule ($todayName)",
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: typography.titleMedium.copyWith(
                        fontWeight: FontWeight.bold,
                        color: colors.textPrimary,
                        fontSize: 15,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 6),
            TextButton(
              onPressed: navigateToTimetable,
              style: TextButton.styleFrom(
                visualDensity: VisualDensity.compact,
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'View Timetable',
                    style: TextStyle(
                      color: colors.primary,
                      fontWeight: FontWeight.bold,
                      fontSize: 13,
                    ),
                  ),"""

new_block = """            Expanded(
              child: Row(
                children: [
                  Icon(Icons.calendar_today_rounded,
                      size: 16, color: colors.primary),
                  const SizedBox(width: 6),
                  Flexible(
                    child: Text(
                      "Today's Schedule ($todayName)",
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: typography.titleMedium.copyWith(
                        fontWeight: FontWeight.bold,
                        color: colors.textPrimary,
                        fontSize: 13.5,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 4),
            TextButton(
              onPressed: navigateToTimetable,
              style: TextButton.styleFrom(
                visualDensity: VisualDensity.compact,
                padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'View Timetable',
                    style: TextStyle(
                      color: colors.primary,
                      fontWeight: FontWeight.bold,
                      fontSize: 12.5,
                    ),
                  ),"""

newline = '\r\n' if '\r\n' in text else '\n'
old_block_norm = old_block.replace('\n', newline)
new_block_norm = new_block.replace('\n', newline)

if old_block_norm in text:
    text = text.replace(old_block_norm, new_block_norm, 1)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    print('Updated successfully!')
else:
    print('Old block not found')
