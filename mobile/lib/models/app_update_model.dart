import '../utils/timezone_utils.dart';

class AppUpdateInfo {
  final bool updateAvailable;
  final String versionName;
  final int versionCode;
  final String packageName;
  final int minSupportedVersionCode;
  final bool isMandatory;
  final String releaseNotes;
  final int fileSizeBytes;
  final String sha256Checksum;
  final String downloadUrl;
  final DateTime? publishedAt;
  final String? message;

  const AppUpdateInfo({
    required this.updateAvailable,
    this.versionName = '',
    this.versionCode = 0,
    this.packageName = 'com.aifaceattendance.mobile_app',
    this.minSupportedVersionCode = 1,
    this.isMandatory = false,
    this.releaseNotes = '',
    this.fileSizeBytes = 0,
    this.sha256Checksum = '',
    this.downloadUrl = '',
    this.publishedAt,
    this.message,
  });

  factory AppUpdateInfo.fromJson(Map<String, dynamic> json) {
    return AppUpdateInfo(
      updateAvailable: json['update_available'] == true,
      versionName: json['version_name']?.toString() ?? '',
      versionCode: (json['version_code'] as num?)?.toInt() ?? 0,
      packageName: json['package_name']?.toString() ?? 'com.aifaceattendance.mobile_app',
      minSupportedVersionCode:
          (json['min_supported_version_code'] as num?)?.toInt() ?? 1,
      isMandatory: json['is_mandatory'] == true,
      releaseNotes: json['release_notes']?.toString() ?? '',
      fileSizeBytes: (json['file_size_bytes'] as num?)?.toInt() ?? 0,
      sha256Checksum: json['sha256_checksum']?.toString() ?? '',
      downloadUrl: json['download_url']?.toString() ?? '',
      publishedAt: json['published_at'] != null
          ? TimezoneUtils.parseUtc(json['published_at'].toString())
          : null,
      message: json['message']?.toString(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'update_available': updateAvailable,
      'version_name': versionName,
      'version_code': versionCode,
      'package_name': packageName,
      'min_supported_version_code': minSupportedVersionCode,
      'is_mandatory': isMandatory,
      'release_notes': releaseNotes,
      'file_size_bytes': fileSizeBytes,
      'sha256_checksum': sha256Checksum,
      'download_url': downloadUrl,
      'published_at': publishedAt?.toIso8601String(),
      'message': message,
    };
  }

  String get fileSizeFormatted {
    if (fileSizeBytes <= 0) return 'Unknown size';
    final mb = fileSizeBytes / (1024 * 1024);
    return '${mb.toStringAsFixed(1)} MB';
  }
}
