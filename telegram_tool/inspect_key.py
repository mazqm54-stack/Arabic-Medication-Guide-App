import os
import sys
import csv
import html
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matcher import LnfVerifier

verifier = LnfVerifier()

user_profile = os.environ.get("USERPROFILE", "")
draft_path = os.path.join(user_profile, "Desktop", "dalili-telegram-set", "answers-DRAFT.csv")
if not os.path.exists(draft_path):
    draft_path = os.path.join(user_profile, "OneDrive", "Desktop", "dalili-telegram-set", "answers-DRAFT.csv")

print(f"Reading from: {draft_path}")

with open(draft_path, "r", encoding="utf-8-sig") as f:
    lines = [l for l in f if not l.startswith("#")]
reader = csv.DictReader(lines)

rows = list(reader)
print(f"Total rows in draft CSV: {len(rows)}")

# Check original removed logic from run_benchmark.py
NON_MED_PATTERNS = [
    r'\baptamil\b', r'\bmilk\b', r'\bحليب\b', r'\bformula\b',
    r'\bshampoo\b', r'\bface\s*wash\b', r'\bsunscreen\b', r'\beyelid\s*foam\b',
    r'\bcollagen\b', r'\bmaxwhite\b', r'\bwhitening\b',
    r'^\s*forte\s*$', r'^\s*no\s*pain\s*$', r'^\s*plus\s*$',
]

all_removed = []
for r in rows:
    img = r['image']
    raw_text = r['proposed_names']
    t = html.unescape(raw_text)
    
    # Notice the chatter gloss
    chatter_matches = re.findall(r'\s*=\s*(no\s*pain|pain|مسكن|مسكنات|فيتامين|مضاد|علاج)[^;]*', t, flags=re.IGNORECASE)
    if chatter_matches:
        print(f"[{img}] Chatter gloss found: {chatter_matches} in '{raw_text}'")
        
    t_stripped_chatter = re.sub(r'\s*=\s*(no\s*pain|pain|مسكن|مسكنات|فيتامين|مضاد|علاج)[^;]*', '', t, flags=re.IGNORECASE)
    parts = re.split(r'[;\n\+&]|(?<=\s)and(?=\s)|(?<=[a-zA-Z0-9])\s*-\s*(?=[a-zA-Z])', t_stripped_chatter)
    for p in parts:
        item = p.strip()
        if not item:
            continue
        item = re.sub(r'^(\d+[\.\-_/)]\s*|\d+\s+|[\-\*\•]\s*)', '', item).strip()
        is_non_med = any(re.search(pat, item, re.IGNORECASE) for pat in NON_MED_PATTERNS)
        if is_non_med or re.match(r'^(forte|plus|extra|sy!+|amp|tab|cap|syp|susp)$', item, re.IGNORECASE) or len(re.findall(r'[a-zA-Z]', item)) < 3:
            all_removed.append((img, item))

print(f"\nTotal removed originally: {len(all_removed)}")
for idx, (img, rm) in enumerate(all_removed, 1):
    print(f"  {idx}. [{img}] '{rm}'")
