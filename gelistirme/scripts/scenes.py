"""Original fox-and-rabbit drawings for the "Biraz bize benziyorlar" corner.
Each scene is a small self-contained SVG (viewBox 0 0 480 360)."""

O = '#63364e'          # outline
CREAM = '#ffe2d6'
DEFS = ('<linearGradient id="fox" x2=".3" y2="1"><stop stop-color="#fca775"/><stop offset="1" stop-color="#de704d"/></linearGradient>'
        '<linearGradient id="bun" x2=".4" y2="1"><stop stop-color="#fff2fb"/><stop offset="1" stop-color="#d3b7e0"/></linearGradient>')
G = f'<g stroke="{O}" stroke-width="3.4" stroke-linejoin="round" stroke-linecap="round">'

FOX_TAIL = ('<path d="M167 251C102 267 77 240 90 190c21 21 62 14 80 44l12 14z" fill="url(#fox)"/>'
            '<path d="M90 190c-4 16-5 31 1 43 10-9 25-10 35-16-17-4-27-15-36-27z" fill="#ffe2ca"/>')
def fox_body(shirt='#b66c7e'):
    return (f'<path d="M149 272c-5-29 9-59 34-65 30-8 55 17 56 65-22 13-69 13-90 0z" fill="{shirt}"/>'
            '<path d="M179 267c-6-18-4-37 5-45 18-13 36 8 36 49" fill="#ffd3d9" stroke="none"/>')
FOX_FACE = ('<path d="M131 181c15 18 30 14 48 14 12 1 20 11 28 11 11 0 20-13 38-17-6 30-24 42-46 45-32 1-62-15-68-53z" fill="#ffeddc" stroke="none"/>'
            '{eyes}'
            '<path d="M190 199q7-3 14 1-8 10-14-1z" fill="#63364e"/>'
            '<path d="M197 205q-5 9-13 5m13-5q5 9 11 5" fill="none" stroke-width="2"/>'
            '<path d="M147 194l8 2m66 5 8-1" stroke="#f79a9c" stroke-width="4"/>')
FOX_EYES = {'smile': '<path d="M163 185q7-8 14-1m35 4q7-7 13 1" fill="none"/>',
            'open': '<ellipse cx="170" cy="182" rx="4.2" ry="5.4" fill="#63364e" stroke="none"/><ellipse cx="219" cy="185" rx="4.2" ry="5.4" fill="#63364e" stroke="none"/><circle cx="171.5" cy="180" r="1.5" fill="#fff" stroke="none"/><circle cx="220.5" cy="183" r="1.5" fill="#fff" stroke="none"/>'}
def fox_head(eyes='smile', ears=True):
    skull = ('<path d="m132 157-8-60q37 10 56 34 16-1 31 5l33-32 2 62c15 35-4 66-46 68-48 4-87-28-68-77z" fill="url(#fox)"/>'
             '<path d="m134 113 8 34 22-13zM218 140l17-22-1 34z" fill="#a74c66" stroke="none"/>') if ears else \
            '<path d="M132 157c2-24 30-34 58-30 30 2 54 12 56 39 15 35-4 66-46 68-48 4-87-28-68-77z" fill="url(#fox)"/>'
    return skull + FOX_FACE.format(eyes=FOX_EYES[eyes])

def bun_body(dress='#a281ba'):
    return (f'<path d="M266 249c-3-21 17-38 35-40 24-3 45 18 46 60-26 16-68 17-81-1z" fill="{dress}"/>'
            '<path d="M288 224q20 26 37-3" fill="#fff0ff"/>')
BUN_EARS = ('<path d="M273 162c-8-14-27-87-9-92 19-6 32 67 30 84m13 2c1-21 21-80 39-74 17 7-10 66-20 81" fill="url(#bun)"/>'
            '<path d="M281 151c-9-18-19-62-14-67 6-1 18 47 18 65m28 2c7-24 23-56 29-56 4 6-10 41-23 61" fill="#f6b3d3" stroke="#ed9bc2" stroke-width="3"/>')
BUN_EYES = {'smile': '<path d="M270 197q7-8 15 0m26-2q7-8 14 0" fill="none"/>',
            'open': '<ellipse cx="277" cy="194" rx="4.2" ry="5.4" fill="#63364e" stroke="none"/><ellipse cx="318" cy="192" rx="4.2" ry="5.4" fill="#63364e" stroke="none"/><circle cx="278.5" cy="192" r="1.5" fill="#fff" stroke="none"/><circle cx="319.5" cy="190" r="1.5" fill="#fff" stroke="none"/>'}
def bun_head(eyes='smile'):
    return ('<path d="M252 191c5-27 26-41 53-40 31 1 56 23 56 49 0 29-28 43-58 41-30-1-56-18-51-50z" fill="url(#bun)"/>'
            + BUN_EYES[eyes] +
            '<path d="M294 203q5-4 11-1-4 8-11 1z" fill="#a55580" stroke="none"/>'
            '<path d="M299 208q-4 6-9 3m9-3q5 6 10 2" fill="none" stroke-width="2"/>'
            '<path d="M262 208l10 2m55-2 10-3" stroke="#ef91be" stroke-width="4"/>')

def place(inner, x, y, s, flip, ax, ay):
    return f'<g transform="translate({x} {y}) scale({-s if flip else s} {s}) translate({-ax} {-ay})">{G}{inner}</g></g>'
def fox(x, y, s=1, flip=False, eyes='smile', shirt='#b66c7e', tail=True, body=True, extra='', over=''):
    """Anchored at the bottom centre of the body. extra is drawn between body and head, over on top."""
    return place((FOX_TAIL if tail else '') + (fox_body(shirt) if body else '') + extra + fox_head(eyes) + over, x, y, s, flip, 194, 272)
def bun(x, y, s=1, flip=False, eyes='smile', dress='#a281ba', ears=0, body=True, extra='', over=''):
    """Anchored at the bottom centre of the body. ears: rotation of the ears in degrees."""
    e = f'<g transform="rotate({ears} 305 172)">{BUN_EARS}</g>' if ears else BUN_EARS
    return place((bun_body(dress) if body else '') + extra + e + bun_head(eyes) + over, x, y, s, flip, 306, 268)

def arm(d, color=CREAM, w=11):
    return (f'<path d="{d}" fill="none" stroke="{O}" stroke-width="{w+6}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')
def spark(points, color='#fff7fb', width=2, size=6):
    return '<path d="' + ''.join(f'M{x} {y-size}v{2*size}m{-size}{-size}h{2*size}' for x, y in points) + f'" stroke="{color}" stroke-width="{width}" stroke-linecap="round" fill="none"/>'
def dots(points, color='#fff', r=1.6):
    return ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>' for x, y in points)
def heart(x, y, s=1, color='#ed83b8', stroke=True):
    return f'<path transform="translate({x} {y}) scale({s})" d="M0 10c-10-8-15-13-9-19 4-4 9-2 12 2 3-4 8-6 12-2 6 6 0 12-10 19z" fill="{color}"' + (f' stroke="{O}" stroke-width="{2/s:.2f}" stroke-linejoin="round"' if stroke else '') + '/>'
def svg(body, extra_defs=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 360"><defs>{DEFS}{extra_defs}</defs>{body}</svg>'
def grad(name, top, bottom, x2=0, y2=1):
    return f'<linearGradient id="{name}" x2="{x2}" y2="{y2}"><stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>'
BG = '<rect width="480" height="360" fill="url(#bg)"/>'
S = f'stroke="{O}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"'

def camera(x, y, s=1, body='#4a3a55'):
    return (f'<g transform="translate({x} {y}) scale({s})" {S}>'
            f'<rect x="-14" y="-31" width="22" height="12" rx="3" fill="{body}"/>'
            f'<rect x="-34" y="-22" width="68" height="44" rx="9" fill="{body}"/>'
            '<rect x="-34" y="-12" width="68" height="9" fill="#e9dcf7" stroke="none" opacity=".35"/>'
            '<circle r="16" fill="#2b2233"/><circle r="9.5" fill="#6d5a8c" stroke="none"/><circle cx="-4" cy="-4" r="3.4" fill="#fff" stroke="none" opacity=".9"/>'
            '<rect x="18" y="-17" width="10" height="6" rx="2" fill="#ffe9a8" stroke-width="2"/></g>')

# ---------------------------------------------------------------- 1 · photography
def scene_photo():
    line = '<path d="M-10 40Q240 86 490 30" fill="none" stroke="#b78aa8" stroke-width="2"/>'
    def polaroid(x, y, rot, inner):
        return (f'<g transform="translate({x} {y}) rotate({rot})"><rect x="-21" y="-2" width="42" height="50" rx="3" fill="#fff" stroke="{O}" stroke-width="2"/>'
                f'<rect x="-16" y="3" width="32" height="30" fill="{inner[0]}"/>{inner[1]}<rect x="-4" y="-7" width="8" height="10" rx="2" fill="#f39ac0" stroke="{O}" stroke-width="1.5"/></g>')
    pols = (polaroid(70, 50, -7, ('#ffd9a8', '<circle cx="0" cy="24" r="9" fill="#ff9d6c"/><rect x="-16" y="24" width="32" height="9" fill="#c9689a"/>')) +
            polaroid(170, 64, 4, ('#39254f', dots([(-8, 10), (6, 8), (10, 20), (-3, 22), (-11, 27)], '#fff', 1.4) + '<circle cx="5" cy="15" r="5" fill="#fff3c4"/><circle cx="7.5" cy="13.5" r="4.5" fill="#39254f"/>')) +
            polaroid(300, 62, -4, ('#cfe8f7', '<path d="M-16 33l10-17 8 10 6-8 8 15z" fill="#8f7fc0"/>')) +
            polaroid(405, 46, 8, ('#ffe1ee', heart(0, 14, .9, '#ed83b8', False))))
    brackets = ('<path d="M268 132v-16h16M412 116h16v16M428 290v16h-16M284 306h-16v-16" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
                '<circle cx="348" cy="211" r="5" fill="none" stroke="#fff" stroke-width="2" opacity=".9"/>')
    flash = '<g transform="translate(206 242)"><path d="M0-17 4-4 17 0 4 4 0 17-4 4-17 0-4-4z" fill="#fff8d8" stroke="#ffd166" stroke-width="2" stroke-linejoin="round"/></g>'
    body = (BG + '<circle cx="348" cy="200" r="120" fill="#fff6fb" opacity=".5"/>' + line + pols +
            '<ellipse cx="240" cy="330" rx="230" ry="26" fill="#e7bcd7" opacity=".6"/>' +
            fox(352, 320, .9, flip=True, eyes='smile', extra='', over=arm('M228 250q20-22 24-48') ) +
            heart(300, 150, 1.1) + brackets +
            bun(128, 322, .95, eyes='open') + camera(160, 268, .92) +
            arm('M100 266q18 22 34 8', '#fff0ff') + arm('M204 266q-8 14-18 6', '#fff0ff') + flash +
            spark([(30, 150), (452, 120), (236, 110)], '#d77fb0'))
    return svg(body, grad('bg', '#fde3ee', '#e9dcf7', 1, 1)), 'Deklanşöre basmadan önce hep ona bakıyor.', 'Fotoğraf makinesiyle tilkinin fotoğrafını çeken tavşan; yukarıda ipe asılmış küçük kareler'

# ---------------------------------------------------------------- 2 · sport
def dumbbell(x, y, rot=0):
    return (f'<g transform="translate({x} {y}) rotate({rot})" {S}><rect x="-17" y="-3.5" width="34" height="7" rx="3" fill="#cfc3e6"/>'
            '<rect x="-25" y="-11" width="10" height="22" rx="4" fill="#ff8fb3"/><rect x="15" y="-11" width="10" height="22" rx="4" fill="#ff8fb3"/></g>')
def scene_sport():
    track = ('<path d="M-20 300Q240 250 500 300V380H-20z" fill="#f4a58c"/>'
             '<path d="M-20 318Q240 268 500 318M-20 340Q240 290 500 340" fill="none" stroke="#fff3ea" stroke-width="3" stroke-dasharray="1 0"/>')
    hills = '<path d="M-20 290Q110 215 250 280T500 262V320H-20z" fill="#bfe3c8"/><path d="M-20 300Q160 250 300 292T500 288V320H-20z" fill="#a5d6b4"/>'
    sun = '<circle cx="396" cy="78" r="34" fill="#fff0b8"/><circle cx="396" cy="78" r="48" fill="#fff0b8" opacity=".35"/>'
    band = '<path d="M254 180q51-22 105-2" fill="none" stroke="#63364e" stroke-width="13" stroke-linecap="round"/><path d="M254 180q51-22 105-2" fill="none" stroke="#ff6fa6" stroke-width="8" stroke-linecap="round"/>'
    card = (f'<g transform="translate(420 168) rotate(8)" {S}><rect x="-34" y="-30" width="68" height="60" rx="9" fill="#fff"/>'
            f'<text x="0" y="13" text-anchor="middle" font-family="Verdana,Arial,sans-serif" font-weight="700" font-size="34" fill="{O}" stroke="none">10</text></g>')
    bottle = (f'<g transform="translate(268 300)" {S}><rect x="-9" y="-30" width="18" height="34" rx="6" fill="#bfe6ff"/><rect x="-5" y="-38" width="10" height="9" rx="2" fill="#63a8d8"/>'
              '<path d="M-9-10h18" stroke="#63a8d8"/></g>')
    drops = '<path d="M190 150q-7 10 0 14 7-4 0-14zM86 196q-6 9 0 12 6-3 0-12z" fill="#9fd8ff" stroke="#63a8d8" stroke-width="1.5"/>'
    shoes = (f'<g {S}><ellipse cx="118" cy="322" rx="19" ry="9" fill="#fff"/><ellipse cx="166" cy="322" rx="19" ry="9" fill="#fff"/>'
             '<path d="M108 319h10M156 319h10" stroke="#ff6fa6"/></g>')
    body = (BG + sun + '<path d="M40 70q20-18 40 0 26-6 30 14H24q0-12 16-14z" fill="#fff" opacity=".8"/><path d="M230 46q16-14 32 0 20-4 24 12h-70q0-10 14-12z" fill="#fff" opacity=".7"/>' +
            hills + track +
            fox(352, 322, .92, flip=True, shirt='#5aa9c9') + arm('M392 270q34-10 30-66') + card + bottle +
            bun(140, 318, .95, dress='#ff8fb3', over=band) + shoes +
            arm('M110 262q-28 2-40-24', '#fff0ff') + arm('M172 262q28 2 40-24', '#fff0ff') +
            dumbbell(66, 232, -20) + dumbbell(216, 232, 20) + drops +
            spark([(250, 150), (30, 130)], '#ffb86b'))
    return svg(body, grad('bg', '#cdeeff', '#ffe9d6')), 'O ter atarken tilki puanı çoktan vermiş: on üzerinden on.', 'Saç bandıyla ağırlık kaldıran tavşan ve ona 10 puan kartı tutan tilki'

# ---------------------------------------------------------------- 3 · painting
def scene_paint():
    wall = BG + '<rect y="286" width="480" height="74" fill="#e8c9a8"/><path d="M0 286h480" stroke="#c9a27e" stroke-width="3"/>'
    window = (f'<g {S}><rect x="318" y="30" width="126" height="112" rx="8" fill="#bfe6ff"/><path d="M381 30v112M318 86h126" /></g>'
              '<circle cx="350" cy="60" r="12" fill="#fff0b8"/><path d="M392 120q12-12 24 0 14-2 16 10h-50q0-8 10-10z" fill="#fff"/>')
    easel = (f'<g {S}><path d="M196 300 232 96M284 300 248 96M240 300V110" fill="none" stroke-width="6" stroke="#9a6b4b"/>'
             '<rect x="176" y="92" width="128" height="148" rx="4" fill="#fffdf8"/><rect x="170" y="238" width="140" height="10" rx="4" fill="#b98560"/></g>')
    portrait = ('<rect x="184" y="100" width="112" height="132" fill="#ffe6f1"/>'
                '<circle cx="240" cy="160" r="42" fill="#fff6c9" opacity=".8"/>'
                + place(fox_head('smile'), 240, 214, .52, False, 187, 236) +
                '<path d="M190 222q14-10 30-2M262 224q14-8 28 2" fill="none" stroke="#ff9ec4" stroke-width="5" stroke-linecap="round"/>')
    beret = (f'<g {S}><path d="M262 158c-8-22 22-36 52-32 26 3 40 18 30 32-22-10-56-10-82 0z" fill="#d6456f"/><path d="M306 126q2-9 8-10" fill="none"/></g>')
    palette = (f'<g transform="translate(56 262) rotate(-12)" {S}><path d="M-30 0c0-20 20-28 38-24 20 4 30 18 24 32-6 12-20 6-26 12-8 8-36 6-36-20z" fill="#e2b98f"/>'
               '<circle cx="-12" cy="-8" r="5" fill="#ff6fa6" stroke="none"/><circle cx="4" cy="-12" r="5" fill="#ffd166" stroke="none"/><circle cx="16" cy="-2" r="5" fill="#6ec6ff" stroke="none"/><circle cx="-14" cy="8" r="5" fill="#9b7fd1" stroke="none"/></g>')
    brush = (f'<g {S}><path d="M150 248 182 212" stroke="#9a6b4b" stroke-width="5"/><path d="M182 212l10-13-3 16z" fill="#ff7b54" stroke-width="2"/></g>')
    stool = f'<g {S}><rect x="340" y="290" width="92" height="12" rx="5" fill="#b98560"/><path d="M352 302l-8 40M420 302l8 40M386 302v38" fill="none" stroke="#9a6b4b" stroke-width="5"/></g>'
    rose = (f'<g {S}><path d="M199 208q24 10 40-6" fill="none" stroke="#5c9a6b" stroke-width="3.4"/><path d="M218 212q4 8 12 6" fill="#7fbf8a" stroke-width="2"/><circle cx="246" cy="198" r="10" fill="#ff5d8f"/><path d="M241 197q5-6 10 0" fill="none" stroke-width="2"/></g>')
    splats = '<circle cx="118" cy="330" r="6" fill="#ff6fa6"/><circle cx="262" cy="338" r="4" fill="#6ec6ff"/><circle cx="300" cy="324" r="5" fill="#ffd166"/><circle cx="24" cy="318" r="4" fill="#9b7fd1"/>'
    body = (wall + window + splats + easel + portrait + stool +
            fox(386, 292, .82, flip=True, eyes='smile', over=rose) +
            bun(104, 326, .95, dress='#7fb7c9', over=beret) +
            arm('M74 270q-10 6-14 0', '#fff0ff') + palette + arm('M136 270q12 2 18-18', '#fff0ff') + brush +
            spark([(150, 60), (40, 120)], '#e8a4c6'))
    return svg(body, grad('bg', '#fff4e6', '#ffe9ef')), 'Tuvalindeki en sevdiği model, en zor yerinde duran model.', 'Bereli tavşan şövalede tilkinin portresini yapıyor; tilki ağzında bir gülle taburede poz veriyor'

# ---------------------------------------------------------------- 4 · stars
def scene_stars():
    import random
    rnd = random.Random(7)
    small = dots([(rnd.randint(5, 475), rnd.randint(5, 215)) for _ in range(70)], '#ffffff', 1.1) + dots([(rnd.randint(5, 475), rnd.randint(5, 200)) for _ in range(26)], '#ffe9f6', 1.9)
    milky = '<ellipse cx="250" cy="96" rx="290" ry="40" transform="rotate(-18 250 96)" fill="url(#mw)"/>'
    pts = [(318, 84), (338, 62), (362, 70), (366, 98), (318, 148), (270, 98), (274, 70), (298, 62)]   # a heart-shaped constellation
    lines = '<path d="M' + ' '.join(f'{x} {y}' for x, y in pts) + 'z" fill="none" stroke="#ffe9f6" stroke-width="1.4" opacity=".75"/>'
    cons = lines + ''.join(f'<path transform="translate({x} {y})" d="M0-6 1.6-1.6 6 0 1.6 1.6 0 6-1.6 1.6-6 0-1.6-1.6z" fill="#fff6c9"/>' for x, y in pts)
    shooting = '<path d="M60 40 150 78" stroke="url(#tail)" stroke-width="4" stroke-linecap="round"/><path transform="translate(152 79)" d="M0-8 2-2 8 0 2 2 0 8-2 2-8 0-2-2z" fill="#fff"/>'
    moon = '<circle cx="424" cy="58" r="24" fill="#fff3c4"/><circle cx="434" cy="51" r="21" fill="#2b1d49"/>'
    hill = '<path d="M-20 300Q240 236 500 300V380H-20z" fill="#241634"/><path d="M-20 318Q240 262 500 318V380H-20z" fill="#1b1028"/>'
    scope = (f'<g {S}><path d="M92 300 110 246M128 300 110 246M110 302V246" fill="none" stroke="#8b7aa8" stroke-width="4"/>'
             '<g transform="translate(110 244) rotate(-38)"><rect x="-22" y="-10" width="70" height="20" rx="6" fill="#cfc3e6"/><rect x="44" y="-13" width="14" height="26" rx="4" fill="#9b8bc0"/><rect x="-32" y="-6" width="12" height="12" rx="3" fill="#9b8bc0"/></g></g>')
    blanket = '<path d="M150 300q95-22 220 0l14 26q-124-18-248 0z" fill="#c9547e" stroke="#63364e" stroke-width="3" stroke-linejoin="round"/><path d="M176 304l-6 16M226 298l-3 18M290 298l3 18M340 304l6 16" stroke="#ffd1e3" stroke-width="3" stroke-linecap="round"/>'
    thermos = f'<g transform="translate(398 296)" {S}><rect x="-9" y="-26" width="18" height="30" rx="5" fill="#6ec6b8"/><rect x="-7" y="-33" width="14" height="8" rx="3" fill="#fff"/></g>'
    body = (BG + milky + small + cons + shooting + moon + hill + scope + blanket + thermos +
            fox(318, 312, .86, flip=True) +
            bun(212, 312, .86, eyes='open') +
            arm('M236 262q30-30 44-84', '#fff0ff', 9) +
            heart(264, 286, .9))
    defs = (grad('bg', '#1c1440', '#5a3a78') +
            '<radialGradient id="mw"><stop stop-color="#b9a4ff" stop-opacity=".42"/><stop offset="1" stop-color="#b9a4ff" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="tail" x1="0" y1="0" x2="1" y2="0"><stop stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>')
    return svg(body, defs), 'Aynı gökyüzü, iki dilek; ikisi de birbirine dair.', 'Gece tepede battaniyenin üstünde oturan tilki ve tavşan; tavşan kalp biçimli bir takımyıldızı gösteriyor, yanlarında teleskop var'

# ---------------------------------------------------------------- 5 · games
def pad(x, y, s=1, color='#f4f0ff', rot=0):
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({s})" {S}><path d="M-30-12h60c12 0 16 30 8 34-8 3-14-10-20-10h-36c-6 0-12 13-20 10-8-4-4-34 8-34z" fill="{color}"/>'
            '<path d="M-22 2h12M-16-4v12" stroke-width="3.5"/><circle cx="14" cy="-1" r="3.4" fill="#ff6fa6" stroke="none"/><circle cx="23" cy="5" r="3.4" fill="#6ec6ff" stroke="none"/></g>')
def pixel_heart(x, y, u=5, color='#ff5d8f'):
    cells = ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...']
    return ''.join(f'<rect x="{x+c*u}" y="{y+r*u}" width="{u}" height="{u}" fill="{color}"/>' for r, row in enumerate(cells) for c, ch in enumerate(row) if ch == '#')
def scene_game():
    room = BG + '<rect y="292" width="480" height="68" fill="#2a1d45"/>'
    glow = '<ellipse cx="240" cy="372" rx="280" ry="150" fill="url(#screen)"/>'
    frame = (f'<g {S}><rect x="150" y="26" width="180" height="78" rx="10" fill="#17102b"/></g>' +
             pixel_heart(170, 46) + pixel_heart(212, 46) + pixel_heart(254, 46, color='#5b4a78') +
             '<text x="304" y="60" text-anchor="middle" font-family="Courier New,monospace" font-weight="700" font-size="15" fill="#ffe66d">x2</text>'
             '<text x="240" y="94" text-anchor="middle" font-family="Courier New,monospace" font-weight="700" font-size="13" fill="#9cf7d1">P1 + P2 = TAKIM</text>')
    couch = (f'<g {S}><rect x="36" y="150" width="408" height="150" rx="34" fill="#7b5aa8"/><rect x="24" y="214" width="56" height="100" rx="22" fill="#8e6dbd"/><rect x="400" y="214" width="56" height="100" rx="22" fill="#8e6dbd"/>'
             '<rect x="72" y="252" width="336" height="60" rx="20" fill="#9a7bc8"/></g>')
    headset = (f'<g {S}><path d="M128 168C118 96 252 92 248 170" fill="none" stroke-width="8" stroke="#3b2d57"/>'
               '<rect x="116" y="158" width="20" height="38" rx="9" fill="#ff8fb3"/><rect x="240" y="160" width="20" height="38" rx="9" fill="#ff8fb3"/>'
               '<path d="M126 196q0 26 34 26" fill="none" stroke-width="3" stroke="#3b2d57"/><circle cx="162" cy="222" r="5" fill="#3b2d57"/></g>')
    bowl = (f'<g transform="translate(240 322)" {S}><path d="M-34-6h68l-8 30h-52z" fill="#ff6f6f"/><path d="M-26-6v28M-10-6v30M8-6v30M24-6v28" stroke="#fff" stroke-width="3"/>'
            '<circle cx="-22" cy="-12" r="9" fill="#fff8e0"/><circle cx="-6" cy="-18" r="10" fill="#fff8e0"/><circle cx="12" cy="-16" r="10" fill="#fff8e0"/><circle cx="26" cy="-10" r="8" fill="#fff8e0"/></g>')
    body = (room + frame + couch +
            fox(160, 300, .9, shirt='#3f7fb5', over=headset) + bun(322, 300, .92, flip=True, eyes='open', dress='#ff8fb3') + glow +
            arm('M130 250q10 22 26 18') + arm('M190 250q-6 20-12 18') + pad(160, 270, .8, '#f4f0ff', -6) +
            arm('M292 250q8 22 20 18', '#fff0ff') + arm('M350 250q-8 22-20 18', '#fff0ff') + pad(322, 270, .8, '#ffe1ee', 6) +
            bowl + spark([(56, 70), (424, 90), (96, 128)], '#9cf7d1', 2, 5) +
            '<text x="398" y="140" text-anchor="middle" font-family="Courier New,monospace" font-weight="700" font-size="17" fill="#ffe66d">+100</text>')
    defs = grad('bg', '#221a44', '#3a2760') + '<radialGradient id="screen"><stop stop-color="#7fe7ff" stop-opacity=".38"/><stop offset="1" stop-color="#7fe7ff" stop-opacity="0"/></radialGradient>'
    return svg(body, defs), 'İki kişilik oyun, tek takım.', 'Kanepede yan yana oyun kolu tutan kulaklıklı tilki ve tavşan; duvardaki ekranda piksel kalpler'

# ---------------------------------------------------------------- 6 · motorcycle
def wheel(x, y, r=38):
    return (f'<g {S}><circle cx="{x}" cy="{y}" r="{r}" fill="#3a2a45"/><circle cx="{x}" cy="{y}" r="{r-11}" fill="#e9dcf7"/><circle cx="{x}" cy="{y}" r="7" fill="#9b8bc0"/>'
            f'<path d="M{x-r+13} {y}h{2*r-26}M{x} {y-r+13}v{2*r-26}" stroke-width="2" opacity=".6"/></g>')
def scene_moto():
    sky = BG + '<circle cx="372" cy="226" r="74" fill="#fff0b8" opacity=".55"/><circle cx="372" cy="226" r="52" fill="#ffe08a"/>'
    clouds = '<path d="M50 84q22-20 44 0 28-6 32 16H32q0-14 18-16z" fill="#fff" opacity=".55"/><path d="M286 54q16-14 32 0 20-4 24 12h-70q0-10 14-12z" fill="#fff" opacity=".45"/>'
    hills = '<path d="M-20 262Q90 196 200 240T500 214V300H-20z" fill="#d98ab0"/><path d="M-20 276Q150 232 280 262T500 252V300H-20z" fill="#b96a9e"/>'
    road = '<path d="M-20 292h520v88H-20z" fill="#4a3558"/><path d="M-10 334h60M90 334h60M190 334h60M290 334h60M390 334h60" stroke="#ffe9a8" stroke-width="5" stroke-linecap="round"/>'
    speed = '<path d="M8 196h54M-4 226h40M14 262h46M30 158h30" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".75"/>'
    dust = '<circle cx="62" cy="318" r="12" fill="#fff" opacity=".5"/><circle cx="40" cy="306" r="8" fill="#fff" opacity=".4"/><circle cx="24" cy="320" r="6" fill="#fff" opacity=".3"/>'
    rear = wheel(128, 292) + wheel(356, 292)
    frame = (f'<g {S}>'
             '<path d="M356 292 322 206" fill="none" stroke="#8b7aa8" stroke-width="8"/>'                       # fork
             '<path d="M128 292 176 250h110l34-34" fill="none" stroke="#5b4a78" stroke-width="9"/>'             # frame
             '<path d="M96 250q34-22 76-8l-10 20q-36-8-60 6z" fill="#e8547a"/>'                                 # rear fender
             '<path d="M150 236q62-14 110 0l-6 22H160z" fill="#3a2a45"/>'                                       # seat
             '<path d="M252 232q40-24 74-4l-12 34h-58z" fill="#e8547a"/>'                                       # tank
             '<path d="M270 240q20-10 38-2" fill="none" stroke="#ffc2d4" stroke-width="4"/>'
             '<rect x="196" y="262" width="78" height="34" rx="10" fill="#8b7aa8"/><path d="M210 272h50M210 284h50" stroke-width="2"/>'  # engine
             '<path d="M150 300h90q14 0 16-10" fill="none" stroke="#cfc3e6" stroke-width="9"/>'                 # exhaust
             '<path d="M300 202h40" fill="none" stroke="#3a2a45" stroke-width="7"/>'                            # handlebar
             '<circle cx="342" cy="222" r="13" fill="#fff3b0"/>'                                                # headlight
             '</g><path d="M354 216l110-14v44l-110-18z" fill="#fff3b0" opacity=".35"/>')
    fox_helmet = (f'<g {S}><path d="M120 176C108 76 262 70 256 178c-40-22-92-24-136-2z" fill="#3b2d57"/><path d="M134 124q52-34 108 0" fill="none" stroke="#ff9d6c" stroke-width="6"/>'
                  '<path d="M124 170q62-30 130 2" fill="none" stroke="#9fd8ff" stroke-width="7" opacity=".9"/></g>')
    bun_helmet = (f'<g {S}><path d="M250 190c-8-58 108-62 112 2-34-18-78-18-112-2z" fill="#fff"/><path d="M262 160q44-26 88 2" fill="none" stroke="#ff8fb3" stroke-width="6"/></g>')
    scarf = '<path d="M150 214q-40-6-62-28-4 18 8 30-22 0-34-10 8 26 42 28 26 2 46-8z" fill="#ff8fb3" stroke="#63364e" stroke-width="3" stroke-linejoin="round"/>'
    # (helmets hide the fox's ears, so the fox is drawn from a head without them)
    fox_rider = place(fox_body('#3b2d57') + fox_head('smile', ears=False) + fox_helmet, 262, 252, .7, False, 194, 272)
    body = (sky + clouds + hills + road + speed + dust + rear + scarf +
            bun(178, 252, .7, dress='#a281ba', ears=-62, over=bun_helmet) + fox_rider + frame +
            arm('M196 226q34 16 62 2', '#fff0ff', 9) + arm('M280 222q20-4 38-18', CREAM, 9) +
            heart(118, 150, 1.0) + heart(84, 122, .7) +
            spark([(430, 60), (226, 60)], '#fff', 2, 5))
    return svg(body, grad('bg', '#ffb4a2', '#ffd6e8')), 'Arkasında o varken yol hiç bitmesin istiyor.', 'Gün batımında motosiklet süren kasklı tilki ve arkasında ona sarılan, kulakları rüzgârda uçuşan tavşan'

# ---------------------------------------------------------------- 7 · exploring
def scene_explore():
    sky = BG + '<circle cx="84" cy="70" r="30" fill="#fff0b8"/><circle cx="84" cy="70" r="44" fill="#fff0b8" opacity=".35"/>'
    clouds = '<path d="M180 60q18-16 36 0 22-4 26 14h-78q0-12 16-14z" fill="#fff" opacity=".8"/><path d="M360 96q14-12 28 0 18-4 22 10h-62q0-8 12-10z" fill="#fff" opacity=".7"/>'
    mountains = ('<path d="M120 250 232 96l112 154z" fill="#a99bd8"/><path d="M232 96l-30 42 16-8 14 14 12-12 18 8z" fill="#fff"/>'
                 '<path d="M270 250 368 130l112 120z" fill="#c2b3ea"/><path d="M368 130l-24 30 14-6 10 10 12-10 14 8z" fill="#fff"/>'
                 '<path d="M-20 250 70 150l100 100z" fill="#c9bdf0"/>')
    balloon = (f'<g transform="translate(300 62)" {S}><path d="M0-30c22 0 30 18 24 34-4 12-16 20-18 28h-12c-2-8-14-16-18-28-6-16 2-34 24-34z" fill="#ff8fb3"/>'
               '<path d="M-8-29c-8 12-8 40 2 61M8-29c8 12 8 40-2 61" fill="none" stroke-width="2"/><rect x="-7" y="38" width="14" height="10" rx="2" fill="#b98560"/><path d="M-6 32v6M6 32v6" stroke-width="1.5"/></g>')
    land = '<path d="M-20 262Q120 222 260 250T500 236V380H-20z" fill="#bfe3c8"/><path d="M-20 300Q200 258 500 296V380H-20z" fill="#9fd3ae"/>'
    path_ = '<path d="M250 356q-40-40 40-58t60-44q-10-18-50-16" fill="none" stroke="#fff6dc" stroke-width="7" stroke-linecap="round" stroke-dasharray="2 15"/>'
    pin = (f'<g transform="translate(238 236)" {S}><path d="M0 0c-16-18-16-34 0-36 16 2 16 18 0 36z" fill="#ff5d8f"/><circle cy="-22" r="5" fill="#fff" stroke="none"/></g>')
    sign = (f'<g {S}><path d="M432 330V176" stroke="#9a6b4b" stroke-width="7" fill="none"/>'
            '<path d="M392 186h62l14 13-14 13h-62z" fill="#ffe1a8"/><path d="M472 226h-62l-14 13 14 13h62z" fill="#ffd1e3"/><path d="M392 266h56l14 13-14 13h-56z" fill="#cfe8f7"/></g>'
            + heart(424, 195, .55, '#ff5d8f', False) +
            '<path transform="translate(438 239)" d="M0-7 2-2 7 0 2 2 0 7-2 2-7 0-2-2z" fill="#9b7fd1"/>'
            f'<text x="424" y="285" text-anchor="middle" font-family="Verdana,Arial,sans-serif" font-weight="700" font-size="15" fill="{O}">?</text>')
    straps = '<path d="M172 214q-8 26-4 52M214 214q8 26 4 52" fill="none" stroke="#4f8f6a" stroke-width="7"/>'
    pack = f'<g {S}><rect x="226" y="208" width="34" height="52" rx="12" fill="#4f8f6a"/><rect x="232" y="228" width="22" height="16" rx="4" fill="#6fb38a"/></g>'
    map_ = (f'<g transform="translate(150 286) rotate(-4)" {S}><path d="M-44-22l28 6 30-6 30 6v40l-30-6-30 6-28-6z" fill="#fff8e6"/><path d="M-16-16v40M14-22v40" stroke-width="1.6" opacity=".6"/>'
            '<path d="M-34 6q14-18 26-4t26-8 20 6" fill="none" stroke="#ff7b54" stroke-width="2.4" stroke-dasharray="4 4"/><path d="M32-8l8 8m0-8-8 8" stroke="#d6456f" stroke-width="2.6"/></g>')
    hat = (f'<g {S}><path d="M246 170q60-34 122 0" fill="none" stroke="#e2b98f" stroke-width="12"/><path d="M270 158c4-22 70-24 76 0-24-8-52-8-76 0z" fill="#f0cfa6"/></g>')
    cam = camera(306, 252, .5, '#4a3a55')
    strap = '<path d="M286 224q20 30 40 0" fill="none" stroke="#3b2d57" stroke-width="2.4"/>'
    body = (sky + clouds + mountains + balloon + land + path_ + pin + sign +
            fox(152, 326, .92, extra=pack + straps) +
            bun(318, 326, .92, flip=True, eyes='open', dress='#f2a65a', over=hat) +
            f'<g transform="translate(318 326) scale(-.92 .92) translate(-306 -268)">{strap}{cam}</g>' +
            map_ + arm('M112 268q-6 14 2 22') + arm('M186 268q8 12 2 22') +
            arm('M352 268q34-8 52-34', '#fff0ff') +
            spark([(30, 200), (206, 190)], '#ffb86b', 2, 5))
    return svg(body, grad('bg', '#bfe9ff', '#fff1dc')), 'Haritada olmayan yerlere, birlikte.', 'Dağ manzarasında elinde harita tutan sırt çantalı tilki ve boynunda fotoğraf makinesiyle ufku gösteren şapkalı tavşan'

def new_scenes():
    return [scene_photo(), scene_stars(), scene_moto(), scene_paint(), scene_game(), scene_sport(), scene_explore()]

if __name__ == '__main__':
    import sys
    for i, (markup, caption, alt) in enumerate(new_scenes()):
        open(f'{sys.argv[1]}/new{i}.svg', 'w', encoding='utf-8').write(markup)
    print('scenes ok')
