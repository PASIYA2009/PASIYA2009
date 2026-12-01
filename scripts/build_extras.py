#!/usr/bin/env python3
"""Builds dist/activity.svg (live GitHub stats dashboard) and dist/snake-ui.svg (snake inside a UI frame).

Runs inside GitHub Actions after the snake action. Standard library only.
Usage:  python3 scripts/build_extras.py [dist_dir] [--mock]
Env:    GITHUB_TOKEN, GH_USER (default PASIYA2009)
"""
import datetime
import html
import json
import math
import os
import random
import re
import sys
import urllib.request

DIST = next((a for a in sys.argv[1:] if not a.startswith('--')), 'dist')
MOCK = '--mock' in sys.argv
USER = os.environ.get('GH_USER', 'PASIYA2009')
TOKEN = os.environ.get('GITHUB_TOKEN', '')

CY, VI, PK, AM, GR, BL = '#22d3ee', '#a78bfa', '#f472b6', '#fbbf24', '#34d399', '#60a5fa'
CARD, STROKE, TXT, MUT = '#0f1730', '#26335a', '#f1f5ff', '#9aa8cc'
FONT = "'Segoe UI','Helvetica Neue',Roboto,'Noto Sans',Arial,sans-serif"
MONO = "'JetBrains Mono','Cascadia Code',Consolas,Menlo,'DejaVu Sans Mono','Courier New',monospace"
LEVELS = ['#141c3a', '#0e4f5a', '#0e7490', '#22d3ee', '#a78bfa']
LANG_COLORS = [CY, VI, PK, AM, GR, BL]


def e(s):
    return html.escape(str(s), quote=False)


# ------------------------------------------------------------------ data
QUERY = """
query($login:String!){ user(login:$login){
  followers{totalCount} following{totalCount}
  repositories(ownerAffiliations:OWNER,isFork:false,first:100){ totalCount nodes{ stargazerCount
    languages(first:6,orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } } }
  contributionsCollection{ totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } }
} }"""


def fetch():
    if MOCK:
        return mock()
    try:
        req = urllib.request.Request(
            'https://api.github.com/graphql',
            data=json.dumps({'query': QUERY, 'variables': {'login': USER}}).encode(),
            headers={'Authorization': 'bearer ' + TOKEN, 'Content-Type': 'application/json', 'User-Agent': 'profile-build'})
        with urllib.request.urlopen(req, timeout=30) as r:
            u = json.load(r)['data']['user']
        repos = u['repositories']['nodes']
        langs = {}
        for rp in repos:
            for ed in rp['languages']['edges']:
                n = ed['node']['name']
                d = langs.setdefault(n, [0, ed['node'].get('color')])
                d[0] += ed['size']
        cc = u['contributionsCollection']
        days = [d for w in cc['contributionCalendar']['weeks'] for d in w['contributionDays']]
        return dict(repos=u['repositories']['totalCount'], stars=sum(x['stargazerCount'] for x in repos),
                    followers=u['followers']['totalCount'], total=cc['contributionCalendar']['totalContributions'],
                    commits=cc['totalCommitContributions'], prs=cc['totalPullRequestContributions'],
                    langs=langs, days=days)
    except Exception as ex:  # keep the workflow alive, render an empty state
        print('GitHub API failed:', ex)
        return None


def mock():
    random.seed(11)
    end = datetime.date(2026, 12, 1)
    days = []
    for k in range(371):
        d = end - datetime.timedelta(days=370 - k)
        c = random.choice([0, 0, 0, 1, 2, 3, 5, 8]) if random.random() > .25 else 0
        if k > 340:
            c = random.choice([2, 3, 5, 7])
        days.append({'date': d.isoformat(), 'contributionCount': c})
    return dict(repos=16, stars=42, followers=107, total=sum(x['contributionCount'] for x in days), commits=640, prs=12,
                langs={'JavaScript': [6552, '#f1e05a'], 'HTML': [2559, '#e34c26'], 'CSS': [885, '#563d7c'], 'Python': [300, '#3572A5']},
                days=days)


def streaks(days):
    counts = [d['contributionCount'] for d in days]
    best = cur = 0
    for c in counts:
        cur = cur + 1 if c > 0 else 0
        best = max(best, cur)
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1
    cs = 0
    while i >= 0 and counts[i] > 0:
        cs += 1
        i -= 1
    return cs, best, (max(counts) if counts else 0)


# ------------------------------------------------------------------ svg helpers
COMMON_CSS = """
.rise{animation:rise .9s cubic-bezier(.2,.8,.2,1) both}
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
.shine{animation:shine 6s ease-in-out infinite}
@keyframes shine{0%{transform:translateX(0)}45%,100%{transform:translateX(1100px)}}
.pulse{animation:pl 2.4s ease-in-out infinite}
@keyframes pl{0%,100%{opacity:.35}50%{opacity:1}}
.cell{opacity:0;animation:cell .5s ease-out forwards}
@keyframes cell{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:scale(1)}}
.today{animation:pl 1.6s ease-in-out infinite}
"""


def wrap_svg(w, h, body, css='', defs='', desc=''):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{e(desc)}">
<title>{e(desc)}</title>
<defs>
<linearGradient id="flow" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="0" spreadMethod="reflect"><stop offset="0" stop-color="{CY}"/><stop offset=".5" stop-color="{VI}"/><stop offset="1" stop-color="{PK}"/><animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="{2*w} 0" dur="10s" repeatCount="indefinite"/></linearGradient>
<linearGradient id="shg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".13"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<filter id="glow" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
{defs}
</defs>
<style>.ui{{font-family:{FONT}}}.m{{font-family:{MONO}}}{COMMON_CSS}{css}</style>
{body}
</svg>'''


_n = [0]


def card(x, y, w, h, acc, inner, i=0, r=20):
    _n[0] += 1
    c = f'k{_n[0]}'
    return f'''<g class="rise" style="animation-delay:{0.12*i:.2f}s">
<clipPath id="{c}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>
<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{CARD}" stroke="{STROKE}" stroke-width="1.5"/>
<g clip-path="url(#{c})">
<circle cx="{x+w-30}" cy="{y+20}" r="90" fill="{acc}" opacity=".09"/>
<rect x="{x}" y="{y}" width="{w}" height="4" fill="{acc}"><animate attributeName="opacity" values=".5;1;.5" dur="3s" begin="{0.3*i:.1f}s" repeatCount="indefinite"/></rect>
<rect class="shine" x="{x-170}" y="{y}" width="110" height="{h}" fill="url(#shg)" style="animation-delay:{0.9*i:.1f}s"/>
{inner}
</g></g>'''


def fmt(n):
    return f'{n:,}' if isinstance(n, int) else str(n)


# ------------------------------------------------------------------ activity dashboard
def activity(d):
    W = 900
    body = ''
    empty = d is None
    stats = [('REPOSITORIES', d['repos'] if not empty else '—', 'public repos', CY, '</>'),
             ('STARS EARNED', d['stars'] if not empty else '—', 'across all repos', AM, '★'),
             ('FOLLOWERS', d['followers'] if not empty else '—', 'people following', PK, '♥'),
             ('CONTRIBUTIONS', d['total'] if not empty else '—', 'in the last year', VI, '↑')]
    tw, gap = 207, 24
    for i, (lab, val, sub, c, g) in enumerate(stats):
        x = i * (tw + gap)
        inner = f'''<text class="ui" x="{x+tw-16}" y="104" text-anchor="end" font-size="70" font-weight="800" fill="{c}" opacity=".08">{e(g)}</text>
<circle cx="{x+26}" cy="34" r="5" fill="{c}" class="pulse"/>
<text class="m" x="{x+40}" y="39" font-size="12.5" letter-spacing="3" fill="{c}">{lab}</text>
<text class="ui" x="{x+22}" y="80" font-size="40" font-weight="800" fill="{TXT}">{e(fmt(val))}</text>
<text class="ui" x="{x+22}" y="102" font-size="15" fill="{MUT}">{sub}</text>'''
        body += card(x, 0, tw, 118, c, inner, i)

    # languages panel
    y0 = 138
    langs = []
    if not empty and d['langs']:
        tot = sum(v[0] for v in d['langs'].values()) or 1
        items = sorted(d['langs'].items(), key=lambda kv: -kv[1][0])[:5]
        for k, (n, (sz, col)) in enumerate(items):
            langs.append((n, sz / tot * 100, col if (col and re.match(r'^#[0-9a-fA-F]{6}$', col)) else LANG_COLORS[k % 6]))
    inner = f'<text class="m" x="26" y="{y0+38}" font-size="13" letter-spacing="3.5" fill="{CY}">TOP LANGUAGES</text>'
    bx, bw = 26, 380
    inner += f'<rect x="{bx}" y="{y0+58}" width="{bw}" height="16" rx="8" fill="#18224a"/>'
    clip_w = bw
    inner += f'<clipPath id="lbar"><rect x="{bx}" y="{y0+58}" width="0" height="16" rx="8"><animate attributeName="width" values="0;{clip_w};{clip_w}" keyTimes="0;.25;1" dur="9s" repeatCount="indefinite"/></rect></clipPath><g clip-path="url(#lbar)">'
    xx = bx
    for n, p, c in langs:
        wseg = bw * p / 100
        inner += f'<rect x="{xx:.1f}" y="{y0+58}" width="{wseg:.1f}" height="16" fill="{c}"/>'
        xx += wseg
    inner += '</g>'
    if not langs:
        inner += f'<text class="ui" x="26" y="{y0+120}" font-size="17" fill="{MUT}">Language data will appear after the next update.</text>'
    for k, (n, p, c) in enumerate(langs):
        yy = y0 + 112 + k * 25
        inner += f'<circle cx="{34}" cy="{yy-5}" r="6" fill="{c}"/><text class="ui" x="52" y="{yy}" font-size="18" font-weight="600" fill="{TXT}">{e(n)}</text><text class="m" x="{bx+bw}" y="{yy}" text-anchor="end" font-size="16" fill="{MUT}">{p:.1f}%</text>'
    body += card(0, y0, 432, 232, VI, inner, 4)

    # streak panel
    cs, best, bestday = streaks(d['days']) if not empty else (0, 0, 0)
    X = 468
    r = 58
    cx, cy = X + 100, y0 + 124
    frac = min(1.0, cs / best) if best else 0
    circ = 2 * math.pi * r
    inner = f'<text class="m" x="{X+26}" y="{y0+38}" font-size="13" letter-spacing="3.5" fill="{PK}">STREAK</text>'
    inner += f'''<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#18224a" stroke-width="12"/>
<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#flow)" stroke-width="12" stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ:.1f}" transform="rotate(-90 {cx} {cy})" filter="url(#glow)"><animate attributeName="stroke-dashoffset" values="{circ:.1f};{circ*(1-frac):.1f};{circ*(1-frac):.1f}" keyTimes="0;.3;1" dur="9s" repeatCount="indefinite"/></circle>
<text class="ui" x="{cx}" y="{cy+8}" text-anchor="middle" font-size="40" font-weight="800" fill="{TXT}">{cs if not empty else '—'}</text>
<text class="m" x="{cx}" y="{cy+30}" text-anchor="middle" font-size="11" letter-spacing="2" fill="{MUT}">DAYS NOW</text>'''
    rows = [('LONGEST STREAK', f'{best} days' if not empty else '—', CY), ('TOTAL COMMITS', fmt(d['commits']) if not empty else '—', AM),
            ('PULL REQUESTS', fmt(d['prs']) if not empty else '—', GR), ('BEST DAY', f'{bestday}' if not empty else '—', PK)]
    for k, (lab, val, c) in enumerate(rows):
        yy = y0 + 72 + k * 44
        inner += f'<rect x="{X+190}" y="{yy-18}" width="3" height="28" rx="1.5" fill="{c}"/><text class="m" x="{X+204}" y="{yy-8}" font-size="11.5" letter-spacing="2.5" fill="{MUT}">{lab}</text><text class="ui" x="{X+204}" y="{yy+15}" font-size="22" font-weight="800" fill="{TXT}">{e(val)}</text>'
    body += card(X, y0, 432, 232, PK, inner, 5)

    # heatmap
    y1 = y0 + 232 + 20
    hh = 238
    inner = f'<text class="m" x="26" y="{y1+38}" font-size="13" letter-spacing="3.5" fill="{CY}">CONTRIBUTION MAP</text>'
    cells = ''
    if not empty and d['days']:
        days = d['days'][-371:]
        first = datetime.date.fromisoformat(days[0]['date'])
        mx = max(x['contributionCount'] for x in days) or 1
        gx0, gy0, pitch = 62, y1 + 84, 15
        months = {}
        for x in days:
            dt = datetime.date.fromisoformat(x['date'])
            row = (dt.weekday() + 1) % 7
            col = ((dt - first).days + (first.weekday() + 1) % 7) // 7
            c = x['contributionCount']
            lv = 0 if c == 0 else min(4, max(1, math.ceil(c / mx * 4)))
            cells += f'<rect class="cell" x="{gx0+col*pitch}" y="{gy0+row*pitch}" width="12" height="12" rx="3" fill="{LEVELS[lv]}" style="animation-delay:{col*0.025:.2f}s"/>'
            if dt.day <= 7 and row == 0 or (dt == first):
                months.setdefault(dt.month, (col, dt.strftime('%b')))
        last = days[-1]
        lcol = ((datetime.date.fromisoformat(last['date']) - first).days + (first.weekday() + 1) % 7) // 7
        lrow = (datetime.date.fromisoformat(last['date']).weekday() + 1) % 7
        cells += f'<rect class="today" x="{gx0+lcol*pitch-2}" y="{gy0+lrow*pitch-2}" width="16" height="16" rx="4" fill="none" stroke="{PK}" stroke-width="2"/>'
        prev = -99
        for m, (col, name) in sorted(months.items(), key=lambda kv: kv[1][0]):
            if col - prev >= 3:
                cells += f'<text class="m" x="{gx0+col*pitch}" y="{gy0-10}" font-size="12" fill="{MUT}">{name}</text>'
                prev = col
        for row, nm in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')):
            cells += f'<text class="m" x="26" y="{gy0+row*pitch+10}" font-size="11" fill="{MUT}">{nm}</text>'
    else:
        cells = f'<text class="ui" x="26" y="{y1+120}" font-size="17" fill="{MUT}">Contribution data will appear after the next update.</text>'
    inner += cells
    lx = 900 - 26 - 5 * 17 - 70
    inner += f'<text class="m" x="{lx}" y="{y1+hh-18}" text-anchor="end" font-size="12" fill="{MUT}">LESS</text>'
    for k, c in enumerate(LEVELS):
        inner += f'<rect x="{lx+8+k*17}" y="{y1+hh-29}" width="12" height="12" rx="3" fill="{c}"/>'
    inner += f'<text class="m" x="{lx+8+5*17+6}" y="{y1+hh-18}" font-size="12" fill="{MUT}">MORE</text>'
    upd = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    inner += f'<text class="m" x="26" y="{y1+hh-18}" font-size="12" letter-spacing="1" fill="{MUT}">@{USER}  ·  UPDATED {upd} UTC</text>'
    body += card(0, y1, 900, hh, CY, inner, 6)
    return wrap_svg(W, y1 + hh, body, desc=f'GitHub activity dashboard for {USER}')


# ------------------------------------------------------------------ snake frame
def wrap_snake(src, dst):
    try:
        s = open(src, encoding='utf8').read()
        m = re.search(r'<svg\b([^>]*)>(.*)</svg>\s*$', s, re.S)
        attrs, inner = m.group(1), m.group(2)
        vb = re.search(r'viewBox="([^"]+)"', attrs).group(1)
        vx, vy, vw, vh = [float(v) for v in vb.split()]
    except Exception as ex:
        print('snake wrap skipped:', ex)
        if os.path.exists(src):
            open(dst, 'w', encoding='utf8').write(open(src, encoding='utf8').read())
        return
    W = 900
    sw = 852
    sh = sw * vh / vw
    top = 84
    H = round(top + sh + 26)
    leg = ''.join(f'<rect x="{708+k*17}" y="30" width="12" height="12" rx="3" fill="{c}"/>' for k, c in enumerate(LEVELS))
    css = '.sn-dash{animation:sndash 3.5s linear infinite}@keyframes sndash{to{stroke-dashoffset:-120}}'
    out = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub contribution snake">
<defs>
<linearGradient id="snbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1330"/><stop offset="1" stop-color="#150f30"/></linearGradient>
<linearGradient id="snb" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CY}"/><stop offset=".5" stop-color="{VI}"/><stop offset="1" stop-color="{PK}"/></linearGradient>
<clipPath id="snc"><rect width="{W}" height="{H}" rx="26"/></clipPath>
</defs>
<style>.snm{{font-family:{MONO}}}.snu{{font-family:{FONT}}}{css}</style>
<rect width="{W}" height="{H}" rx="26" fill="url(#snbg)"/>
<g clip-path="url(#snc)"><circle cx="800" cy="20" r="150" fill="{VI}" opacity=".10"/><circle cx="60" cy="{H}" r="120" fill="{CY}" opacity=".08"/></g>
<rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" rx="25" fill="none" stroke="{VI}" stroke-opacity=".35" stroke-width="1.5"/>
<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="25" fill="none" stroke="url(#snb)" stroke-width="3" stroke-dasharray="16 14" class="sn-dash"/>
<rect x="26" y="22" width="6" height="34" rx="3" fill="{CY}"/>
<text class="snm" x="46" y="34" font-size="13" letter-spacing="4" fill="{CY}">LIVE  /  CONTRIBUTIONS</text>
<text class="snu" x="46" y="58" font-size="26" font-weight="800" fill="{TXT}">THE CODE SNAKE</text>
<text class="snm" x="696" y="41" text-anchor="end" font-size="12" fill="{MUT}">LESS</text>{leg}
<text class="snm" x="{708+5*17+6}" y="41" font-size="12" fill="{MUT}">MORE</text>
<rect x="24" y="{top-6}" width="{W-48}" height="{round(sh+12)}" rx="16" fill="#0a1024" stroke="{STROKE}"/>
<svg x="24" y="{top}" width="{sw}" height="{sh:.1f}" viewBox="{vx} {vy} {vw} {vh}">{inner}</svg>
</svg>'''
    open(dst, 'w', encoding='utf8').write(out)


if __name__ == '__main__':
    os.makedirs(DIST, exist_ok=True)
    data = fetch()
    open(os.path.join(DIST, 'activity.svg'), 'w', encoding='utf8').write(activity(data))
    wrap_snake(os.path.join(DIST, 'github-contribution-grid-snake-dark.svg'), os.path.join(DIST, 'snake-ui.svg'))
    print('built extras in', DIST, 'mock' if MOCK else ('live' if data else 'empty-state'))
