import json

with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw_responses = json.load(f)

check_images = ["4.jpg", "5.jpg", "12.jpg", "17.jpg", "49.jpg", "60.jpg"]

for img in check_images:
    resp = raw_responses.get(img, {})
    items = resp.get("data", {}).get("items", [])
    print(f"\n=================== {img} ===================")
    print(f"Total items returned: {len(items)}")
    for idx, it in enumerate(items, 1):
        print(f"  {idx}. line_text: '{it.get('line_text_as_written')}'")
        print(f"     medicine_en: '{it.get('medicine_name_en')}' | conf: {it.get('confidence')} | status: {it.get('status')}")
        print(f"     active: '{it.get('active_ingredient')}' | matched_lnf: {bool(it.get('libyan_brands'))}")
