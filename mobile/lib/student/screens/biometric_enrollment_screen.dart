import 'dart:async';
import 'dart:io';
import 'package:camera/camera.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../core/network/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../models/biometric_enrollment_model.dart';
import '../../services/biometric_enrollment_service.dart';
import '../../widgets/widgets.dart';
import '../widgets/face_movement_animation.dart';

class BiometricEnrollmentScreen extends StatefulWidget {
  const BiometricEnrollmentScreen({Key? key}) : super(key: key);

  @override
  State<BiometricEnrollmentScreen> createState() =>
      _BiometricEnrollmentScreenState();
}

class _BiometricEnrollmentScreenState extends State<BiometricEnrollmentScreen>
    with TickerProviderStateMixin {
  final ImagePicker _picker = ImagePicker();
  File? _selectedImage;
  Uint8List? _selectedImageBytes;
  String? _selectedImageName;
  bool _showingIntro = true;
  String _currentStep = 'FRONTAL';
  bool _isMirrored = false;

  // Live Camera & Face Movement Animation state
  CameraController? _cameraController;
  AnimationController? _animController;
  bool _isLiveCapturing = false;
  bool _isCameraInitializing = false;
  String? _cameraErrorMessage;
  double _holdProgress = 0.0;
  Timer? _holdTimer;
  FaceMovementPose _activePose = FaceMovementPose.front;

  @override
  void initState() {
    super.initState();
    _retrieveLostData();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final service =
          Provider.of<BiometricEnrollmentService>(context, listen: false);
      service.fetchEnrollmentStatus().then((_) {
        if (mounted) {
          _syncCurrentStep(service.status);
        }
      });
    });
  }

  @override
  void dispose() {
    _holdTimer?.cancel();
    _animController?.dispose();
    _cameraController?.dispose();
    super.dispose();
  }

  FaceMovementPose _resolvePose() {
    return FaceMovementPoseExt.fromStep(_currentStep);
  }

  Future<void> _retrieveLostData() async {
    try {
      final LostDataResponse response = await _picker.retrieveLostData();
      if (response.isEmpty) return;
      if (response.file != null && mounted) {
        final bytes = await response.file!.readAsBytes();
        final file = kIsWeb ? null : File(response.file!.path);
        setState(() {
          _selectedImage = file;
          _selectedImageBytes = bytes;
          _selectedImageName = response.file!.name;
        });
        final service =
            Provider.of<BiometricEnrollmentService>(context, listen: false);
        await service.validatePoseBytes(
            bytes, response.file!.name, _currentStep,
            mirrored: _isMirrored);
      } else if (response.exception != null && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
              content: Text('Camera error: ${response.exception!.message}')),
        );
      }
    } catch (_) {}
  }

  void _syncCurrentStep(EnrollmentStatusModel? status) {
    if (status == null) return;
    if (status.templatesCount == 0) {
      _currentStep = 'FRONTAL';
    } else if (status.templatesCount == 1) {
      _currentStep = 'LEFT_15';
    } else if (status.templatesCount == 2) {
      _currentStep = 'RIGHT_15';
    } else {
      _currentStep = 'COMPLETE';
    }
    _activePose = _resolvePose();
    if (status.templatesCount >= 3) {
      _showingIntro = false;
    }
    if (mounted) {
      setState(() {});
    }
  }

  String _getStepBadgeText(String step) {
    switch (step) {
      case 'FRONTAL':
        return 'STEP 1 / 3 — FRONT';
      case 'LEFT_15':
        return 'STEP 2 / 3 — LEFT ~15°';
      case 'RIGHT_15':
        return 'STEP 3 / 3 — RIGHT ~15°';
      case 'UP':
        return 'STEP 4 — LOOK UP';
      case 'DOWN':
        return 'STEP 5 — LOOK DOWN';
      default:
        return 'COMPLETE';
    }
  }

  String _getStepTitle(String step) {
    switch (step) {
      case 'FRONTAL':
        return 'Step 1 of 3: Frontal Reference';
      case 'LEFT_15':
        return 'Step 2 of 3: Slight Left Angle (15°)';
      case 'RIGHT_15':
        return 'Step 3 of 3: Slight Right Angle (15°)';
      case 'UP':
        return 'Step 4: Look Up Angle';
      case 'DOWN':
        return 'Step 5: Look Down Angle';
      default:
        return 'Enrollment Complete';
    }
  }

  String _getStepTargetAngle(String step) {
    switch (step) {
      case 'FRONTAL':
        return 'Target: 0° ±8° (Center)';
      case 'LEFT_15':
        return 'Target: approximately 15° left (9° – 21°)';
      case 'RIGHT_15':
        return 'Target: approximately 15° right (9° – 21°)';
      case 'UP':
        return 'Target: approximately 15° up (7° – 23°)';
      case 'DOWN':
        return 'Target: approximately 15° down (-23° – -7°)';
      default:
        return 'All captures accepted';
    }
  }

  List<String> _getStepGuidance(String step) {
    switch (step) {
      case 'FRONTAL':
        return const [
          'Look directly at the camera.',
          'Keep your head straight.',
          'Keep both eyes clearly visible.',
          'Keep your nose centered between the eyes.',
          'Do not tilt or rotate your head.'
        ];
      case 'LEFT_15':
        return const [
          'Slowly turn your head slightly to the LEFT.',
          'Do not move the camera.',
          'Keep both eyes visible.',
          'Do not tilt your head upward or downward.'
        ];
      case 'RIGHT_15':
        return const [
          'Slowly turn your head slightly to the RIGHT.',
          'Do not move the camera.',
          'Keep both eyes visible.',
          'Do not tilt your head upward or downward.'
        ];
      case 'UP':
        return const [
          'Tilt your head slightly UPWARDS.',
          'Keep your face centered in the frame.',
          'Keep both eyes visible.',
          'Do not turn your head left or right.'
        ];
      case 'DOWN':
        return const [
          'Tilt your head slightly DOWNWARDS.',
          'Keep your face centered in the frame.',
          'Keep both eyes visible.',
          'Do not turn your head left or right.'
        ];
      default:
        return const ['Enrollment verified.'];
    }
  }

  // --- Live Camera & Animation Controls ---

  Future<void> _startLiveCamera() async {
    setState(() {
      _isLiveCapturing = true;
      _isCameraInitializing = true;
      _cameraErrorMessage = null;
      _holdProgress = 0.0;
      _activePose = _resolvePose();
    });

    _startAnimation();

    try {
      final cameras = await availableCameras();
      CameraDescription? frontCamera;
      for (final cam in cameras) {
        if (cam.lensDirection == CameraLensDirection.front) {
          frontCamera = cam;
          break;
        }
      }
      frontCamera ??= cameras.isNotEmpty ? cameras.first : null;

      if (frontCamera != null) {
        final controller = CameraController(
          frontCamera,
          ResolutionPreset.high,
          enableAudio: false,
          imageFormatGroup: ImageFormatGroup.jpeg,
        );
        await controller.initialize();
        if (mounted && _isLiveCapturing) {
          setState(() {
            _cameraController = controller;
            _isCameraInitializing = false;
          });
          _startHoldProgressSimulation();
          return;
        } else {
          await controller.dispose();
        }
      } else {
        if (mounted) {
          setState(() {
            _isCameraInitializing = false;
            _cameraErrorMessage = 'No camera found on device.';
          });
        }
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _isCameraInitializing = false;
          _cameraErrorMessage = 'Camera unavailable. Use Upload / Gallery capture below.';
        });
      }
    }
  }

  void _startAnimation() {
    _animController?.stop();
    _animController?.dispose();
    _animController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1400),
    )..repeat();
  }

  void _stopLiveCameraAndAnimation() {
    _holdTimer?.cancel();
    _holdTimer = null;
    _animController?.stop();
    _animController?.dispose();
    _animController = null;
    _cameraController?.dispose();
    _cameraController = null;
    if (mounted) {
      setState(() {
        _isLiveCapturing = false;
        _isCameraInitializing = false;
        _holdProgress = 0.0;
      });
    }
  }

  void _startHoldProgressSimulation() {
    _holdTimer?.cancel();
    _holdProgress = 0.0;
    const tickDuration = Duration(milliseconds: 60);
    const totalTicks = 45; // ~2.7s smooth hold
    int currentTick = 0;

    _holdTimer = Timer.periodic(tickDuration, (timer) {
      if (!mounted || !_isLiveCapturing) {
        timer.cancel();
        return;
      }
      currentTick++;
      setState(() {
        _holdProgress = (currentTick / totalTicks).clamp(0.0, 1.0);
      });

      if (currentTick >= totalTicks) {
        timer.cancel();
        _takeLivePhoto();
      }
    });
  }

  Future<void> _takeLivePhoto() async {
    if (_cameraController != null && _cameraController!.value.isInitialized) {
      try {
        final XFile pic = await _cameraController!.takePicture();
        final bytes = await pic.readAsBytes();
        final file = kIsWeb ? null : File(pic.path);
        _stopLiveCameraAndAnimation();
        if (!mounted) return;
        setState(() {
          _selectedImage = file;
          _selectedImageBytes = bytes;
          _selectedImageName = pic.name;
        });
        final service =
            Provider.of<BiometricEnrollmentService>(context, listen: false);
        await service.validatePoseBytes(bytes, pic.name, _currentStep,
            mirrored: _isMirrored);
        return;
      } catch (e) {
        debugPrint('Camera capture error: $e');
      }
    }

    // Fallback: stop live preview and open camera picker
    _stopLiveCameraAndAnimation();
    _pickAndValidateImage(ImageSource.camera);
  }

  Future<void> _pickAndValidateImage(ImageSource source) async {
    final service =
        Provider.of<BiometricEnrollmentService>(context, listen: false);
    try {
      final XFile? pickedFile = await _picker.pickImage(
        source: source,
        maxWidth: 960,
        maxHeight: 960,
        imageQuality: 85,
        preferredCameraDevice: CameraDevice.front,
      );

      if (pickedFile == null || !mounted) return;

      final bytes = await pickedFile.readAsBytes();
      final file = kIsWeb ? null : File(pickedFile.path);
      service.clearValidation();
      setState(() {
        _selectedImage = file;
        _selectedImageBytes = bytes;
        _selectedImageName = pickedFile.name;
      });

      await service.validatePoseBytes(bytes, pickedFile.name, _currentStep,
          mirrored: _isMirrored);
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error accessing camera/image: $e')),
      );
    }
  }

  Future<void> _submitCapture() async {
    if (_selectedImageBytes == null && _selectedImage == null) return;
    final service =
        Provider.of<BiometricEnrollmentService>(context, listen: false);
    final colors = context.colors;

    final bool success = _selectedImageBytes != null
        ? await service.captureTemplateBytes(
            _selectedImageBytes!,
            _selectedImageName ?? 'face.jpg',
            _currentStep,
            mirrored: _isMirrored,
          )
        : await service.captureTemplate(_selectedImage!, _currentStep,
            mirrored: _isMirrored);
    if (!mounted) return;

    if (success) {
      setState(() {
        _selectedImage = null;
        _selectedImageBytes = null;
        _selectedImageName = null;
        _syncCurrentStep(service.status);
      });

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: colors.present,
          content: Text(service.successMessage ?? 'Capture accepted!'),
        ),
      );
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: colors.absent,
          content: Text(service.errorMessage ??
              'Capture failed validation. Please retry.'),
        ),
      );
    }
  }

  void _confirmReset() {
    final colors = context.colors;
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: colors.surface,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.dialog),
          side: BorderSide(color: colors.border),
        ),
        title: Text('Reset Face Enrollment?',
            style: TextStyle(
                fontWeight: FontWeight.bold, color: colors.textPrimary)),
        content: Text(
          'This will delete all previously captured face templates and restart the 3-step capture process.',
          style: TextStyle(color: colors.textSecondary),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child:
                Text('Cancel', style: TextStyle(color: colors.textSecondary)),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: colors.error,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(AppRadius.pill)),
            ),
            onPressed: () async {
              Navigator.pop(ctx);
              final service = Provider.of<BiometricEnrollmentService>(context,
                  listen: false);
              await service.resetEnrollment();
              setState(() {
                _selectedImage = null;
                _selectedImageBytes = null;
                _selectedImageName = null;
                _currentStep = 'FRONTAL';
              });
            },
            child: const Text('Reset All'),
          ),
        ],
      ),
    );
  }

  Widget _buildIntroView() {
    final colors = context.colors;
    final typography = context.typography;

    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(
          horizontal: AppSpacing.xl,
          vertical: AppSpacing.lg,
        ),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 480),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              // 1. Centered floating animated character above the card
              const _FaceCharacterAnimation(),

              // 2. Vertical gap between character and card
              const SizedBox(height: 12),

              // 3. Existing Face Capture Protocol card
              GlassCard(
                variant: GlassCardVariant.elevated,
                padding: const EdgeInsets.all(AppSpacing.xl),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.all(AppSpacing.sm),
                          decoration: BoxDecoration(
                            color: colors.heroChip,
                            shape: BoxShape.circle,
                          ),
                          child: Icon(Icons.face_retouching_natural_rounded,
                              color: colors.primary, size: 28),
                        ),
                        const SizedBox(width: AppSpacing.md),
                        Expanded(
                          child: Text(
                            'Face Capture Protocol',
                            style: typography.titleLarge.copyWith(
                              fontWeight: FontWeight.bold,
                              color: colors.textPrimary,
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: AppSpacing.lg),
                    Text(
                      'Before starting:',
                      style: TextStyle(
                          fontWeight: FontWeight.bold,
                          fontSize: 14,
                          color: colors.textPrimary),
                    ),
                    const SizedBox(height: AppSpacing.sm),
                    Text('• Use good, even lighting.',
                        style: TextStyle(
                            fontSize: 13, color: colors.textSecondary)),
                    const SizedBox(height: 4),
                    Text('• Keep the camera at eye level.',
                        style: TextStyle(
                            fontSize: 13, color: colors.textSecondary)),
                    const SizedBox(height: 4),
                    Text('• Keep your face fully visible.',
                        style: TextStyle(
                            fontSize: 13, color: colors.textSecondary)),
                    const SizedBox(height: 4),
                    Text('• Remove sunglasses/masks where possible.',
                        style: TextStyle(
                            fontSize: 13, color: colors.textSecondary)),
                    const SizedBox(height: 4),
                    Text('• Keep the camera steady.',
                        style: TextStyle(
                            fontSize: 13, color: colors.textSecondary)),
                    const SizedBox(height: 4),
                    Text('• Do not use another person\'s photo.',
                        style: TextStyle(
                            fontSize: 13, color: colors.textSecondary)),
                    const SizedBox(height: AppSpacing.lg),
                    Text(
                      'You will capture 3 face templates:',
                      style: TextStyle(
                          fontWeight: FontWeight.bold,
                          fontSize: 14,
                          color: colors.textPrimary),
                    ),
                    const SizedBox(height: AppSpacing.sm),
                    Text('1. Straight / Front (0° ±8°)',
                        style: TextStyle(
                            fontSize: 13, color: colors.textSecondary)),
                    const SizedBox(height: 4),
                    Text('2. Slight Left (~15° ±6°)',
                        style: TextStyle(
                            fontSize: 13, color: colors.textSecondary)),
                    const SizedBox(height: 4),
                    Text('3. Slight Right (~15° ±6°)',
                        style: TextStyle(
                            fontSize: 13, color: colors.textSecondary)),
                    const SizedBox(height: AppSpacing.md),
                    Text(
                      'Follow the on-screen guide for each capture.',
                      style: TextStyle(
                          fontStyle: FontStyle.italic, color: colors.textMuted),
                    ),
                    const SizedBox(height: AppSpacing.xl),
                    PrimaryButton(
                      text: 'Start Enrollment',
                      isFullWidth: true,
                      onPressed: () {
                        setState(() {
                          _showingIntro = false;
                        });
                      },
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildProgressHeader(EnrollmentStatusModel? status) {
    final colors = context.colors;
    final count = status?.templatesCount ?? 0;
    final isComplete = count >= 3;

    return GlassCard(
      variant:
          isComplete ? GlassCardVariant.elevated : GlassCardVariant.standard,
      tint: isComplete ? colors.presentBg : null,
      borderColor: isComplete ? colors.present : null,
      padding: const EdgeInsets.all(AppSpacing.cardInnerPadding),
      child: Column(
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  isComplete ? 'ENROLLMENT COMPLETE' : 'ENROLLMENT IN PROGRESS',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 1.1,
                    color: isComplete ? colors.present : colors.textSecondary,
                  ),
                ),
              ),
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: isComplete ? colors.present : colors.primary,
                  borderRadius: AppRadius.pillBorder,
                ),
                child: Text(
                  '$count / 3 Captures',
                  style: TextStyle(
                    color: isComplete ? Colors.white : colors.onPrimary,
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.md),
          ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: LinearProgressIndicator(
              value: (count / 3.0).clamp(0.0, 1.0),
              minHeight: 8,
              backgroundColor: colors.surfaceMuted,
              valueColor: AlwaysStoppedAnimation<Color>(
                isComplete ? colors.present : colors.primary,
              ),
            ),
          ),
          const SizedBox(height: AppSpacing.sm),
          Text(
            isComplete
                ? 'Face enrollment complete — 3 of 3 captures accepted.'
                : (status?.message ??
                    'Complete all 3 captures to finish enrollment.'),
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: isComplete ? colors.present : colors.textPrimary,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildLiveAssistanceGuide(PoseValidationResultModel val) {
    final colors = context.colors;
    final bool isReady = val.isReady;
    final statusColor = isReady ? colors.present : colors.warning;
    final statusBg = isReady ? colors.presentBg : colors.warningBg;

    final bool yawOk = _isYawInRange(val);
    final bool pitchOk = _isPitchInRange(val);
    final bool rollOk = _isRollInRange(val);

    String headAngleText;
    if (yawOk) {
      headAngleText = 'Angle: Correct';
    } else if (val.status == 'POSE_TOO_LEFT') {
      headAngleText = 'Turn slightly RIGHT';
    } else if (val.status == 'POSE_TOO_RIGHT') {
      headAngleText = 'Turn slightly LEFT';
    } else if (val.status == 'POSE_WRONG_DIRECTION') {
      headAngleText =
          _currentStep == 'LEFT_15' ? 'Turn to LEFT' : 'Turn to RIGHT';
    } else if (val.pose != null && val.pose!.yaw < 0) {
      headAngleText =
          _currentStep == 'LEFT_15' ? 'Turn less LEFT' : 'Turn slightly RIGHT';
    } else {
      headAngleText =
          _currentStep == 'RIGHT_15' ? 'Turn less RIGHT' : 'Turn slightly LEFT';
    }

    String tiltText;
    if (pitchOk) {
      tiltText = 'Tilt: Level';
    } else if (val.status == 'HEAD_TOO_HIGH') {
      tiltText = 'Tilt: Lower Head';
    } else if (val.status == 'HEAD_TOO_LOW') {
      tiltText = 'Tilt: Raise Head';
    } else {
      tiltText = 'Tilt: Straighten';
    }

    String rollText = rollOk ? 'Position: Upright' : 'Position: Keep Level';

    return GlassCard(
      variant: GlassCardVariant.standard,
      borderColor: statusColor,
      borderWidth: 1.8,
      padding: const EdgeInsets.all(AppSpacing.cardInnerPadding),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Icon(
                isReady
                    ? Icons.check_circle_rounded
                    : Icons.info_outline_rounded,
                color: statusColor,
                size: 22,
              ),
              const SizedBox(width: AppSpacing.sm),
              Expanded(
                child: Text(
                  val.status.replaceAll('_', ' '),
                  style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                      color: statusColor),
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(width: AppSpacing.sm),
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: statusBg,
                  borderRadius: AppRadius.smallBorder,
                ),
                child: Text(
                  isReady ? 'READY' : 'RETRY NEEDED',
                  style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: statusColor),
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.sm),
          Text(
            val.message,
            style: TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w600,
                color: colors.textPrimary),
          ),
          Divider(height: 20, color: colors.border),
          if (val.pose != null) ...[
            Wrap(
              alignment: WrapAlignment.center,
              spacing: AppSpacing.sm,
              runSpacing: AppSpacing.xs,
              children: [
                _buildQualitativeChip(headAngleText, yawOk),
                _buildQualitativeChip(tiltText, pitchOk),
                _buildQualitativeChip(rollText, rollOk),
              ],
            ),
            const SizedBox(height: AppSpacing.md),
          ],
          Wrap(
            alignment: WrapAlignment.spaceAround,
            spacing: AppSpacing.sm,
            runSpacing: AppSpacing.xs,
            children: [
              _buildMiniMetric('Face Detection',
                  val.faceBox != null ? 'Detected' : 'Searching'),
              if (val.lighting != null)
                _buildMiniMetric('Lighting', val.lighting!),
              if (val.confidence != null)
                _buildMiniMetric(
                    'Clarity', val.confidence! >= 0.8 ? 'Good' : 'Moderate'),
            ],
          ),
        ],
      ),
    );
  }

  bool _isYawInRange(PoseValidationResultModel val) {
    if (val.pose == null) return false;
    final y = val.pose!.yaw;
    final min = val.targetRange?['yaw_min'] ??
        (_currentStep == 'FRONTAL'
            ? -8.0
            : (_currentStep == 'LEFT_15' ? -21.0 : 9.0));
    final max = val.targetRange?['yaw_max'] ??
        (_currentStep == 'FRONTAL'
            ? 8.0
            : (_currentStep == 'LEFT_15' ? -9.0 : 21.0));
    return y >= min && y <= max;
  }

  bool _isPitchInRange(PoseValidationResultModel val) {
    if (val.pose == null) return false;
    final p = val.pose!.pitch;
    final min = val.targetRange?['pitch_min'] ??
        (_currentStep == 'UP' ? 7.0 : (_currentStep == 'DOWN' ? -23.0 : -8.0));
    final max = val.targetRange?['pitch_max'] ??
        (_currentStep == 'UP' ? 23.0 : (_currentStep == 'DOWN' ? -7.0 : 8.0));
    return p >= min && p <= max;
  }

  bool _isRollInRange(PoseValidationResultModel val) {
    if (val.pose == null) return false;
    final r = val.pose!.roll;
    final min = val.targetRange?['roll_min'] ?? -8.0;
    final max = val.targetRange?['roll_max'] ?? 8.0;
    return r >= min && r <= max;
  }

  Widget _buildQualitativeChip(String text, bool inRange) {
    final colors = context.colors;
    final color = inRange ? colors.present : colors.warning;
    final bg = inRange ? colors.presentBg : colors.warningBg;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: AppRadius.smallBorder,
        border: Border.all(color: color.withValues(alpha: 0.5)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(inRange ? Icons.check_rounded : Icons.sync_problem_rounded,
              size: 14, color: color),
          const SizedBox(width: 4),
          Text(
            text,
            style: TextStyle(
                fontSize: 11, fontWeight: FontWeight.bold, color: color),
          ),
        ],
      ),
    );
  }

  Widget _buildMiniMetric(String label, String value) {
    final colors = context.colors;
    return Text.rich(
      TextSpan(
        text: '$label: ',
        style: TextStyle(fontSize: 11, color: colors.textMuted),
        children: [
          TextSpan(
            text: value,
            style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.bold,
                color: colors.textPrimary),
          ),
        ],
      ),
    );
  }

  Widget _buildImagePreview(BiometricEnrollmentService service) {
    final colors = context.colors;
    final val = service.lastValidation;
    final isReady = val?.isReady ?? false;

    return LayoutBuilder(
      builder: (context, constraints) {
        final previewHeight = (constraints.maxWidth * 0.75).clamp(240.0, 320.0);
        final ovalWidth = (previewHeight * 0.48).clamp(115.0, 160.0);
        final ovalHeight = (previewHeight * 0.65).clamp(155.0, 210.0);

        return ClipRRect(
          borderRadius: AppRadius.cardBorder,
          child: Container(
            height: previewHeight,
            width: double.infinity,
            decoration: BoxDecoration(
              color: colors.isDark
                  ? const Color(0xFF14131B)
                  : const Color(0xFF1F1D2B),
              borderRadius: AppRadius.cardBorder,
              border: Border.all(
                color: isReady ? colors.present : colors.glassBorder,
                width: isReady ? 2.0 : 1.2,
              ),
            ),
            child: Stack(
              alignment: Alignment.center,
              children: [
                _selectedImageBytes != null
                    ? Image.memory(
                        _selectedImageBytes!,
                        height: previewHeight,
                        width: double.infinity,
                        fit: BoxFit.contain,
                      )
                    : kIsWeb
                        ? Image.network(
                            _selectedImage!.path,
                            height: previewHeight,
                            width: double.infinity,
                            fit: BoxFit.contain,
                          )
                        : Image.file(
                            _selectedImage!,
                            height: previewHeight,
                            width: double.infinity,
                            fit: BoxFit.contain,
                          ),
                Container(
                  width: ovalWidth,
                  height: ovalHeight,
                  decoration: BoxDecoration(
                    border: Border.all(
                      color: isReady ? colors.present : Colors.white70,
                      width: 2.2,
                    ),
                    borderRadius: BorderRadius.circular(ovalWidth / 2),
                  ),
                ),
                Container(
                  width: 8,
                  height: 8,
                  decoration: BoxDecoration(
                    color: isReady ? colors.present : Colors.white70,
                    shape: BoxShape.circle,
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  /// Live Camera Capture View matching reference screenshot media_1792600895960_1254f722.jpg
  Widget _buildLiveCaptureView(BiometricEnrollmentService service) {
    final colors = context.colors;
    final currentPose = _activePose;

    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(
          horizontal: AppSpacing.md,
          vertical: AppSpacing.sm,
        ),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 480),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // 1. Top Instruction Card
              FaceMovementTopCard(
                pose: currentPose,
                holdProgress: _holdProgress,
              ),
              const SizedBox(height: AppSpacing.md),

              // 2. Camera Viewport
              LayoutBuilder(
                builder: (context, constraints) {
                  final previewH =
                      (constraints.maxWidth * 0.95).clamp(260.0, 360.0);
                  return ClipRRect(
                    borderRadius: BorderRadius.circular(AppRadius.card),
                    child: Container(
                      height: previewH,
                      width: double.infinity,
                      decoration: BoxDecoration(
                        color: colors.isDark
                            ? const Color(0xFF14131B)
                            : const Color(0xFF1F1D2B),
                        borderRadius: BorderRadius.circular(AppRadius.card),
                        border: Border.all(
                          color: colors.present.withValues(alpha: 0.4),
                          width: 1.5,
                        ),
                      ),
                      child: Stack(
                        alignment: Alignment.center,
                        children: [
                          if (_cameraController != null &&
                              _cameraController!.value.isInitialized)
                            SizedBox.expand(
                              child: FittedBox(
                                fit: BoxFit.cover,
                                child: SizedBox(
                                  width: _cameraController!
                                          .value.previewSize?.height ??
                                      1,
                                  height: _cameraController!
                                          .value.previewSize?.width ??
                                      1,
                                  child: CameraPreview(_cameraController!),
                                ),
                              ),
                            )
                          else
                            Center(
                              child: Column(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  if (_isCameraInitializing)
                                    const CircularProgressIndicator()
                                  else ...[
                                    Icon(
                                      Icons.camera_front_rounded,
                                      size: 52,
                                      color:
                                          Colors.white.withValues(alpha: 0.5),
                                    ),
                                    const SizedBox(height: 8),
                                    Text(
                                      _cameraErrorMessage ??
                                          'Camera Active & Ready',
                                      style: TextStyle(
                                        color:
                                            Colors.white.withValues(alpha: 0.7),
                                        fontSize: 12.5,
                                      ),
                                    ),
                                  ],
                                ],
                              ),
                            ),

                          // Live Dynamic Facial Movement Overlay (Dashed arrow / Corner reticle)
                          if (_animController != null)
                            Positioned.fill(
                              child: AnimatedBuilder(
                                animation: _animController!,
                                builder: (context, child) {
                                  return CustomPaint(
                                    painter: FaceMovementOverlayPainter(
                                      pose: currentPose,
                                      animationValue:
                                          _animController?.value ?? 0.0,
                                      primaryGreen: colors.present,
                                    ),
                                  );
                                },
                              ),
                            ),

                          // Tap Shutter Button inside camera viewport
                          Positioned(
                            bottom: 12,
                            child: Material(
                              color: Colors.transparent,
                              child: InkWell(
                                onTap: _takeLivePhoto,
                                borderRadius: BorderRadius.circular(32),
                                child: Container(
                                  width: 58,
                                  height: 58,
                                  decoration: BoxDecoration(
                                    shape: BoxShape.circle,
                                    border: Border.all(
                                      color: Colors.white,
                                      width: 3.5,
                                    ),
                                    color: colors.present,
                                    boxShadow: [
                                      BoxShadow(
                                        color: colors.present
                                            .withValues(alpha: 0.4),
                                        blurRadius: 10,
                                        spreadRadius: 2,
                                      ),
                                    ],
                                  ),
                                  child: const Center(
                                    child: Icon(
                                      Icons.camera_alt_rounded,
                                      color: Colors.white,
                                      size: 26,
                                    ),
                                  ),
                                ),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  );
                },
              ),
              const SizedBox(height: AppSpacing.md),

              // 3. Status Pill
              FaceMovementStatusPill(
                pose: currentPose,
                isDetected: true,
              ),
              const SizedBox(height: AppSpacing.md),

              // 4. 5-Step Pose Progress Row
              FacePoseSelectorRow(
                currentPose: currentPose,
                completedSteps: service.status?.completedSteps ?? [],
                onPoseSelected: (selectedPose) {
                  setState(() {
                    _activePose = selectedPose;
                    _holdProgress = 0.0;
                  });
                  _startHoldProgressSimulation();
                },
              ),
              const SizedBox(height: AppSpacing.md),

              // 5. Cancel Button
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                  foregroundColor: colors.textSecondary,
                  side: BorderSide(color: colors.border),
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(AppRadius.card),
                  ),
                ),
                onPressed: _stopLiveCameraAndAnimation,
                icon: const Icon(Icons.close_rounded, size: 18),
                label: const Text(
                  '✕ Cancel',
                  style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildCompletedView(EnrollmentStatusModel status) {
    final colors = context.colors;
    final typography = context.typography;

    return Center(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.xl),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Container(
              padding: const EdgeInsets.all(AppSpacing.xl),
              decoration: BoxDecoration(
                color: colors.presentBg,
                shape: BoxShape.circle,
              ),
              child: Icon(Icons.check_circle_rounded,
                  size: 72, color: colors.present),
            ),
            const SizedBox(height: AppSpacing.lg),
            Text(
              'Face Enrollment Complete',
              style: typography.headlineMedium.copyWith(
                fontWeight: FontWeight.bold,
                color: colors.textPrimary,
              ),
            ),
            const SizedBox(height: AppSpacing.xs),
            Text(
              '3 of 3 captures accepted.',
              style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
                  color: colors.present),
            ),
            const SizedBox(height: AppSpacing.md),
            Text(
              'Your facial recognition biometric templates are verified and active for AI classroom attendance.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 14, color: colors.textSecondary),
            ),
            const SizedBox(height: AppSpacing.xxl),
            PrimaryButton(
              text: 'Return to Profile',
              icon: Icons.arrow_back,
              onPressed: () => Navigator.pop(context),
            ),
            const SizedBox(height: AppSpacing.md),
            TextButton.icon(
              icon: Icon(Icons.restart_alt_rounded, color: colors.error),
              label: Text('Re-enroll Biometrics',
                  style: TextStyle(color: colors.error)),
              onPressed: _confirmReset,
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final service = Provider.of<BiometricEnrollmentService>(context);
    final status = service.status;
    final bool isAllCompleted = (status?.templatesCount ?? 0) >= 3;

    if (service.errorMessage != null && status == null && !service.isLoading) {
      final mapped = ApiClient.describeError(
        ApiException(
          service.lastErrorStatusCode ?? 0,
          service.errorMessage!,
        ),
      );
      return Scaffold(
        backgroundColor: colors.background,
        appBar: AppBar(
          title: const Text('Biometric Face Enrollment'),
          elevation: 0,
        ),
        body: ServerConnectionFailureView(
          isFullScreen: false,
          title: mapped.title,
          message: mapped.message,
          icon: mapped.statusCode == 503
              ? Icons.build_circle_outlined
              : (mapped.isNetwork
                  ? Icons.cloud_off_rounded
                  : Icons.error_outline_rounded),
          onRetry: () async {
            await service.fetchEnrollmentStatus();
            _syncCurrentStep(service.status);
          },
        ),
      );
    }

    if (_isLiveCapturing) {
      return Scaffold(
        backgroundColor: colors.background,
        appBar: AppBar(
          title: const Text('Biometric Face Enrollment'),
          elevation: 0,
          leading: IconButton(
            icon: const Icon(Icons.arrow_back),
            onPressed: _stopLiveCameraAndAnimation,
          ),
          actions: [
            IconButton(
              icon: const Icon(Icons.help_outline_rounded),
              tooltip: 'Capture Guidelines',
              onPressed: () {
                _stopLiveCameraAndAnimation();
                setState(() => _showingIntro = true);
              },
            ),
          ],
        ),
        body: Stack(
          children: [
            AppScaffold.buildLiquidAmbientCanvas(context),
            _buildLiveCaptureView(service),
          ],
        ),
      );
    }

    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        title: const Text('Biometric Face Enrollment'),
        elevation: 0,
        actions: [
          IconButton(
            icon: const Icon(Icons.help_outline_rounded),
            tooltip: 'Capture Guidelines',
            onPressed: () => setState(() => _showingIntro = true),
          ),
          if ((status?.templatesCount ?? 0) > 0)
            IconButton(
              icon: const Icon(Icons.refresh_rounded),
              tooltip: 'Reset Enrollment',
              onPressed: _confirmReset,
            ),
        ],
      ),
      body: Stack(
        children: [
          AppScaffold.buildLiquidAmbientCanvas(context),
          _showingIntro
              ? _buildIntroView()
              : (isAllCompleted
                  ? _buildCompletedView(status!)
                  : SingleChildScrollView(
                      padding: const EdgeInsets.all(AppSpacing.md),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          // Progress Banner
                          _buildProgressHeader(status),
                          const SizedBox(height: AppSpacing.md),

                          // Current Step Card
                          GlassCard(
                            variant: GlassCardVariant.standard,
                            padding: const EdgeInsets.all(
                                AppSpacing.cardInnerPadding),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  _getStepBadgeText(_currentStep),
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: FontWeight.bold,
                                    letterSpacing: 1.1,
                                    color: colors.accentStrong,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  _getStepTitle(_currentStep),
                                  style: TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.bold,
                                    color: colors.textPrimary,
                                  ),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  _getStepTargetAngle(_currentStep),
                                  style: TextStyle(
                                    fontSize: 13,
                                    fontWeight: FontWeight.w600,
                                    color: colors.accentStrong,
                                  ),
                                ),
                                Divider(height: 18, color: colors.glassBorder),
                                ..._getStepGuidance(_currentStep).map(
                                  (g) => Padding(
                                    padding: const EdgeInsets.only(bottom: 4.0),
                                    child: Row(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Icon(Icons.check,
                                            size: 14, color: colors.present),
                                        const SizedBox(width: 6),
                                        Expanded(
                                          child: Text(
                                            g,
                                            style: TextStyle(
                                                fontSize: 12,
                                                color: colors.textPrimary),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(height: AppSpacing.md),

                          // Image Preview with Live Assistance
                          if (_selectedImageBytes != null ||
                              _selectedImage != null) ...[
                            _buildImagePreview(service),
                            const SizedBox(height: AppSpacing.md),
                          ],

                          // Live Pose Assistance & Status Card
                          if (service.lastValidation != null) ...[
                            _buildLiveAssistanceGuide(service.lastValidation!),
                            const SizedBox(height: AppSpacing.md),
                          ],

                          // Front Camera Mirror Correction Toggle
                          GlassCard(
                            variant: GlassCardVariant.muted,
                            padding: EdgeInsets.zero,
                            child: Material(
                              color: Colors.transparent,
                              child: SwitchListTile(
                                dense: true,
                                title: Text(
                                  'Front Camera Mirror Correction',
                                  style: TextStyle(
                                      fontSize: 12,
                                      fontWeight: FontWeight.w600,
                                      color: colors.textPrimary),
                                ),
                                subtitle: Text(
                                  'Turn ON if your selfie camera preview is mirrored',
                                  style: TextStyle(
                                      fontSize: 11, color: colors.textMuted),
                                ),
                                value: _isMirrored,
                                onChanged: (val) {
                                  setState(() {
                                    _isMirrored = val;
                                  });
                                  if (_selectedImageBytes != null) {
                                    service.validatePoseBytes(
                                        _selectedImageBytes!,
                                        _selectedImageName ?? 'face.jpg',
                                        _currentStep,
                                        mirrored: _isMirrored);
                                  } else if (_selectedImage != null) {
                                    service.validatePose(
                                        _selectedImage!, _currentStep,
                                        mirrored: _isMirrored);
                                  }
                                },
                              ),
                            ),
                          ),
                          const SizedBox(height: AppSpacing.md),

                          // Action Buttons
                          if (_selectedImageBytes == null &&
                              _selectedImage == null) ...[
                            PrimaryButton(
                              text:
                                  'Take Photo for ${_currentStep.replaceAll('_', ' ')}',
                              icon: Icons.camera_alt_rounded,
                              isFullWidth: true,
                              onPressed: _startLiveCamera,
                            ),
                            const SizedBox(height: AppSpacing.sm),
                            SecondaryButton(
                              text: 'Select from Gallery',
                              icon: Icons.photo_library_outlined,
                              isFullWidth: true,
                              onPressed: () =>
                                  _pickAndValidateImage(ImageSource.gallery),
                            ),
                          ] else ...[
                            LayoutBuilder(
                              builder: (context, constraints) {
                                final isNarrow = constraints.maxWidth < 420;
                                if (isNarrow) {
                                  return Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.stretch,
                                    children: [
                                      PrimaryButton(
                                        text: 'Accept & Proceed',
                                        icon: Icons.check_circle_outline,
                                        isFullWidth: true,
                                        onPressed:
                                            (service.lastValidation?.isReady ??
                                                        false) &&
                                                    !service.isLoading
                                                ? _submitCapture
                                                : null,
                                      ),
                                      const SizedBox(height: AppSpacing.sm),
                                      SecondaryButton(
                                        text: 'Retake',
                                        icon: Icons.refresh,
                                        isFullWidth: true,
                                        onPressed: _startLiveCamera,
                                      ),
                                    ],
                                  );
                                }
                                return Row(
                                  children: [
                                    Expanded(
                                      flex: 2,
                                      child: SecondaryButton(
                                        text: 'Retake',
                                        icon: Icons.refresh,
                                        isFullWidth: true,
                                        onPressed: _startLiveCamera,
                                      ),
                                    ),
                                    const SizedBox(width: AppSpacing.sm),
                                    Expanded(
                                      flex: 3,
                                      child: PrimaryButton(
                                        text: 'Accept & Proceed',
                                        icon: Icons.check_circle_outline,
                                        isFullWidth: true,
                                        onPressed:
                                            (service.lastValidation?.isReady ??
                                                        false) &&
                                                    !service.isLoading
                                                ? _submitCapture
                                                : null,
                                      ),
                                    ),
                                  ],
                                );
                              },
                            ),
                          ],

                          if (service.isLoading) ...[
                            const SizedBox(height: AppSpacing.lg),
                            const Center(child: CircularProgressIndicator()),
                          ],
                        ],
                      ),
                    )),
        ],
      ),
    );
  }
}

class _FaceCharacterAnimation extends StatelessWidget {
  const _FaceCharacterAnimation();

  @override
  Widget build(BuildContext context) {
    final isReducedMotion = MediaQuery.of(context).disableAnimations;

    final poster = Image.asset(
      'assets/animations/face-character-poster.png',
      fit: BoxFit.contain,
      alignment: Alignment.center,
      filterQuality: FilterQuality.high,
      errorBuilder: (context, error, stackTrace) => const SizedBox.shrink(),
    );

    final animatedAsset = Image.asset(
      'assets/animations/face-character-transparent.webp',
      fit: BoxFit.contain,
      alignment: Alignment.center,
      gaplessPlayback: true,
      filterQuality: FilterQuality.high,
      errorBuilder: (context, error, stackTrace) => Image.asset(
        'assets/animations/face-character.gif',
        fit: BoxFit.contain,
        alignment: Alignment.center,
        gaplessPlayback: true,
        filterQuality: FilterQuality.high,
        errorBuilder: (context, error, stackTrace) => poster,
      ),
    );

    return RepaintBoundary(
      child: Semantics(
        label: 'Face capture character guide',
        child: SizedBox(
          height: 180,
          width: 180,
          child: isReducedMotion ? poster : animatedAsset,
        ),
      ),
    );
  }
}
