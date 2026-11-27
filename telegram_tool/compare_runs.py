import os
import sys
import json
import csv
import html
import re
from typing import Dict, Any, List, Tuple, Set

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matcher import LnfVerifier, levenshtein_distance
from run_benchmark_v2 import PrescriptionEvaluator, load_partial_key, get_desktop_dir

def compare():
    evaluator = PrescriptionEvaluator()
    desktop = get_desktop_dir()
    draft_path = os.path.join(desktop, "dalili-telegram-set", "answers-DRAFT.csv")
    cleaned_keys = load_partial_key(draft_path, evaluator.verifier)
    total_key_meds = sum(len(v) for v in cleaned_keys.values())

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    v1_path = os.path.join(project_root, "telegram_tool", "raw_benchmark_responses.json")
    v2_path = os.path.join(project_root, "telegram_tool", "raw_benchmark_responses_v2.json")

    with open(v1_path, "r", encoding="utf-8") as f:
        v1_raw = json.load(f)
    with open(v2_path, "r", encoding="utf-8") as f:
        v2_raw = json.load(f)

    def evaluate_dataset(raw_dict):
        exact_matches = []
        borderline_matches = []
        not_found_keys = []
        conf_split_exact = {"high": 0, "medium": 0, "low": 0}
        conf_split_all = {"high": 0, "medium": 0, "low": 0}
        
        # map key item to matched app item
        key_matches_map = {}

        for img_num in range(1, 61):
            img = f"{img_num}.jpg"
            resp = raw_dict.get(img, {})
            data = resp.get("data", {})
            app_items = data.get("items", []) if isinstance(data, dict) else []
            key_meds = cleaned_keys.get(img, [])

            for k in key_meds:
                k_id = f"{img}::{k['clean']}"
                matched = False
                m_type_best = 'none'
                detail_best = ''
                matched_item = None

                for it in app_items:
                    m_type, detail = evaluator.match_key_with_item(k, it)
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
                    conf_split_exact[conf] += 1
                    conf_split_all[conf] += 1
                    key_matches_map[k_id] = {
                        "type": "exact",
                        "item": matched_item,
                        "conf": conf,
                        "detail": detail_best
                    }
                elif m_type_best == 'borderline':
                    borderline_matches.append((img, k, matched_item, detail_best))
                    conf = matched_item.get('confidence', 'low')
                    conf_split_all[conf] += 1
                    key_matches_map[k_id] = {
                        "type": "borderline",
                        "item": matched_item,
                        "conf": conf,
                        "detail": detail_best
                    }
                else:
                    not_found_keys.append((img, k, app_items))
                    key_matches_map[k_id] = None

        return {
            "exact": exact_matches,
            "borderline": borderline_matches,
            "not_found": not_found_keys,
            "conf_exact": conf_split_exact,
            "conf_all": conf_split_all,
            "key_map": key_matches_map
        }

    res_v1 = evaluate_dataset(v1_raw)
    res_v2 = evaluate_dataset(v2_raw)

    print("=================================================================")
    print("                 BENCHMARK RUN COMPARISON (MEASURED)             ")
    print("=================================================================")
    print(f"Total Partial Key Medicines: {total_key_meds}")
    
    cov_v1_exact = len(res_v1['exact'])
    cov_v1_all = cov_v1_exact + len(res_v1['borderline'])
    cov_v2_exact = len(res_v2['exact'])
    cov_v2_all = cov_v2_exact + len(res_v2['borderline'])

    print(f"\n1. COVERAGE:")
    print(f"  Previous Run (v1):")
    print(f"    - Exact matches:      {cov_v1_exact} / {total_key_meds} ({cov_v1_exact / total_key_meds * 100:.1f}%)")
    print(f"    - Borderline matches: {len(res_v1['borderline'])} / {total_key_meds} ({len(res_v1['borderline']) / total_key_meds * 100:.1f}%)")
    print(f"    - Total Found:        {cov_v1_all} / {total_key_meds} ({cov_v1_all / total_key_meds * 100:.1f}%)")
    print(f"    - Not Found:          {len(res_v1['not_found'])} / {total_key_meds} ({len(res_v1['not_found']) / total_key_meds * 100:.1f}%)")
    print(f"  New Run (v2 - Decoupled LNF):")
    print(f"    - Exact matches:      {cov_v2_exact} / {total_key_meds} ({cov_v2_exact / total_key_meds * 100:.1f}%)")
    print(f"    - Borderline matches: {len(res_v2['borderline'])} / {total_key_meds} ({len(res_v2['borderline']) / total_key_meds * 100:.1f}%)")
    print(f"    - Total Found:        {cov_v2_all} / {total_key_meds} ({cov_v2_all / total_key_meds * 100:.1f}%)")
    print(f"    - Not Found:          {len(res_v2['not_found'])} / {total_key_meds} ({len(res_v2['not_found']) / total_key_meds * 100:.1f}%)")

    print(f"\n2. CONFIDENCE SPLIT OF FOUND ITEMS:")
    print(f"  Previous Run (v1 - Total Found = {cov_v1_all}):")
    print(f"    - HIGH:   {res_v1['conf_all']['high']} ({res_v1['conf_all']['high'] / cov_v1_all * 100:.1f}%)")
    print(f"    - MEDIUM: {res_v1['conf_all']['medium']} ({res_v1['conf_all']['medium'] / cov_v1_all * 100:.1f}%)")
    print(f"    - LOW:    {res_v1['conf_all']['low']} ({res_v1['conf_all']['low'] / cov_v1_all * 100:.1f}%)")
    print(f"  New Run (v2 - Total Found = {cov_v2_all}):")
    if cov_v2_all > 0:
        print(f"    - HIGH:   {res_v2['conf_all']['high']} ({res_v2['conf_all']['high'] / cov_v2_all * 100:.1f}%)")
        print(f"    - MEDIUM: {res_v2['conf_all']['medium']} ({res_v2['conf_all']['medium'] / cov_v2_all * 100:.1f}%)")
        print(f"    - LOW:    {res_v2['conf_all']['low']} ({res_v2['conf_all']['low'] / cov_v2_all * 100:.1f}%)")

    print(f"\n3. HOW MANY CORRECT READS CHANGED CONFIDENCE:")
    conf_changes = []
    for k_id, v1_match in res_v1['key_map'].items():
        v2_match = res_v2['key_map'].get(k_id)
        if v1_match and v2_match:
            c1 = v1_match['conf']
            c2 = v2_match['conf']
            if c1 != c2:
                conf_changes.append((k_id, c1, c2, v1_match['item'].get('medicine_name_en'), v2_match['item'].get('medicine_name_en')))

    print(f"  Total correct reads changing confidence between v1 and v2: {len(conf_changes)}")
    for k_id, c1, c2, n1, n2 in conf_changes:
        print(f"    - [{k_id}]: {c1} -> {c2} ('{n1}' vs '{n2}')")

    print(f"\n4. NAME CHANGES ACROSS ALL RETURNED ITEMS:")
    # Compare all app items returned per image
    total_app_items_v1 = sum(len((v1_raw.get(f"{i}.jpg", {}).get("data", {}) or {}).get("items", [])) for i in range(1, 61))
    total_app_items_v2 = sum(len((v2_raw.get(f"{i}.jpg", {}).get("data", {}) or {}).get("items", [])) for i in range(1, 61))
    print(f"  Total app items returned: v1={total_app_items_v1}, v2={total_app_items_v2}")

    name_differences = []
    different_medicines = []

    for img_num in range(1, 61):
        img = f"{img_num}.jpg"
        items1 = (v1_raw.get(img, {}).get("data", {}) or {}).get("items", [])
        items2 = (v2_raw.get(img, {}).get("data", {}) or {}).get("items", [])

        # Match items by position or similarity
        for idx in range(max(len(items1), len(items2))):
            it1 = items1[idx] if idx < len(items1) else None
            it2 = items2[idx] if idx < len(items2) else None
            if it1 and it2:
                name1 = (it1.get("medicine_name_en") or "").strip()
                name2 = (it2.get("medicine_name_en") or "").strip()
                if name1.lower() != name2.lower():
                    name_differences.append((img, idx+1, name1, name2, it1.get("confidence"), it2.get("confidence")))
                    # Check if it changed to a genuinely different medicine (e.g. not just spelling)
                    clean1 = evaluator.verifier.strip_strength_and_form(name1).lower()
                    clean2 = evaluator.verifier.strip_strength_and_form(name2).lower()
                    if clean1 != clean2 and levenshtein_distance(clean1, clean2) > 1:
                        different_medicines.append((img, idx+1, name1, name2))

    print(f"  Count of names changed between runs: {len(name_differences)}")
    print(f"  Names changed to a DIFFERENT medicine: {len(different_medicines)}")
    for img, line_idx, n1, n2 in different_medicines:
        print(f"    - [{img} line {line_idx}]: '{n1}' -> '{n2}'")

    print("\nAll name differences (sample/full):")
    for img, line_idx, n1, n2, c1, c2 in name_differences:
        print(f"    - [{img} line {line_idx}]: '{n1}' [{c1}] -> '{n2}' [{c2}]")

if __name__ == "__main__":
    compare()
