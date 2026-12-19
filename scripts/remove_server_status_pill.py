import os

def remove_from_login_screen():
    path = "mobile/lib/auth/screens/login_screen.dart"
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    newline = "\r\n" if "\r\n" in text else "\n"

    # 1. Remove from desktop/tablet column
    old_desktop_block = """                      Align(
                        alignment: Alignment.topRight,
                        child: _buildServerStatusPill(colors),
                      ),
                      const SizedBox(height: 10),"""
    old_desktop_block_norm = old_desktop_block.replace("\n", newline)
    if old_desktop_block_norm in text:
        text = text.replace(old_desktop_block_norm, "", 1)
        print("Removed server status pill from desktop/tablet layout.")
    else:
        print("Desktop/tablet server status block not found!")

    # 2. Update _buildTopUtilityRow to only render brand lockup
    old_row_block = """  Widget _buildTopUtilityRow(BuildContext context, AppColors colors) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Flexible(
          flex: 3,
          child: FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: _buildBrandLockup(colors, isDesktop: false),
          ),
        ),
        const SizedBox(width: 8),
        Flexible(
          flex: 2,
          child: FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerRight,
            child: _buildServerStatusPill(colors),
          ),
        ),
      ],
    );
  }"""
    
    new_row_block = """  Widget _buildTopUtilityRow(BuildContext context, AppColors colors) {
    return Align(
      alignment: Alignment.centerLeft,
      child: _buildBrandLockup(colors, isDesktop: false),
    );
  }"""
    
    old_row_block_norm = old_row_block.replace("\n", newline)
    new_row_block_norm = new_row_block.replace("\n", newline)
    if old_row_block_norm in text:
        text = text.replace(old_row_block_norm, new_row_block_norm, 1)
        print("Updated _buildTopUtilityRow cleanly.")
    else:
        print("_buildTopUtilityRow not found!")

    # 3. Remove _buildServerStatusPill method definition
    # Find start and end of _buildServerStatusPill
    lines = text.splitlines(keepends=True)
    start_idx = -1
    end_idx = -1
    for i, line in enumerate(lines):
        if "Widget _buildServerStatusPill(AppColors colors) {" in line:
            start_idx = i
            # Find the closing brace of this method
            brace_count = 0
            for j in range(i, len(lines)):
                brace_count += lines[j].count("{") - lines[j].count("}")
                if brace_count == 0 and j > i:
                    end_idx = j + 1
                    break
            break

    if start_idx != -1 and end_idx != -1:
        print(f"Removing _buildServerStatusPill from line {start_idx+1} to {end_idx}")
        # also remove leading empty line if present
        if start_idx > 0 and lines[start_idx-1].strip() == "":
            start_idx -= 1
        lines = lines[:start_idx] + lines[end_idx:]
        text = "".join(lines)
        print("Removed _buildServerStatusPill method.")
    else:
        print("_buildServerStatusPill method definition not found!")

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("login_screen.dart updated successfully.")

def update_test():
    path = "mobile/test/login_branding_and_theme_contrast_test.dart"
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    newline = "\r\n" if "\r\n" in text else "\n"

    # Replace expect server_status_pill findsOneWidget with findsNothing
    old_test = """          // Brand lockup and title must exist
          expect(find.text('Go-On'), findsOneWidget);
          expect(find.text('College Attendance System'), findsOneWidget);
          expect(find.byKey(const Key('server_status_pill')), findsOneWidget);

          // Verify no overflow exception occurred
          expect(tester.takeException(), isNull,
              reason: 'Overflow occurred at $size in $mode');

          // If mobile layout (< 768), verify logo lockup and server status pill do NOT collide or overlap
          if (size.width < 768) {
            final brandFinder = find.text('Go-On');
            final pillFinder = find.byKey(const Key('server_status_pill'));
            final brandRect = tester.getRect(brandFinder);
            final pillRect = tester.getRect(pillFinder);

            expect(brandRect.overlaps(pillRect), isFalse,
                reason:
                    'Brand lockup overlaps server status pill at $size in $mode');
          }"""

    new_test = """          // Brand lockup and title must exist
          expect(find.text('Go-On'), findsOneWidget);
          expect(find.text('College Attendance System'), findsOneWidget);
          expect(find.byKey(const Key('server_status_pill')), findsNothing);

          // Verify no overflow exception occurred
          expect(tester.takeException(), isNull,
              reason: 'Overflow occurred at $size in $mode');"""

    old_test_norm = old_test.replace("\n", newline)
    new_test_norm = new_test.replace("\n", newline)

    if old_test_norm in text:
        text = text.replace(old_test_norm, new_test_norm, 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print("login_branding_and_theme_contrast_test.dart updated successfully.")
    else:
        print("Test block not found!")

if __name__ == "__main__":
    remove_from_login_screen()
    update_test()
