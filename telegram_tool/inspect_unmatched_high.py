import json
import sys

sys.path.insert(0, 'telegram_tool')
from exact_eval import exact_matches, borderline_matches, cleaned_keys
from simulate_matcher import match_libyan_medicine

all_found = exact_matches + borderline_matches
matched_app_items = set()
for img, k, app_it, det in all_found:
    matched_app_items.add((img, app_it.get('medicine_name_en'), app_it.get('line_text_as_written')))

with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw = json.load(f)

unmatched_high = []
for img_num in range(1, 61):
    img = f"{img_num}.jpg"
    items = raw.get(img, {}).get("data", {}).get("items", [])
    keys_str = "; ".join(k['display'] for k in cleaned_keys.get(img, []))
    for it in items:
        if it.get('confidence') == 'high':
            ident = (img, it.get('medicine_name_en'), it.get('line_text_as_written'))
            if ident not in matched_app_items:
                res = match_libyan_medicine(it.get('medicine_name_en'), it.get('medicine_name_ar'), it.get('active_ingredient'))
                unmatched_high.append((img, it, keys_str, res))

print(f"Total HIGH confidence app items NOT matching key: {len(unmatched_high)}")

for idx, (img, it, keys_str, res) in enumerate(unmatched_high, 1):
    name = it.get('medicine_name_en')
    line = it.get('line_text_as_written')
    has_lnf = 'libyan_brands' in it
    adj = res.get('confidenceAdjustment')
    mtype = res.get('matchType')
    print(f"\n{idx}. [{img}] '{name}' | in_lnf: {has_lnf} | Adj: {adj} | MatchType: {mtype}")
    print(f"    Line text: '{line}'")
    print(f"    Key had: '{keys_str}'")
