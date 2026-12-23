"""Güncelleme 17: içerik bankası rev 2. Yeni söz/soru/quiz ekler, kısa quiz sorularını
tam cümleye çevirir (seçenekler aynı kalır). usage: bank17.py <eski icerik.json> <yeni icerik.json>"""
import sys, json, re, os
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icerik')
src, dst = sys.argv[1:3]
d = json.load(open(src, encoding='utf-8'))
items = d['items']
ids = {i[0] for i in items}
rewrite = dict(l.split('|', 1) for l in open(os.path.join(here, 'quiz-yeniden.txt'), encoding='utf-8').read().strip().split('\n'))
for item in items:
    if str(item[0]) in rewrite:
        item[2] = [rewrite.pop(str(item[0]))] + item[2][1:]
assert not rewrite, rewrite
def lines(name): return [l.strip() for l in open(os.path.join(here, name), encoding='utf-8') if l.strip()]
def norm(t): return re.sub(r'[^a-zçğıöşü0-9]', '', t.lower())
seen = {(i[1], norm(i[2] if isinstance(i[2], str) else i[2][0])) for i in items}
def add(kind, start, rows):
    n = start
    for row in rows:
        while n in ids: n += 1
        key = (kind, norm(row if isinstance(row, str) else row[0]))
        assert key not in seen, key
        seen.add(key); ids.add(n); items.append([n, kind, row]); n += 1
add('quote', 361, lines('yeni-soz.txt'))
add('question', 1362, lines('yeni-soru.txt'))
for kind, start, name in (('quizA', 2338, 'yeni-quizA.txt'), ('quizB', 3336, 'yeni-quizB.txt'), ('quizK', 4338, 'yeni-quizK.txt')):
    rows = [l.split('|') for l in lines(name)]
    assert all(len(r) == 5 and all(1 <= len(x) <= 200 for x in r) for r in rows), name
    add(kind, start, rows)
for i in items:
    if isinstance(i[2], str): assert 3 <= len(i[2]) <= 300
items.sort(key=lambda i: i[0])
out = {'rev': 2, 'items': items}
s = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
assert '</script' not in s.lower() and '\u2028' not in s and '\u2029' not in s
open(dst, 'w', encoding='utf-8').write(s)
import collections; print(collections.Counter(i[1] for i in items), len(s))
