import 'dart:math' as math;
import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';

/// Represents the five biometric face pose steps.
enum FaceMovementPose {
  front,
  left,
  right,
  up,
  down,
}

extension FaceMovementPoseExt on FaceMovementPose {
  String get stepKey {
    switch (this) {
      case FaceMovementPose.front:
        return 'FRONTAL';
      case FaceMovementPose.left:
        return 'LEFT_15';
      case FaceMovementPose.right:
        return 'RIGHT_15';
      case FaceMovementPose.up:
        return 'UP';
      case FaceMovementPose.down:
        return 'DOWN';
    }
  }

  String get label {
    switch (this) {
      case FaceMovementPose.front:
        return 'Front';
      case FaceMovementPose.left:
        return 'Left';
      case FaceMovementPose.right:
        return 'Right';
      case FaceMovementPose.up:
        return 'Up';
      case FaceMovementPose.down:
        return 'Down';
    }
  }

  String get title {
    switch (this) {
      case FaceMovementPose.front:
        return 'Look at the camera';
      case FaceMovementPose.left:
        return 'Turn your head to the LEFT';
      case FaceMovementPose.right:
        return 'Turn your head to the RIGHT';
      case FaceMovementPose.up:
        return 'Look UP';
      case FaceMovementPose.down:
        return 'Look DOWN';
    }
  }

  String get subtitle {
    switch (this) {
      case FaceMovementPose.front:
        return 'Keep your face inside the circle.';
      case FaceMovementPose.left:
        return 'Turn head ~15° left and hold steady.';
      case FaceMovementPose.right:
        return 'Turn head ~15° right and hold steady.';
      case FaceMovementPose.up:
        return 'Tilt head slightly upwards and hold.';
      case FaceMovementPose.down:
        return 'Tilt head slightly downwards and hold.';
    }
  }

  static FaceMovementPose fromStep(String step) {
    final s = step.toUpperCase().trim();
    if (s.contains('LEFT')) return FaceMovementPose.left;
    if (s.contains('RIGHT')) return FaceMovementPose.right;
    if (s.contains('UP')) return FaceMovementPose.up;
    if (s.contains('DOWN')) return FaceMovementPose.down;
    return FaceMovementPose.front;
  }
}

/// Dynamic live overlay that renders the directional animations
/// (animated dashed arrow with glowing tip, origin dot, face oval, and corner reticle).
class FaceMovementOverlayPainter extends CustomPainter {
  final FaceMovementPose pose;
  final double animationValue; // 0.0 to 1.0 from AnimationController
  final Color primaryGreen;
  final bool isDetected;

  FaceMovementOverlayPainter({
    required this.pose,
    required this.animationValue,
    this.primaryGreen = const Color(0xFF22C55E),
    this.isDetected = true,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);

    // Oval face guide dimensions
    final ovalW = (size.width * 0.58).clamp(160.0, 230.0);
    final ovalH = (size.height * 0.68).clamp(210.0, 310.0);
    final faceRect = Rect.fromCenter(center: center, width: ovalW, height: ovalH);

    // 1. Face Oval Guide
    final ovalPaint = Paint()
      ..color = Colors.white.withValues(alpha: 0.85)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.5;
    canvas.drawOval(faceRect, ovalPaint);

    // 2. Step-Specific Dynamic Overlay
    switch (pose) {
      case FaceMovementPose.front:
        _paintFrontalReticle(canvas, faceRect);
        break;
      case FaceMovementPose.left:
        _paintLeftArrow(canvas, center, ovalW, ovalH);
        break;
      case FaceMovementPose.right:
        _paintRightArrow(canvas, center, ovalW, ovalH);
        break;
      case FaceMovementPose.up:
        _paintUpArrow(canvas, center, ovalW, ovalH);
        break;
      case FaceMovementPose.down:
        _paintDownArrow(canvas, center, ovalW, ovalH);
        break;
    }
  }

  void _paintFrontalReticle(Canvas canvas, Rect faceRect) {
    // Pulsing reticle brackets at the 4 corners of faceRect
    final pulse = 0.85 + 0.15 * math.sin(animationValue * 2 * math.pi);
    final bracketColor = primaryGreen.withValues(alpha: pulse.clamp(0.4, 1.0));
    final reticlePaint = Paint()
      ..color = bracketColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3.5
      ..strokeCap = StrokeCap.round;

    final glowPaint = Paint()
      ..color = primaryGreen.withValues(alpha: 0.4 * pulse)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 7.0
      ..strokeCap = StrokeCap.round
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 5);

    const cornerLen = 26.0;
    final expandedRect = faceRect.inflate(8.0);

    for (final paint in [glowPaint, reticlePaint]) {
      // Top-Left
      canvas.drawLine(Offset(expandedRect.left, expandedRect.top + cornerLen),
          Offset(expandedRect.left, expandedRect.top), paint);
      canvas.drawLine(Offset(expandedRect.left, expandedRect.top),
          Offset(expandedRect.left + cornerLen, expandedRect.top), paint);

      // Top-Right
      canvas.drawLine(Offset(expandedRect.right - cornerLen, expandedRect.top),
          Offset(expandedRect.right, expandedRect.top), paint);
      canvas.drawLine(Offset(expandedRect.right, expandedRect.top),
          Offset(expandedRect.right, expandedRect.top + cornerLen), paint);

      // Bottom-Left
      canvas.drawLine(
          Offset(expandedRect.left, expandedRect.bottom - cornerLen),
          Offset(expandedRect.left, expandedRect.bottom),
          paint);
      canvas.drawLine(Offset(expandedRect.left, expandedRect.bottom),
          Offset(expandedRect.left + cornerLen, expandedRect.bottom), paint);

      // Bottom-Right
      canvas.drawLine(
          Offset(expandedRect.right - cornerLen, expandedRect.bottom),
          Offset(expandedRect.right, expandedRect.bottom),
          paint);
      canvas.drawLine(
          Offset(expandedRect.right, expandedRect.bottom),
          Offset(expandedRect.right, expandedRect.bottom - cornerLen),
          paint);
    }
  }

  void _paintLeftArrow(
      Canvas canvas, Offset center, double ovalW, double ovalH) {
    // Arrow moves horizontally from right to left across face center
    final startY = center.dy + 8;
    final startX = center.dx + ovalW * 0.22;
    final endX = center.dx - ovalW * 0.48;

    // Faint ghost silhouette turned to the left
    _paintGhostProfile(canvas, Offset(center.dx - ovalW * 0.35, center.dy), -1.0);

    // Origin circular dot
    final dotPaint = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.fill;
    final dotBorderPaint = Paint()
      ..color = primaryGreen
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.0;
    canvas.drawCircle(Offset(startX, startY), 4.5, dotPaint);
    canvas.drawCircle(Offset(startX, startY), 4.5, dotBorderPaint);

    // Flowing dashed line
    final linePaint = Paint()
      ..color = primaryGreen
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3.2
      ..strokeCap = StrokeCap.round;

    final glowLinePaint = Paint()
      ..color = primaryGreen.withValues(alpha: 0.45)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 7.0
      ..strokeCap = StrokeCap.round
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4);

    final phase = -animationValue * 28.0;
    _drawDashedLine(canvas, Offset(startX, startY), Offset(endX + 12, startY),
        glowLinePaint, 7.0, 5.0, phase);
    _drawDashedLine(canvas, Offset(startX, startY), Offset(endX + 12, startY),
        linePaint, 7.0, 5.0, phase);

    // Arrowhead tip pointing left
    final arrowTip = Offset(endX, startY);
    final pulse = 0.9 + 0.15 * math.sin(animationValue * 2 * math.pi);
    _drawArrowHead(
        canvas, arrowTip, math.pi, 14.0 * pulse, primaryGreen);
  }

  void _paintRightArrow(
      Canvas canvas, Offset center, double ovalW, double ovalH) {
    // Arrow moves horizontally from left to right across face center
    final startY = center.dy + 8;
    final startX = center.dx - ovalW * 0.22;
    final endX = center.dx + ovalW * 0.48;

    // Faint ghost silhouette turned to the right
    _paintGhostProfile(canvas, Offset(center.dx + ovalW * 0.35, center.dy), 1.0);

    // Origin circular dot
    final dotPaint = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.fill;
    final dotBorderPaint = Paint()
      ..color = primaryGreen
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.0;
    canvas.drawCircle(Offset(startX, startY), 4.5, dotPaint);
    canvas.drawCircle(Offset(startX, startY), 4.5, dotBorderPaint);

    // Flowing dashed line
    final linePaint = Paint()
      ..color = primaryGreen
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3.2
      ..strokeCap = StrokeCap.round;

    final glowLinePaint = Paint()
      ..color = primaryGreen.withValues(alpha: 0.45)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 7.0
      ..strokeCap = StrokeCap.round
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4);

    final phase = animationValue * 28.0;
    _drawDashedLine(canvas, Offset(startX, startY), Offset(endX - 12, startY),
        glowLinePaint, 7.0, 5.0, phase);
    _drawDashedLine(canvas, Offset(startX, startY), Offset(endX - 12, startY),
        linePaint, 7.0, 5.0, phase);

    // Arrowhead tip pointing right
    final arrowTip = Offset(endX, startY);
    final pulse = 0.9 + 0.15 * math.sin(animationValue * 2 * math.pi);
    _drawArrowHead(
        canvas, arrowTip, 0.0, 14.0 * pulse, primaryGreen);
  }

  void _paintUpArrow(Canvas canvas, Offset center, double ovalW, double ovalH) {
    final startX = center.dx;
    final startY = center.dy + ovalH * 0.15;
    final endY = center.dy - ovalH * 0.52;

    // Origin circular dot
    final dotPaint = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.fill;
    final dotBorderPaint = Paint()
      ..color = primaryGreen
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.0;
    canvas.drawCircle(Offset(startX, startY), 4.5, dotPaint);
    canvas.drawCircle(Offset(startX, startY), 4.5, dotBorderPaint);

    // Flowing vertical dashed line
    final linePaint = Paint()
      ..color = primaryGreen
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3.2
      ..strokeCap = StrokeCap.round;

    final glowLinePaint = Paint()
      ..color = primaryGreen.withValues(alpha: 0.45)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 7.0
      ..strokeCap = StrokeCap.round
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4);

    final phase = -animationValue * 28.0;
    _drawDashedLine(canvas, Offset(startX, startY), Offset(startX, endY + 12),
        glowLinePaint, 7.0, 5.0, phase);
    _drawDashedLine(canvas, Offset(startX, startY), Offset(startX, endY + 12),
        linePaint, 7.0, 5.0, phase);

    // Arrowhead tip pointing UP
    final arrowTip = Offset(startX, endY);
    final pulse = 0.9 + 0.15 * math.sin(animationValue * 2 * math.pi);
    _drawArrowHead(
        canvas, arrowTip, -math.pi / 2, 14.0 * pulse, primaryGreen);
  }

  void _paintDownArrow(
      Canvas canvas, Offset center, double ovalW, double ovalH) {
    final startX = center.dx;
    final startY = center.dy - ovalH * 0.15;
    final endY = center.dy + ovalH * 0.52;

    // Origin circular dot
    final dotPaint = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.fill;
    final dotBorderPaint = Paint()
      ..color = primaryGreen
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.0;
    canvas.drawCircle(Offset(startX, startY), 4.5, dotPaint);
    canvas.drawCircle(Offset(startX, startY), 4.5, dotBorderPaint);

    // Flowing vertical dashed line
    final linePaint = Paint()
      ..color = primaryGreen
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3.2
      ..strokeCap = StrokeCap.round;

    final glowLinePaint = Paint()
      ..color = primaryGreen.withValues(alpha: 0.45)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 7.0
      ..strokeCap = StrokeCap.round
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4);

    final phase = animationValue * 28.0;
    _drawDashedLine(canvas, Offset(startX, startY), Offset(startX, endY - 12),
        glowLinePaint, 7.0, 5.0, phase);
    _drawDashedLine(canvas, Offset(startX, startY), Offset(startX, endY - 12),
        linePaint, 7.0, 5.0, phase);

    // Arrowhead tip pointing DOWN
    final arrowTip = Offset(startX, endY);
    final pulse = 0.9 + 0.15 * math.sin(animationValue * 2 * math.pi);
    _drawArrowHead(
        canvas, arrowTip, math.pi / 2, 14.0 * pulse, primaryGreen);
  }

  void _paintGhostProfile(Canvas canvas, Offset pos, double direction) {
    final ghostPaint = Paint()
      ..color = Colors.white.withValues(alpha: 0.18)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.8;

    final path = Path();
    final s = direction.isNegative ? -1.0 : 1.0;
    path.moveTo(pos.dx - 18 * s, pos.dy - 35);
    path.quadraticBezierTo(pos.dx, pos.dy - 30, pos.dx + 12 * s, pos.dy - 10);
    path.lineTo(pos.dx + 18 * s, pos.dy + 4); // nose tip
    path.lineTo(pos.dx + 8 * s, pos.dy + 8);
    path.lineTo(pos.dx + 12 * s, pos.dy + 18); // chin
    path.quadraticBezierTo(pos.dx, pos.dy + 30, pos.dx - 18 * s, pos.dy + 35);

    canvas.drawPath(path, ghostPaint);
  }

  void _drawDashedLine(Canvas canvas, Offset p1, Offset p2, Paint paint,
      double dashLength, double gapLength, double phase) {
    final dx = p2.dx - p1.dx;
    final dy = p2.dy - p1.dy;
    final totalDistance = math.sqrt(dx * dx + dy * dy);
    if (totalDistance <= 0) return;

    final unitX = dx / totalDistance;
    final unitY = dy / totalDistance;
    final period = dashLength + gapLength;

    double start = (phase % period);
    if (start > 0) start -= period;

    while (start < totalDistance) {
      final segStart = math.max(0.0, start);
      final segEnd = math.min(totalDistance, start + dashLength);
      if (segEnd > segStart) {
        canvas.drawLine(
          Offset(p1.dx + unitX * segStart, p1.dy + unitY * segStart),
          Offset(p1.dx + unitX * segEnd, p1.dy + unitY * segEnd),
          paint,
        );
      }
      start += period;
    }
  }

  void _drawArrowHead(Canvas canvas, Offset tip, double angle, double length,
      Color arrowColor) {
    final fillPaint = Paint()
      ..color = arrowColor
      ..style = PaintingStyle.fill;

    final glowPaint = Paint()
      ..color = arrowColor.withValues(alpha: 0.5)
      ..style = PaintingStyle.fill
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 6);

    final path = Path();
    path.moveTo(tip.dx, tip.dy);
    path.lineTo(
      tip.dx - length * math.cos(angle - math.pi / 5),
      tip.dy - length * math.sin(angle - math.pi / 5),
    );
    path.lineTo(
      tip.dx - length * 0.55 * math.cos(angle),
      tip.dy - length * 0.55 * math.sin(angle),
    );
    path.lineTo(
      tip.dx - length * math.cos(angle + math.pi / 5),
      tip.dy - length * math.sin(angle + math.pi / 5),
    );
    path.close();

    canvas.drawPath(path, glowPaint);
    canvas.drawPath(path, fillPaint);
  }

  @override
  bool shouldRepaint(covariant FaceMovementOverlayPainter oldDelegate) {
    return oldDelegate.animationValue != animationValue ||
        oldDelegate.pose != pose ||
        oldDelegate.isDetected != isDetected;
  }
}

/// Custom painter for rendering the clean 5-pose head icons in the selector row.
class PoseHeadPainter extends CustomPainter {
  final FaceMovementPose pose;
  final Color strokeColor;
  final Color fillColor;

  PoseHeadPainter({
    required this.pose,
    required this.strokeColor,
    required this.fillColor,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final paint = Paint()
      ..color = strokeColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.8
      ..strokeCap = StrokeCap.round;

    final fill = Paint()
      ..color = fillColor
      ..style = PaintingStyle.fill;

    final w = size.width;
    final h = size.height;

    switch (pose) {
      case FaceMovementPose.front:
        // Oval head contour
        final headRect =
            Rect.fromCenter(center: center, width: w * 0.62, height: h * 0.72);
        canvas.drawOval(headRect, fill);
        canvas.drawOval(headRect, paint);
        // Neck lines
        canvas.drawLine(Offset(center.dx - w * 0.16, center.dy + h * 0.32),
            Offset(center.dx - w * 0.22, center.dy + h * 0.44), paint);
        canvas.drawLine(Offset(center.dx + w * 0.16, center.dy + h * 0.32),
            Offset(center.dx + w * 0.22, center.dy + h * 0.44), paint);
        break;

      case FaceMovementPose.left:
        // Head turned left
        final path = Path();
        path.moveTo(center.dx - w * 0.08, center.dy - h * 0.35);
        path.quadraticBezierTo(
            center.dx + w * 0.32, center.dy - h * 0.25, center.dx + w * 0.28, center.dy + h * 0.15);
        path.quadraticBezierTo(
            center.dx + w * 0.22, center.dy + h * 0.35, center.dx - w * 0.05, center.dy + h * 0.36);
        path.lineTo(center.dx - w * 0.22, center.dy + h * 0.20); // nose/chin contour
        path.quadraticBezierTo(
            center.dx - w * 0.32, center.dy - h * 0.10, center.dx - w * 0.08, center.dy - h * 0.35);
        canvas.drawPath(path, fill);
        canvas.drawPath(path, paint);
        break;

      case FaceMovementPose.right:
        // Head turned right
        final path = Path();
        path.moveTo(center.dx + w * 0.08, center.dy - h * 0.35);
        path.quadraticBezierTo(
            center.dx - w * 0.32, center.dy - h * 0.25, center.dx - w * 0.28, center.dy + h * 0.15);
        path.quadraticBezierTo(
            center.dx - w * 0.22, center.dy + h * 0.35, center.dx + w * 0.05, center.dy + h * 0.36);
        path.lineTo(center.dx + w * 0.22, center.dy + h * 0.20);
        path.quadraticBezierTo(
            center.dx + w * 0.32, center.dy - h * 0.10, center.dx + w * 0.08, center.dy - h * 0.35);
        canvas.drawPath(path, fill);
        canvas.drawPath(path, paint);
        break;

      case FaceMovementPose.up:
        // Head looking up
        final headRect = Rect.fromCenter(
            center: Offset(center.dx, center.dy - h * 0.05),
            width: w * 0.60,
            height: h * 0.65);
        canvas.drawOval(headRect, fill);
        canvas.drawOval(headRect, paint);
        // Subtle upward indicator line / chin
        canvas.drawLine(Offset(center.dx - w * 0.12, center.dy + h * 0.15),
            Offset(center.dx + w * 0.12, center.dy + h * 0.15), paint);
        break;

      case FaceMovementPose.down:
        // Head looking down
        final headRect = Rect.fromCenter(
            center: Offset(center.dx, center.dy + h * 0.05),
            width: w * 0.60,
            height: h * 0.65);
        canvas.drawOval(headRect, fill);
        canvas.drawOval(headRect, paint);
        // Subtle downward indicator line
        canvas.drawLine(Offset(center.dx - w * 0.12, center.dy + h * 0.25),
            Offset(center.dx + w * 0.12, center.dy + h * 0.25), paint);
        break;
    }
  }

  @override
  bool shouldRepaint(covariant PoseHeadPainter oldDelegate) {
    return oldDelegate.pose != pose ||
        oldDelegate.strokeColor != strokeColor ||
        oldDelegate.fillColor != fillColor;
  }
}

/// The Top Instruction Card displayed during live camera capture.
class FaceMovementTopCard extends StatelessWidget {
  final FaceMovementPose pose;
  final double holdProgress; // 0.0 to 1.0

  const FaceMovementTopCard({
    Key? key,
    required this.pose,
    this.holdProgress = 0.0,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;

    IconData stepIcon;
    switch (pose) {
      case FaceMovementPose.front:
        stepIcon = Icons.filter_center_focus_rounded;
        break;
      case FaceMovementPose.left:
        stepIcon = Icons.turn_left_rounded;
        break;
      case FaceMovementPose.right:
        stepIcon = Icons.turn_right_rounded;
        break;
      case FaceMovementPose.up:
        stepIcon = Icons.arrow_upward_rounded;
        break;
      case FaceMovementPose.down:
        stepIcon = Icons.arrow_downward_rounded;
        break;
    }

    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.md,
        vertical: AppSpacing.sm + 2,
      ),
      decoration: BoxDecoration(
        color: colors.isDark ? const Color(0xFF1E1C27) : Colors.white,
        borderRadius: BorderRadius.circular(AppRadius.card),
        border: Border.all(
          color: colors.border.withValues(alpha: 0.8),
          width: 1.0,
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.06),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          // Left Icon Box
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: colors.presentBg,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(stepIcon, color: colors.present, size: 24),
          ),
          const SizedBox(width: AppSpacing.md),

          // Instruction Text & Progress Bar
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  pose.title,
                  style: TextStyle(
                    fontSize: 14.5,
                    fontWeight: FontWeight.bold,
                    color: colors.textPrimary,
                  ),
                ),
                const SizedBox(height: 4),
                if (pose == FaceMovementPose.front) ...[
                  Text(
                    pose.subtitle,
                    style: TextStyle(
                      fontSize: 12,
                      color: colors.textSecondary,
                    ),
                  ),
                ] else ...[
                  // Dynamic Hold Progress Bar
                  ClipRRect(
                    borderRadius: BorderRadius.circular(3),
                    child: LinearProgressIndicator(
                      value: holdProgress.clamp(0.0, 1.0),
                      minHeight: 5,
                      backgroundColor: colors.surfaceMuted.withValues(alpha: 0.5),
                      valueColor: AlwaysStoppedAnimation<Color>(colors.present),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Status Pill displayed directly below the live camera viewport.
class FaceMovementStatusPill extends StatelessWidget {
  final FaceMovementPose pose;
  final bool isDetected;

  const FaceMovementStatusPill({
    Key? key,
    required this.pose,
    this.isDetected = true,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;

    final String statusText = pose == FaceMovementPose.front
        ? 'Face detected'
        : 'Good! Hold for a moment...';

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
          decoration: BoxDecoration(
            color: colors.presentBg,
            borderRadius: BorderRadius.circular(AppRadius.pill),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.check_circle_rounded,
                  color: colors.present, size: 16),
              const SizedBox(width: 6),
              Text(
                statusText,
                style: TextStyle(
                  fontSize: 12.5,
                  fontWeight: FontWeight.bold,
                  color: colors.present,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 6),
        Text(
          'Please follow the animation',
          style: TextStyle(
            fontSize: 12.5,
            fontWeight: FontWeight.w500,
            color: colors.textMuted,
          ),
        ),
      ],
    );
  }
}

/// The 5-Step Pose Progress Indicator Row matching the reference screenshot.
class FacePoseSelectorRow extends StatelessWidget {
  final FaceMovementPose currentPose;
  final List<String> completedSteps;
  final ValueChanged<FaceMovementPose>? onPoseSelected;

  const FacePoseSelectorRow({
    Key? key,
    required this.currentPose,
    this.completedSteps = const [],
    this.onPoseSelected,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;

    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
      children: FaceMovementPose.values.map((p) {
        final isActive = p == currentPose;
        final isCompleted = completedSteps.contains(p.stepKey);

        Color circleBg;
        Color borderColor;
        Color iconStroke;
        Color iconFill;

        if (isActive) {
          circleBg = colors.presentBg;
          borderColor = colors.present;
          iconStroke = colors.present;
          iconFill = colors.present.withValues(alpha: 0.2);
        } else if (isCompleted) {
          circleBg = colors.presentBg.withValues(alpha: 0.6);
          borderColor = colors.present.withValues(alpha: 0.5);
          iconStroke = colors.present;
          iconFill = colors.present.withValues(alpha: 0.15);
        } else {
          circleBg = colors.isDark ? const Color(0xFF1F1D2B) : const Color(0xFFF3F4F6);
          borderColor = colors.border.withValues(alpha: 0.6);
          iconStroke = colors.textMuted;
          iconFill = Colors.transparent;
        }

        return GestureDetector(
          onTap: () {
            if (onPoseSelected != null) {
              onPoseSelected!(p);
            }
          },
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: circleBg,
                  shape: BoxShape.circle,
                  border: Border.all(
                    color: borderColor,
                    width: isActive ? 2.4 : 1.2,
                  ),
                ),
                child: Center(
                  child: CustomPaint(
                    size: const Size(26, 26),
                    painter: PoseHeadPainter(
                      pose: p,
                      strokeColor: iconStroke,
                      fillColor: iconFill,
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 4),
              Text(
                p.label,
                style: TextStyle(
                  fontSize: 11.5,
                  fontWeight: isActive ? FontWeight.bold : FontWeight.w500,
                  color: isActive
                      ? colors.present
                      : (isCompleted ? colors.textPrimary : colors.textMuted),
                ),
              ),
            ],
          ),
        );
      }).toList(),
    );
  }
}
