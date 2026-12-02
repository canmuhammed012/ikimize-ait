"""The picture corner. Hosted build (default): every picture is an original drawing.
With a fourth argument "append": the new drawings join the pictures already in the file."""
import sys, re, urllib.parse
sys.path.insert(0, '/home/claude/scripts')
from scenes import new_scenes
src, dst, preview = sys.argv[1], sys.argv[2], sys.argv[3]
append = len(sys.argv) > 4 and sys.argv[4] == 'append'
s = open(src, encoding='utf-8').read()

start = s.index('<ellipse cx="235" cy="282"')
end = s.index('</g>', start) + 4
figures = s[start:end].replace('\n', '')
pair = figures[figures.index('<g stroke'):]            # fox and rabbit without the ground shadow
pair = pair.replace('stroke="#ed9bc2" stroke-width="5"', 'fill="#f6b3d3" stroke="#ed9bc2" stroke-width="3"')
assert 'fill="#f6b3d3"' in pair
heart = '<path d="M242 227C212 200 115 140 117 91c2-51 64-69 104-34l20 22 20-22c39-35 102-17 104 34 2 49-95 109-123 136z" fill="url(#glow)" opacity=".9"/>'
defs = ('<radialGradient id="heartGlow"><stop stop-color="#fff3fb"/><stop offset="1" stop-color="#ffa7da"/></radialGradient>'
        '<radialGradient id="glow"><stop stop-color="#fff3fb"/><stop offset="1" stop-color="#ffa7da"/></radialGradient>'
        '<linearGradient id="fox" x2=".3" y2="1"><stop stop-color="#fca775"/><stop offset="1" stop-color="#de704d"/></linearGradient>'
        '<linearGradient id="bun" x2=".4" y2="1"><stop stop-color="#fff2fb"/><stop offset="1" stop-color="#d3b7e0"/></linearGradient>')

def spark(points, color, width=2):
    return '<path d="' + ''.join(f'M{x} {y-6}v12m-6-6h12' for x, y in points) + f'" stroke="{color}" stroke-width="{width}" stroke-linecap="round" fill="none"/>'

def svg(view, body, extra_defs=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}"><defs>{defs}{extra_defs}</defs>{body}</svg>'

close_up = svg('96 58 288 192',
    '<rect x="96" y="58" width="288" height="192" fill="url(#bg)"/>'
    '<circle cx="240" cy="160" r="118" fill="#fff6fb" opacity=".55"/>'
    + spark([(118, 84), (366, 96), (238, 76), (352, 226), (112, 214)], '#d77fb0') +
    '<path d="M228 96c-5-5-10 1 0 8 10-7 5-13 0-8z" fill="#ef8fbd"/>' + pair,
    '<linearGradient id="bg" x2="1" y2="1"><stop stop-color="#fde3ee"/><stop offset="1" stop-color="#e9dcf7"/></linearGradient>')

hug = svg('50 22 380 290',
    '<rect x="50" y="22" width="380" height="290" fill="url(#bg)"/>' + heart +
    spark([(85, 126), (378, 111), (106, 165), (227, 44)], '#fff7fb') +
    '<ellipse cx="235" cy="284" rx="150" ry="17" fill="#b4789f" opacity=".35"/>' + pair,
    '<linearGradient id="bg" y2="1"><stop stop-color="#f6cfe5"/><stop offset="1" stop-color="#fbe9f3"/></linearGradient>')

night = svg('40 14 390 296',
    '<rect x="40" y="14" width="390" height="296" fill="url(#bg)"/>'
    '<circle cx="100" cy="72" r="32" fill="#fff3c4"/><circle cx="114" cy="63" r="29" fill="#39254f"/>'
    + spark([(184, 48), (158, 104), (402, 150), (70, 158), (262, 38), (398, 62)], '#ffe9f6', 1.6) +
    '<path d="M40 276q195-34 390 0v34H40z" fill="#2c1c40"/>'
    '<g transform="translate(470 0) scale(-1 1)">' + pair + '</g>',
    '<linearGradient id="bg" y2="1"><stop stop-color="#33214d"/><stop offset="1" stop-color="#6a4279"/></linearGradient>')

photo, stars, moto, paint, game, sport, explore = new_scenes()
ours = [
    (close_up, 'Yan yana, tam kadraj.', 'Yan yana duran tilki ve tavşanın yakın çekim çizimi'),
    (hug, 'Bir sarılmalık mola.', 'Kocaman bir kalbin önünde küçük bir kalbi birlikte tutan tilki ve tavşan'),
    (night, 'Ay ışığında ikimiz.', 'Hilalin altında yan yana oturan tilki ve tavşan'),
]
scenes = [photo, stars, moto, paint, game, sport, explore] if append else [ours[0], photo, stars, moto, ours[1], paint, game, sport, explore, ours[2]]
for i, (markup, _, _) in enumerate(scenes):
    open(f'{preview}/scene{i}.svg', 'w', encoding='utf-8').write(markup)

entries = ',\n'.join(" ['data:image/svg+xml," + urllib.parse.quote(markup, safe='') + "','" + caption + "','" + alt + "']" for markup, caption, alt in scenes)
pattern = re.compile(r"const photos=\[\n.*?\n\];", re.S)
assert len(pattern.findall(s)) == 1
if append:
    s = pattern.sub(lambda m: m.group(0)[:-3] + ',\n' + entries + '\n];', s)
else:
    s = pattern.sub(lambda m: 'const photos=[\n' + entries + '\n];', s)
    assert 'data:image/png' not in s
old = '<p class="muted">Bir tilki, bir tavşan, üç küçük kare.</p><div class="album-counter" id="photoCounter" aria-live="polite">1 / 3</div>'
assert s.count(old) == 1
s = s.replace(old, '<p class="muted">Bir tilki, bir tavşan ve sevdikleri her şey.</p><div class="album-counter" id="photoCounter" aria-live="polite">1 / 10</div>')
open(dst, 'w', encoding='utf-8').write(s)
print('ok', len(s))
