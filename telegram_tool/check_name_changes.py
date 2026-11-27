import json
import sys
import os

sys.path.insert(0, 'telegram_tool')
from matcher import LnfVerifier, levenshtein_distance
from exact_eval import cleaned_keys

verifier = LnfVerifier()

with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw_responses = json.load(f)

# Track name replacements across all 60 images
name_changes = []

for img_num in range(1, 61):
    img = f"{img_num}.jpg"
    resp = raw_responses.get(img, {})
    data = resp.get("data", {})
    items = data.get("items", [])
    keys_for_img = cleaned_keys.get(img, [])
    
    for it_idx, it in enumerate(items):
        final_name = it.get('medicine_name_en', '')
        line_text = it.get('line_text_as_written', '')
        has_brands = bool(it.get('libyan_brands'))
        
        if not has_brands:
            continue
            
        # The item was matched in LNF!
        # Check if final_name differs substantially from line_text
        # Or let's check how final_name relates to line_text
        # Also check against key
        
        # Check key matches for this prescription
        key_match = None
        for k in keys_for_img:
            # check if line_text or final_name relates to key
            if k['clean'] in final_name.lower() or final_name.lower() in k['clean']:
                key_match = k
                break
            d = levenshtein_distance(k['clean'], verifier.strip_strength_and_form(final_name).lower())
            if d <= 2:
                key_match = k
                break
                
        name_changes.append({
            'image': img,
            'final_name': final_name,
            'line_text': line_text,
            'active_ingredient': it.get('active_ingredient', ''),
            'key_match': key_match['display'] if key_match else '(no key match for this item)',
            'confidence': it.get('confidence')
        })

print(f"Total matched items: {len(name_changes)}")
for idx, nc in enumerate(name_changes, 1):
    print(f"\n{idx}. [{nc['image']}] Final Name: '{nc['final_name']}'")
    print(f"    Line text: '{nc['line_text']}'")
    print(f"    Active: '{nc['active_ingredient']}' | Conf: {nc['confidence']}")
    print(f"    Key has: '{nc['key_match']}'")
