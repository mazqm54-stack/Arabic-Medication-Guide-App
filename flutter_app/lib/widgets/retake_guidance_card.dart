import 'package:flutter/material.dart';
import '../constants/theme.dart';

/// Friendly Arabic guidance card displayed when image quality is inadequate (`isClear == false`)
/// or on capture error. Features 3 actionable tips for capturing a clear photo.
class RetakeGuidanceCard extends StatelessWidget {
  final String? retakeMessage;
  final VoidCallback onRetake;
  final VoidCallback? onPickGallery;

  const RetakeGuidanceCard({
    super.key,
    this.retakeMessage,
    required this.onRetake,
    this.onPickGallery,
  });

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final cardBg = isDark ? const Color(0xFF1E1E1E) : Colors.white;
    final borderColor = isDark ? const Color(0xFF334155) : AppTheme.dividerColor;
    final primaryText = isDark ? Colors.white : AppTheme.textPrimary;
    final secondaryText = isDark ? const Color(0xFFCBD5E1) : AppTheme.textSecondary;
    final badgeBg = isDark ? const Color(0xFF381E08) : const Color(0xFFFFF8E1);
    final badgeFg = isDark ? const Color(0xFFFBBF24) : const Color(0xFFD97706);

    final message = (retakeMessage != null && retakeMessage!.trim().isNotEmpty)
        ? retakeMessage!
        : 'الصورة غير واضحة بما يكفي للتعرف الدقيق على الدواء. يرجى اتباع الإرشادات التالية للحصول على أفضل نتيجة:';

    return Directionality(
      textDirection: TextDirection.rtl,
      child: Card(
        margin: EdgeInsets.zero,
        elevation: 2,
        color: cardBg,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: BorderSide(color: borderColor, width: 1),
        ),
        child: Padding(
          padding: const EdgeInsets.all(22),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Top illustration badge
              Center(
                child: Container(
                  width: 72,
                  height: 72,
                  decoration: BoxDecoration(
                    color: badgeBg,
                    shape: BoxShape.circle,
                  ),
                  child: Icon(
                    Icons.center_focus_strong_rounded,
                    size: 38,
                    color: badgeFg,
                  ),
                ),
              ),
              const SizedBox(height: 16),
              // Card title
              Text(
                'نحتاج صورة أكثر وضوحاً',
                style: TextStyle(
                  fontFamily: AppTheme.fontFamily,
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                  color: primaryText,
                ),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 8),
              // Empathetic message
              Text(
                message,
                style: TextStyle(
                  fontFamily: AppTheme.fontFamily,
                  fontSize: 14,
                  color: secondaryText,
                  height: 1.5,
                ),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 20),
              // 3-Point Guidance Tiles
              _buildGuidanceTile(
                isDark: isDark,
                number: '١',
                icon: Icons.light_mode_outlined,
                iconColor: badgeFg,
                title: 'إضاءة جيدة بدون ظلال أو لمعان قوي',
                subtitle: 'صوّر في مكان مضاء جيداً وتجنب انعكاس فلاش الكاميرا أو سقوط الظلال على الكتابة.',
              ),
              const SizedBox(height: 10),
              _buildGuidanceTile(
                isDark: isDark,
                number: '٢',
                icon: Icons.crop_free_rounded,
                iconColor: isDark ? AppTheme.secondaryTeal : AppTheme.primaryTeal,
                title: 'تصوير العلبة أو الروشتة كاملة داخل الإطار',
                subtitle: 'تأكد من ظهور كافة حواف العلبة أو كامل أسطر الروشتة دون اقتطاع لأي جزء.',
              ),
              const SizedBox(height: 10),
              _buildGuidanceTile(
                isDark: isDark,
                number: '٣',
                icon: Icons.stay_current_portrait_rounded,
                iconColor: isDark ? const Color(0xFF818CF8) : const Color(0xFF4338CA),
                title: 'تثبيت الهاتف بوضوح لتجنب الاهتزاز',
                subtitle: 'أمسك الهاتف بكلتا يديك بثبات وانتظر ثانية حتى يركز الفوكس وتصبح الكلمات حادة.',
              ),
              const SizedBox(height: 24),
              // Primary Retake Action Button
              ElevatedButton.icon(
                onPressed: onRetake,
                icon: const Icon(Icons.camera_alt_rounded, size: 22),
                label: const Text('إعادة التقاط الصورة الآن'),
                style: ElevatedButton.styleFrom(
                  minimumSize: const Size.fromHeight(52),
                  backgroundColor: AppTheme.primaryTeal,
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                  ),
                  textStyle: const TextStyle(
                    fontFamily: AppTheme.fontFamily,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              // Optional Secondary Gallery Action Button
              if (onPickGallery != null) ...[
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: onPickGallery,
                  icon: const Icon(Icons.photo_library_outlined, size: 20),
                  label: const Text('اختيار صورة من المعرض'),
                  style: OutlinedButton.styleFrom(
                    minimumSize: const Size.fromHeight(48),
                    foregroundColor: AppTheme.primaryTeal,
                    side: const BorderSide(color: AppTheme.primaryTeal, width: 1.5),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(14),
                    ),
                    textStyle: const TextStyle(
                      fontFamily: AppTheme.fontFamily,
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildGuidanceTile({
    required bool isDark,
    required String number,
    required IconData icon,
    required Color iconColor,
    required String title,
    required String subtitle,
  }) {
    final tileBg = isDark ? const Color(0xFF282828) : AppTheme.backgroundLight;
    final tileBorder = isDark ? const Color(0xFF383838) : AppTheme.dividerColor;
    final iconBoxBg = isDark ? const Color(0xFF1E1E1E) : Colors.white;
    final primaryText = isDark ? Colors.white : AppTheme.textPrimary;
    final secondaryText = isDark ? const Color(0xFFCBD5E1) : AppTheme.textSecondary;

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: tileBg,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: tileBorder),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: iconBoxBg,
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: tileBorder),
            ),
            child: Icon(icon, size: 20, color: iconColor),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '$number. $title',
                  style: TextStyle(
                    fontFamily: AppTheme.fontFamily,
                    fontSize: 13,
                    fontWeight: FontWeight.bold,
                    color: primaryText,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  subtitle,
                  style: TextStyle(
                    fontFamily: AppTheme.fontFamily,
                    fontSize: 12,
                    color: secondaryText,
                    height: 1.4,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
