/// Shared display formatting helpers (WP-12).
/// Does not alter backend attendance percentage math.
String formatAttendancePercentage(double? value, {int decimals = 1}) {
  if (value == null || value.isNaN || value.isInfinite) {
    return '${0.0.toStringAsFixed(decimals)}%';
  }
  return '${value.toStringAsFixed(decimals)}%';
}
