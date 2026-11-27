import json
import sys
import os

sys.path.insert(0, 'telegram_tool')
from exact_eval import exact_matches, borderline_matches, cleaned_keys

# Combine exact and borderline matches
all_found = exact_matches + borderline_matches

print(f"Total matching items: {len(all_found)}")

low_conf_matches = []
for img, k, app_it, det in all_found:
    conf = app_it.get('confidence')
    if conf == 'low':
        matched_lnf = bool(app_it.get('libyan_brands'))
        low_conf_matches.append((img, k, app_it, det, matched_lnf))

print(f"\nTotal matching items with final confidence LOW: {len(low_conf_matches)}")

for idx, (img, k, app_it, det, lnf) in enumerate(low_conf_matches, 1):
    name = app_it.get('medicine_name_en')
    line = app_it.get('line_text_as_written')
    st = app_it.get('status')
    is_conf = app_it.get('is_confirmed')
    inst = app_it.get('written_instructions')
    print(f"\n{idx}. [{img}] Key: '{k['display']}' <=> App: '{name}'")
    print(f"    Line text: '{line}'")
    print(f"    In LNF directory: {lnf} | Status: {st} | is_confirmed: {is_conf}")
    print(f"    Instructions: '{inst}'")
    print(f"    Match detail: {det}")
