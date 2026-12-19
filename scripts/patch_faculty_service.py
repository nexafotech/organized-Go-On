with open('mobile/lib/services/faculty_service.dart', 'r', encoding='utf-8') as f:
    content = f.read()

target1 = """  ActiveClassSlot? _activeSlot;
  bool _hasActiveSlot = false;"""

replacement1 = """  ActiveClassSlot? _activeSlot;
  bool _hasActiveSlot = false;
  ActiveClassSlot? _upcomingSlot;
  bool _hasUpcomingSlot = false;"""

target2 = """  ActiveClassSlot? get activeSlot => _activeSlot;
  bool get hasActiveSlot => _hasActiveSlot;"""

replacement2 = """  ActiveClassSlot? get activeSlot => _activeSlot;
  bool get hasActiveSlot => _hasActiveSlot;
  ActiveClassSlot? get upcomingSlot => _upcomingSlot;
  bool get hasUpcomingSlot => _hasUpcomingSlot;"""

target3 = """        _isClassAdvisor = response['is_class_advisor'] as bool? ?? false;"""

replacement3 = """        if (response['upcoming_class'] != null &&
            response['upcoming_class'] is Map) {
          _upcomingSlot = ActiveClassSlot.fromJson(
              Map<String, dynamic>.from(response['upcoming_class'] as Map));
          _hasUpcomingSlot = true;
        } else {
          _upcomingSlot = null;
          _hasUpcomingSlot = false;
        }

        _isClassAdvisor = response['is_class_advisor'] as bool? ?? false;"""

norm = content.replace('\r\n', '\n')
assert target1 in norm, "Target 1 not found"
assert target2 in norm, "Target 2 not found"
assert target3 in norm, "Target 3 not found"

patched = norm.replace(target1, replacement1).replace(target2, replacement2).replace(target3, replacement3)
with open('mobile/lib/services/faculty_service.dart', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(patched)
print("Updated mobile/lib/services/faculty_service.dart successfully!")
