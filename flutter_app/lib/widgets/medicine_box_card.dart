import 'package:flutter/material.dart';
import '../constants/theme.dart';
import '../models/medicine_box.dart';
import '../services/api_service.dart';
import 'feedback_widget.dart';

/// Presentation card displaying structured medicine box analysis results.
/// Features RTL Arabic layout, Material 3 styling, active ingredient chip,
/// usage guidelines, and high-visibility warning section.
class MedicineBoxCard extends StatelessWidget {
  final MedicineBoxAnalysis analysis;
  final VoidCallback? onNewScan;
  final ApiService? apiService;

  const MedicineBoxCard({
    super.key,
    required this.analysis,
    this.onNewScan,
    this.apiService,
  });

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final confidenceColor = AppTheme.getConfidenceColor(analysis.confidence, isDark: isDark);
    final cardBgColor = isDark ? const Color(0xFF1E1E1E) : Colors.white;

    return Directionality(
      textDirection: TextDirection.rtl,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Card(
            margin: EdgeInsets.zero,
            elevation: 2,
            color: cardBgColor,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(18),
              side: BorderSide(
                color: confidenceColor.withValues(alpha: isDark ? 0.45 : 0.35),
                width: 1.5,
              ),
            ),
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _buildHeaderRow(context, isDark),
                  const SizedBox(height: 14),
                  _buildMedicineTitle(isDark),
                  if (analysis.activeIngredient.trim().isNotEmpty) ...[
                    const SizedBox(height: 12),
                    _buildActiveIngredientChip(isDark),
                  ],
                  const SizedBox(height: 18),
                  Divider(
                    color: isDark ? const Color(0xFF334155) : AppTheme.dividerColor,
                    height: 1,
                  ),
                  const SizedBox(height: 18),
                  if (analysis.uses.isNotEmpty) ...[
                    _buildUsesSection(isDark),
                    const SizedBox(height: 18),
                  ],
                  if (analysis.howAndWhen.isNotEmpty) ...[
                    _buildHowAndWhenSection(isDark),
                    const SizedBox(height: 18),
                  ],
                  if (analysis.warnings.isNotEmpty) ...[
                    _buildWarningsSection(isDark),
                    const SizedBox(height: 18),
                  ],
                  if (analysis.evidenceText.trim().isNotEmpty) ...[
                    _buildEvidenceSection(isDark),
                    const SizedBox(height: 18),
                  ],
                  _buildAdvisoryFooter(isDark),
                ],
              ),
            ),
          ),
          FeedbackWidget(type: 'box', apiService: apiService),
          if (onNewScan != null) ...[
            const SizedBox(height: 16),
            ElevatedButton.icon(
              onPressed: onNewScan,
              icon: const Icon(Icons.refresh_rounded, size: 20),
              label: const Text('تحليل علبة جديدة'),
              style: ElevatedButton.styleFrom(
                minimumSize: const Size.fromHeight(50),
                backgroundColor: AppTheme.primaryTeal,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }

  /// Top badge and confidence rating row
  Widget _buildHeaderRow(BuildContext context, bool isDark) {
    final badgeBg = isDark ? const Color(0xFF0D3B40) : AppTheme.primaryContainer;
    final badgeFg = isDark ? AppTheme.secondaryTeal : AppTheme.primaryTeal;

    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
          decoration: BoxDecoration(
            color: badgeBg,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                Icons.medication_rounded,
                size: 16,
                color: badgeFg,
              ),
              const SizedBox(width: 6),
              Text(
                'علبة دواء مؤكدة',
                style: TextStyle(
                  fontFamily: AppTheme.fontFamily,
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                  color: badgeFg,
                ),
              ),
            ],
          ),
        ),
        _buildConfidenceBadge(context, analysis.confidence),
      ],
    );
  }

  /// Dynamic confidence indicator badge with color and icon
  Widget _buildConfidenceBadge(BuildContext context, String confidence) {
    String label;
    switch (confidence.toLowerCase()) {
      case 'high':
        label = 'دقة قراءة عالية';
        break;
      case 'medium':
        label = 'دقة قراءة متوسطة';
        break;
      default:
        label = 'دقة قراءة منخفضة';
        break;
    }

    return AppTheme.buildConfidenceBadge(
      context: context,
      confidence: confidence,
      labelText: label,
    );
  }

  /// Arabic and English medicine names
  Widget _buildMedicineTitle(bool isDark) {
    final arName = analysis.medicineNameAr.trim().isNotEmpty
        ? analysis.medicineNameAr
        : 'اسم الدواء غير محدد';
    final enName = analysis.medicineNameEn.trim();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          arName,
          style: TextStyle(
            fontFamily: AppTheme.fontFamily,
            fontSize: 22,
            fontWeight: FontWeight.bold,
            color: isDark ? Colors.white : AppTheme.textPrimary,
            height: 1.3,
          ),
        ),
        if (enName.isNotEmpty) ...[
          const SizedBox(height: 4),
          Text(
            enName,
            style: TextStyle(
              fontFamily: AppTheme.fontFamily,
              fontSize: 15,
              fontWeight: FontWeight.w600,
              color: isDark ? const Color(0xFF94A3B8) : AppTheme.textSecondary,
              letterSpacing: 0.3,
            ),
          ),
        ],
      ],
    );
  }

  /// Active ingredient chip
  Widget _buildActiveIngredientChip(bool isDark) {
    final chipBg = isDark ? const Color(0xFF14301B) : const Color(0xFFF0FDF4);
    final chipBorder = isDark ? const Color(0xFF22543D) : const Color(0xFFBBF7D0);
    final chipFg = isDark ? const Color(0xFF86EFAC) : const Color(0xFF166534);

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: chipBg,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: chipBorder),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            Icons.science_outlined,
            size: 18,
            color: chipFg,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              'المادة الفعالة: ${analysis.activeIngredient}',
              style: TextStyle(
                fontFamily: AppTheme.fontFamily,
                fontSize: 13,
                fontWeight: FontWeight.w600,
                color: chipFg,
                height: 1.4,
              ),
            ),
          ),
        ],
      ),
    );
  }

  /// Uses / Indications section
  Widget _buildUsesSection(bool isDark) {
    final accentColor = isDark ? AppTheme.secondaryTeal : AppTheme.primaryTeal;
    final bodyColor = isDark ? const Color(0xFFF1F5F9) : AppTheme.textPrimary;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _buildSectionHeader(
          isDark: isDark,
          icon: Icons.check_circle_outline_rounded,
          iconColor: accentColor,
          title: 'دواعي الاستعمال',
        ),
        const SizedBox(height: 10),
        for (final use in analysis.uses)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  margin: const EdgeInsets.only(top: 6, left: 10),
                  width: 6,
                  height: 6,
                  decoration: BoxDecoration(
                    color: accentColor,
                    shape: BoxShape.circle,
                  ),
                ),
                Expanded(
                  child: Text(
                    use,
                    style: TextStyle(
                      fontFamily: AppTheme.fontFamily,
                      fontSize: 14,
                      color: bodyColor,
                      height: 1.45,
                    ),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }

  /// How and when to use section
  Widget _buildHowAndWhenSection(bool isDark) {
    final isPrinted = analysis.usageSource == 'printed';
    final accentColor = isDark ? AppTheme.secondaryTeal : AppTheme.primaryTeal;
    final bodyColor = isDark ? const Color(0xFFF1F5F9) : AppTheme.textPrimary;
    final badgeBg = isPrinted
        ? (isDark ? const Color(0xFF0D3B40) : AppTheme.primaryContainer)
        : (isDark ? const Color(0xFF381E08) : AppTheme.warningOrangeBackground);
    final badgeFg = isPrinted
        ? (isDark ? AppTheme.secondaryTeal : AppTheme.primaryTeal)
        : (isDark ? const Color(0xFFFDBA74) : AppTheme.warningOrangeText);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            _buildSectionHeader(
              isDark: isDark,
              icon: Icons.schedule_rounded,
              iconColor: accentColor,
              title: 'طريقة ومواعيد الاستخدام',
            ),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: badgeBg,
                borderRadius: BorderRadius.circular(6),
              ),
              child: Text(
                isPrinted ? 'مطبوع على العلبة' : 'إرشادات شائعة',
                style: TextStyle(
                  fontFamily: AppTheme.fontFamily,
                  fontSize: 10,
                  fontWeight: FontWeight.bold,
                  color: badgeFg,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 10),
        for (final instruction in analysis.howAndWhen)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.arrow_left_rounded,
                  size: 20,
                  color: accentColor,
                ),
                const SizedBox(width: 4),
                Expanded(
                  child: Text(
                    instruction,
                    style: TextStyle(
                      fontFamily: AppTheme.fontFamily,
                      fontSize: 14,
                      color: bodyColor,
                      height: 1.45,
                    ),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }

  /// High-visibility warnings section with WCAG AA compliant contrast
  Widget _buildWarningsSection(bool isDark) {
    final bg = isDark ? const Color(0xFF381E08) : AppTheme.warningOrangeBackground;
    final border = isDark ? const Color(0xFF9A3412) : AppTheme.warningOrangeBorder;
    final iconColor = isDark ? const Color(0xFFFB923C) : AppTheme.warningOrange;
    final textColor = isDark ? const Color(0xFFFDBA74) : AppTheme.warningOrangeText;

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: border, width: 1.2),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                Icons.warning_amber_rounded,
                color: iconColor,
                size: 20,
              ),
              const SizedBox(width: 8),
              Text(
                'تحذيرات واحتياطات هامة',
                style: TextStyle(
                  fontFamily: AppTheme.fontFamily,
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                  color: textColor,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          for (final warning in analysis.warnings)
            Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  margin: const EdgeInsets.only(top: 6, left: 8),
                  width: 5,
                  height: 5,
                  decoration: BoxDecoration(
                    color: textColor,
                    shape: BoxShape.circle,
                  ),
                ),
                Expanded(
                  child: Text(
                    warning,
                    style: TextStyle(
                      fontFamily: AppTheme.fontFamily,
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: textColor,
                      height: 1.4,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  /// Collapsible / expandable or subtle evidence text section
  Widget _buildEvidenceSection(bool isDark) {
    final bg = isDark ? const Color(0xFF282828) : AppTheme.backgroundLight;
    final border = isDark ? const Color(0xFF334155) : AppTheme.dividerColor;
    final labelColor = isDark ? const Color(0xFFCBD5E1) : AppTheme.textSecondary;
    final bodyColor = isDark ? const Color(0xFF94A3B8) : AppTheme.textMuted;

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                Icons.document_scanner_outlined,
                size: 16,
                color: labelColor,
              ),
              const SizedBox(width: 6),
              Text(
                'النص المقروء من العلبة للتحقق:',
                style: TextStyle(
                  fontFamily: AppTheme.fontFamily,
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                  color: labelColor,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            analysis.evidenceText,
            style: TextStyle(
              fontFamily: AppTheme.fontFamily,
              fontSize: 12,
              color: bodyColor,
              height: 1.4,
            ),
          ),
        ],
      ),
    );
  }

  /// Standard clinical safety footer
  Widget _buildAdvisoryFooter(bool isDark) {
    return Center(
      child: Text(
        'دليلي الدوائي أداة استرشادية ذكية ولا تغني عن استشارة الصيدلي أو الطبيب المعالج.',
        style: TextStyle(
          fontFamily: AppTheme.fontFamily,
          fontSize: 11,
          color: isDark ? const Color(0xFF94A3B8) : AppTheme.textMuted,
          height: 1.4,
        ),
        textAlign: TextAlign.center,
      ),
    );
  }

  Widget _buildSectionHeader({
    required bool isDark,
    required IconData icon,
    required Color iconColor,
    required String title,
  }) {
    return Row(
      children: [
        Icon(icon, size: 18, color: iconColor),
        const SizedBox(width: 8),
        Text(
          title,
          style: TextStyle(
            fontFamily: AppTheme.fontFamily,
            fontSize: 15,
            fontWeight: FontWeight.bold,
            color: isDark ? Colors.white : AppTheme.textPrimary,
          ),
        ),
      ],
    );
  }
}
