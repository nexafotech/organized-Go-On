with open("mobile/lib/faculty/screens/faculty_notification_history_screen.dart", "r", encoding="utf-8") as f:
    code = f.read()

# Add imports
if "package:flutter/foundation.dart" not in code:
    code = code.replace(
        "import 'package:flutter/material.dart';",
        "import 'package:flutter/material.dart';\nimport 'package:flutter/foundation.dart';\nimport '../../widgets/common/web_push_notification_card.dart';"
    )

# Update empty state
old_empty = """    if (items.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.xxl),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                _selectedFilterIndex == 1
                    ? Icons.mark_email_read_rounded
                    : Icons.notifications_none_rounded,
                size: 64,
                color: colors.textMuted.withValues(alpha: 0.5),
              ),
              const SizedBox(height: AppSpacing.md),
              Text(
                _selectedFilterIndex == 1
                    ? 'No unread notifications'
                    : 'No notifications yet',
                style: TextStyle(
                  color: colors.textPrimary,
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                _selectedFilterIndex == 1
                    ? 'All your notifications have been marked as read.'
                    : 'Class updates and announcements will appear here.',
                textAlign: TextAlign.center,
                style: TextStyle(color: colors.textSecondary, fontSize: 13),
              ),
            ],
          ),
        ),
      );
    }"""

new_empty = """    if (items.isEmpty) {
      if (kIsWeb) {
        return ListView(
          padding: const EdgeInsets.symmetric(
            horizontal: AppSpacing.md,
            vertical: AppSpacing.sm,
          ),
          children: [
            const WebPushNotificationCard(),
            Padding(
              padding: const EdgeInsets.all(AppSpacing.xxl),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(
                    _selectedFilterIndex == 1
                        ? Icons.mark_email_read_rounded
                        : Icons.notifications_none_rounded,
                    size: 64,
                    color: colors.textMuted.withValues(alpha: 0.5),
                  ),
                  const SizedBox(height: AppSpacing.md),
                  Text(
                    _selectedFilterIndex == 1
                        ? 'No unread notifications'
                        : 'No notifications yet',
                    style: TextStyle(
                      color: colors.textPrimary,
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    _selectedFilterIndex == 1
                        ? 'All your notifications have been marked as read.'
                        : 'Class updates and announcements will appear here.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: colors.textSecondary, fontSize: 13),
                  ),
                ],
              ),
            ),
          ],
        );
      }
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.xxl),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                _selectedFilterIndex == 1
                    ? Icons.mark_email_read_rounded
                    : Icons.notifications_none_rounded,
                size: 64,
                color: colors.textMuted.withValues(alpha: 0.5),
              ),
              const SizedBox(height: AppSpacing.md),
              Text(
                _selectedFilterIndex == 1
                    ? 'No unread notifications'
                    : 'No notifications yet',
                style: TextStyle(
                  color: colors.textPrimary,
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                _selectedFilterIndex == 1
                    ? 'All your notifications have been marked as read.'
                    : 'Class updates and announcements will appear here.',
                textAlign: TextAlign.center,
                style: TextStyle(color: colors.textSecondary, fontSize: 13),
              ),
            ],
          ),
        ),
      );
    }"""

# Handle CRLF in file
if "\r\n" in code:
    old_empty = old_empty.replace("\n", "\r\n")
    new_empty = new_empty.replace("\n", "\r\n")

if old_empty in code:
    code = code.replace(old_empty, new_empty, 1)
    print("Replaced empty state successfully!")
else:
    print("Could not find old_empty pattern.")

# Update list builder
old_list = """    return ListView.builder(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.md,
        vertical: AppSpacing.sm,
      ),
      itemCount: items.length,
      itemBuilder: (context, index) {
        final item = items[index];
        return _buildNotificationCard(item, notifService, colors);
      },
    );"""

new_list = """    return ListView.builder(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.md,
        vertical: AppSpacing.sm,
      ),
      itemCount: items.length + (kIsWeb ? 1 : 0),
      itemBuilder: (context, index) {
        if (kIsWeb && index == 0) {
          return const WebPushNotificationCard();
        }
        final item = items[kIsWeb ? index - 1 : index];
        return _buildNotificationCard(item, notifService, colors);
      },
    );"""

if "\r\n" in code:
    old_list = old_list.replace("\n", "\r\n")
    new_list = new_list.replace("\n", "\r\n")

if old_list in code:
    code = code.replace(old_list, new_list, 1)
    print("Replaced list builder successfully!")
else:
    print("Could not find old_list pattern.")

with open("mobile/lib/faculty/screens/faculty_notification_history_screen.dart", "w", encoding="utf-8") as f:
    f.write(code)

print("Updated faculty_notification_history_screen.dart")
