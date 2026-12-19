with open('mobile/lib/widgets/attendance/interactive_attendance_overview_card.dart', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add import
import_target = "import 'full_day_breakdown_card.dart';"
import_replacement = """import 'full_day_breakdown_card.dart';
import '../../services/holiday_service.dart';"""
if import_target in content:
    content = content.replace(import_target, import_replacement, 1)

# 2. Add state fields and _loadHolidaysForCurrentMonth
state_target = """  late AnimationController _animController;
  late Animation<double> _anim;"""
state_replacement = """  late AnimationController _animController;
  late Animation<double> _anim;

  Map<String, dynamic> _monthHolidays = {};
  bool _isLoadingHolidays = false;

  Future<void> _loadHolidaysForCurrentMonth() async {
    setState(() => _isLoadingHolidays = true);
    try {
      final h = await HolidayService().fetchStudentCalendarHolidays(_selectedYear, _selectedMonth);
      if (mounted) {
        setState(() {
          _monthHolidays = h;
          _isLoadingHolidays = false;
        });
      }
    } catch (_) {
      if (mounted) {
        setState(() => _isLoadingHolidays = false);
      }
    }
  }"""
if state_target in content:
    content = content.replace(state_target, state_replacement, 1)

# 3. Call _loadHolidaysForCurrentMonth in initState
init_target = """    _animController.forward();
  }"""
init_replacement = """    _animController.forward();
    _loadHolidaysForCurrentMonth();
  }"""
if init_target in content:
    content = content.replace(init_target, init_replacement, 1)

# 4. Trigger reload on month decrease
month_dec_target = """                            setState(() {
                              _selectedMonth--;
                              final maxD =
                                  DateTime(_selectedYear, _selectedMonth + 1, 0)
                                      .day;
                              if (_selectedDayNumber > maxD)
                                _selectedDayNumber = maxD;
                            });"""
month_dec_replacement = """                            setState(() {
                              _selectedMonth--;
                              final maxD =
                                  DateTime(_selectedYear, _selectedMonth + 1, 0)
                                      .day;
                              if (_selectedDayNumber > maxD)
                                _selectedDayNumber = maxD;
                            });
                            _loadHolidaysForCurrentMonth();"""
assert month_dec_target in content, 'month_dec_target not found'
content = content.replace(month_dec_target, month_dec_replacement, 1)

# 5. Trigger reload on month dropdown change
month_drop_target = """                          setState(() {
                            _selectedMonth = newMonth;
                            final maxD =
                                DateTime(_selectedYear, _selectedMonth + 1, 0)
                                    .day;
                            if (_selectedDayNumber > maxD)
                              _selectedDayNumber = maxD;
                          });"""
month_drop_replacement = """                          setState(() {
                            _selectedMonth = newMonth;
                            final maxD =
                                DateTime(_selectedYear, _selectedMonth + 1, 0)
                                    .day;
                            if (_selectedDayNumber > maxD)
                              _selectedDayNumber = maxD;
                          });
                          _loadHolidaysForCurrentMonth();"""
assert month_drop_target in content, 'month_drop_target not found'
content = content.replace(month_drop_target, month_drop_replacement, 1)

# 6. Trigger reload on month increase
month_inc_target = """                            setState(() {
                              _selectedMonth++;
                              final maxD =
                                  DateTime(_selectedYear, _selectedMonth + 1, 0)
                                      .day;
                              if (_selectedDayNumber > maxD)
                                _selectedDayNumber = maxD;
                            });"""
month_inc_replacement = """                            setState(() {
                              _selectedMonth++;
                              final maxD =
                                  DateTime(_selectedYear, _selectedMonth + 1, 0)
                                      .day;
                              if (_selectedDayNumber > maxD)
                                _selectedDayNumber = maxD;
                            });
                            _loadHolidaysForCurrentMonth();"""
assert month_inc_target in content, 'month_inc_target not found'
content = content.replace(month_inc_target, month_inc_replacement, 1)

# 7. Add holiday check in _generateMonthDays
gen_target = """      if (matchingEntry != null) {"""
gen_replacement = """      final holidayInfo = _monthHolidays[dateStr];
      if (holidayInfo != null) {
        final isHalfDay = holidayInfo['holiday_type'] == 'HALF_DAY';
        final isInst = holidayInfo['scope'] == 'INSTITUTION';
        status = isHalfDay ? 'HALF_DAY_HOLIDAY' : 'HOLIDAY';
        label = isHalfDay
            ? 'HALF-DAY HOLIDAY'
            : (isInst ? 'COLLEGE HOLIDAY' : 'DEPARTMENT HOLIDAY');
        details = holidayInfo['title'] ?? 'Holiday declared';
        attended = 0;
        periods = [];
        for (int i = 0; i < dayTimetable.length; i++) {
          final t = dayTimetable[i];
          final pnum = t.periodNumber ?? (i + 1);
          final isExempt = !isHalfDay ||
              (holidayInfo['half_day_period'] == 'MORNING' && pnum <= 4) ||
              (holidayInfo['half_day_period'] == 'AFTERNOON' && pnum >= 5);
          periods.add(PeriodEntryModel(
            periodNumber: pnum,
            periodName: t.periodName ?? 'Period $pnum',
            subjectCode: t.subjectCode ?? '',
            subjectName: t.subjectName ?? '',
            status: isExempt ? 'HOLIDAY_EXEMPT' : 'SCHEDULED',
          ));
        }
      } else if (matchingEntry != null) {"""
assert gen_target in content, 'gen_target not found'
content = content.replace(gen_target, gen_replacement, 1)

# 8. Add holidayInfo to _DayAttendanceData instantiation
inst_target = """        periodsAttended: attended,
        totalPeriods: effectiveTotal,
      ));"""
inst_replacement = """        periodsAttended: attended,
        totalPeriods: effectiveTotal,
        holidayInfo: holidayInfo,
      ));"""
assert inst_target in content, 'inst_target not found'
content = content.replace(inst_target, inst_replacement, 1)

# 9. Update _DayAttendanceData class definition
class_target = """class _DayAttendanceData {
  final int dayNumber;
  final String dateStr;
  final String status; // PRESENT, ABSENT, OD, WEEKEND
  final String statusLabel;
  final String formattedDate;
  final String details;
  final DateWiseEntryModel entry;
  final int periodsAttended;
  final int totalPeriods;

  _DayAttendanceData({
    required this.dayNumber,
    required this.dateStr,
    required this.status,
    required this.statusLabel,
    required this.formattedDate,
    required this.details,
    required this.entry,
    required this.periodsAttended,
    required this.totalPeriods,
  });"""
class_replacement = """class _DayAttendanceData {
  final int dayNumber;
  final String dateStr;
  final String status; // PRESENT, ABSENT, OD, WEEKEND, HOLIDAY, HALF_DAY_HOLIDAY
  final String statusLabel;
  final String formattedDate;
  final String details;
  final DateWiseEntryModel entry;
  final int periodsAttended;
  final int totalPeriods;
  final Map<String, dynamic>? holidayInfo;

  _DayAttendanceData({
    required this.dayNumber,
    required this.dateStr,
    required this.status,
    required this.statusLabel,
    required this.formattedDate,
    required this.details,
    required this.entry,
    required this.periodsAttended,
    required this.totalPeriods,
    this.holidayInfo,
  });"""
assert class_target in content, 'class_target not found'
content = content.replace(class_target, class_replacement, 1)

# 10. Pass holidayInfo to FullDayBreakdownCard
breakdown_target = """        FullDayBreakdownCard(
          entry: selectedDay.entry,
          subjects: widget.subjects,
          timetable: widget.timetable,
        ),"""
breakdown_replacement = """        FullDayBreakdownCard(
          entry: selectedDay.entry,
          subjects: widget.subjects,
          timetable: widget.timetable,
          holidayInfo: selectedDay.holidayInfo,
        ),"""
assert breakdown_target in content, 'breakdown_target not found'
content = content.replace(breakdown_target, breakdown_replacement, 1)

# 11. Add holiday cases to tile styling
tile_target = """        case 'PRESENT':"""
tile_replacement = """        case 'HOLIDAY':
          staticColor = const Color(0xFF7C3AED); // Amethyst Purple
          textColor = Colors.white;
          border = Border.all(
            color: Colors.white.withValues(alpha: 0.35),
            width: 1.0,
          );
          boxShadow = [
            BoxShadow(
              color: const Color(0xFF7C3AED).withValues(alpha: 0.35),
              blurRadius: 4,
              offset: const Offset(0, 1.5),
            ),
          ];
          break;
        case 'HALF_DAY_HOLIDAY':
          staticColor = const Color(0xFF0D9488); // Teal
          textColor = Colors.white;
          border = Border.all(
            color: Colors.white.withValues(alpha: 0.35),
            width: 1.0,
          );
          boxShadow = [
            BoxShadow(
              color: const Color(0xFF0D9488).withValues(alpha: 0.35),
              blurRadius: 4,
              offset: const Offset(0, 1.5),
            ),
          ];
          break;
        case 'PRESENT':"""
assert tile_target in content, 'tile_target not found'
content = content.replace(tile_target, tile_replacement, 1)

# 12. Add accessible star / icon to tile stack
stack_target = """              child: Center(
                child: Text(
                  '${data.dayNumber}',"""
stack_replacement = """              child: Stack(
                alignment: Alignment.center,
                children: [
                  if (data.status == 'HOLIDAY')
                    Positioned(
                      top: 3,
                      right: 3,
                      child: Icon(Icons.star_rounded, size: 8, color: Colors.amberAccent),
                    ),
                  if (data.status == 'HALF_DAY_HOLIDAY')
                    Positioned(
                      top: 3,
                      right: 3,
                      child: Icon(Icons.star_half_rounded, size: 8, color: Colors.cyanAccent),
                    ),
                  Text(
                    '${data.dayNumber}',"""
assert stack_target in content, 'stack_target not found'
content = content.replace(stack_target, stack_replacement, 1)

# 13. Close stack properly
close_target = """                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );"""
close_replacement = """                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );"""
assert close_target in content, 'close_target not found'
content = content.replace(close_target, close_replacement, 1)

# 14. Add Holiday and Half-Day Holiday to Legend
legend_target = """              _buildApplePaletteRow(
                label: 'Selected Day',"""
legend_replacement = """              _buildApplePaletteRow(
                label: 'College / Dept Holiday',
                color: const Color(0xFF7C3AED),
                textColor: const Color(0xFF7C3AED),
                pillBg: const Color(0xFF7C3AED).withValues(alpha: 0.12),
                pillBorder: const Color(0xFF7C3AED).withValues(alpha: 0.35),
                count: 'Exempt',
                colors: colors,
              ),
              const SizedBox(height: 11),
              _buildApplePaletteRow(
                label: 'Half-Day Holiday',
                color: const Color(0xFF0D9488),
                textColor: const Color(0xFF0D9488),
                pillBg: const Color(0xFF0D9488).withValues(alpha: 0.12),
                pillBorder: const Color(0xFF0D9488).withValues(alpha: 0.35),
                count: 'Half Exempt',
                colors: colors,
              ),
              const SizedBox(height: 11),
              _buildApplePaletteRow(
                label: 'Selected Day',"""
assert legend_target in content, 'legend_target not found'
content = content.replace(legend_target, legend_replacement, 1)

with open('mobile/lib/widgets/attendance/interactive_attendance_overview_card.dart', 'w', encoding='utf-8') as f:
    f.write(content)

print('Successfully patched interactive_attendance_overview_card.dart with Holiday Calendar support.')
