import json
import sys
import os

sys.path.insert(0, 'telegram_tool')
from exact_eval import cleaned_keys
from simulate_matcher import match_libyan_medicine

with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw = json.load(f)

# Let's inspect all items where final_name differs from line_text or where matcher returned a different name
replaced_cases = []

for img_num in range(1, 61):
    img = f"{img_num}.jpg"
    items = raw.get(img, {}).get("data", {}).get("items", [])
    keys_for_img = cleaned_keys.get(img, [])
    keys_str = "; ".join(k['display'] for k in keys_for_img)
    
    for it in items:
        final_name = it.get('medicine_name_en', '')
        line = it.get('line_text_as_written', '')
        has_lnf = 'libyan_brands' in it
        
        if not has_lnf:
            continue
            
        # Check what simulate_matcher returns
        res = match_libyan_medicine(final_name, it.get('medicine_name_ar', ''), it.get('active_ingredient', ''))
        corr = res.get('correctedNameEn', '')
        
        # In the worker, matchLibyanMedicine was called on Gemini's medicine_name_en.
        # If Gemini's medicine_name_en was extracted from line_text, let's see how final_name compares to line_text!
        
        # Check if line_text contains a different medicine name
        # For instance: line has 'predni 5' -> final is 'Prednisolone'
        # line has 'Apis' -> final is 'Atrovent'
        # line has 'Omeprazel' -> final is 'Omeprazole'
        # line has 'Pantoprazel' -> final is 'Pantoprazole'
        # line has 'Stelora' -> final is 'Stelara'
        # line has 'Jasmin' -> final is 'Yasmin'
        # line has 'Klavid' vs 'Klacid'
        # line has 'Panta omprzol' -> final is 'Pantoprazole 40mg'
        # line has 'Meropenam' -> final is 'Meropenem'
        # line has 'metoclopram' -> final is 'Metoclopramide'
        # line has 'Adcur' -> final is 'Adcort'
        
        # Let's see if the word in line_text is different from final_name
        norm_final = final_name.lower().strip()
        norm_line = line.lower().strip()
        
        # Check if final name appears in line text
        if norm_final not in norm_line and not any(w in norm_line for w in norm_final.split()):
            # Name was replaced
            replaced_cases.append({
                'image': img,
                'final_name': final_name,
                'line_text': line,
                'keys': keys_str,
                'type': 'different'
            })
        elif norm_final not in norm_line:
            # Spelling or variant difference
            replaced_cases.append({
                'image': img,
                'final_name': final_name,
                'line_text': line,
                'keys': keys_str,
                'type': 'spelling_correction'
            })

print(f"Total potential replaced cases found: {len(replaced_cases)}")
for idx, rc in enumerate(replaced_cases, 1):
    print(f"\n{idx}. [{rc['image']}] Final: '{rc['final_name']}' | Type: {rc['type']}")
    print(f"    Line: '{rc['line_text']}'")
    print(f"    Key had: '{rc['keys']}'")
