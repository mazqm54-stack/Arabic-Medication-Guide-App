"""
Telegram Reply Parser and Medicine Candidate Extractor
Filters chatter/greetings/prayers and extracts candidate medicine names.
"""

import re
from typing import List, Dict, Any, Tuple

# Common Arabic conversational patterns to discard
CHATTER_PATTERNS = [
    r"^(شكرا|شكراً|مشكور|بارك الله|جزاك الله|تسلم|احسنت|يعطيك العافية|الله يحفظك|بالتوفيق)",
    r"^(ما شاء الله|تبارك الله|صحيح|تمام|ممتاز|صح)",
    r"^(سلام عليكم|السلام عليكم|صباح الخير|مساء الخير|مرحبا|أهلا|اهلا)",
    r"^(مش واضح|غير واضح|ما عرفت|ما عرفتها|الخط صعب|صعبة|مش مفهوم)",
    r"^(دكتور|يا دكتور|دكتورة|يا دكتورة)\s*$",
    r"^(شنو|شن|ايش|إيش|شو|ماهو|ما هو)\s+(التشخيص|الحالة|الدواء|الاسم)\??",
    r"^(ممكن|ممكن صورة|ممكن توضيح|وضح الصورة|صورة مش واضحة)\??",
]

CHATTER_REGEX = re.compile("|".join(CHATTER_PATTERNS), re.IGNORECASE)

def is_chatter_or_noise(text: str) -> bool:
    """Returns True if the text is purely social chatter, a question, or a prayer."""
    stripped = text.strip()
    if not stripped:
        return True
        
    # Check if matches pure chatter patterns
    if CHATTER_REGEX.search(stripped):
        # If it doesn't contain Latin characters at all, it's definitely chatter
        if not re.search(r"[a-zA-Z]", stripped):
            return True
            
    # Pure Arabic text with no Latin letters and typical chatter phrases
    if not re.search(r"[a-zA-Z]", stripped):
        # Purely Arabic: unless it contains specific known Arabic drug names, treat as chatter/noise
        arabic_drug_indicators = ["باراسيتامول", "اموكسيل", "فلاجيل", "بروفين", "اوغمنتين", "كتافلام", "فولتارين"]
        if not any(d in stripped for d in arabic_drug_indicators):
            return True

    return False

def extract_medicine_candidates_from_text(text: str) -> List[str]:
    """
    Extracts candidate medicine names from reply text.
    Handles multi-line replies, numbered lists (1. Amoxil 500, 2- Flagyl),
    and separates multiple items.
    """
    if is_chatter_or_noise(text):
        return []
        
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    candidates = []
    
    for line in lines:
        if is_chatter_or_noise(line):
            continue
            
        # Strip leading numbering like '1.', '1-', '1)', '2 -', '- ', '* '
        clean_line = re.sub(r"^(\d+[\.\-\)]\s*|[\-\*\•]\s*)", "", line).strip()
        
        # Check if line contains Latin letters (prescriptions in Libya are written in Latin)
        has_latin = bool(re.search(r"[a-zA-Z]", clean_line))
        if not has_latin:
            # Check for Arabic drug name
            arabic_drug_indicators = ["باراسيتامول", "اموكسيل", "فلاجيل", "بروفين", "اوغمنتين", "كتافلام", "فولتارين"]
            if any(d in clean_line for d in arabic_drug_indicators):
                candidates.append(clean_line)
            continue
            
        # Clean line lightly: normalize spaces, strip trailing conversational words
        # Remove trailing Arabic comments like (كويس، حسب علمي، مش متأكد)
        clean_line = re.sub(r"[\(\[\{][^\)\]\}]*[\)\]\}]", "", clean_line).strip()
        
        # If there's an Arabic prefix like 'أعتقد' or 'الدواء هو', strip it
        clean_line = re.sub(r"^(اعتقد|أعتقد|ممكن|احتمال|الدواء هو|اسم الدواء)\s*[:\-]?\s*", "", clean_line, flags=re.IGNORECASE).strip()
        
        # Keep if looks like medicine: starts with Latin letter or has Latin token of >= 3 chars
        latin_match = re.search(r"\b[a-zA-Z]{3,}\b", clean_line)
        if latin_match:
            # Keep only the Latin portion and any associated dosage/strength/form
            # e.g. "Amoxil 500mg tab" or "Cataflam 50"
            tokens = clean_line.split()
            med_tokens = []
            for t in tokens:
                # Include Latin words, numbers, and dosage units
                if re.search(r"[a-zA-Z0-9%\./\-\+]", t):
                    # Exclude pure Arabic conversational tokens mixed in
                    if not re.search(r"[\u0600-\u06FF]", t):
                        med_tokens.append(t)
            if med_tokens:
                cand = " ".join(med_tokens).strip()
                if len(cand) >= 3:
                    candidates.append(cand)
                    
    return candidates

def aggregate_replies(reply_texts: List[str]) -> Tuple[List[str], int, str]:
    """
    Aggregates proposed medicine names across all replies for a single prescription.
    Returns:
        proposed_names: List of distinct proposed medicine names
        agreed_count: Maximum number of agreeing replies
        conflict: 'yes' | 'no'
    """
    if not reply_texts:
        return [], 0, "no"
        
    all_candidates_by_reply = []
    normalized_counts: Dict[str, int] = {}
    display_names: Dict[str, str] = {}
    
    for text in reply_texts:
        cands = extract_medicine_candidates_from_text(text)
        if cands:
            all_candidates_by_reply.append(cands)
            for c in cands:
                # normalize for counting agreement (lowercase, alphanumeric only)
                norm = re.sub(r"[^a-z0-9]", "", c.lower())
                if norm:
                    normalized_counts[norm] = normalized_counts.get(norm, 0) + 1
                    if norm not in display_names:
                        display_names[norm] = c
                        
    if not all_candidates_by_reply:
        return [], 0, "no"
        
    # Check agreement count
    max_agreed = max(normalized_counts.values()) if normalized_counts else 1
    
    # Check conflict:
    # If different replies propose completely different medicines (different roots),
    # and agreement is split between different names (e.g. 2 votes for Panadol, 2 votes for Cataflam),
    # or conflicting single suggestions.
    conflict = "no"
    if len(all_candidates_by_reply) >= 2:
        # Check if replies are contradictory
        # E.g. reply 1 has 1 medicine, reply 2 has 1 medicine, but they are different
        distinct_norm_sets = [set(re.sub(r"[^a-z0-9]", "", c.lower()) for c in r) for r in all_candidates_by_reply]
        # Compare pairwise
        for i in range(len(distinct_norm_sets)):
            for j in range(i + 1, len(distinct_norm_sets)):
                set_i = distinct_norm_sets[i]
                set_j = distinct_norm_sets[j]
                if set_i and set_j and not (set_i & set_j):
                    # Zero intersection between replies!
                    conflict = "yes"
                    break
            if conflict == "yes":
                break
                
    # List of proposed names sorted by frequency
    sorted_norms = sorted(normalized_counts.keys(), key=lambda k: normalized_counts[k], reverse=True)
    proposed_names = [display_names[k] for k in sorted_norms]
    
    return proposed_names, max_agreed, conflict
