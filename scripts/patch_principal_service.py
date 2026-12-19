with open("mobile/lib/services/principal_service.dart", "r", encoding="utf-8") as f:
    s = f.read()

# Replace ${ApiConfig.baseUrl} with empty so relative paths are used
s = s.replace("${ApiConfig.baseUrl}", "")

profile_methods = """
  // 11. Principal Profile & Account Self-Service
  Future<Map<String, dynamic>?> fetchProfile() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final res = await _apiClient.get(ApiConfig.principalProfile);
      _isLoading = false;
      notifyListeners();
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<bool> updateProfile({
    String? fullName,
    String? email,
    String? phone,
    String? avatarId,
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    final body = <String, dynamic>{
      if (fullName != null && fullName.trim().isNotEmpty) 'full_name': fullName.trim(),
      if (email != null) 'email': email.trim(),
      if (phone != null) 'phone': phone.trim(),
      if (avatarId != null && avatarId.trim().isNotEmpty) 'avatar_id': avatarId.trim(),
    };

    try {
      await _apiClient.patch(ApiConfig.principalProfile, body: body);
      _isLoading = false;
      notifyListeners();
      return true;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }
}
"""

last_brace = s.rfind("}")
if last_brace != -1:
    s = s[:last_brace] + profile_methods
    with open("mobile/lib/services/principal_service.dart", "w", encoding="utf-8") as f:
        f.write(s)
    print("principal_service.dart updated successfully!")
