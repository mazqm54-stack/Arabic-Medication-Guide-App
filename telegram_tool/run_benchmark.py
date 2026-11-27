"""
Dalili Live Benchmark & Comparison Tool
Runs the 60 prescription images through the live Cloudflare Worker.
Performs objective evaluation against the cleaned Telegram partial answer key.
"""

import os
import sys
import json
import time
import base64
import csv
import html
import re
import requests
from typing import Dict, Any, List, Tuple, Set

# Local imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matcher import LnfVerifier, levenshtein_distance

WORKER_URL = "https://dalili-medication-guide-worker.dalili-medication.workers.dev/api/prescription"
DEVICE_ID = "test_ab_bench_eval"
REQUEST_INTERVAL = 6.0  # Exactly 6 seconds between requests

NON_MED_PATTERNS = [
    r'\baptamil\b', r'\bmilk\b', r'\bحليب\b', r'\bformula\b',
    r'\bshampoo\b', r'\bface\s*wash\b', r'\bsunscreen\b', r'\beyelid\s*foam\b',
    r'\bcollagen\b', r'\bmaxwhite\b', r'\bwhitening\b',
    r'^\s*forte\s*$', r'^\s*no\s*pain\s*$', r'^\s*plus\s*$',
]

def get_desktop_dir() -> str:
    user_profile = os.environ.get("USERPROFILE", "")
    onedrive_desktop = os.path.join(user_profile, "OneDrive", "Desktop")
    standard_desktop = os.path.join(user_profile, "Desktop")
    if os.path.exists(onedrive_desktop):
        return onedrive_desktop
    return standard_desktop

def clean_key_names(raw_text: str, verifier: LnfVerifier) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Cleans raw proposed names from reply:
    - Decodes HTML entities
    - Splits on compound delimiters
    - Strips non-medicine words
    - Deduplicates identical medicines in the same image
    """
    t = html.unescape(raw_text)
    # Strip explanatory glosses like =no pain
    t = re.sub(r'\s*=\s*(no\s*pain|pain|مسكن|مسكنات|فيتامين|مضاد|علاج)[^;]*', '', t, flags=re.IGNORECASE)
    parts = re.split(r'[;\n\+&]|(?<=\s)and(?=\s)|(?<=[a-zA-Z0-9])\s*-\s*(?=[a-zA-Z])', t)
    
    unique_meds = []
    seen_canonical = set()
    removed_items = []
    
    for p in parts:
        item = p.strip()
        if not item:
            continue
        # Strip leading numbers/bullets
        item = re.sub(r'^(\d+[\.\-_/)]\s*|\d+\s+|[\-\*\•]\s*)', '', item).strip()
        
        # Check non-med patterns
        is_non_med = any(re.search(pat, item, re.IGNORECASE) for pat in NON_MED_PATTERNS)
        if is_non_med or re.match(r'^(forte|plus|extra|sy!+|amp|tab|cap|syp|susp)$', item, re.IGNORECASE) or len(re.findall(r'[a-zA-Z]', item)) < 3:
            removed_items.append(item)
            continue
            
        clean_name = verifier.strip_strength_and_form(item)
        if not clean_name:
            removed_items.append(item)
            continue
            
        # Get canonical LNF entry if exists
        verif = verifier.verify_single_name(item)
        canon_key = verif['matched_entry'].lower() if verif['matched_entry'] else clean_name
        
        if canon_key not in seen_canonical:
            seen_canonical.add(canon_key)
            unique_meds.append({
                'display': item,
                'clean': clean_name,
                'canonical': verif['matched_entry'] or item,
                'match_type': verif['match_type']
            })
            
    return unique_meds, removed_items

class PrescriptionEvaluator:
    def __init__(self):
        self.verifier = LnfVerifier()
        # Build quick generic lookup table from LNF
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
            
        # Also check fuzzy brand match
        for b_k in self.brand_to_generics:
            if abs(len(b_k) - len(clean_name)) <= 1:
                if levenshtein_distance(b_k, clean_name) <= 1:
                    gens.update(self.brand_to_generics[b_k])
                    break
        return gens

    def match_key_with_item(self, key_obj: Dict[str, Any], app_item: Dict[str, Any]) -> Tuple[str, str]:
        """
        Matching Rule:
        Returns (match_status, details)
        match_status: 'exact' | 'borderline' | 'none'
        """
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

def main():
    print("=" * 70)
    print("  Dalili Live Worker Benchmark & Comparison Tool (60 Prescriptions)")
    print(f"  Worker: {WORKER_URL}")
    print(f"  Device ID: {DEVICE_ID}")
    print(f"  Interval: {REQUEST_INTERVAL}s")
    print("=" * 70)
    
    evaluator = PrescriptionEvaluator()
    desktop_dir = get_desktop_dir()
    telegram_set_dir = os.path.join(desktop_dir, "dalili-telegram-set")
    draft_csv_path = os.path.join(telegram_set_dir, "answers-DRAFT.csv")
    
    if not os.path.exists(draft_csv_path):
        print(f"[ERROR] {draft_csv_path} not found!")
        sys.exit(1)
        
    # 1. Parse draft CSV and extract partial answer keys
    raw_keys_by_image = {}
    with open(draft_csv_path, "r", encoding="utf-8-sig") as f:
        lines = [l for l in f if not l.startswith("#")]
    reader = csv.DictReader(lines)
    for r in reader:
        raw_keys_by_image[r['image']] = r['proposed_names']
        
    cleaned_keys: Dict[str, List[Dict[str, Any]]] = {}
    all_removed_names: List[Tuple[str, str]] = []
    
    for img_name, raw_str in raw_keys_by_image.items():
        meds, removed = clean_key_names(raw_str, evaluator.verifier)
        cleaned_keys[img_name] = meds
        for rm in removed:
            all_removed_names.append((img_name, rm))
            
    print(f"\n[1] Parser Cleaning Completed:")
    print(f"  Total non-medicine names removed: {len(all_removed_names)}")
    total_key_meds = sum(len(v) for v in cleaned_keys.values())
    print(f"  Total valid partial key medicines kept: {total_key_meds} across 60 images")
    print("\n  10 Examples of removed non-medicine words:")
    for idx, (img, rm) in enumerate(all_removed_names[:10], 1):
        print(f"    {idx}. [{img}] '{rm}'")
        
    # 2. Check or load raw responses file in project folder
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw_responses_path = os.path.join(project_root, "telegram_tool", "raw_benchmark_responses.json")
    
    raw_responses: Dict[str, Any] = {}
    if os.path.exists(raw_responses_path):
        try:
            with open(raw_responses_path, "r", encoding="utf-8") as rf:
                raw_responses = json.load(rf)
            print(f"\n[Info] Found existing raw responses cache with {len(raw_responses)} images.")
        except Exception:
            raw_responses = {}
            
    # 3. Send images to live Worker
    headers = {
        "Content-Type": "application/json",
        "X-Device-Id": DEVICE_ID
    }
    
    print("\n[2] Executing Live Benchmark (1 request every 6s, stop on 429)...")
    images_to_run = [f"{i}.jpg" for i in range(1, 61)]
    
    stop_triggered = False
    
    for idx, img_filename in enumerate(images_to_run, 1):
        if img_filename in raw_responses and raw_responses[img_filename].get('status_code') == 200:
            print(f"  [{idx}/60] {img_filename}: Already cached (HTTP 200), skipping network call.")
            continue
            
        img_full_path = os.path.join(telegram_set_dir, img_filename)
        if not os.path.exists(img_full_path):
            print(f"  [ERROR] Image file {img_full_path} not found!")
            continue
            
        with open(img_full_path, "rb") as img_f:
            b64_data = base64.b64encode(img_f.read()).decode("utf-8")
            
        payload = {
            "image": b64_data,
            "mode": "prescription",
            "client_version": "0.0.4",
            "device_id": DEVICE_ID
        }
        
        print(f"  [{idx}/60] Sending {img_filename} to Worker...", end="", flush=True)
        t0 = time.time()
        
        try:
            resp = requests.post(WORKER_URL, json=payload, headers=headers, timeout=40)
            elapsed = time.time() - t0
            
            if resp.status_code == 429:
                print(f" [STOP 429] Rate limit reached! Halting benchmark.")
                raw_responses[img_filename] = {
                    "status_code": 429,
                    "error": "RATE_LIMIT_EXCEEDED",
                    "elapsed": elapsed
                }
                stop_triggered = True
                break
                
            resp_json = {}
            try:
                resp_json = resp.json()
            except Exception:
                resp_json = {"raw_text": resp.text}
                
            raw_responses[img_filename] = {
                "status_code": resp.status_code,
                "data": resp_json,
                "elapsed": elapsed
            }
            print(f" HTTP {resp.status_code} ({elapsed:.1f}s) - {len(resp_json.get('items', []))} items returned.")
            
        except requests.exceptions.Timeout:
            print(f" TIMEOUT (40s)")
            raw_responses[img_filename] = {
                "status_code": 504,
                "error": "CLIENT_TIMEOUT"
            }
        except Exception as ex:
            print(f" ERROR: {ex}")
            raw_responses[img_filename] = {
                "status_code": 500,
                "error": str(ex)
            }
            
        # Save raw responses incrementally
        with open(raw_responses_path, "w", encoding="utf-8") as wf:
            json.dump(raw_responses, wf, indent=2, ensure_ascii=False)
            
        # Pause 6 seconds before next request
        if idx < 60:
            time.sleep(REQUEST_INTERVAL)
            
    print(f"\nRaw responses saved to: {raw_responses_path}")
    
    if stop_triggered:
        print("[WARNING] Benchmark stopped early due to HTTP 429 rate limit.")
        
    # 4. Objective Evaluation
    print("\n" + "=" * 70)
    print("  OBJECTIVE EVALUATION REPORT [MEASURED]")
    print("=" * 70)
    
    total_key_names_count = 0
    key_names_found_count = 0
    found_by_confidence = {"high": 0, "medium": 0, "low": 0}
    borderline_matches_list = []
    
    not_found_unclear_count = 0
    not_found_read_different_count = 0
    not_found_missing_completely_count = 0
    
    unclear_images = []
    error_images = []
    
    high_conf_unmatched_items = []
    
    review_rows = []
    
    for img_filename in images_to_run:
        resp_entry = raw_responses.get(img_filename)
        if not resp_entry:
            error_images.append((img_filename, "NOT_CALLED"))
            continue
            
        if resp_entry.get("status_code") != 200:
            error_images.append((img_filename, f"HTTP_{resp_entry.get('status_code')}"))
            continue
            
        data = resp_entry.get("data", {})
        is_clear = data.get("is_clear", True)
        app_items = data.get("items", [])
        
        if not is_clear:
            unclear_images.append((img_filename, data.get("retake_message", "is_clear=false")))
            
        key_meds = cleaned_keys.get(img_filename, [])
        total_key_names_count += len(key_meds)
        
        # Track matched app items to find unmatched high confidence items later
        matched_app_indices = set()
        
        # Check each key medicine
        for k_idx, k_obj in enumerate(key_meds):
            matched = False
            best_conf = ""
            best_match_type = ""
            best_app_item = None
            best_app_idx = -1
            
            for a_idx, a_item in enumerate(app_items):
                m_type, details = evaluator.match_key_with_item(k_obj, a_item)
                if m_type in ['exact', 'borderline']:
                    matched = True
                    best_match_type = m_type
                    best_conf = a_item.get('confidence', 'low')
                    best_app_item = a_item
                    best_app_idx = a_idx
                    if m_type == 'borderline':
                        borderline_matches_list.append((img_filename, k_obj['display'], a_item.get('medicine_name_en', ''), details))
                    break
                    
            if matched:
                key_names_found_count += 1
                matched_app_indices.add(best_app_idx)
                found_by_confidence[best_conf] = found_by_confidence.get(best_conf, 0) + 1
            else:
                # Key name NOT found
                # Classify reason:
                # Did app return unclear items?
                unclear_items = [it for it in app_items if it.get('status') == 'unclear' or not it.get('medicine_name_en')]
                other_confirmed_items = [it for it in app_items if it.get('medicine_name_en') and it.get('status') != 'unclear']
                
                if unclear_items:
                    not_found_unclear_count += 1
                    disagreement_type = "missed (returned as unclear)"
                elif other_confirmed_items:
                    not_found_read_different_count += 1
                    disagreement_type = "read-wrong"
                else:
                    not_found_missing_completely_count += 1
                    disagreement_type = "missed (no items returned)"
                    
                # Format app items string with confidence
                app_items_str = "; ".join(f"{it.get('medicine_name_en', 'unclear')} [{it.get('confidence')}]" for it in app_items) if app_items else "(empty)"
                
                review_rows.append({
                    "image": img_filename,
                    "key_names": k_obj['display'],
                    "app_names": app_items_str,
                    "type": disagreement_type,
                    "my_verdict": ""
                })
                
        # Check for App items with confidence HIGH that match nothing in the key
        key_display_all = "; ".join(k['display'] for k in key_meds) if key_meds else "(no key replies)"
        for a_idx, a_item in enumerate(app_items):
            if a_idx not in matched_app_indices:
                conf = a_item.get('confidence', '')
                status = a_item.get('status', '')
                name = a_item.get('medicine_name_en', '').strip()
                if conf == 'high' and status == 'confirmed' and name:
                    high_conf_unmatched_items.append((img_filename, name, key_display_all))
                    review_rows.append({
                        "image": img_filename,
                        "key_names": key_display_all,
                        "app_names": f"{name} [high]",
                        "type": "high-confidence-unmatched",
                        "my_verdict": ""
                    })
                    
    # Write dalili-review.csv
    review_csv_path = os.path.join(desktop_dir, "dalili-review.csv")
    fieldnames = ["image", "key_names", "app_names", "type", "my_verdict"]
    
    # Sort by type: missed, read-wrong, high-confidence-unmatched
    type_priority = {
        "read-wrong": 0,
        "missed (returned as unclear)": 1,
        "missed (no items returned)": 2,
        "high-confidence-unmatched": 3
    }
    review_rows.sort(key=lambda r: type_priority.get(r["type"], 99))
    
    with open(review_csv_path, "w", newline="", encoding="utf-8-sig") as cf:
        writer = csv.DictWriter(cf, fieldnames=fieldnames)
        writer.writeheader()
        for r in review_rows:
            writer.writerow(r)
            
    # Also write to local Desktop if different
    alt_desktop = os.path.join(os.environ.get("USERPROFILE", ""), "Desktop", "dalili-review.csv")
    if alt_desktop != review_csv_path and os.path.exists(os.path.dirname(alt_desktop)):
        try:
            with open(alt_desktop, "w", newline="", encoding="utf-8-sig") as cf:
                writer = csv.DictWriter(cf, fieldnames=fieldnames)
                writer.writeheader()
                for r in review_rows:
                    writer.writerow(r)
        except Exception:
            pass

    # Print Report
    coverage_pct = (key_names_found_count / total_key_names_count * 100) if total_key_names_count else 0.0
    print(f"\n[A] COVERAGE [MEASURED]:")
    print(f"  - Total partial key names: {total_key_names_count}")
    print(f"  - Key names found by app:  {key_names_found_count} ({coverage_pct:.1f}%)")
    print(f"  - Key names NOT found:     {total_key_names_count - key_names_found_count} ({100 - coverage_pct:.1f}%)")
    
    print(f"\n[B] CONFIDENCE DISTRIBUTION OF FOUND KEY NAMES [MEASURED]:")
    print(f"  - High Confidence:   {found_by_confidence['high']} ({(found_by_confidence['high']/key_names_found_count*100 if key_names_found_count else 0):.1f}%)")
    print(f"  - Medium Confidence: {found_by_confidence['medium']} ({(found_by_confidence['medium']/key_names_found_count*100 if key_names_found_count else 0):.1f}%)")
    print(f"  - Low Confidence:    {found_by_confidence['low']} ({(found_by_confidence['low']/key_names_found_count*100 if key_names_found_count else 0):.1f}%)")
    
    print(f"\n[C] BREAKDOWN OF KEY NAMES NOT FOUND [MEASURED]:")
    print(f"  - Returned as unclear / low:          {not_found_unclear_count}")
    print(f"  - Read as a different name:           {not_found_read_different_count}")
    print(f"  - Missing completely (empty/unclear): {not_found_missing_completely_count}")
    
    print(f"\n[D] UNCLEAR IMAGES & FAILURES [MEASURED]:")
    print(f"  - Images with is_clear=false: {len(unclear_images)}")
    for img, msg in unclear_images:
        print(f"    * {img}: {msg}")
    print(f"  - HTTP / Network Failures:    {len(error_images)}")
    for img, err in error_images:
        print(f"    * {img}: {err}")
        
    print(f"\n[E] HIGH CONFIDENCE APP ITEMS UNMATCHED IN KEY ({len(high_conf_unmatched_items)} items) [MEASURED]:")
    print("  (Note: UNVERIFIED because the Telegram reply key is partial and may name only some medicines)")
    for img, name, k_names in high_conf_unmatched_items:
        print(f"    * [{img}] App read with HIGH confidence: '{name}' | Key had: '{k_names}'")
        
    print(f"\n[F] BORDERLINE MATCHES ({len(borderline_matches_list)} items) [MEASURED]:")
    for img, k_name, a_name, detail in borderline_matches_list:
        print(f"    * [{img}] Key: '{k_name}' <=> App: '{a_name}' ({detail})")
        
    print(f"\n[G] REVIEW CSV CREATED [MEASURED]:")
    print(f"  - Path: {review_csv_path}")
    print(f"  - Total Disagreement Rows: {len(review_rows)}")
    
if __name__ == "__main__":
    main()
