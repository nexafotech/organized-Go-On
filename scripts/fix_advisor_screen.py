with open('mobile/lib/admin/screens/admin_class_advisor_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace('\r\n', '\n')

t1 = """    return Material(
      color: colors.surface,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
      child: Container(
      ),
      padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 20,
        bottom: MediaQuery.of(context).viewInsets.bottom + 20,
      ),
      constraints: BoxConstraints(
        maxHeight: MediaQuery.of(context).size.height * 0.85,
      ),
      child: Column("""

r1 = """    return Container(
      padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 20,
        bottom: MediaQuery.of(context).viewInsets.bottom + 20,
      ),
      constraints: BoxConstraints(
        maxHeight: MediaQuery.of(context).size.height * 0.85,
      ),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
      ),
      child: Column("""

if t1 in text:
    text = text.replace(t1, r1, 1)
    print('P1 OK')
else:
    print('P1 NOT FOUND')

t2 = """                      return Container(
                        margin: const EdgeInsets.symmetric(vertical: 3),
                        decoration: BoxDecoration(
                              : Colors.transparent,
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(
                            color: isSelected
                                ? colors.accent
                                : Colors.transparent,
                          ),
                        ),
                        child: Material(
                          color: isSelected ? colors.accent.withValues(alpha: 0.12) : Colors.transparent,
                          borderRadius: BorderRadius.circular(10),
                            dense: true,"""

r2 = """                      return Container(
                        margin: const EdgeInsets.symmetric(vertical: 3),
                        decoration: BoxDecoration(
                          color: isSelected
                              ? colors.accent.withValues(alpha: 0.12)
                              : Colors.transparent,
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(
                            color: isSelected
                                ? colors.accent
                                : Colors.transparent,
                          ),
                        ),
                        child: ListTile(
                          dense: true,"""

if t2 in text:
    text = text.replace(t2, r2, 1)
    print('P2 OK')
else:
    print('P2 NOT FOUND')

with open('mobile/lib/admin/screens/admin_class_advisor_screen.dart', 'w', encoding='utf-8', newline='\n') as f:
    f.write(text)

print('DONE')
