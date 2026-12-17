import os

card_path = os.path.join('mobile', 'lib', 'widgets', 'attendance', 'attendance_summary_card.dart')
with open(card_path, 'r', encoding='utf-8') as f:
    c = f.read().replace('\r\n', '\n')

old_code = '''  int get displayPresent {
    if (purePresent != null) return purePresent!;
    if (present + absent == total && od > 0) {
      return (present - od).clamp(0, total);
    }
    return present;
  }'''

new_code = '''  int get displayPresent {
    int p = purePresent ?? present;
    if (present + absent == total && od > 0) {
      p = present - od;
    }
    if (total > 0) {
      p = p.clamp(0, total);
    }
    return p;
  }

  int get effectiveAttended {
    final att = displayPresent + od;
    return total > 0 ? att.clamp(0, total) : att;
  }'''

assert old_code in c, 'old_code not found'
c = c.replace(old_code, new_code, 1)

old_str = "'${displayPresent + od} / $total attended'"
new_str = "'${effectiveAttended} / $total attended'"
assert old_str in c, 'old_str not found'
c = c.replace(old_str, new_str, 1)

with open(card_path, 'w', encoding='utf-8') as f:
    f.write(c)

print('Successfully patched attendance_summary_card.dart!')
