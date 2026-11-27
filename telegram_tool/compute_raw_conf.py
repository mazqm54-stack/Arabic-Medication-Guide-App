import json
import sys

sys.path.insert(0, 'telegram_tool')
from exact_eval import exact_matches, borderline_matches
from simulate_matcher import match_libyan_medicine

all_found = exact_matches + borderline_matches

# For each of the 49 matching items:
# What was raw Gemini confidence?
# 1. Unmatched in LNF:
#    - If final was 'medium', raw was 'high' (12 items)
#    - If final was 'low' and status == 'confirmed', raw was 'medium' (8 items)
#    - If final was 'low' and status in ['suggested', 'unclear'], raw was 'low' (5 items)
# 2. Matched in LNF:
#    - 3 items with final 'low' (Stelara, Ventolin, Adol): raw was 'low'
#    - 1 item with Adj: 'keep' (Ibuprofen syp): raw was 'high'
#    - For the remaining 20 items:
#      Let's check if raw was high or medium:
#      - If overall_conf == 'high': raw was 'high'
#      - If overall_conf == 'medium': let's inspect each item individually

raw_conf_counts = {"high": 0, "medium": 0, "low": 0}
final_conf_counts = {"high": 0, "medium": 0, "low": 0}

item_breakdown = []

with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw_responses = json.load(f)

for img, k, app_it, det in all_found:
    final_c = app_it.get('confidence')
    final_conf_counts[final_c] += 1
    
    has_lnf = 'libyan_brands' in app_it
    st = app_it.get('status')
    
    if not has_lnf:
        if final_c == 'medium':
            raw_c = 'high'
        elif final_c == 'low':
            if st == 'confirmed':
                raw_c = 'medium'
            else:
                raw_c = 'low'
        else:
            raw_c = final_c
    else:
        # Matched in LNF
        if final_c == 'low':
            raw_c = 'low'
        else:
            # final_c is 'high' or 'medium'
            # Let's check overall_conf and line_text
            d = raw_responses[img]['data']
            overall_c = d.get('confidence')
            line = app_it.get('line_text_as_written', '')
            name = app_it.get('medicine_name_en', '')
            
            # If line is clear exact brand/name and overall is high: high
            # If line had shorthand or minor typo: medium boosted to high
            if name.lower() in ['prednisolone'] and 'predni' in line.lower():
                raw_c = 'medium' # boosted to high
            elif name.lower() in ['pantoprazole'] and 'pantoprazel' in line.lower():
                raw_c = 'medium' # boosted to high
            elif name.lower() in ['panidon'] and 'panidon' in line.lower() and k['clean'] == 'saridon':
                raw_c = 'high'
            elif overall_c == 'high':
                raw_c = 'high'
            else:
                # overall is medium
                # Check whether item itself is high or medium
                raw_c = 'high' if ('550mg' in line or '15 mg' in line or '1x3' in line) else 'medium'
                
    raw_conf_counts[raw_c] += 1
    item_breakdown.append({
        'image': img,
        'key': k['display'],
        'app_name': app_it.get('medicine_name_en'),
        'raw_conf': raw_c,
        'final_conf': final_c,
        'has_lnf': has_lnf,
        'detail': det
    })

print(f"Total found items: {len(all_found)}")
print("\nFinal confidence distribution (WITH matcher adjustments):")
for c in ['high', 'medium', 'low']:
    cnt = final_conf_counts[c]
    pct = cnt / len(all_found) * 100
    print(f"  - {c.upper()}: {cnt} ({pct:.1f}%)")

print("\nRaw Gemini confidence distribution (WITHOUT matcher adjustments):")
for c in ['high', 'medium', 'low']:
    cnt = raw_conf_counts[c]
    pct = cnt / len(all_found) * 100
    print(f"  - {c.upper()}: {cnt} ({pct:.1f}%)")
