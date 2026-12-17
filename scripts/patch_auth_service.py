with open("mobile/lib/services/auth_service.dart", "r", encoding="utf-8") as f:
    s = f.read()

target = """      final response = await _apiClient.patch(
        ApiConfig.facultyProfile,
        body: payload,
      );"""

replacement = """      final String endpoint = (_currentUser?.role == 'PRINCIPAL')
          ? ApiConfig.principalProfile
          : (_currentUser?.role == 'HOD')
              ? ApiConfig.hodProfile
              : ApiConfig.facultyProfile;

      final response = await _apiClient.patch(
        endpoint,
        body: payload,
      );"""

if target in s:
    s = s.replace(target, replacement)
    with open("mobile/lib/services/auth_service.dart", "w", encoding="utf-8") as f:
        f.write(s)
    print("auth_service.dart updated successfully!")
else:
    print("Target not found in auth_service.dart")
