import json

with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw_responses = json.load(f)

matched_high_items = []
for img, resp in raw_responses.items():
    items = resp.get("data", {}).get("items", [])
    for it in items:
        if it.get("libyan_brands") and it.get("confidence") == "high":
            matched_high_items.append((img, it))

print(f"Total matched high items: {len(matched_high_items)}")
for idx, (img, it) in enumerate(matched_high_items[:15], 1):
    print(f"{idx}. [{img}] {it.get('medicine_name_en')} | line: '{it.get('line_text_as_written')}' | ar: '{it.get('medicine_name_ar')}' | active: '{it.get('active_ingredient')}'")
