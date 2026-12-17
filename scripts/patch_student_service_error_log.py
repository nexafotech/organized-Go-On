with open("mobile/lib/services/student_service.dart", "r", encoding="utf-8") as f:
    content = f.read()

old_code = """        notifyListeners();
      }
    } catch (_) {}
  }"""

new_code = """        notifyListeners();
      }
    } catch (e, stack) {
      debugPrint('[StudentService] fetchAttendanceReport error: $e\\n$stack');
    }
  }"""

assert old_code in content, "old_code not found in student_service.dart"
content = content.replace(old_code, new_code)

with open("mobile/lib/services/student_service.dart", "w", encoding="utf-8") as f:
    f.write(content)

print("Added error logging to fetchAttendanceReport")
