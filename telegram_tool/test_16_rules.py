import json
import os
import re

with open("worker/src/libyan_drugs_data.json", "r", encoding="utf-8") as f:
    lnf_data = json.load(f)

generics_map = lnf_data.get("generics", {})
brands_map = lnf_data.get("brands", {})

all_brand_keys = list(brands_map.keys())
all_generic_keys = list(generics_map.keys())

def normalize_english(text: str) -> str:
    if not text: return ''
    s = text.lower()
    s = re.sub(r'[®™]', '', s)
    s = re.sub(r'\b(and|with)\b', ' ', s)
    s = re.sub(r'[\(\)\[\],;\.\/\-\+\&]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def strip_strength_and_form(text: str) -> str:
    if not text: return ''
    s = text.lower()
    s = re.sub(r'^r/?\s+', ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'\b\d+(\.\d+)?\s*(mg|g|mcg|ml|iu|%)\b', ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'\b\d+\s*x\s*\d+(\s*x\s*\d+)?\b', ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'\b\d+\s*x\b', ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'\bx\s*\d+\b', ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'\b\d+\s*(m|j|d|h|c\.?c\.?)\b', ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'\b\d+\b', ' ', s)
    forms_pattern = (
        r'\b(tabs?|tablets?|caps?|capsules?|cp|cps|comp|comprim[eé]s?|g[eé]l|g[eé]lules?|'
        r'syrups?|syr|syp|suspensions?|susp|injections?|inj|ampoules?|amp|vials?|vial|'
        r'ointments?|oint|creams?|cr|suppositories?|supp|sachets?|sach|drops|gtt|sol|solutions?|'
        r'lotions?|lotion|gels?|gel|sprays?|patch|inh|inhalers?|eff)\b'
    )
    s = re.sub(forms_pattern, ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'\b(x|sos|prn|od|qd|bid|tid|qid|hs|ac|pc|po|im|iv|sc|s/c)\b', ' ', s, flags=re.IGNORECASE)
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z\s]', ' ', s)).strip()

def levenshtein_distance(a: str, b: str) -> int:
    if a == b: return 0
    if not a: return len(b)
    if not b: return len(a)
    row = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        prev = i - 1
        new_row = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur = prev if a[i - 1] == b[j - 1] else min(prev, new_row[j - 1], row[j]) + 1
            prev = row[j]
            new_row[j] = cur
        row = new_row
    return row[-1]

def find_dist1_candidates(name: str):
    q = strip_strength_and_form(normalize_english(name))
    if not q or len(q) < 6:
        return []
    first_char = q[0]
    
    candidates = set()
    for b in all_brand_keys:
        if b and b[0] == first_char and abs(len(b) - len(q)) <= 1:
            if levenshtein_distance(q, b) == 1:
                candidates.add(('brand', brands_map[b]['b']))
                
    for g in all_generic_keys:
        if g and g[0] == first_char and abs(len(g) - len(q)) <= 1:
            if levenshtein_distance(q, g) == 1:
                candidates.add(('generic', generics_map[g]['i']))
                
    return list(candidates)

# The 16 replacement cases from previous session:
cases = [
    ("2.jpg", "Cipro", "Ciprofloxacin"),
    ("4.jpg", "Apis and spuffs", "Atrovent"),
    ("8.jpg", "predni 5", "Prednisolone"),
    ("8.jpg", "سالبوتامول", "Salbutamol (Albuterol)"),
    ("10.jpg", "Omeprazel", "Omeprazole"),
    ("10.jpg", "Pantoprazel", "Pantoprazole"),
    ("11.jpg", "Stelora", "Stelara"),
    ("15.jpg", "Jasmin", "Yasmin"),
    ("19.jpg", "Vent", "Ventolin"),
    ("19.jpg", "Aug", "Augmentin"),
    ("27.jpg", "Adcur", "Adcort"),
    ("27.jpg", "اليكاتونه", "Elica"),
    ("37.jpg", "Dexamethason", "Dexamethasone"),
    ("41.jpg", "Panta omprzol", "Pantoprazole 40mg"),
    ("42.jpg", "Meropenam", "Meropenem"),
    ("47.jpg", "metoclopram", "Metoclopramide"),
]

print("Evaluating 16 replacements under NEW RULE:\n")
print(f"{'#':<3} | {'Image':<6} | {'Original (Gemini)':<18} | {'Old Replaced Name':<22} | {'Len>=6?':<7} | {'Dist==1?':<8} | {'1st Char?':<9} | {'# Cand':<6} | {'Replaced under NEW Rule?'}")
print("-" * 115)

for idx, (img, orig, old_rep) in enumerate(cases, 1):
    q = strip_strength_and_form(normalize_english(orig))
    # If Arabic or empty clean
    if not q:
        q = orig.strip()
    
    len_ok = len(q) >= 6
    rep_clean = strip_strength_and_form(normalize_english(old_rep))
    dist = levenshtein_distance(q, rep_clean)
    dist_ok = dist == 1
    char_ok = bool(q and rep_clean and q[0].lower() == rep_clean[0].lower())
    
    cands = find_dist1_candidates(q)
    cand_count = len(cands)
    unique_cand_names = set(c[1].lower() for c in cands)
    
    replaced = len_ok and dist_ok and char_ok and len(unique_cand_names) == 1
    
    cand_info = f"{len(unique_cand_names)} ({list(unique_cand_names)[0]})" if len(unique_cand_names) == 1 else str(len(unique_cand_names))
    print(f"{idx:<3} | {img:<6} | {orig:<18} | {old_rep:<22} | {str(len_ok):<7} | {f'{dist} (dist=1)' if dist_ok else f'{dist} (NO)':<8} | {str(char_ok):<9} | {cand_info:<6} | {'YES - REPLACED' if replaced else 'NO - KEPT AS IS'}")
