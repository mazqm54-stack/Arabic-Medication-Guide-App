import { describe, it, expect } from 'vitest';
import {
  matchLibyanMedicine,
  findClosestCandidates,
  normalizeEnglish,
  normalizeArabic,
  isMalformedName,
  levenshteinDistance
} from '../worker/src/libyan_matcher';

describe('Libyan National Formulary Matcher (worker/src/libyan_matcher.ts) - Decoupled Rules', () => {
  it('normalizes English and Arabic text correctly', () => {
    expect(normalizeEnglish('Augmentin® 375mg (Tab)')).toBe('augmentin 375mg tab');
    expect(normalizeArabic('أَمُوكْسِيسِيلِين')).toBe('اموكسيسيلين');
    expect(normalizeArabic('أدوية مُسَكِّنة')).toBe('ادويه مسكنه');
  });

  it('calculates accurate Levenshtein distance', () => {
    expect(levenshteinDistance('augmentin', 'augmentin')).toBe(0);
    expect(levenshteinDistance('augmentn', 'augmentin')).toBe(1);
    expect(levenshteinDistance('divida', 'divido')).toBe(1);
    expect(levenshteinDistance('panadol', 'paracetamol')).toBe(6);
  });

  it('detects malformed names: only flags if fewer than 3 letters (Rule 4)', () => {
    expect(isMalformedName('Kyzak')).toBe(false); // 5 letters, valid length
    expect(isMalformedName('ab')).toBe(true); // < 3 letters, malformed
    expect(isMalformedName('bbbbbb')).toBe(false); // 6 letters, not malformed under new rule
    expect(isMalformedName('GTN')).toBe(false); // whitelisted short medical acronym
    expect(isMalformedName('ASA')).toBe(false); // whitelisted short medical acronym
    expect(isMalformedName('brkfldtzq')).toBe(false); // 9 letters, not malformed under new rule
  });

  it('matches exact brand names and enriches with generic, Arabic, brands, and forms (Rule 2)', () => {
    const match = matchLibyanMedicine('Augmentin');
    expect(match.matched).toBe(true);
    expect(match.isExact).toBe(true);
    expect(match.nameReplaced).toBe(false);
    expect(match.matchType).toBe('exact_brand');
    expect(match.correctedNameEn).toBe('Augmentin');
    expect(match.genericNameEn.toLowerCase()).toContain('amoxicillin');
    expect(match.arabicName).toBeTruthy();
    expect(match.confidenceAdjustment).toBe('keep'); // Rule 1: Never boosts or demotes
    expect(match.libyanBrands.length).toBeGreaterThan(0);
    expect(match.forms.length).toBeGreaterThan(0);
  });

  it('matches exact generic names and enriches (Rule 2)', () => {
    const match = matchLibyanMedicine('Amoxicillin');
    expect(match.matched).toBe(true);
    expect(match.isExact).toBe(true);
    expect(match.nameReplaced).toBe(false);
    expect(match.matchType).toBe('exact_generic');
    expect(match.correctedNameEn.toLowerCase()).toContain('amoxicillin');
    expect(match.arabicName).toBe('أموكسيسيلين');
    expect(match.confidenceAdjustment).toBe('keep'); // Rule 1: Never changes confidence
  });

  it('matches exact Arabic names (Rule 2)', () => {
    const match = matchLibyanMedicine('', 'أموكسيسيلين');
    expect(match.matched).toBe(true);
    expect(match.isExact).toBe(true);
    expect(match.matchType).toBe('exact_arabic');
    expect(match.correctedNameEn.toLowerCase()).toContain('amoxicillin');
    expect(match.confidenceAdjustment).toBe('keep');
  });

  it('allows name replacement ONLY under strict Rule 3 (dist 1, len >= 6, same first char, 1 candidate)', () => {
    // "Augmentn" -> "Augmentin" (dist 1, len 8 >= 6, starts with 'A', exactly 1 candidate)
    const match1 = matchLibyanMedicine('Augmentn');
    expect(match1.matched).toBe(true);
    expect(match1.isExact).toBe(false); // Not exact: do not enrich full brand/forms
    expect(match1.nameReplaced).toBe(true);
    expect(match1.correctedNameEn).toBe('Augmentin');
    expect(match1.libyanBrands).toEqual([]); // Rule 2: Only enriches on exact match
    expect(match1.confidenceAdjustment).toBe('keep'); // Rule 1: Never changes confidence

    // "Divida" -> "Divido" (dist 1, len 6 >= 6, starts with 'D', exactly 1 candidate)
    const match2 = matchLibyanMedicine('Divida');
    expect(match2.matched).toBe(true);
    expect(match2.nameReplaced).toBe(true);
    expect(match2.correctedNameEn).toBe('Divido');
  });

  it('prevents name replacement if length < 6 letters (Rule 3)', () => {
    // "Acic" (length 4 < 6): replacement forbidden, keep Gemini reading
    const match = matchLibyanMedicine('Acic');
    expect(match.nameReplaced).toBe(false);
    expect(match.correctedNameEn).toBe('Acic');
    expect(match.confidenceAdjustment).toBe('keep');
  });

  it('prevents name replacement if edit distance > 1 or first letter differs (Rule 3)', () => {
    // "Jasmin" vs "Yasmin" (first char 'J' vs 'Y') -> kept as Jasmin
    const match1 = matchLibyanMedicine('Jasmin');
    expect(match1.nameReplaced).toBe(false);
    expect(match1.correctedNameEn).toBe('Jasmin');

    // "Apis and spuffs" -> NOT replaced with Atrovent
    const match2 = matchLibyanMedicine('Apis and spuffs');
    expect(match2.nameReplaced).toBe(false);
    expect(match2.correctedNameEn).toBe('Apis and spuffs');
  });

  it('strips form and direction tokens and matches exact entry with keep (Rule 1 & 2)', () => {
    const match = matchLibyanMedicine('Domperidone cp x 3m');
    expect(match.matched).toBe(true);
    expect(match.isExact).toBe(true);
    expect(match.correctedNameEn).toBe('Domperidone');
    expect(match.genericNameEn).toBe('Domperidone');
    expect(match.confidenceAdjustment).toBe('keep');
  });

  it('does NOT demote or mark unclear when absent from directory (Rule 4)', () => {
    const match = matchLibyanMedicine('SpecialNovelMedicine');
    expect(match.matched).toBe(false);
    expect(match.isExact).toBe(false);
    expect(match.isMalformed).toBe(false);
    expect(match.confidenceAdjustment).toBe('keep');
    expect(match.correctedNameEn).toBe('SpecialNovelMedicine'); // preserved
  });

  it('returns candidate recommendations for unclear lines based on visible letters', () => {
    const candidates = findClosestCandidates('aug', 5);
    expect(candidates).toContain('Augmentin');
    expect(candidates.length).toBeGreaterThan(0);
    expect(candidates.length).toBeLessThanOrEqual(5);
  });
});
