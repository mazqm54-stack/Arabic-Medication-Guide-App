import json
import os
import re

with open("worker/src/libyan_drugs_data.json", "r", encoding="utf-8") as f:
    lnf_data = json.load(f)

generics_map = lnf_data.get("generics", {})
brands_map = lnf_data.get("brands", {})

all_brand_keys = list(brands_map.keys())
all_generic_keys = list(generics_map.keys())

def strip_strength_and_form(text: str) -> str:
    if not text:
        return ''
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

def normalize_english(text: str) -> str:
    if not text:
        return ''
    s = text.lower()
    s = re.sub(r'[®™]', '', s)
    s = re.sub(r'\b(and|with)\b', ' ', s)
    s = re.sub(r'[\(\)\[\],;\.\/\-\+\&]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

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

def match_libyan_medicine(name_en: str, name_ar: str = '', active_ingredient: str = ''):
    norm_en = normalize_english(name_en)
    stripped_en = strip_strength_and_form(norm_en)
    norm_active = normalize_english(active_ingredient)
    
    # 1. Exact match on Generic
    cand_g = norm_en if norm_en in generics_map else None
    g_via_stripped = False
    if not cand_g and stripped_en and stripped_en in generics_map:
        cand_g = stripped_en
        g_via_stripped = True
    if cand_g:
        g_entry = generics_map[cand_g]
        return {
            'matched': True,
            'matchType': 'exact_generic',
            'correctedNameEn': g_entry['i'],
            'confidenceAdjustment': 'keep' if g_via_stripped else 'boost'
        }
        
    # 2. Exact match on Brand
    cand_b = norm_en if norm_en in brands_map else None
    b_via_stripped = False
    if not cand_b and stripped_en and stripped_en in brands_map:
        cand_b = stripped_en
        b_via_stripped = True
    if cand_b:
        b_entry = brands_map[cand_b]
        return {
            'matched': True,
            'matchType': 'exact_brand',
            'correctedNameEn': b_entry['b'],
            'confidenceAdjustment': 'keep' if b_via_stripped else 'boost'
        }
        
    # 3. Exact on active ingredient
    if norm_active and norm_active != norm_en and norm_active in generics_map:
        g_entry = generics_map[norm_active]
        return {
            'matched': True,
            'matchType': 'exact_generic',
            'correctedNameEn': name_en,
            'confidenceAdjustment': 'boost'
        }
        
    # 5. Strict Fuzzy
    query_key = stripped_en or norm_en
    is_stripped_fuzzy = bool(stripped_en and stripped_en != norm_en)
    if len(query_key) >= 5:
        max_dist = 2 if len(query_key) >= 8 else 1
        best_dist = 999
        best_type = None
        best_key = None
        
        for b_key in all_brand_keys:
            if abs(len(b_key) - len(query_key)) > max_dist:
                continue
            d = levenshtein_distance(query_key, b_key)
            if d <= max_dist and d < best_dist:
                best_dist = d
                best_type = 'brand'
                best_key = b_key
                if d == 1 and len(query_key) < 8:
                    break
                    
        if best_dist > 1:
            for g_key in all_generic_keys:
                if abs(len(g_key) - len(query_key)) > max_dist:
                    continue
                d = levenshtein_distance(query_key, g_key)
                if d <= max_dist and d < best_dist:
                    best_dist = d
                    best_type = 'generic'
                    best_key = g_key
                    
        if best_key and best_dist <= max_dist:
            if best_type == 'brand':
                b_entry = brands_map[best_key]
                return {
                    'matched': True,
                    'matchType': 'fuzzy_brand',
                    'correctedNameEn': b_entry['b'],
                    'confidenceAdjustment': 'keep' if is_stripped_fuzzy else 'boost'
                }
            else:
                g_entry = generics_map[best_key]
                return {
                    'matched': True,
                    'matchType': 'fuzzy_generic',
                    'correctedNameEn': g_entry['i'],
                    'confidenceAdjustment': 'keep' if is_stripped_fuzzy else 'boost'
                }
                
    return {
        'matched': False,
        'correctedNameEn': name_en,
        'confidenceAdjustment': 'demote'
    }

print("Matcher loaded successfully.")
