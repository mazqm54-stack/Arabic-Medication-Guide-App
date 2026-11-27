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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matcher import LnfVerifier, levenshtein_distance

WORKER_URL = "https://dalili-medication-guide-worker.dalili-medication.workers.dev/api/prescription"
DEVICE_ID = "test_ab_bench_eval"
REQUEST_INTERVAL = 6.0

def get_desktop_dir() -> str:
    user_profile = os.environ.get("USERPROFILE", "")
    onedrive_desktop = os.path.join(user_profile, "OneDrive", "Desktop")
    standard_desktop = os.path.join(user_profile, "Desktop")
    if os.path.exists(onedrive_desktop):
        return onedrive_desktop
    return standard_desktop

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
            
        # 3. Borderline Match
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

def load_partial_key(draft_path: str, verifier: LnfVerifier) -> Dict[str, List[Dict[str, Any]]]:
    with open(draft_path, "r", encoding="utf-8-sig") as f:
        lines = [l for l in f if not l.startswith("#")]
    reader = csv.DictReader(lines)
    rows = list(reader)

    cleaned_keys: Dict[str, List[Dict[str, Any]]] = {}
    for r in rows:
        img = r['image']
        raw_text = r['proposed_names']
        t = html.unescape(raw_text)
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
    return cleaned_keys

def main():
    evaluator = PrescriptionEvaluator()
    desktop = get_desktop_dir()
    telegram_set_dir = os.path.join(desktop, "dalili-telegram-set")
    draft_path = os.path.join(telegram_set_dir, "answers-DRAFT.csv")
    
    cleaned_keys = load_partial_key(draft_path, evaluator.verifier)
    total_key_meds = sum(len(v) for v in cleaned_keys.values())
    print(f"[MEASURED] Loaded partial key: {total_key_meds} items across {len(cleaned_keys)} images.")
    
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_raw_path = os.path.join(project_root, "telegram_tool", "raw_benchmark_responses_v2.json")
    
    raw_responses_v2: Dict[str, Any] = {}
    if os.path.exists(output_raw_path):
        try:
            with open(output_raw_path, "r", encoding="utf-8") as f:
                raw_responses_v2 = json.load(f)
            print(f"[Info] Found existing v2 cache with {len(raw_responses_v2)} responses.")
        except Exception:
            raw_responses_v2 = {}

    headers = {
        "Content-Type": "application/json",
        "X-Device-Id": DEVICE_ID
    }
    
    images_to_run = [f"{i}.jpg" for i in range(1, 61)]
    print(f"\n[MEASURED] Starting benchmark of {len(images_to_run)} images against Worker...")
    
    for idx, img_name in enumerate(images_to_run, 1):
        if img_name in raw_responses_v2 and raw_responses_v2[img_name].get("status_code") == 200:
            print(f"  [{idx}/60] {img_name}: already completed in v2 cache.")
            continue
            
        img_path = os.path.join(telegram_set_dir, img_name)
        if not os.path.exists(img_path):
            print(f"  [{idx}/60] {img_name}: file not found at {img_path}")
            continue
            
        with open(img_path, "rb") as f:
            b64_data = base64.b64encode(f.read()).decode("utf-8")
            
        payload = {
            "image": b64_data,
            "mode": "prescription",
            "client_version": "0.0.5",
            "device_id": DEVICE_ID
        }
        
        print(f"  [{idx}/60] Sending {img_name} to live Worker...", end="", flush=True)
        t0 = time.time()
        try:
            resp = requests.post(WORKER_URL, json=payload, headers=headers, timeout=60)
            elapsed = time.time() - t0
            
            if resp.status_code == 429:
                print(f" [STOP 429] Rate limit hit on {img_name}! Halting benchmark.")
                raw_responses_v2[img_name] = {
                    "status_code": 429,
                    "error": "RATE_LIMIT_EXCEEDED",
                    "elapsed": elapsed
                }
                with open(output_raw_path, "w", encoding="utf-8") as f:
                    json.dump(raw_responses_v2, f, ensure_ascii=False, indent=2)
                sys.exit(1)
                
            resp_json = {}
            try:
                resp_json = resp.json()
            except Exception:
                resp_json = {"raw_text": resp.text}
                
            raw_responses_v2[img_name] = {
                "status_code": resp.status_code,
                "data": resp_json,
                "elapsed": elapsed
            }
            items_count = len(resp_json.get("items", [])) if isinstance(resp_json, dict) else 0
            print(f" HTTP {resp.status_code} ({elapsed:.1f}s) - {items_count} items")
            
            # Save incrementally after every request
            with open(output_raw_path, "w", encoding="utf-8") as f:
                json.dump(raw_responses_v2, f, ensure_ascii=False, indent=2)
                
        except requests.exceptions.Timeout:
            print(f" TIMEOUT (40s)")
            raw_responses_v2[img_name] = {
                "status_code": 504,
                "error": "CLIENT_TIMEOUT"
            }
            with open(output_raw_path, "w", encoding="utf-8") as f:
                json.dump(raw_responses_v2, f, ensure_ascii=False, indent=2)
        except Exception as ex:
            print(f" ERROR: {ex}")
            raw_responses_v2[img_name] = {
                "status_code": 500,
                "error": str(ex)
            }
            with open(output_raw_path, "w", encoding="utf-8") as f:
                json.dump(raw_responses_v2, f, ensure_ascii=False, indent=2)
                
        if idx < len(images_to_run):
            time.sleep(REQUEST_INTERVAL)

    print(f"\n[MEASURED] Live benchmark completed. Saved {len(raw_responses_v2)} raw responses to {output_raw_path}")

if __name__ == "__main__":
    main()
