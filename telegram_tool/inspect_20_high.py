import json

with open("telegram_tool/raw_benchmark_responses.json", "r", encoding="utf-8") as f:
    raw = json.load(f)

# The 20 items with final high and matched in LNF
items_to_check = [
    ('1.jpg', 'Apranax'),
    ('2.jpg', 'Mobic'),
    ('5.jpg', 'Esoral 20'),
    ('5.jpg', 'Apranax'),
    ('8.jpg', 'Prednisolone'),
    ('10.jpg', 'Pantoprazole'),
    ('14.jpg', 'Flagyl'),
    ('31.jpg', 'Pulmicort'),
    ('31.jpg', 'Xilon'),
    ('31.jpg', 'Klavid'),
    ('34.jpg', 'Olanzapine'),
    ('38.jpg', 'Mobic'),
    ('45.jpg', 'Soriatane'),
    ('48.jpg', 'Skinoren'),
    ('50.jpg', 'Etorel'),
    ('56.jpg', 'Zofran'),
    ('56.jpg', 'Omeprazole'),
    ('57.jpg', 'Panidon'),
    ('58.jpg', 'Omnic 0.4'),
]

for img, name in items_to_check:
    d = raw[img]['data']
    overall_conf = d.get('confidence')
    evidence = d.get('evidence_text')
    for it in d.get('items', []):
        if it.get('medicine_name_en') == name:
            line = it.get('line_text_as_written')
            ar = it.get('medicine_name_ar')
            act = it.get('active_ingredient')
            print(f"[{img}] {name} | overall_conf={overall_conf} | line='{line}' | ar='{ar}' | act='{act}'")
