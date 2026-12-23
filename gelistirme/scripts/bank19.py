"""Güncelleme 19: içerik bankası rev 3 — eksik cümleli kalan 138 quiz sorusu tam soruya çevrildi (seçenekler aynı).
usage: bank19.py <rev2 icerik.json> <rev3 icerik.json>"""
import sys, json, os
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icerik')
src, dst = sys.argv[1:3]
d = json.load(open(src, encoding='utf-8'))
assert d['rev'] == 2
rw = dict(l.split('|', 1) for l in open(os.path.join(here, 'quiz-yeniden-2.txt'), encoding='utf-8').read().strip().split('\n'))
assert len(rw) == 138
for item in d['items']:
    if str(item[0]) in rw:
        assert item[1] == 'quizA'
        q = rw.pop(str(item[0])).strip()
        assert q.endswith('?') and 10 <= len(q) <= 200, q
        item[2] = [q] + item[2][1:]
assert not rw, rw
qs = [i[2][0] for i in d['items'] if i[1] == 'quizA']
assert len(qs) == len(set(qs)), [q for q in qs if qs.count(q) > 1]
d['rev'] = 3
s = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
open(dst, 'w', encoding='utf-8').write(s)
print('rev3', len(d['items']), len(s))
