import os

filepath = 'mobile/lib/hod/screens/hod_dashboard_screen.dart'
with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add imports if not present
if "import 'hod_notifications_sheet.dart';" not in content:
    import_target = "import 'hod_messages_sheet.dart';"
    import_replacement = (
        "import 'hod_messages_sheet.dart';\n"
        "import 'hod_notifications_sheet.dart';\n"
        "import '../../services/notification_service.dart';\n"
        "import '../../core/network/api_client.dart';"
    )
    if import_target in content:
        content = content.replace(import_target, import_replacement, 1)
        print("Patched imports")
    else:
        print("ERROR: import_target not found")

# 2. Update initState to fetch notifications and refresh unread count
if "hodService.fetchNotifications();" not in content:
    init_target = "hodService.fetchDepartmentMessages();"
    init_replacement = (
        "hodService.fetchDepartmentMessages();\n"
        "      hodService.fetchNotifications();\n"
        "      try {\n"
        "        final notifService = Provider.of<NotificationService>(context, listen: false);\n"
        "        notifService.refreshUnreadCount(ApiClient());\n"
        "      } catch (_) {}"
    )
    if init_target in content:
        content = content.replace(init_target, init_replacement, 1)
        print("Patched initState")
    else:
        print("ERROR: init_target not found")

# 3. Update _refreshData to include hodService.fetchNotifications()
if "hodService.fetchSupportTickets()," in content and "hodService.fetchNotifications()," not in content:
    refresh_target = "hodService.fetchSupportTickets(),"
    refresh_replacement = (
        "hodService.fetchSupportTickets(),\n"
        "      hodService.fetchNotifications(),"
    )
    content = content.replace(refresh_target, refresh_replacement, 1)
    print("Patched _refreshData")

# 4. In build(), get NotificationService and unreadNotifs
if "unreadNotifs" not in content:
    build_target = "final authService = Provider.of<AuthService>(context);"
    build_replacement = (
        "final authService = Provider.of<AuthService>(context);\n\n"
        "    NotificationService? notifService;\n"
        "    try {\n"
        "      notifService = Provider.of<NotificationService>(context);\n"
        "    } catch (_) {}\n\n"
        "    final unreadNotifs = hodService.unreadNotifications > 0\n"
        "        ? hodService.unreadNotifications\n"
        "        : (notifService?.unreadCount ?? 0);"
    )
    if build_target in content:
        content = content.replace(build_target, build_replacement, 1)
        print("Patched build() unreadNotifs")
    else:
        print("ERROR: build_target not found")

# 5. Add notification bell to appBar actions
if "hod_notifications_appbar_button" not in content:
    found_actions = False
    for line_ending in ["\r\n", "\n"]:
        probe = f"actions: [{line_ending}          IconButton({line_ending}            key: const ValueKey('hod_messages_appbar_button'),"
        if probe in content:
            bell_widget = (
                f"actions: [{line_ending}"
                f"          Stack({line_ending}"
                f"            alignment: Alignment.center,{line_ending}"
                f"            clipBehavior: Clip.none,{line_ending}"
                f"            children: [{line_ending}"
                f"              IconButton({line_ending}"
                f"                key: const ValueKey('hod_notifications_appbar_button'),{line_ending}"
                f"                visualDensity: VisualDensity.compact,{line_ending}"
                f"                icon: Icon({line_ending}"
                f"                  unreadNotifs > 0 ? Icons.notifications_active_rounded : Icons.notifications_outlined,{line_ending}"
                f"                  color: unreadNotifs > 0 ? colors.accent : colors.textPrimary,{line_ending}"
                f"                ),{line_ending}"
                f"                tooltip: unreadNotifs > 0 ? 'Notifications ($unreadNotifs unread)' : 'Notifications',{line_ending}"
                f"                onPressed: () => HodNotificationsSheet.show(context),{line_ending}"
                f"              ),{line_ending}"
                f"              if (unreadNotifs > 0){line_ending}"
                f"                Positioned({line_ending}"
                f"                  top: 6,{line_ending}"
                f"                  right: 6,{line_ending}"
                f"                  child: IgnorePointer({line_ending}"
                f"                    child: Container({line_ending}"
                f"                      key: const ValueKey('hod_notifications_unread_badge'),{line_ending}"
                f"                      padding: EdgeInsets.symmetric({line_ending}"
                f"                        horizontal: unreadNotifs > 9 ? 4.5 : 0.0,{line_ending}"
                f"                        vertical: 1.0,{line_ending}"
                f"                      ),{line_ending}"
                f"                      constraints: const BoxConstraints(minWidth: 17, minHeight: 17),{line_ending}"
                f"                      decoration: BoxDecoration({line_ending}"
                f"                        color: colors.error,{line_ending}"
                f"                        borderRadius: BorderRadius.circular(9),{line_ending}"
                f"                        border: Border.all({line_ending}"
                f"                          color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),{line_ending}"
                f"                          width: 1.5,{line_ending}"
                f"                        ),{line_ending}"
                f"                        boxShadow: [{line_ending}"
                f"                          BoxShadow({line_ending}"
                f"                            color: Colors.black.withValues(alpha: 0.15),{line_ending}"
                f"                            blurRadius: 3,{line_ending}"
                f"                            offset: const Offset(0, 1),{line_ending}"
                f"                          ),{line_ending}"
                f"                        ],{line_ending}"
                f"                      ),{line_ending}"
                f"                      child: Center({line_ending}"
                f"                        child: Text({line_ending}"
                f"                          unreadNotifs > 99 ? '99+' : '$unreadNotifs',{line_ending}"
                f"                          style: const TextStyle({line_ending}"
                f"                            color: Colors.white,{line_ending}"
                f"                            fontSize: 9.5,{line_ending}"
                f"                            fontWeight: FontWeight.w800,{line_ending}"
                f"                            letterSpacing: -0.2,{line_ending}"
                f"                            height: 1.1,{line_ending}"
                f"                          ),{line_ending}"
                f"                          textAlign: TextAlign.center,{line_ending}"
                f"                        ),{line_ending}"
                f"                      ),{line_ending}"
                f"                    ),{line_ending}"
                f"                  ),{line_ending}"
                f"                ),{line_ending}"
                f"            ],{line_ending}"
                f"          ),{line_ending}"
                f"          IconButton({line_ending}"
                f"            key: const ValueKey('hod_messages_appbar_button'),"
            )
            content = content.replace(probe, bell_widget, 1)
            print("Patched appBar actions")
            found_actions = True
            break
    if not found_actions:
        print("ERROR: actions probe not found")

# 6. Add to PopupMenuButton onSelected and itemBuilder
if "if (value == 'notifications')" not in content:
    menu_select_target = "if (value == 'export') {"
    menu_select_replacement = (
        "if (value == 'notifications') {\n"
        "                HodNotificationsSheet.show(context);\n"
        "              } else if (value == 'export') {"
    )
    if menu_select_target in content:
        content = content.replace(menu_select_target, menu_select_replacement, 1)
        print("Patched PopupMenu onSelected")
    else:
        print("ERROR: menu_select_target not found")

if "value: 'notifications'," not in content:
    for line_ending in ["\r\n", "\n"]:
        target_str = f"const PopupMenuItem({line_ending}{line_ending}                value: 'profile',"
        if target_str in content:
            replacement_str = (
                f"PopupMenuItem({line_ending}"
                f"                value: 'notifications',{line_ending}"
                f"                child: Row({line_ending}"
                f"                  children: [{line_ending}"
                f"                    Icon({line_ending}"
                f"                      unreadNotifs > 0 ? Icons.notifications_active_rounded : Icons.notifications_outlined,{line_ending}"
                f"                      size: 18,{line_ending}"
                f"                      color: unreadNotifs > 0 ? colors.accent : colors.textPrimary,{line_ending}"
                f"                    ),{line_ending}"
                f"                    const SizedBox(width: 8),{line_ending}"
                f"                    Expanded({line_ending}"
                f"                      child: Text('Notifications', style: TextStyle(color: colors.textPrimary)),{line_ending}"
                f"                    ),{line_ending}"
                f"                    if (unreadNotifs > 0){line_ending}"
                f"                      Container({line_ending}"
                f"                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),{line_ending}"
                f"                        decoration: BoxDecoration({line_ending}"
                f"                          color: colors.error,{line_ending}"
                f"                          borderRadius: BorderRadius.circular(10),{line_ending}"
                f"                        ),{line_ending}"
                f"                        child: Text({line_ending}"
                f"                          '$unreadNotifs',{line_ending}"
                f"                          style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold),{line_ending}"
                f"                        ),{line_ending}"
                f"                      ),{line_ending}"
                f"                  ],{line_ending}"
                f"                ),{line_ending}"
                f"              ),{line_ending}"
                f"              const PopupMenuDivider(),{line_ending}"
                f"              {target_str}"
            )
            content = content.replace(target_str, replacement_str, 1)
            print("Patched PopupMenu itemBuilder")
            break

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(content)
print("Finished patching hod_dashboard_screen.dart")
