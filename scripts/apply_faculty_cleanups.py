path = "mobile/lib/faculty/screens/faculty_dashboard_screen.dart"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Update ConstrainedBox maxWidth from 240 to 290
text = text.replace("constraints: const BoxConstraints(maxWidth: 240)", "constraints: const BoxConstraints(maxWidth: 290)")

# 2. Update "Today's Schedule ($todayName)" to "Today's Schedule"
text = text.replace('Text(\n                      "Today\'s Schedule ($todayName)",', 'Text(\n                      "Today\'s Schedule",')
text = text.replace('Text(\r\n                      "Today\'s Schedule ($todayName)",', 'Text(\r\n                      "Today\'s Schedule",')
text = text.replace('"Today\'s Schedule ($todayName)"', '"Today\'s Schedule"')

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Faculty cleanups applied successfully.")
