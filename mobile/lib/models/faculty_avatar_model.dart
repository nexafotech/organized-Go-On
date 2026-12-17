import 'student_model.dart';

/// FacultyAvatarItemModel — Illustrated Avatar Catalog Model for Faculty & Class Advisers
/// Represents the 14 distinct cartoon staff portraits (7 male, 7 female)
/// with soft pastel backgrounds, expressive features, and clear black outlines.
class FacultyAvatarItemModel extends AvatarItemModel {
  const FacultyAvatarItemModel({
    required super.id,
    required super.name,
    required super.category,
    super.isNeutral = false,
    required super.tags,
    required super.assetPath,
  });

  static const List<FacultyAvatarItemModel> catalog = [
    // ── Male Faculty (01 - 07) ───────────────────────────────────────────────
    FacultyAvatarItemModel(
      id: 'faculty_male_01',
      name: 'Dr. Marcus (Beard & Dark Blazer)',
      category: 'masculine',
      isNeutral: false,
      tags: ['beard', 'glasses', 'blazer', 'lecturer', 'friendly'],
      assetPath: 'assets/avatars/faculty/faculty_male_01.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_male_02',
      name: 'Prof. Julian (Glasses, White Shirt & Tie)',
      category: 'masculine',
      isNeutral: false,
      tags: ['glasses', 'white-shirt', 'tie', 'scholar', 'academic'],
      assetPath: 'assets/avatars/faculty/faculty_male_02.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_male_03',
      name: 'Dr. Harrison (Man Bun, Beard & Glasses)',
      category: 'masculine',
      isNeutral: false,
      tags: ['man-bun', 'beard', 'glasses', 'modern-faculty', 'creative'],
      assetPath: 'assets/avatars/faculty/faculty_male_03.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_male_04',
      name: 'Prof. David (Open Collar & Dark Blazer)',
      category: 'masculine',
      isNeutral: false,
      tags: ['stubble', 'open-collar', 'blazer', 'approachable'],
      assetPath: 'assets/avatars/faculty/faculty_male_04.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_male_05',
      name: 'Dean Arthur (Beard, Blue Vest & Faculty Lanyard)',
      category: 'masculine',
      isNeutral: false,
      tags: ['beard', 'glasses', 'blue-vest', 'lanyard', 'dean', 'adviser'],
      assetPath: 'assets/avatars/faculty/faculty_male_05.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_male_06',
      name: 'Prof. Oliver (Blue Crewneck & Round Glasses)',
      category: 'masculine',
      isNeutral: false,
      tags: ['round-glasses', 'blue-crewneck', 'mentor'],
      assetPath: 'assets/avatars/faculty/faculty_male_06.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_male_07',
      name: 'Prof. Sterling (Dark Suit & Blue Silk Tie)',
      category: 'masculine',
      isNeutral: false,
      tags: ['beard', 'dark-suit', 'blue-tie', 'senior-faculty'],
      assetPath: 'assets/avatars/faculty/faculty_male_07.png',
    ),

    // ── Female Faculty (01 - 08) ─────────────────────────────────────────────
    FacultyAvatarItemModel(
      id: 'faculty_female_01',
      name: 'Prof. Priya (Blue Blazer & Gold Earrings)',
      category: 'feminine',
      isNeutral: false,
      tags: ['long-hair', 'gold-earrings', 'blue-blazer', 'class-adviser'],
      assetPath: 'assets/avatars/faculty/faculty_female_01.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_female_02',
      name: 'Prof. Clara (Chic Bun, Glasses & Yellow Book)',
      category: 'feminine',
      isNeutral: false,
      tags: ['glasses', 'hair-bun', 'book', 'researcher'],
      assetPath: 'assets/avatars/faculty/faculty_female_02.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_female_03',
      name: 'Prof. Meera (Traditional Saree & Drop Earrings)',
      category: 'feminine',
      isNeutral: false,
      tags: ['saree', 'drop-earrings', 'traditional', 'coordinator'],
      assetPath: 'assets/avatars/faculty/faculty_female_03.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_female_04',
      name: 'Dr. Sophia (Top Bun, Glasses & Blue Book)',
      category: 'feminine',
      isNeutral: false,
      tags: ['top-bun', 'glasses', 'dark-jacket', 'instructor'],
      assetPath: 'assets/avatars/faculty/faculty_female_04.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_female_05',
      name: 'Prof. Clara (Wavy Dark Hair & White Blazer)',
      category: 'feminine',
      isNeutral: false,
      tags: ['wavy-hair', 'white-blazer', 'professor', 'inspirational'],
      assetPath: 'assets/avatars/faculty/faculty_female_05.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_female_06',
      name: 'Dr. Fatima (Classic Black Hijab)',
      category: 'feminine',
      isNeutral: false,
      tags: ['hijab', 'modest', 'warm', 'mentor'],
      assetPath: 'assets/avatars/faculty/faculty_female_06.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_female_07',
      name: 'Prof. Maya (Blue Shirt, Glasses & Folder)',
      category: 'feminine',
      isNeutral: false,
      tags: ['glasses', 'blue-shirt', 'folder', 'lecturer'],
      assetPath: 'assets/avatars/faculty/faculty_female_07.png',
    ),
    FacultyAvatarItemModel(
      id: 'faculty_female_08',
      name: 'Dean Evelyn (Wavy Bob & Statement Earrings)',
      category: 'feminine',
      isNeutral: false,
      tags: ['wavy-bob', 'earrings', 'blazer', 'dean'],
      assetPath: 'assets/avatars/faculty/faculty_female_08.png',
    ),
  ];

  static FacultyAvatarItemModel findById(String? id) {
    if (id == null || id.isEmpty) return catalog.first;
    return catalog.firstWhere(
      (a) => a.id == id,
      orElse: () => catalog.first,
    );
  }

  static String resolveAsset(String? id, {String fallbackSeed = ''}) {
    if (id != null && id.isNotEmpty) {
      if (id.startsWith('assets/')) return id;
      final match = catalog.where((a) => a.id == id);
      if (match.isNotEmpty) return match.first.assetPath;
      if (id.startsWith('avatar_')) {
        return 'assets/avatars/.png';
      }
      final studentMatch = AvatarItemModel.catalog.where((a) => a.id == id);
      if (studentMatch.isNotEmpty) return studentMatch.first.assetPath;
    }
    if (fallbackSeed.isNotEmpty) {
      int hash = 0;
      for (int i = 0; i < fallbackSeed.length; i++) {
        hash = (hash * 31 + fallbackSeed.codeUnitAt(i)) & 0x7FFFFFFF;
      }
      final idx = hash % catalog.length;
      return catalog[idx].assetPath;
    }
    return catalog.first.assetPath;
  }
}
