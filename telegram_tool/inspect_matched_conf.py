import json
import sys

sys.path.insert(0, 'telegram_tool')
from exact_eval import exact_matches, borderline_matches
from simulate_matcher import match_libyan_medicine

all_found = exact_matches + borderline_matches

print(f"Total found items: {len(all_found)}")

matched_in_lnf = []
for img, k, app_it, det in all_found:
    has_lnf = 'libyan_brands' in app_it
    if has_lnf:
        res = match_libyan_medicine(app_it.get('medicine_name_en'), app_it.get('medicine_name_ar'), app_it.get('active_ingredient'))
        matched_in_lnf.append((img, k, app_it, det, res))

print(f"Matched in LNF: {len(matched_in_lnf)}")
for idx, (img, k, app_it, det, res) in enumerate(matched_in_lnf, 1):
    conf = app_it.get('confidence')
    line = app_it.get('line_text_as_written')
    name = app_it.get('medicine_name_en')
    m_type = res.get('matchType')
    adj = res.get('confidenceAdjustment')
    print(f"{idx}. [{img}] '{name}' | Conf: {conf} | Adj: {adj} | MatchType: {m_type}")
    print(f"    Line: '{line}' | Key: '{k['display']}'")
