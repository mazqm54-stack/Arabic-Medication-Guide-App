import os
import sys
import json
import csv
import html
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matcher import LnfVerifier, levenshtein_distance

verifier = LnfVerifier()

user_profile = os.environ.get("USERPROFILE", "")
desktop_dir = os.path.join(user_profile, "OneDrive", "Desktop")
if not os.path.exists(desktop_dir):
    desktop_dir = os.path.join(user_profile, "Desktop")

draft_path = os.path.join(desktop_dir, "dalili-telegram-set", "answers-DRAFT.csv")
if not os.path.exists(draft_path):
    draft_path = os.path.join(user_profile, "Desktop", "dalili-telegram-set", "answers-DRAFT.csv")

with open(draft_path, "r", encoding="utf-8-sig") as f:
    lines = [l for l in f if not l.startswith("#")]
reader = csv.DictReader(lines)
rows = list(reader)

cleaned_keys = {}
for r in rows:
    img = r['image']
    raw_text = r['proposed_names']
    t = html.unescape(raw_text)
    # Strip chatter glosses only
    t = re.sub(r'\s*=\s*(no\s*pain|pain|مسكن|مسكنات|فيتامين|مضاد|علاج)[^;]*', '', t, flags=re.IGNORECASE)
    parts = re.split(r'[;\n\+&]|(?<=\s)and(?=\s)|(?<=[a-zA-Z0-9])\s*-\s*(?=[a-zA-Z])', t)
    
    unique_meds = []
    seen = set()
    for p in parts:
        item = p.strip()
        if not item:
            continue
        item = re.sub(r'^(\d+[\.\-_/)]\s*|\d+\s+|[\-\*\•]\s*)', '', item).strip()
        if not item or len(re.findall(r'[a-zA-Z0-9]', item)) < 2:
            continue
        clean_name = verifier.strip_strength_and_form(item)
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

# Load raw benchmark responses
with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw_responses = json.load(f)

# Use exact_eval logic for matching
from exact_eval import PrescriptionEvaluator
evaluator = PrescriptionEvaluator()

review_rows = []
matched_app_indices_by_img = {}

type_counts = {
    "read-wrong": 0,
    "missed (returned as unclear)": 0,
    "missed (no items returned)": 0,
    "high-confidence-unmatched": 0
}

for img_num in range(1, 61):
    img = f"{img_num}.jpg"
    resp = raw_responses.get(img, {})
    data = resp.get("data", {})
    app_items = data.get("items", [])
    key_meds = cleaned_keys.get(img, [])
    
    matched_app_indices = set()
    
    for k in key_meds:
        matched = False
        matched_idx = -1
        
        for a_idx, a_item in enumerate(app_items):
            m_type, detail = evaluator.match_key_with_item(k, a_item)
            if m_type in ['exact', 'borderline']:
                matched = True
                matched_idx = a_idx
                break
                
        if matched:
            matched_app_indices.add(matched_idx)
        else:
            # Disagreement: key item NOT found
            unclear_items = [it for it in app_items if it.get('status') == 'unclear' or not it.get('medicine_name_en')]
            confirmed_items = [it for it in app_items if it.get('medicine_name_en') and it.get('status') != 'unclear']
            
            if unclear_items:
                disagreement_type = "missed (returned as unclear)"
            elif confirmed_items:
                disagreement_type = "read-wrong"
            else:
                disagreement_type = "missed (no items returned)"
                
            app_items_str = "; ".join(f"{it.get('medicine_name_en', 'unclear')} [{it.get('confidence')}]" for it in app_items) if app_items else "(empty)"
            
            review_rows.append({
                "image": img,
                "key_names": k['display'],
                "app_names": app_items_str,
                "type": disagreement_type,
                "my_verdict": ""
            })
            type_counts[disagreement_type] += 1
            
    # Check for High-confidence unmatched app items
    key_display_all = "; ".join(k['display'] for k in key_meds) if key_meds else "(no key replies)"
    for a_idx, a_item in enumerate(app_items):
        if a_idx not in matched_app_indices:
            conf = a_item.get('confidence', '')
            status = a_item.get('status', '')
            name = a_item.get('medicine_name_en', '').strip()
            if conf == 'high' and status == 'confirmed' and name:
                disagreement_type = "high-confidence-unmatched"
                review_rows.append({
                    "image": img,
                    "key_names": key_display_all,
                    "app_names": f"{name} [high]",
                    "type": disagreement_type,
                    "my_verdict": ""
                })
                type_counts[disagreement_type] += 1

type_priority = {
    "read-wrong": 0,
    "missed (returned as unclear)": 1,
    "missed (no items returned)": 2,
    "high-confidence-unmatched": 3
}
review_rows.sort(key=lambda r: (type_priority.get(r["type"], 99), int(r["image"].replace(".jpg", ""))))

# Write CSV to Desktop
fieldnames = ["image", "key_names", "app_names", "type", "my_verdict"]

review_csv_path1 = os.path.join(desktop_dir, "dalili-review.csv")
with open(review_csv_path1, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for r in review_rows:
        writer.writerow(r)

# If standard Desktop is different from OneDrive Desktop, write there too
std_desktop = os.path.join(user_profile, "Desktop", "dalili-review.csv")
if std_desktop != review_csv_path1 and os.path.exists(os.path.dirname(std_desktop)):
    try:
        with open(std_desktop, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in review_rows:
                writer.writerow(r)
    except Exception:
        pass

print(f"Updated dalili-review.csv written to: {review_csv_path1}")
print(f"Total rows in review CSV: {len(review_rows)}")
print("\nRow count per type:")
for t, cnt in type_counts.items():
    print(f"  - {t}: {cnt}")
