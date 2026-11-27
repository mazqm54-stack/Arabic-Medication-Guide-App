import os
import sys
import json
import csv
import html
import re
from typing import Dict, Any, List, Tuple, Set

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matcher import LnfVerifier, levenshtein_distance

# Initialize verifier
verifier = LnfVerifier()

# Build brand to generic lookup
brand_to_generics: Dict[str, Set[str]] = {}
for b_k, b_v in verifier.brands.items():
    gens = set(g.lower().strip() for g in b_v.get('g', []))
    brand_to_generics[b_k] = gens

def get_generics_for_name(clean_name: str) -> Set[str]:
    gens = set()
    if clean_name in verifier.generics:
        gens.add(clean_name)
    if clean_name in brand_to_generics:
        gens.update(brand_to_generics[clean_name])
    for b_k in brand_to_generics:
        if abs(len(b_k) - len(clean_name)) <= 1:
            if levenshtein_distance(b_k, clean_name) <= 1:
                gens.update(brand_to_generics[b_k])
                break
    return gens

def match_key_with_item(k_clean: str, app_item: Dict[str, Any]) -> Tuple[str, str]:
    raw_app_name = (app_item.get('medicine_name_en') or '').strip()
    raw_app_active = (app_item.get('active_ingredient') or '').strip()
    
    a_clean = verifier.strip_strength_and_form(raw_app_name).lower()
    ai_clean = verifier.strip_strength_and_form(raw_app_active).lower()
    
    if not a_clean and not ai_clean:
        return 'none', 'unclear_line'
        
    # 1. Exact Name / Clean Name Match
    if k_clean == a_clean or (ai_clean and k_clean == ai_clean):
        return 'exact', f"Direct name match: '{k_clean}'"
        
    # 2. Same Active Ingredient via LNF
    k_gens = get_generics_for_name(k_clean)
    a_gens = get_generics_for_name(a_clean)
    if ai_clean:
        a_gens.add(ai_clean)
        
    shared_gens = k_gens & a_gens
    if shared_gens:
        return 'exact', f"Same active ingredient: {list(shared_gens)[0]}"
        
    if a_clean in k_gens or k_clean in a_gens:
        return 'exact', f"Brand-Generic equivalence: {k_clean} <=> {a_clean}"
        
    # 3. Borderline Match (Levenshtein distance <= 1 for len>=4 or <=2 for len>=7)
    max_d = 2 if len(k_clean) >= 7 else (1 if len(k_clean) >= 4 else 0)
    if max_d > 0 and a_clean:
        d_name = levenshtein_distance(k_clean, a_clean)
        if d_name <= max_d:
            return 'borderline', f"Borderline spelling (dist {d_name}): '{k_clean}' vs '{a_clean}'"
            
    if max_d > 0 and ai_clean:
        d_ai = levenshtein_distance(k_clean, ai_clean)
        if d_ai <= max_d:
            return 'borderline', f"Borderline active ingredient (dist {d_ai}): '{k_clean}' vs '{ai_clean}'"
            
    # Also check if one contains the other (e.g. 'bi collagen' in 'xen bi collagen')
    if (len(k_clean) >= 5 and len(a_clean) >= 5) and (k_clean in a_clean or a_clean in k_clean):
        return 'borderline', f"Substring overlap: '{k_clean}' vs '{a_clean}'"

    return 'none', ''

# Load draft CSV
user_profile = os.environ.get("USERPROFILE", "")
draft_path = os.path.join(user_profile, "Desktop", "dalili-telegram-set", "answers-DRAFT.csv")
if not os.path.exists(draft_path):
    draft_path = os.path.join(user_profile, "OneDrive", "Desktop", "dalili-telegram-set", "answers-DRAFT.csv")

with open(draft_path, "r", encoding="utf-8-sig") as f:
    lines = [l for l in f if not l.startswith("#")]
reader = csv.DictReader(lines)
rows = list(reader)

cleaned_keys: Dict[str, List[Dict[str, Any]]] = {}

for r in rows:
    img = r['image']
    raw_text = r['proposed_names']
    t = html.unescape(raw_text)
    
    # Strip ONLY chatter glosses like =no pain
    t = re.sub(r'\s*=\s*(no\s*pain|pain|مسكن|مسكنات|فيتامين|مضاد|علاج)[^;]*', '', t, flags=re.IGNORECASE)
    parts = re.split(r'[;\n\+&]|(?<=\s)and(?=\s)|(?<=[a-zA-Z0-9])\s*-\s*(?=[a-zA-Z])', t)
    
    meds = []
    seen = set()
    for p in parts:
        item = p.strip()
        if not item:
            continue
        item = re.sub(r'^(\d+[\.\-_/)]\s*|\d+\s+|[\-\*\•]\s*)', '', item).strip()
        if not item or len(re.findall(r'[a-zA-Z0-9]', item)) < 2:
            continue
        clean_name = verifier.strip_strength_and_form(item).lower()
        if not clean_name:
            clean_name = item.lower()
        if clean_name not in seen:
            seen.add(clean_name)
            meds.append({
                'display': item,
                'clean': clean_name
            })
    cleaned_keys[img] = meds

total_key_meds = sum(len(v) for v in cleaned_keys.values())
print(f"Total key medicines across 60 images (with 9 restored): {total_key_meds}")

# Load raw benchmark responses
with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw_responses = json.load(f)

# Run evaluation
exact_matches = []
borderline_matches = []
not_found_keys = []

found_conf_counts_exact = {"high": 0, "medium": 0, "low": 0}
found_conf_counts_all = {"high": 0, "medium": 0, "low": 0}

for img_num in range(1, 61):
    img = f"{img_num}.jpg"
    resp = raw_responses.get(img, {})
    data = resp.get("data", {})
    app_items = data.get("items", [])
    key_meds = cleaned_keys.get(img, [])
    
    for k in key_meds:
        matched = False
        m_type_best = 'none'
        detail_best = ''
        matched_item = None
        
        for it in app_items:
            m_type, detail = match_key_with_item(k['clean'], it)
            if m_type == 'exact':
                matched = True
                m_type_best = 'exact'
                detail_best = detail
                matched_item = it
                break
            elif m_type == 'borderline' and m_type_best != 'exact':
                matched = True
                m_type_best = 'borderline'
                detail_best = detail
                matched_item = it
                
        if m_type_best == 'exact':
            exact_matches.append((img, k, matched_item, detail_best))
            conf = matched_item.get('confidence', 'low')
            found_conf_counts_exact[conf] += 1
            found_conf_counts_all[conf] += 1
        elif m_type_best == 'borderline':
            borderline_matches.append((img, k, matched_item, detail_best))
            conf = matched_item.get('confidence', 'low')
            found_conf_counts_all[conf] += 1
        else:
            not_found_keys.append((img, k, app_items))

print(f"\nExact matches count: {len(exact_matches)}")
print(f"Borderline matches count: {len(borderline_matches)}")
print(f"Total found (Exact + Borderline): {len(exact_matches) + len(borderline_matches)} / {total_key_meds}")
print(f"Not found count: {len(not_found_keys)}")

print("\nBorderline matches detail:")
for img, k, it, det in borderline_matches:
    print(f"  [{img}] Key: '{k['display']}' (clean: '{k['clean']}') <=> App: '{it.get('medicine_name_en')}' [{it.get('confidence')}] | {det}")
