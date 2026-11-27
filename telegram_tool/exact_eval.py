import os
import sys
import json
import csv
import html
import re
from typing import Dict, Any, List, Tuple, Set

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matcher import LnfVerifier, levenshtein_distance

# Use PrescriptionEvaluator exactly as in run_benchmark.py
class PrescriptionEvaluator:
    def __init__(self):
        self.verifier = LnfVerifier()
        self.brand_to_generics: Dict[str, Set[str]] = {}
        for b_k, b_v in self.verifier.brands.items():
            gens = set(g.lower().strip() for g in b_v.get('g', []))
            self.brand_to_generics[b_k] = gens
            
    def get_generics_for_name(self, clean_name: str) -> Set[str]:
        gens = set()
        if clean_name in self.verifier.generics:
            gens.add(clean_name)
        if clean_name in self.brand_to_generics:
            gens.update(self.brand_to_generics[clean_name])
            
        for b_k in self.brand_to_generics:
            if abs(len(b_k) - len(clean_name)) <= 1:
                if levenshtein_distance(b_k, clean_name) <= 1:
                    gens.update(self.brand_to_generics[b_k])
                    break
        return gens

    def match_key_with_item(self, key_obj: Dict[str, Any], app_item: Dict[str, Any]) -> Tuple[str, str]:
        k_clean = key_obj['clean'].lower()
        
        raw_app_name = (app_item.get('medicine_name_en') or '').strip()
        raw_app_active = (app_item.get('active_ingredient') or '').strip()
        
        a_clean = self.verifier.strip_strength_and_form(raw_app_name).lower()
        ai_clean = self.verifier.strip_strength_and_form(raw_app_active).lower()
        
        if not a_clean and not ai_clean:
            return 'none', 'unclear_line'
            
        # 1. Exact Name / Clean Name Match
        if k_clean == a_clean or (ai_clean and k_clean == ai_clean):
            return 'exact', f"Direct name match: '{k_clean}'"
            
        # 2. Same Active Ingredient via LNF
        k_gens = self.get_generics_for_name(k_clean)
        a_gens = self.get_generics_for_name(a_clean)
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
                
        return 'none', ''

evaluator = PrescriptionEvaluator()

user_profile = os.environ.get("USERPROFILE", "")
draft_path = os.path.join(user_profile, "Desktop", "dalili-telegram-set", "answers-DRAFT.csv")
if not os.path.exists(draft_path):
    draft_path = os.path.join(user_profile, "OneDrive", "Desktop", "dalili-telegram-set", "answers-DRAFT.csv")

with open(draft_path, "r", encoding="utf-8-sig") as f:
    lines = [l for l in f if not l.startswith("#")]
reader = csv.DictReader(lines)
rows = list(reader)

cleaned_keys: Dict[str, List[Dict[str, Any]]] = {}

# In clean_key_names: keep all 9 restored products (cosmetics, shampoos, sunscreen, supplements, vitamins, baby milk).
# Only remove pure chatter glosses like =no pain or empty lines.
for r in rows:
    img = r['image']
    raw_text = r['proposed_names']
    t = html.unescape(raw_text)
    
    # Strip chatter glosses
    t = re.sub(r'\s*=\s*(no\s*pain|pain|مسكن|مسكنات|فيتامين|مضاد|علاج)[^;]*', '', t, flags=re.IGNORECASE)
    parts = re.split(r'[;\n\+&]|(?<=\s)and(?=\s)|(?<=[a-zA-Z0-9])\s*-\s*(?=[a-zA-Z])', t)
    
    unique_meds = []
    seen = set()
    for p in parts:
        item = p.strip()
        if not item:
            continue
        item = re.sub(r'^(\d+[\.\-_/)]\s*|\d+\s+|[\-\*\•]\s*)', '', item).strip()
        # Drop pure chatter or empty
        if not item or len(re.findall(r'[a-zA-Z0-9]', item)) < 2:
            continue
        clean_name = evaluator.verifier.strip_strength_and_form(item)
        if not clean_name:
            clean_name = item.lower()
        else:
            clean_name = clean_name.lower()
            
        if clean_name not in seen:
            seen.add(clean_name)
            unique_meds.append({
                'display': item,
                'clean': clean_name
            })
    cleaned_keys[img] = unique_meds

total_key_meds = sum(len(v) for v in cleaned_keys.values())
print(f"Total key medicines: {total_key_meds}")

# Load raw benchmark responses
with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw_responses = json.load(f)

exact_matches = []
borderline_matches = []
not_found_keys = []

found_exact_by_conf = {"high": 0, "medium": 0, "low": 0}
found_all_by_conf = {"high": 0, "medium": 0, "low": 0}

for img_num in range(1, 61):
    img = f"{img_num}.jpg"
    resp = raw_responses.get(img, {})
    data = resp.get("data", {})
    app_items = data.get("items", [])
    key_meds = cleaned_keys.get(img, [])
    
    for k in key_meds:
        matched = False
        best_mtype = 'none'
        best_detail = ''
        best_app_item = None
        
        for it in app_items:
            m_type, detail = evaluator.match_key_with_item(k, it)
            if m_type == 'exact':
                matched = True
                best_mtype = 'exact'
                best_detail = detail
                best_app_item = it
                break
            elif m_type == 'borderline' and best_mtype != 'exact':
                matched = True
                best_mtype = 'borderline'
                best_detail = detail
                best_app_item = it
                
        if best_mtype == 'exact':
            exact_matches.append((img, k, best_app_item, best_detail))
            c = best_app_item.get('confidence', 'low')
            found_exact_by_conf[c] += 1
            found_all_by_conf[c] += 1
        elif best_mtype == 'borderline':
            borderline_matches.append((img, k, best_app_item, best_detail))
            c = best_app_item.get('confidence', 'low')
            found_all_by_conf[c] += 1
        else:
            not_found_keys.append((img, k, app_items))

print(f"\n[MEASURED] EXACT MATCHES: {len(exact_matches)} ({len(exact_matches)/total_key_meds*100:.1f}%)")
print(f"[MEASURED] BORDERLINE MATCHES: {len(borderline_matches)} ({len(borderline_matches)/total_key_meds*100:.1f}%)")
total_found = len(exact_matches) + len(borderline_matches)
print(f"[MEASURED] TOTAL FOUND (Exact + Borderline): {total_found} ({total_found/total_key_meds*100:.1f}%)")
print(f"[MEASURED] NOT FOUND: {len(not_found_keys)} ({len(not_found_keys)/total_key_meds*100:.1f}%)")

print("\n[MEASURED] Confidence split of EXACT matches:")
for c in ['high', 'medium', 'low']:
    cnt = found_exact_by_conf[c]
    pct = cnt / len(exact_matches) * 100 if exact_matches else 0
    print(f"  - {c.upper()}: {cnt} ({pct:.1f}%)")

print("\n[MEASURED] Confidence split of ALL found matches (Exact + Borderline):")
for c in ['high', 'medium', 'low']:
    cnt = found_all_by_conf[c]
    pct = cnt / total_found * 100 if total_found else 0
    print(f"  - {c.upper()}: {cnt} ({pct:.1f}%)")

print("\n[MEASURED] List of Borderline Matches:")
for img, k, it, det in borderline_matches:
    print(f"  [{img}] Key: '{k['display']}' <=> App: '{it.get('medicine_name_en')}' [{it.get('confidence')}] ({det})")
