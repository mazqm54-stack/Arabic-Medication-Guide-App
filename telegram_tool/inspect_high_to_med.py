import json
import sys

sys.path.insert(0, 'telegram_tool')
from exact_eval import exact_matches, borderline_matches

all_found = exact_matches + borderline_matches

demoted_high_to_med = []
for img, k, app_it, det in all_found:
    conf = app_it.get('confidence')
    lnf = bool(app_it.get('libyan_brands'))
    if conf == 'medium' and not lnf:
        demoted_high_to_med.append((img, k, app_it, det))

print(f"Total matching items demoted from HIGH to MEDIUM: {len(demoted_high_to_med)}")
for idx, (img, k, app_it, det) in enumerate(demoted_high_to_med, 1):
    name = app_it.get('medicine_name_en')
    line = app_it.get('line_text_as_written')
    st = app_it.get('status')
    print(f"\n{idx}. [{img}] Key: '{k['display']}' <=> App: '{name}'")
    print(f"    Line text: '{line}' | Status: {st}")
    print(f"    Match detail: {det}")
