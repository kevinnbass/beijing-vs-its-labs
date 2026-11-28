"""Build the Chinese-language version of the figure "Beijing vs. its labs" (China chip-policy project, output idea 20).

Round 4: adapted from the core's builder as rebuilt on Nov 23, 2026 (scripts/cn_figure_build.py; an
unchanged copy is in english_originals/). Everything it writes is in this folder; the core's files are only read.

Run: python3 -I make_inputs.py                                           first: writes figure_data.txt and template.html
     python3 -I cn_figure_build.py                                       checks every quotation, writes the page
     python3 -I cn_figure_build.py --png     the same, then exports PNG images of it
Reads figure_data.txt and template.html (this folder) and, like the core's builder, the project's tables
(research/cn_chip_policy_20261120/tables/: house_licence_table.tsv, provinces_31.tsv, chip_evaluations.tsv,
state_media_items.tsv, state_media_baseline_2024_2025h1.tsv, spokespeople_answers_census.tsv,
local_vouchers_other_provisions.tsv). Nothing is written unless:
  1. every "Q" and "!" line is found in its saved copy (research/primary/<id>), as in the core's builder;
  2. every pair of quote marks in a T or C line, and in the finished page, holds words that are part of a checked
     Q or ! line (so quote marks hold only a source's exact words, never my Chinese rendering of English);
  3. every record whose Q is English has a Z line (my Chinese rendering) and no record whose Q is Chinese has one;
  4. scripts/cn_has.py passes on quotes.tsv (written here from the Q and ! lines);
  5. the panels name the same saved ids, in the same order, and the same voucher rates as the core's builder.
Writes: beijing_vs_labs_zh.html, figure_events_zh.tsv, quotes.tsv and, with --png, beijing_vs_labs_zh_*.png.
The page is a build product: a rebuild replaces it. Numbers on the page come from the data file, the tables and this
script only. Before the page is called done: scripts/render_and_look.py (look at every screenshot).
Round 8 (core edit 7, Nov 25, 2026), as the core's builder now does: records are numbered by date, Beijing's rows first,
then the companies'; a block with an "N" line keeps the number given there (record 62, added after the English figure was
made public, so that no record changed its number). The template body types that number in its records note; the build
stops if the note does not name each fixed number.
"""
import ast, html, json, re, subprocess, sys
from collections import Counter
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

F = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[5]            # .
assert (ROOT / 'scripts' / 'cn_srclib.py').exists(), ROOT
sys.path.insert(0, str(ROOT / 'scripts'))
import cn_srclib as L   # noqa: E402

TB = ROOT / 'research/cn_chip_policy_20261120/tables'
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sept', 'Oct', 'Nov', 'Dec']
LANES = {'BH': ('北京', '限制英伟达', 'away'), 'BL': ('北京', '对英伟达较为开放', 'toward'),
         'CN': ('企业', '争取英伟达芯片', 'toward'), 'CH': ('企业', '转向国产芯片', 'away')}
ORDER = ['BH', 'BL', 'CN', 'CH']
OUT = 'beijing_vs_labs_zh'
esc = html.escape
CJK = re.compile(r'[一-鿿]')


def smart(s):
    return re.sub(r'"([^"]*)"', '“\\1”', s).replace("'", '’')


def fmt(d): return f'{d.year}年{d.month}月{d.day}日'


def url(sid):
    u = L.url_of(sid)
    assert u, f'no address to link for {sid}'
    return esc(u, quote=True)


def table(name):
    """Rows of a tab-separated table in the project's tables folder, as dicts (lines starting # are comments)."""
    lines = [l for l in (TB / name).read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#')]
    head = lines[0].split('\t')
    return [dict(zip(head, l.split('\t'))) for l in lines[1:]]


def load():
    evs, checks, cur = [], [], None
    for n, ln in enumerate((F / 'figure_data.txt').read_text(encoding='utf-8').splitlines(), 1):
        if not ln.strip() or ln.startswith('#'): continue
        if ln.startswith('@ '):
            _, lane, kind, d, dl, sid = ln.split()
            assert lane in LANES and kind in ('doc', 'rec', 'press'), (n, ln)
            cur = dict(lane=lane, kind=kind, date=date.fromisoformat(d), dl=None if dl == '-' else dl.replace('_', ' '), sid=sid, T='', S='', Q='', E='', U='', C='', Z='', rawT='', rawC='', N='', A='')
            evs.append(cur)
        elif ln.startswith('! '):
            sid, q = ln[2:].split(' | ', 1); checks.append((sid.strip(), q.strip()))
        elif ln[:2] in ('T ', 'S ', 'Q ', 'E ', 'U ', 'C ', 'Z ', 'N ', 'A '):
            if ln[0] in 'TC': cur['raw' + ln[0]] = ln[2:].strip()
            cur[ln[0]] = smart(ln[2:].strip()) if ln[0] in 'TSC' else ln[2:].strip()
        else: sys.exit(f'line {n} not understood: {ln[:60]}')
    return evs, checks


def within(seg, verified):
    """True when the quoted words are part of a checked quotation (spacing, case and quote style ignored)."""
    s = L.squash(seg)
    return bool(s) and any(s in v for v in verified)


def verify(evs, checks):
    bad = []
    for e in evs:
        if not (e['T'] and e['S'] and e['Q']): bad.append(f"incomplete block {e['sid']}")
        elif not L.has(e['Q'], e['sid']): bad.append(f"NOT FOUND in {e['sid']}: {e['Q'][:70]}")
        if CJK.search(e['Q']) and e['Z']: bad.append(f"Z line on a Chinese source {e['sid']}")
        if not CJK.search(e['Q']) and not e['Z']: bad.append(f"no Z line (Chinese rendering) for the English source {e['sid']}")
        if '"' in e['Z'] or '“' in e['Z']: bad.append(f"quote marks inside a Z line {e['sid']}")
        if '"' in e['S'] or '“' in e['S']: bad.append(f"quote marks inside an S line {e['sid']}")
    for sid, q in checks:
        if not L.has(q, sid): bad.append(f'NOT FOUND in {sid}: {q[:70]}')
    assert not L.has('this sentence was never written by anyone at all', evs[0]['sid']), 'the control quotation was found: the check cannot fail'
    # quote marks in a T or C line hold only words that are part of a checked quotation of the same saved id
    for e in evs:
        ids = {e['sid']}
        if e['A']:
            ids.add(e['A'].split(' | ', 1)[0])
        own = [L.squash(x['Q']) for x in evs if x['sid'] in ids] + [L.squash(q) for sid, q in checks if sid in ids]
        for raw in (e['rawT'], e['rawC']):
            assert raw.count('"') % 2 == 0, f"odd number of quote marks: {raw}"
            for seg in re.findall(r'"([^"]*)"', raw):
                if not within(seg, own): bad.append(f"quoted words not part of a checked quotation of {e['sid']}: {seg}")
    assert not within('这句话谁也没有写过', [L.squash(e['Q']) for e in evs]), 'the control for quoted words passed: the check cannot fail'
    return bad


def page_quotes_ok(page, evs, checks):
    """Every pair of curly quote marks in the page's visible text must hold words that are part of a checked quotation."""
    verified = [L.squash(e['Q']) for e in evs] + [L.squash(q) for _, q in checks]
    text = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', page)
    text = re.sub(r'(?s)<!--.*?-->', ' ', text)
    text = html.unescape(re.sub(r'(?s)<[^>]+>', ' ', text))
    assert text.count('“') == text.count('”'), 'unbalanced curly quote marks in the page text'
    segs = re.findall(r'“([^“”]*)”', text)
    return segs, [s for s in segs if not within(s, verified)]


def mirror_check():
    """The panels here must name the same saved ids, in the same order, as the core's builder, and the same voucher
    rows (rates and ids); the nine revenue figures must be the core's. Read from the two source files."""
    ID = re.compile(r"""['"]((?:cn|man|ms)-[a-z0-9-]+)['"]""")

    def funcs(p):
        src = p.read_text(encoding='utf-8'); tree = ast.parse(src)
        return {n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, ast.FunctionDef)}
    en, zh = funcs(F / 'english_originals' / 'cn_figure_build.py'), funcs(Path(__file__))
    for fn in ('bars', 'revenue', 'provinces', 'paper', 'vouchers', 'bodies', 'hfac', 'evaluations', 'state_media'):
        a, b = ID.findall(en[fn]), ID.findall(zh[fn])
        assert a == b, f'{fn}(): the saved ids are not the core\'s, in its order:\n core {a}\n here {b}'
    # voucher round 3 (Nov 25, 2026): neither builder types a rate or a count any more (both take the counted rows and their rates from
    # scripts/cn_voucher_classes.py); what is compared is each row's label in the tables, its month and the saved copy it links
    row_en = re.compile(r"'([AB]\d+)': \('[^']*', '(\w+) (\d{4})', '((?:cn|man|ms)-[a-z0-9-]+)'")
    row_zh = re.compile(r"'([AB]\d+)': \('[^']*', \((\d{4}), (\d+)\), '((?:cn|man|ms)-[a-z0-9-]+)'")
    mon = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sept', 'Oct', 'Nov', 'Dec']
    a = [(k, int(y), mon.index(m) + 1, i) for k, m, y, i in row_en.findall(en['vouchers'])]; b = [(k, int(y), int(m), i) for k, y, m, i in row_zh.findall(zh['vouchers'])]
    took = "rows[k] = (place, when, C[k]['h'], C[k]['o'], sid, note)"
    assert a == b and len(b) >= 21 and took in en['vouchers'] and took in zh['vouchers'], 'the voucher rows are not the core\'s'      # 21 rows at core edit 8; 38 since voucher round 3
    num = re.compile(r"\('(\d{4}-\d\d-\d\d)', ([\d \-]+),")
    assert num.findall(en['revenue']) == num.findall(zh['revenue']) and len(num.findall(zh['revenue'])) == 9, 'the revenue figures are not the core\'s'
    for fn in ('hfac', 'evaluations', 'state_media'):          # the counting code itself: the same asserts
        a, b = re.findall(r'assert [^\n]+', en[fn]), re.findall(r'assert [^\n]+', zh[fn])
        assert [x.split(', ')[0] for x in a] == [x.split(', ')[0] for x in b], f'{fn}(): the asserts differ from the core\'s'


def number(evs):
    """Number the records by date, Beijing's rows first and then the companies', except a record with an "N" line, which
    keeps the number given there (core edit 7, Nov 25, 2026: a record added after the figure was made public takes the
    next free number, so no earlier record changes its number). Returns each side's records by date, fixed ones included,
    for the lists under the chart. Copied from the core's builder of edit 7 (english_originals/cn_figure_build.py)."""
    free = [e for e in evs if not e['N']]
    b = sorted([e for e in free if e['lane'][0] == 'B'], key=lambda e: e['date'])
    c = sorted([e for e in free if e['lane'][0] == 'C'], key=lambda e: e['date'])
    for i, e in enumerate(b + c, 1): e['n'] = i
    for e in evs:
        if e['N']: e['n'] = int(e['N'])
    assert sorted(e['n'] for e in evs) == list(range(1, len(evs) + 1)), 'the record numbers do not run from 1 to the number of records'
    assert all(e['n'] > len(free) for e in evs if e['N']), 'a fixed number falls among the numbers given by date'
    for e in evs:
        e['when'] = e['dl'] or fmt(e['date']); e['url'] = e['U'] or L.url_of(e['sid'])
        e['also_url'], e['also_source'] = '', ''
        if e['A']:
            sid, label = e['A'].split(' | ', 1)
            e['also_url'], e['also_source'] = L.url_of(sid), smart(label)
            assert e['also_url'] and e['also_url'] != e['url'] and e['also_source'], (e['n'], e['A'])
        e['dir'] = LANES[e['lane']][2]; e['solid'] = e['kind'] != 'press'
    b = sorted([e for e in evs if e['lane'][0] == 'B'], key=lambda e: e['date'])
    c = sorted([e for e in evs if e['lane'][0] == 'C'], key=lambda e: e['date'])
    return b, c


# ---------- the dated strip (SVG) ----------
W, GL, GR = 1400, 216, 26
A, BK, C = date(2023, 1, 1), date(2025, 1, 1), date(2026, 12, 1)
FRAC, R, PITCH = 0.15, 10, 23


def X(d):
    x0, x1 = GL, W - GR
    if d < BK: return x0 + (d - A).days / (BK - A).days * FRAC * (x1 - x0)
    return x0 + FRAC * (x1 - x0) + (d - BK).days / (C - BK).days * (1 - FRAC) * (x1 - x0)


def strip(evs):
    top, y, out, lanes = 50, 50, [], {}
    for k in ORDER:
        placed = []
        for e in sorted([e for e in evs if e['lane'] == k], key=lambda e: e['date']):
            x, lv = X(e['date']), 0
            while any(l == lv and abs(x - px) < PITCH + 1 for px, l in placed): lv += 1   # PITCH + 1: rings 22.5 px wide never touch
            placed.append((x, lv)); e['x'], e['lv'] = x, lv
        h = (max(l for _, l in placed) + 1) * PITCH + 16
        lanes[k] = (y, h); y += h + (16 if k == 'BL' else 0)
    bottom = y
    H = bottom + 40
    xb = X(BK)
    out.append(f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="strip-t strip-d"><title id="strip-t">按日期排列的记录，2023年至2026年11月</title>'
               f'<desc id="strip-d">每个带编号的圆点是一条有日期的记录，逐条列在图的下方。共四行：'
               f'{esc("、".join("".join(LANES[k][:2]) for k in ORDER))}。</desc>')
    out.append(f'<rect class="era" x="{GL}" y="{top}" width="{xb - GL:.1f}" height="{bottom - top}"/>')
    ticks = [(date(2023, 1, 1), '2023年'), (date(2024, 1, 1), '2024年')] + [(date(y_, m, 1), (f'{y_}年{m}月' if m == 1 else f'{m}月')) for y_ in (2025, 2026) for m in (1, 4, 7, 10)]
    for d, lab in ticks:
        x = X(d); strong = d.month == 1
        out.append(f'<line class="grid{" yr" if strong else ""}" x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{bottom + 6}"/><text class="tick{" yr" if strong else ""}" x="{x + 4:.1f}" y="{bottom + 22}">{lab}</text>')
    out.append(f'<text class="eranote" x="{GL + 6}" y="{bottom + 37}">2023年和2024年画得较窄</text>')
    # The third flag: Nvidia, Nov 17, 2026: "we are no longer shipping licensed Hopper Data Center products to China";
    # Reuters: "The Hopper family includes the H200" (both "!" lines). Why it stopped is not said here.
    for d, lab, anchor in ((date(2025, 7, 15), '2025年7月 · 美国重新批准H20对华销售', 'end'), (date(2025, 12, 8), '2025年12月8日 · 美国表示将允许H200', 'start'), (date(2026, 11, 17), '2026年11月17日 · 英伟达称H200停发', 'end')):
        x = X(d); dx = -7 if anchor == 'end' else 7
        out.append(f'<line class="flag" x1="{x:.1f}" y1="14" x2="{x:.1f}" y2="{bottom}"/><text class="flagt" x="{x + dx:.1f}" y="26" text-anchor="{anchor}">{esc(lab)}</text>')
    for k in ORDER:
        y0, h = lanes[k]; who, what, dr = LANES[k]
        out.append(f'<line class="lane" x1="0" y1="{y0 + h}" x2="{W}" y2="{y0 + h}"/>')
        cy = y0 + h / 2
        out.append(f'<text class="who" x="10" y="{cy - 4:.1f}">{who}</text><circle class="sw {dr}" cx="16" cy="{cy + 11:.1f}" r="5"/><text class="what" x="28" y="{cy + 15:.1f}">{what}</text>')
    y0, h = lanes['BL']
    out.append(f'<line class="band" x1="0" y1="{y0 + h + 8}" x2="{W}" y2="{y0 + h + 8}"/>')
    for e in sorted(evs, key=lambda e: e['n']):
        y0, h = lanes[e['lane']]
        cy = y0 + h - 8 - R - e['lv'] * PITCH
        out.append(f'<a href="#e{e["n"]}" class="pin {e["dir"]} {"solid" if e["solid"] else "hollow"}" data-n="{e["n"]}" data-tip="1" aria-label="{e["n"]}. {esc(e["when"])}：{esc(e["T"], quote=True)}">'
                   f'<circle cx="{e["x"]:.1f}" cy="{cy:.1f}" r="{R}"/><text x="{e["x"]:.1f}" y="{cy + 4:.1f}">{e["n"]}</text></a>')
        if e['C']:                                         # a short label beside the mark: "start|end dx dy words"
            anchor, dx, dy, words = e['C'].split(' ', 3)
            out.append(f'<text class="call" x="{e["x"] + float(dx):.1f}" y="{cy + float(dy):.1f}" text-anchor="{anchor}">{e["n"]} · {esc(words)}</text>')
    out.append('</svg>')
    return '\n'.join(out)


# ---------- panels ----------
def pin(e, tip=True):
    return f'<a href="#e{e["n"]}" class="p {e["dir"]} {"solid" if e["solid"] else "hollow"}" data-n="{e["n"]}"{" data-tip=1" if tip else ""} aria-label="第{e["n"]}条记录">{e["n"]}</a>'


def by(evs, sid, lane=None):
    m = [e for e in evs if e['sid'] == sid and (lane is None or e['lane'] == lane)]
    assert len(m) == 1, (sid, lane, len(m)); return m[0]


def hfac():
    """The House committee's table (by its summary, a BIS summary; status as of May 11, 2026): sums by exporter, status and
    location, made here from tables/house_licence_table.tsv (54 rows, read twice from the page images and checked
    against the text layer by agent L04). The totals must equal the summary's own figures, which "!" lines check in the
    saved summary. The table does not say which chip each row is (the summary: Nvidia's H200 and AMD's MI325X); the
    bars say "Nvidia as exporter". RWA is "Returned without action" on the export bureau's own pages ("!" line)."""
    rows = [dict(exp=r['exporter'], con=r['consignee'], chips=int(r['chip_count'].replace(',', '')), status=r['status'],
                 loc=r['location'], submitted=r['date_submitted'])
            for r in table('house_licence_table.tsv')]

    def s(**k):
        sel = [r for r in rows if all(r[a] == b for a, b in k.items())]
        return sum(r['chips'] for r in sel), len(sel)
    t = dict(all=s(), appr=s(status='Approved, not shipped'), appr_nv=s(status='Approved, not shipped', exp='Nvidia'),
             appr_amd=s(status='Approved, not shipped', exp='AMD'), rwa=s(status='RWA'), rwa_nv=s(status='RWA', exp='Nvidia'),
             rwa_amd=s(status='RWA', exp='AMD'))
    abroad = [r for r in rows if r['loc'] != 'China']
    t['abroad'] = (sum(r['chips'] for r in abroad), len(abroad))
    t['abroad_places'] = sorted({r['loc'] for r in abroad})
    assert t['all'] == (3_444_160, 54) and t['appr'] == (879_868, 21), t          # the summary's own figures ("!" lines)
    assert t['appr_nv'][0] + t['appr_amd'][0] == t['appr'][0] and t['rwa_nv'][0] + t['rwa_amd'][0] == t['rwa'][0], t
    assert t['rwa'] == (1_888_950, 9) and t['rwa_nv'] == (1_738_950, 7) and t['rwa_amd'] == (150_000, 2), t
    assert t['abroad'] == (1_118_500, 5) and all(r['status'] == 'RWA' and r['exp'] == 'Nvidia' for r in abroad), t
    assert all(re.search(r'bytedance|byteplus|tiktok|alibaba', r['con'], re.I) for r in abroad), [r['con'] for r in abroad]
    assert 2 * t['rwa'][0] > t['all'][0], 'the applications returned without action do not cover more than half of the chips listed'
    tencent = [r for r in rows if r['submitted'] == '12/19/2025' and 'tencent' in r['con'].lower()]
    assert [(r['exp'], r['status'], r['chips']) for r in tencent] == [('Nvidia', 'Approved, not shipped', 75_000)], tencent
    t['tencent_chips'] = tencent[0]['chips']
    return t


def bars(evs):
    h = hfac()
    f = lambda v: f'{v:,}'
    zh = {'Indonesia': '印度尼西亚', 'Malaysia': '马来西亚', 'Thailand': '泰国'}
    places = '、'.join(zh[p] for p in h['abroad_places'][:-1]) + '和' + zh[h['abroad_places'][-1]]
    # Round 14 of this folder (Nov 26, 2026), as the core's builder: a bar whose count rests on unnamed people carries the report
    # in its own label (据报道，...); the two sums of Washington's table stay.
    rows = [  # label, value text, chips (for the width), class, note, events
        ('据报道，中国企业为2026年订购', '超过200万枚', 2_000_000, 'toward',
         '路透社，2025年12月31日，援引未具名人士', [by(evs, 'cn-labs-h200-two-million-202512-relay1-wayback')]),
        ('华盛顿批准的英伟达申请所涉芯片', f(h['appr_nv'][0]) + '枚', h['appr_nv'][0], 'us',
         f'共{h["appr_nv"][1]}份申请，截至2026年5月11日均标为“Approved, not shipped”（已批准、未发货）。加上AMD的同类芯片'
         f'（{f(h["appr_amd"][0])}枚，{h["appr_amd"][1]}份申请），合计{f(h["appr"][0])}枚。表格“H200 License and Equivalent Application Status as of May 11, 2026”（截至2026年5月11日的H200许可及同类申请状态），'
         '由众议院外交事务委员会于2026年11月19日公布；各项合计为本页所算。', []),
        ('华盛顿未予处理即退回的英伟达申请所涉芯片', f(h['rwa_nv'][0]) + '枚', h['rwa_nv'][0], 'us',
         f'以英伟达为出口商的申请共{h["rwa_nv"][1]}份，其中{h["abroad"][1]}份将{places}列为拟定目的地（涉及{f(h["abroad"][0])}枚芯片）。'
         f'这几份申请所列运营方或收货方与ByteDance、BytePlus、TikTok或Alibaba有关。加上AMD的{h["rwa_amd"][1]}份，退回的申请共涉及表内{f(h["all"][0])}枚芯片中的{f(h["rwa"][0])}枚。表格没有说明原因。', []),
        ('据报道，北京方面有条件批准', '超过40万枚', 400_000, 'toward',
         '对象是字节跳动、阿里巴巴和腾讯。路透社，2026年1月28日，援引未具名人士', [by(evs, 'ms-bj-20260128-h200-nod-standard')]),
        ('据报道，截至7月北京方面可能批准的总量', '不到20万枚', 200_000, 'toward',
         'The Information援引未具名人士，经路透社转述，2026年7月8日', [by(evs, 'cn-acts-reuters-ti-cap-20260708-relay1')]),
        ('两家企业收到H200的报道（英国《金融时报》援引两名未具名人士）', '各约1万枚', 20_000, 'toward',
         '英国《金融时报》援引两名未具名人士，称字节跳动和腾讯各收到约1万枚H200处理器（原文：“ByteDance and Tencent have each received about 10,000 H200 processors”，路透社转述，2026年8月18日）。'
         '路透社11月5日援引一名未具名人士称，数家中国大型互联网企业各获得约1万枚H200（原文：“Several major Chinese internet companies have each obtained about 10,000 H200 chips”）。',
         [by(evs, 'cn-tolerate-reutersaug26-relay1-wayback')]),
        ('关于H200库存的报道', '约60万枚', 600_000, 'away',
         '路透社2026年11月5日援引两名未具名人士称，约60万枚英伟达先进AI芯片存放在香港，等待运往中国（原文：“About 600,000 of Nvidia’s advanced artificial intelligence chips are stored in Hong Kong awaiting shipment to China”）。'
         '该报道称北京方面仍未批准大规模进口（原文：“withholds approval for large-scale imports”）。', [by(evs, 'cn-clips-evidence-1')]),
    ]
    out = ['<div class="bars">']
    for lab, val, n, cls, note, es in rows:
        head, last = lab[:-3], lab[-3:]            # the last characters and the marks stay on one line
        lab_h = f'{esc(head)}<span class="nw">{esc(last)}{chr(160)}{"".join(pin(e) for e in es)}</span>' if es else esc(lab)
        out.append(f'<div class="bar-row"><div class="bar-lab">{lab_h}</div>'
                   f'<div class="bar-track"><i class="{cls}" style="--f:{n / 2_000_000:.4f}"></i><b>{esc(val)}</b></div>'
                   f'<div class="bar-note">{esc(note)}</div></div>')
    out.append('</div>')
    return '\n'.join(out), h


def share():
    rows = [('美国收紧出口管制之前', [('toward', 95, '英伟达约95%'), ('rest', 5, '')], '英伟达：约占中国先进芯片市场的95%。', '路透社，2026年5月14日'),
            ('2025年', [('toward', 55, '英伟达55%'), ('other', 4, ''), ('away', 41, '中国厂商41%')],
             '按AI加速卡出货量计：英伟达55%，AMD 4%，中国厂商41%。燧原科技的招股说明书依据IDC数据和自身销量，称英伟达约220万张，总量约400万张。',
             'IDC数据，据路透社报道，2026年4月1日；燧原科技招股说明书，2026年9月'),
            ('2026年1月至6月', [('toward', 34, '英伟达34%'), ('away', 28, '华为28%'), ('rest', 38, '其他38%')], '英伟达34%，华为28%。其余38%中，报道点名平头哥7%、寒武纪5%、昆仑芯4%、海光3%；剩下的19%（本页相减所得）没有细分。', 'IDC数据，据路透社报道，2026年10月13日')]
    out = ['<div class="share">']
    for lab, segs, cap, src in rows:
        out.append(f'<div class="sh-row"><div class="sh-lab">{esc(lab)}</div><div class="sh-bar" role="img" aria-label="{esc(cap, quote=True)}">' +
                   ''.join(f'<i class="{c}" style="flex:{w}"></i>' for c, w, _ in segs) + '</div>'
                   '<div class="sh-keys">' + ''.join(f'<span style="flex:{w}">{esc(t)}</span>' for _, w, t in segs) + '</div>'
                   f'<div class="sh-cap">{esc(cap)} <span class="srcn">{esc(src)}</span></div></div>')
    out.append('<div class="sh-cap">灰色是AMD（2025年为4%）。斜线合计图中未单独标出的份额。</div>')
    out.append('</div>')
    return '\n'.join(out)


def revenue():
    """Nvidia's revenue from direct customers headquartered in China and Hong Kong, by quarter, in millions of dollars.
    Every number is a cell of a filing's own table (checked by the "!" lines at the end of figure_data.txt); the two
    fourth quarters are a year's figure less its first nine months, computed here. The same figures as the core's."""
    q = [('2024-10-27', 8142, '', 'man-ms-sec-10q-2025-10'),
         ('2025-01-26', 25048 - 17230, '全年25,048减去前九个月的17,230', 'man-ms-sec-10k-fy2026'),
         ('2025-04-27', 9659, '', 'man-ms-sec-10q-2026-04'),
         ('2025-07-27', 3985, '', 'man-ms-sec-10q-2026-07'),
         ('2025-10-26', 2973, '', 'man-ms-sec-10q-2025-10'),
         ('2026-01-25', 19677 - 16617, '全年19,677减去前九个月的16,617', 'man-ms-sec-10k-fy2026'),
         ('2026-04-26', 4550, '', 'man-ms-sec-10q-2026-04'),
         ('2026-07-26', 7880, '', 'man-ms-sec-10q-2026-07'),
         ('2026-10-25', 11050, '', 'ms-p3-nvda-8k-20261117-pdf')]
    mx = max(v for _, v, _, _ in q)
    bn = lambda v: str((Decimal(v) / 1000).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP))
    said = '；'.join(f'{fmt(date.fromisoformat(d))}：{v:,}' for d, v, _, _ in q)
    out = [f'<div class="revwrap"><div class="rev" role="img" aria-label="按季度截止日列出，单位百万美元。{esc(said, quote=True)}">']
    for d, v, how, sid in q:
        dt = date.fromisoformat(d)
        tip = f'截至{fmt(dt)}的季度：{v:,}百万美元' + (f'（本页相减所得：{how}）' if how else '')
        out.append(f'<div class="rv" title="{esc(tip, quote=True)}"><b>{bn(v)}{"*" if how else ""}</b><i style="--h:{v / mx:.4f}"></i><span>{dt.month}月<em>{dt.year}</em></span></div>')
    out.append('</div>')
    docs = [('man-ms-sec-10q-2025-10', '截至2025年10月26日的季度'), ('man-ms-sec-10k-fy2026', '截至2026年1月25日的财年'), ('man-ms-sec-10q-2026-04', '截至2026年4月26日的季度'),
            ('man-ms-sec-10q-2026-07', '截至2026年7月26日的季度'), ('ms-p3-nvda-8k-20261117-pdf', '2026年11月17日提交的业绩文件')]
    out.append('<p class="fine">图中月份是季度截止的月份。* 本页相减所得：全年数字减去前九个月。英伟达的报告：' +
               '、'.join(f'<a href="{url(sid)}">{esc(lab)}</a>' for sid, lab in docs) + '。</p>')
    # Nvidia's own words on the latest quarter's licensed sales ("!" lines on cn-o38-nvda-q3fy27-call-transcript-pdf)
    out.append('<p class="fine">关于最近一个季度，英伟达说，获许可的Hopper数据中心产品第三季度对华销售额为24亿美元（原文：“Q3 sales of licensed Hopper Data Center products to China was $2.4 billion”），'
               '并说公司已不再向中国发运这类产品（原文：“we are no longer shipping licensed Hopper Data Center products to China”）'
               f'（<a href="{url("cn-o38-nvda-q3fy27-call-transcript-pdf")}">业绩电话会，2026年11月17日</a>）。它没有说明原因。</p></div>')
    return '\n'.join(out)


def provinces():
    """The 31 provincial-level governments by what their published plans were found to set: counted here from
    tables/provinces_31.tsv, as the core's builder counts them. The nine shares measure different things, so they are
    listed with what each counts, never drawn as one series. Each share's words are a "!" line. Core edit 8 (Nov 25, 2026):
    Zhejiang is a ninth, as the core's builder has it; its share is for one sector's computing and is a project target
    (the page's own heading is 工程目标), said in its row."""
    pr = table('provinces_31.tsv')
    cnt = Counter(r['result'] for r in pr)
    assert len(pr) == 31 and sum(cnt.values()) == 31 and set(cnt) == {'share', 'plan_no_share', 'account_only', 'not_reached'}, cnt
    zh = {'Jiangsu': '江苏', 'Guangdong': '广东', 'Tianjin': '天津', 'Hebei': '河北', 'Shanghai': '上海', 'Sichuan': '四川', 'Inner Mongolia': '内蒙古', 'Shandong': '山东', 'Zhejiang': '浙江', 'Tibet': '西藏', 'Xinjiang': '新疆'}
    one = lambda k: [zh[r['government']] for r in pr if r['result'] == k]
    acc, nr = one('account_only'), one('not_reached')
    seg = [('away', cnt['share'], f'{cnt["share"]}个设定了占比'), ('rest', cnt['plan_no_share'], f'已查阅{cnt["plan_no_share"]}个政府的规划，均未列明占比'),
           ('other', cnt['account_only'], f'{cnt["account_only"]}个的规划只见于有关报道（{"、".join(acc)}）'),
           ('none', cnt['not_reached'], f'{cnt["not_reached"]}个未能查到（{"、".join(nr)}）')]
    shares = [  # government, share as written, of what and by when, how it is worded or held, saved id
        ('Jiangsu', '70%以上', '新建算力中心的国产算力芯片使用占比，2030年（2025年为50%）', '属“预期性”指标', 'cn-factions-jiangsu-plan'),
        ('Guangdong', '70%', '新增算力中的国产化占比，到2025年底', '用词是“力争”；九个部门的方案', 'cn-o39b-guangdong-yuesuan-2024'),
        ('Tianjin', '超过60%', '全市算力中心的国产算力芯片使用占比，到2026年', '', 'cn-o39-tianjin-plan-2024'),
        ('Hebei', '60%以上', '新增算力基础软硬件设施的“自主可控”比例，到2025年', '河北省政府自己的网页', 'cn-o39-hebei-opinion-2024-wayback'),
        ('Zhejiang', '超60%', '仅为一个行业（全省信息通信行业）的国产化算力占比，到2030年', '是该行业五年规划中一项重点工程的“工程目标”；由省通信管理局、省发展改革委印发', 'cn-ga31-cndocs-52'),
        ('Shanghai', '超过50%', '新建智算中心的国产算力芯片使用占比，到2025年', '转载于其他网站的文本', 'cn-policy-shanghai-domestic-target'),
        ('Sichuan', '超过50%', '国产化算力设备占比', '用词是“力争”；转载于其他网站的文本', 'cn-factions-sichuan50'),
        ('Inner Mongolia', '50%以上', '国产化算力占比，到2025年，是该区国家算力枢纽的目标之一', '', 'cn-o39-nmg-plan-pdf-wayback'),
        ('Shandong', '90%', '全省数据中心的国产化算力占比，到2025年', '报纸对规划的报道', 'cn-o39-shandong-network-2022')]
    tab = {r['government']: r['saved_ids'].split()[0] for r in pr if r['result'] == 'share'}
    assert {g: s for g, _, _, _, s in shares} == tab, ('the shares listed are not the table\'s', tab)
    # the bar read aloud: one sentence of its own (second reading of Nov 25, 2026, line 7); the keys keep their short forms
    lab = (f'31个省级政府中，{cnt["share"]}个设定了占比；另有{cnt["plan_no_share"]}个政府的规划已查阅，均未列明占比；'
           f'{cnt["account_only"]}个仅见有关其规划的报道（{"、".join(acc)}）；{cnt["not_reached"]}个未能查阅其规划（{"、".join(nr)}）。')
    out = [f'<div class="prov"><div class="pv-bar" role="img" aria-label="{esc(lab, quote=True)}">'
           + ''.join(f'<i class="{c}" style="flex:{w}"></i>' for c, w, _ in seg) + '</div><div class="pv-keys">'
           + ''.join(f'<span><i class="k {c}"></i>{esc(t)}</span>' for c, _, t in seg) + '</div>', '<table class="pv"><tbody>']
    for g, sh, what, how, sid in shares:
        out.append(f'<tr><th>{esc(zh[g])}</th><td class="sh">{esc(sh)}</td><td>{esc(what)}{("；" + esc(how)) if how else ""} <a class="srcn" href="{url(sid)}">来源</a></td></tr>')
    out.append('</tbody></table></div>')
    return '\n'.join(out)


def evaluations():
    """AI chips on the state security-and-reliability evaluation lists, counted from tables/chip_evaluations.tsv, as
    the core's builder counts them."""
    rows = [r for r in table('chip_evaluations.tsv') if '人工智能训练推理芯片' in r['category'] and not r['cells'].startswith('序号')]
    lists = sorted({r['page_date'] for r in rows})
    makers = {r['cells'].split(' | ')[2] for r in rows}
    assert lists == ['2026-05-26', '2026-09-20'] and len(rows) == 11 and len(makers) == 8, (lists, len(rows), len(makers))
    return len(rows), len(makers), [date.fromisoformat(d) for d in lists]


def paper(evs):
    n, m, ds = evaluations()
    rows = [('20%', '政府采购中，符合本国产品标准的货物享受的报价扣除；自2026年1月1日起施行，符合该标准的外资企业产品平等参与', '国务院办公厅，2025年9月；财政部，2025年12月', 'cn-policy-domestic-product-standard-2025'),
            (f'全部{n}款', f'通过国家安全可靠测评的AI芯片，全部出自在中国境内注册的厂商，共{m}家（{ds[1].year}年{ds[0].month}月和{ds[1].month}月两批名单）。'
             '只有中国境内注册的实体可以送测；企业自愿申请，测评结果由企业和用户自主选择使用', f'测评中心，{ds[1].year}年{ds[1].month}月', 'cn-le14-itsec-2026-3'),
            ('46家', '美国企业的产品，政府采购人不得采购（不包括在华美资企业）。英伟达、英特尔、AMD、美光和高通不在其列', '财政部，2026年6月22日', 'cn-le14-mof-us-firms-measures-20260622')]
    lst = L.page('cn-le14-mof-us-firms-list-20260622')       # the list read whole: the names in the row are absent; a control is present
    assert 'lockheedmartin' in lst and not any(w in lst for w in ('nvidia', '英伟达', 'intel', '英特尔', 'advancedmicro', 'amd', '超威', 'micron', '美光', 'qualcomm', '高通', '芯片')), 'the list of 46 names a chip maker'
    out = ['<div class="paper">', provinces()]
    for big, txt, when, sid in rows:
        out.append(f'<div class="pp"><b>{esc(big)}</b><span>{esc(txt)} <a class="srcn" href="{url(sid)}">{esc(when)}</a></span></div>')
    out.append('<div class="pp none"><b>没有找到</b><span>在所阅读的政策网页和全国性文件目录中，没有找到公开发布的全国性国产AI芯片占比，也没有找到公开发布的不准购买英伟达芯片的命令。'
               f'有报道称，一份全国性规划草案要求至少80%的核心技术（包括AI芯片）为国产（彭博社，2026年6月，经<a class="srcn" href="{url("cn-le14-tnw-295b-plan-20260609")}">其他媒体转述</a>；消息来自未具名人士，他们说细节可能变化）；'
               '被问到外媒有关中国政府正研究大规模投资算力网络的报道时，国家发展改革委没有给出占比，只说“在具体建设过程中，市场力量将起决定性作用”，并表示将“加强统筹协调和政策引导”'
               f'（<a class="srcn" href="{url("cn-le27-ndrc-presser-20260618-json")}">新闻发布会，2026年6月18日：网站的文本文件</a>）。'
               '找到的有约束力的采购规定针对党政机关、事业单位或财政资金；2023年的美光案（这里最早的一条记录）针对关键信息基础设施的运营者。</span></div>'
               '<p class="fine">其他公开文件也支持国产算力。内蒙古为采用国产化算力建设超大规模智算中心的企业提供用地、绿电和能耗指标等保障'
               f'（<a class="srcn" href="{url("cn-ga31-dcstateeast-8")}">自治区措施</a>）。安徽宿州高新技术产业开发区管委会在市政府网站发布的答复中说，按科技部试行指南，'
               f'要获认定为国家人工智能算力平台，自主研发芯片所提供的算力标称值须占系统总算力标称值的至少60%（<a class="srcn" href="{url("cn-ga31-cnpress2ap3-23")}">管委会答复</a>）。'
               '没有找到科技部的原件。</p>'
               f'<p class="fine">全国网络安全标准化技术委员会秘书处在AI加速芯片<a class="srcn" href="{url("cn-ga31-msspostsp2-38")}">实践指南</a>中建议，'
               '芯片不应提供远程关闭、定位或与未声明的通信实体交互数据的功能。这条建议未点名任何厂商。该指南提供实践建议，不是强制性标准。</p>')
    out.append('</div>')
    return '\n'.join(out)


def vouchers():
    """Local computing vouchers and like subsidies: the general rate a local rule pays of a firm's bill for rented or bought
    computing (the rate for an ordinary applicant; a higher rate for a named kind of firm, whatever the chip, is in the
    row's note), for home-made computing against other computing, as each rule states it (one measure throughout).
    As in the core's builder since voucher round 3 (Nov 25, 2026): WHICH rules are drawn, each rule's two rates and its
    class are not typed here; they are the counted rows of scripts/cn_voucher_classes.py (compute()). This function holds
    only what the page says of each row in Chinese (SHOWN: the place, the year and month on its page, the saved copy the
    row links, a note), in the core's order and with the core's saved ids and months (mirror_check() compares them).
    38 rules where 21 were drawn. The third class is "state no higher rate for home-made computing"; inside it Hangzhou's
    plan of 2025 (30% or 20% by a type of computing facility it does not name) is drawn apart, with its own mark, and never
    as a one-rate rule. A rule that gives the payment another name than voucher carries a tag. Quote marks in a note hold
    only a source's exact words, each part of a "!" line of the data. The Chinese of the notes follows the source's own
    Chinese where the source is Chinese (the session's rule of Nov 25, 2026).
    Voucher round 5 (Nov 25, 2026), as the core's builder: 90 rules, the rules found by searches that went province by
    province and city by city. The rules that favour home-made computing and Hangzhou's are full rows with notes; the
    rules of one rate are a compact list in columns, by kind of government and by rate (place, month linking the saved
    copy, a dot on the same 0 to 60% scale, the rate); a dagger marks a rule that gives the payment another name than
    voucher, a letter a note under the list (only notes on home-made computing and those the rulings ask for).
    Voucher round 8 (Nov 25, 2026), as the core's builder: 91 rules; Shantou's implementing rules counted (its month is the
    page's posting date), Langfang read on the city's disclosure platform, the Zhengzhou Airport Zone in a capture of the
    zone's own page (signed Aug 2025)."""
    import cn_voucher_classes as VC
    R = VC.compute(); C = R['counted']
    SHOWN = {  # row of the voucher tables: place, rule (year and month on its page), the saved copy the row links (a saved id of the row), note
        'A3': ('杭州市', (2025, 6), 'cn-ga31-voucherrulesmissing-40', '一般为30%；使用算力设施开展模型训练、推理和应用的，“按照算力设施的不同类型给予30%或20%的分档补贴”，方案没有写明哪一类设施适用哪一档；年申报智算合同累计金额50万元（含）以下的中小企业最高50%；自2025年7月15日起施行，同时废止2024年7月的规定（国产算力设施30%、其他算力设施20%）；文本见杭州市档案馆网站'),
        'A6': ('杭州市滨江区', (2026, 8), 'cn-ga31-twelve-18', '文本见该区政协网站'),
        'A7': ('温州市', (2025, 8), 'cn-le15-zj-oss-web1825-e66330', ''),
        'A12': ('上海市', (2025, 7), 'cn-le15-sheitc-8cea38', '对自主智能算力设施部署项目，给予最高10%建设支持'),
        'A14': ('成都市', (2026, 4), 'cn-ga31-vouchernamedrules-5', '补贴自主可控算力；中小企业两档抵扣比例分别增加10%；自2026年5月13日起生效；文本见一家咨询公司的网页，已与市经信局签发文件的扫描件人工核对'),
        'A18': ('四川省', (2026, 8), 'cn-ga31-unsaved-sc-338hao-fgw-wayback', '成立3年内的初创企业30%，人工智能一人公司40%；省发展改革委的措施（川发改数据〔2026〕338号），2026年8月11日成文、8月13日发布'),
        'B1': ('北京经济技术开发区', (2024, 11), 'cn-le28-etown-29hao-20241126', '取代了2024年3月最高按40%和最高按30%支付的规定；云服务企业采购装国产芯片的服务器、并在经开区算力调度平台上架对外提供服务的，另按这部分服务器的采购金额给予最高10%的支持'),
        'B5': ('深圳市', (2024, 12), 'cn-le28-sz-gxj-2024-13hao', '把模型迁移到国产芯片另有支持'),
        'B8': ('深圳市龙华区', (2024, 11), 'cn-le28-sz-longhua-2024-20hao', ''),
        'B10': ('广州开发区和黄埔区', (2025, 6), 'cn-le28-gz-huangpu-2025-7hao', ''),
        'B15': ('武汉市洪山区', (2025, 9), 'cn-le28-wuhan-hongshan-2025-2hao', ''),
        'B17': ('青岛市', (2026, 3), 'cn-le28-qingdao-2026-9hao-smartcity', ''),
        'B21': ('浙江省', (2025, 4), 'cn-ga31-plantexts-1', '对发放算力券的地方的指导；落款日期为2025年4月17日（浙政发〔2025〕10号），自2025年5月31日起实施；省政府自己发布的PDF文件'),
        'B34': ('湖北省', (2026, 9), 'cn-ga31-plantexts-12', '同一主体每年最高300万元；一人公司（OPC）不论用哪类算力都按30%补贴；文本连同印发通知见武汉市数据局网站'),
        'B40': ('芜湖市', (2026, 7), 'cn-ga04-wh-voucher-rule-2026-24hao', ''),
        'B42': ('苏州市', (2026, 1), 'cn-ga04-sz-suzhou-aiplus-2026-18hao', ''),
        'B44': ('天津市', (2025, 4), 'cn-ga31-twelve-17', ''),
        'B46': ('新疆维吾尔自治区', (2026, 5), 'cn-ga31-provtexts-9', ''),
        'B47': ('贵州省', (2026, 1), 'cn-ga31-plantexts-13', '使用国产化算力开展适配另有30%的激励'),
        'B48': ('武汉市', (2026, 9), 'cn-ga31-sciowhole-115', '市数据局的算力券管理办法，自2026年10月29日起施行，有效期1年；该市2025年2月的政策措施仍然有效，不论用什么芯片都按50%补助，最高20万元'),
        'B49': ('安徽省', (2025, 8), 'cn-ga31-voucherrulesmissing-37', ''),
        'B50': ('辽宁省', (2026, 10), 'cn-ga31-voucherrulesmissing-8', ''),
        'B53': ('湖南省', (2026, 5), 'cn-ga31-unsaved3-sciowhole114-gxt-gfxwj', '细则写明的目的包括“引导算力需求方优先使用国产算力资源”，补贴比例并无不同'),
        'B55': ('北京市', (2026, 6), 'cn-ga31-voucherrulesmissing-4', '算力开放单位须“可基于国产芯片并使用国产软件栈提供算力服务”：这是对供给方的条件，不是更高的补贴比例，也不是只补贴这类服务的规定'),
        'B59': ('黑龙江省', (2026, 4), 'cn-ga31-voucherrulesmissing-9', ''),
        'B61': ('江苏省', (2026, 9), 'cn-ga31-voucherrulesmissing-11', '省市支持总额的上限；各设区市在上限范围内自行确定具体比例'),
        'B64': ('福建省', (2026, 2), 'cn-ga31-voucherrulesmissing-74', ''),
        'B66': ('江西省', (2026, 8), 'cn-ga31-voucherrulesmissing-15', ''),
        'B67': ('山东省', (2026, 1), 'cn-ga31-voucherrulesmissing-16', ''),
        'B69': ('河南省', (2025, 8), 'cn-ga31-voucherrulesmissing-17', ''),
        'B76': ('宁波市', (2026, 3), 'cn-ga31-voucherrulesmissing-71', '只有国产算力服务的合同可以申领；单个算力需求方每年最高150万元；按年度发放的规定，第四期算力券到2026年12月31日为止；文本见一家商业政策服务平台的页面，页面载有通知全文'),
        'B80': ('厦门市', (2026, 10), 'cn-ga31-voucherrulesmissing-30', ''),
        'B81': ('四川天府新区', (2024, 4), 'cn-ga31-voucherrulesmissing-34', ''),
        'B84': ('河北省', (2026, 11), 'cn-ga31-voucherrulesmissing-36', ''),
        'B91': ('山西省', (2026, 9), 'cn-ga31-voucher2-shanxi-rules-yuncheng', ''),
        'B93': ('广州市白云区', (2026, 3), 'cn-ga31-voucherrulesmissing-54', ''),
        'B96': ('内蒙古自治区', (2024, 9), 'cn-ga31-voucherrulesmissing-59', ''),
        'B97': ('上海临港新片区', (2025, 5), 'cn-ga31-voucherrulesmissing-60', '租赁之外，采购芯片关键核心技术自主可控的智算设备，最高补贴采购额的10%'),
        'B100': ('青海省', (2024, 3), 'cn-ga31-unsaved4copies-43', ''),
        'B103': ('沈阳市', (2026, 1), 'cn-ga31-vouchernamedrules-4', '辽宁省数据和政务服务局在一份答复中称，沈阳、大连两市的算力券面向使用本地国产算力资源的用户；该市自己的政策文本未写明算力来源'),
        'B105': ('无锡市', (2025, 5), 'cn-ga31-vcityeast-2', ''),
        'B106': ('常州市', (2025, 1), 'cn-ga31-vcityeast-83', ''),
        'B109': ('南通市', (2025, 9), 'cn-ga31-vcityeast-46', ''),
        'B114': ('盐城市', (2026, 10), 'cn-ga31-vcityeast-47', ''),
        'B117': ('连云港市', (2026, 11), 'cn-ga31-vcityeast-18', ''),
        'B119': ('宿迁市', (2026, 2), 'cn-ga31-vcityeast-19', ''),
        'B123': ('嘉兴市', (2024, 10), 'cn-ga31-vcityeast-23', ''),
        'B127': ('金华市', (2025, 10), 'cn-ga31-vcityeast-61', ''),
        'B129': ('台州市黄岩区', (2025, 7), 'cn-ga31-vcityeast-55', '补贴企业为自身研发采购的自主智能算力服务；适用于2025年1月1日至2027年12月31日的支出（黄政发〔2025〕18号）；对其他算力没有规定比例'),
        'B130': ('衢州市', (2026, 3), 'cn-ga31-vcityeast-28', ''),
        'B134': ('杭州市钱塘区', (2025, 12), 'cn-ga31-vcityeast-33', ''),
        'B135': ('上海市徐汇区', (2025, 4), 'cn-ga31-vcityeast-34', ''),
        'B139': ('上海市闵行区', (2026, 2), 'cn-ga31-vcityeast-35', ''),
        'B142': ('上海市松江区', (2025, 11), 'cn-ga31-vcityeast-39', ''),
        'B145': ('上海市青浦区', (2026, 9), 'cn-ga31-vcityeast-41', ''),
        'B146': ('上海市普陀区', (2025, 1), 'cn-ga31-vcityeast-42', ''),
        'B151': ('佛山市', (2025, 8), 'cn-ga31-vcitysouth-1', ''),
        'B152': ('东莞市', (2025, 2), 'cn-ga31-vcitysouth-3', ''),
        'B153': ('东莞滨海湾新区', (2026, 5), 'cn-ga31-vcitysouth-53', '同一个50%的比例，补贴购买新区算力、数据以及国产操作系统适配、国产芯片适配等服务的费用'),
        'B154': ('珠海市', (2026, 3), 'cn-ga31-vcitysouth-70', ''),
        'B155': ('汕头市', (2026, 11), 'cn-ga31-vcitysouth-9', ''),
        'B156': ('中山市', (2026, 1), 'cn-ga31-vcitysouth-14', ''),
        'B158': ('韶关市', (2026, 4), 'cn-ga31-vcitysouth-15', ''),
        'B160': ('深圳市光明区', (2025, 3), 'cn-ga31-vcitysouth-24', ''),
        'B162': ('广州市南沙区', (2025, 7), 'cn-ga31-vcitysouth-26', ''),
        'B167': ('福州市', (2024, 3), 'cn-ga31-vcitysouth-41', ''),
        'B168': ('泉州市', (2025, 12), 'cn-ga31-vcitysouth-33', ''),
        'B169': ('漳州市', (2025, 7), 'cn-ga31-vcitysouth-34', ''),
        'B171': ('南宁市', (2025, 4), 'cn-ga31-vcitysouth-39', ''),
        'B172': ('广州市天河区', (2024, 11), 'cn-ga31-vcitysouth-46', ''),
        'B175': ('北京市朝阳区', (2026, 5), 'cn-ga31-vcitynorth-3', ''),
        'B176': ('北京市石景山区', (2024, 3), 'cn-ga31-vcitynorth-4', ''),
        'B177': ('北京市丰台区', (2025, 10), 'cn-ga31-vcitynorth-8', ''),
        'B178': ('天津市河北区', (2024, 4), 'cn-ga31-vcitynorth-10', '补贴购买一个点名的中心（天津人工智能计算中心）的算力服务，《天津日报》称该中心为纯国产化算力；自发布之日起生效，有效期四年（第十四条）'),
        'B179': ('廊坊市', (2025, 2), 'cn-ga31-voucher8-langfang-2025-zfxxgk', ''),
        'B180': ('大同市', (2025, 8), 'cn-ga31-vcitynorth-15', ''),
        'B181': ('郑州市', (2024, 5), 'cn-ga31-vcitynorth-20', ''),
        'B182': ('郑州高新区', (2025, 7), 'cn-ga31-vcitynorth-56', ''),
        'B183': ('郑州航空港区', (2025, 8), 'cn-ga31-voucher8-airport-2025-www-wayback', ''),
        'B185': ('北京市海淀区（中关村科学城）', (2025, 8), 'cn-ga31-voucher5-haidian-2025-measures', '补贴比例所在的句子“鼓励大模型企业使用国产算力”，比例并无不同；该区的申报指南对购买或租用GPU算力的合同按同一个50%补贴'),
        'B191': ('淮南市', (2026, 11), 'cn-ga31-vcitywest-2', ''),
        'B192': ('长沙经济技术开发区', (2026, 3), 'cn-ga31-vcitywest-6', '补贴为智能体应用租用国产智能算力的费用，每年最高100万元；开发区2026年3月23日的措施，文本见一个省级新闻网站'),
        'B193': ('武汉市武昌区', (2026, 5), 'cn-ga31-vcitywest-27', ''),
        'B194': ('成都高新区', (2026, 9), 'cn-ga31-vcitywest-12', ''),
        'B196': ('合肥高新区', (2025, 1), 'cn-ga31-vcitywest-50', ''),
        'B197': ('南昌高新区', (2026, 4), 'cn-ga31-vcitywest-48', ''),
        'B206': ('温州市龙湾区和温州湾新区', (2026, 5), 'cn-ga31-voucherearlierrules-48', '该区和温州湾新区执行温州市的30%和10%，自2026年6月21日起施行，有效期至2027年12月31日；文本见一家媒体网站'),
        'B207': ('温州市鹿城区', (2023, 10), 'cn-ga31-voucherearlierrules-35', ''),
        'B209': ('苏州工业园区', (2025, 11), 'cn-ga31-voucher5-sip-2025-37hao', '园区2025年11月12日的措施，同时废止2023年的措施；读的是一家商业政策服务平台文件库所存的签发文件'),
        'B214': ('惠州仲恺高新区', (2026, 4), 'cn-ga31-voucher5-zhongkai-plan-wayback', '有现行补贴比例的行动方案，自2026年4月1日起实施，至2027年12月31日结束；读的是互联网档案馆对该区页面的存档'),
        'B216': ('深圳市福田区', (2024, 11), 'cn-ga31-voucher5-futian-2024-wayback', ''),
        'B218': ('天津市滨海新区', (2024, 3), 'cn-ga31-voucherrulesmissingp3-7', '较高一档适用于自主信创智算。有效期至2027年12月31日。月份据转载地址。'),
        'B219': ('山西转型综合改革示范区', (2025, 6), 'cn-ga31-vcitynorthp3-27', '经评审，补贴最高为算力服务合同金额的20%，每个申领主体最高100万元，算力券每年发放总额不超过1000万元。据黄河新闻网转载，有效期至2027年12月31日。'),
        # round 21 (core batch 19, O3): the two rules that join the count, in the core's order (B228, B229); the place as the saved page prints it (龙港市; the page names 温州市 as the city whose policy it carries out, and the English row adds Wenzhou too)
        'B228': ('深圳市宝安区', (2025, 5), 'cn-w18-w1-83-1', ''),
        'B229': ('龙港市（温州）', (2026, 9), 'cn-w18-w1-187-1', '两档比例均为一般情况下的比例；2026年9月24日公布，自公布之日起施行，有效期至2027年12月31日；文本见一家数据合规网站转载的全文'),
    }
    assert set(SHOWN) == set(C), ('the panel’s rows are not the counted rules', sorted(set(SHOWN) ^ set(C)))
    rows = {}
    for k, (place, when, sid, note) in SHOWN.items():
        ids = [x.strip() for x in R['ROWS'][k]['saved_id'].split(';')]
        assert sid in ids and (sid == C[k]['sid'] or k == 'A18'), (k, 'the row links a copy that is not the one the count reads')      # Sichuan links the issuer's own page (an Archive capture); the count reads the news site's full text
        rows[k] = (place, when, C[k]['h'], C[k]['o'], sid, note)
    mx = 60
    assert max(max(r[2], r[3]) for r in rows.values()) <= mx
    key = lambda k: rows[k][1]
    grp = lambda cls: sorted((k for k in C if C[k]['cls'] == cls), key=key)
    ti, only, one, two = grp(VC.MORE), grp(VC.ONLY), grp(VC.ONE), grp(VC.TWO)
    third = two + one
    # the panel's counts are the classifier's, and the table it writes says the same
    assert f'{len(rows)} / {len(ti)} / {len(only)} / {len(third)}' == R['line']
    assert (len(rows), len(ti), len(only), len(one), len(two)) == (95, 9, 4, 81, 1)
    cls = [l.split('\t') for l in (TB / 'local_vouchers_classes.tsv').read_text(encoding='utf-8').split('\n') if l and not l.startswith('#')][1:]
    assert {c[0]: c[2] for c in cls if c[2] != VC.NOT} == {k: C[k]['cls'] for k in C}, 'tables/local_vouchers_classes.tsv is not the classifier’s result: run scripts/cn_voucher_classes.py --write'
    assert all(rows[k][2] > rows[k][3] > 0 for k in ti) and all(rows[k][3] == 0 for k in only) and all(rows[k][2] == rows[k][3] for k in third)
    tiers = {k: sorted(int(x) for x in VC.BYTYPE.search(C[k]['sent']).groups()) for k in two}      # a rule of two rates by an unnamed type: its two rates, from its own sentence
    assert all(len(set(v)) == 2 and max(v) <= mx for v in tiers.values())

    def row(k):
        place, when, hm, ot, sid, note = rows[k]
        if k in tiers:
            lo, hi = tiers[k]
            dots = (f'<i class="vl unk" style="--a:{lo / mx:.4f};--b:{hi / mx:.4f}"></i><i class="vd unk" style="--x:{lo / mx:.4f}"></i>'
                    f'<i class="vd unk" style="--x:{hi / mx:.4f}"></i><b class="vn" style="--x:{lo / mx:.4f}">{lo}%</b><b class="vn" style="--x:{hi / mx:.4f}">{hi}%</b>')
            lab = f'{hi}%或{lo}%，按算力设施的类型分档，规定没有写明类型'
        elif ot == 0:
            x = hm / mx
            side = f'right:calc({(1 - x) * 100:.2f}% + 11px)' if x >= 0.5 else f'left:calc({x * 100:.2f}% + 11px)'      # the words stay inside the row's own track
            dots = f'<i class="vd away" style="--x:{x:.4f}"></i><b class="vn side" style="{side}">{hm}%，只补贴国产算力</b>'
            lab = f'国产{hm}%，其他算力不补贴'
        else:
            dots = (f'<i class="vl" style="--a:{ot / mx:.4f};--b:{hm / mx:.4f}"></i><i class="vd toward" style="--x:{ot / mx:.4f}"></i>'
                    f'<i class="vd away" style="--x:{hm / mx:.4f}"></i><b class="vn" style="--x:{ot / mx:.4f}">{ot}%</b><b class="vn" style="--x:{hm / mx:.4f}">{hm}%</b>')
            lab = f'国产{hm}%，其他{ot}%'
        tag = '' if C[k]['voucher'] else ' <span class="vtag">规定未称之为券</span>'
        close = ' close' if ot > 0 and 0 < hm - ot <= 5 else ''
        return (f'<div class="vr"><div class="vlab">{esc(place)} <a class="srcn" href="{url(sid)}">{when[0]}年{when[1]}月</a>{tag}</div>'
                f'<div class="vt{close}" role="img" aria-label="{esc(place, quote=True)}：{lab}">{dots}</div>{("<div class=vnote>" + esc(note) + "</div>") if note else ""}</div>')
    axis = '<div class="vr axis"><div></div><div class="vt">' + ''.join(f'<span style="--x:{v / mx:.4f}">{v}%</span>' for v in (0, 20, 40, 60)) + '</div></div>'
    place = lambda k: rows[k][0]
    listed = lambda names: names[0] if len(names) == 1 else '、'.join(names[:-1]) + '和' + names[-1]
    # the one-rate rules, compact: by kind of government, then by rate (highest first) and place (the core's order: its English place names)
    PROVINCE_LEVEL_CITIES = ('Beijing city', 'Shanghai', 'Tianjin', 'Chongqing')      # the four cities of province level
    def kind(k):
        lv = R['ROWS'][k]['level']
        if 'province' in lv or C[k]['gov'] in PROVINCE_LEVEL_CITIES: return 0
        return 1 if lv == 'city' else 2
    KINDS = ('省级政府', '城市', '区、开发区和新区')
    by_kind = [sorted((k for k in one if kind(k) == i), key=lambda k: (-rows[k][2], rows[k][0])) for i in range(3)]
    assert sum(map(len, by_kind)) == len(one) and all(by_kind)
    letters, foot = {}, []
    for k in [k for g in by_kind for k in g]:
        if rows[k][5]:
            letters[k] = 'abcdefghijklmnopqrstuvwxyz'[len(letters)]; foot.append((letters[k], k))
    assert len(letters) <= 26
    def mini(k):
        place_, when, hm, ot, sid, note = rows[k]
        dag = '' if C[k]['voucher'] else '<span class="vdag" title="规定未称之为券">†</span>'
        fn = f'<sup class="vfl">{letters[k]}</sup>' if k in letters else ''
        rate = f'{hm}%'
        label = f'各类算力一律{rate}'
        if k == 'B219':
            assert '不超过算力服务合同金额的' + rate in L.squash(C[k]['sent']), C[k]['sent']
            rate = f'最高{rate}'
            label = rate
        return (f'<div class="vm"><span class="vml">{esc(place_)} <a class="srcn" href="{url(sid)}">{when[0]}年{when[1]}月</a>{dag}{fn}</span>'
                f'<span class="vmt" role="img" aria-label="{esc(place_, quote=True)}：{label}"><i style="--x:{hm / mx:.4f}"></i></span><b class="vmp">{rate}</b></div>')
    minis = ''.join(f'<div class="vmh">{KINDS[i]}：{len(g)}个</div>' + ''.join(mini(k) for k in g) for i, g in enumerate(by_kind))
    notes = ''.join(f'<p><b>{l}</b> {esc(place(k))}：{esc(rows[k][5])}</p>' for l, k in foot)
    (hz,) = two; lo, hi = tiers[hz]; (old,) = R['earlier'][hz]
    old_h, old_o = VC.pct(R['ROWS'][old]['rate_home']), VC.pct(R['ROWS'][old]['rate_other']); old_year = R['ROWS'][old]['date'][:4]
    assert old_year.isdigit() and old_h > old_o > 0
    words = f'按照算力设施的不同类型给予{hi}%或{lo}%的分档补贴'      # the plan's own words, with its two rates in its own order
    assert L.squash(words) in C[hz]['sent'], 'the quoted tier words are not the plan’s'
    adapt = [k for k in one if k in getattr(VC, 'ADAPT', {})]
    assert len(adapt) == 2 and all(k in letters for k in adapt), 'the two rules counted under the second named exception, each with its note'
    nv = sum(not C[k]['voucher'] for k in one)
    alt = R['alt']
    # Count the wording of the higher rate. Wuhan's use of 国产 describes model tokens at its lower rate.
    favoured_kind = re.compile(r'(?<!非)(自主信创|自主可控|自主|国产)(?:人工智能算力|智能算力|算力服务|智算)')
    tier_words = {k: favoured_kind.findall(L.squash(C[k]['words'].split(' / ', 1)[0])) for k in ti}
    independent = sum(words in (['自主'], ['自主可控']) for words in tier_words.values())
    assert (len(ti), independent) == (9, 8) and tier_words['B218'] == ['自主信创'], tier_words

    # The provisions table has one row per provision. Count each rule once.
    other_support = {r['row_id'] for r in table('local_vouchers_other_provisions.tsv')}
    assert other_support <= set(third), other_support - set(third)
    assert (len(other_support), len(third)) == (9, 82), 'argument point 3 counts 9 of the 82 rules'
    out = ['<div class="vkey"><span><i class="sw away"></i>国产算力</span><span><i class="sw toward"></i>其他算力</span><span><i class="sw both"></i>各类算力适用同一比例</span>'
           '<span><i class="sw unk"></i>按算力设施的类型分档，规定没有写明类型</span></div>',
           '<div class="vgrid">',
           f'<div class="vgrp va"><h3>对国产算力补贴更多：{len(ti)}个</h3>' + ''.join(row(k) for k in ti) + f'<h3>只补贴国产算力：{len(only)}个</h3>' + ''.join(row(k) for k in only) + axis + '</div>',
           f'<p class="fine vf">图中{len(rows)}个地方政府里，{len(ti)}个对国产算力补贴更多，同时仍补贴其他算力；{len(only)}个，即{listed([place(k) for k in only])}，只补贴国产算力；'
           f'其余{len(third)}个没有对国产算力规定更高的比例：其中{len(one)}个各类算力适用同一比例，{place(hz)}的方案“{words}”，没有写明类型'
           f'（该市{old_year}年的规定已废止，原按国产算力设施{old_h}%、其他算力设施{old_o}%补贴）。图中所示是普通申请者适用的比例；多数规定写的是上限。'
           f'这里统计的是按比例补贴企业租用或购买算力费用的规定：多数称为算力券或类似名称；{len(R["other_name"])}个用的是别的名称（补贴、奖励或支持），图中以标签或†标出。'
           '每个政府（省、市、区或开发区）一行：取所找到的、现行有效并写明账单补贴比例的最新一项普遍适用的规定。'
           '这些是逐省、逐市检索找到、保存并读过的规定，不是对所有地方政府的普查：'
           '检索覆盖31个省级政府、24个点名的城市和新区，以及四次逐市检索名单上的城市、区和开发区；其他区县只收录检索中碰到的。'
           f'{len(rows)}个里，{len(R["own"])}个读的是发文政府或机构的官方页面或文件，{len(R["elsewhere"])}个读的是其他来源的文本（其他机构的网站、新闻或商业网站，或互联网档案馆的存档）。'
           '没有列入的有：只见于媒体报道或摘要的规定（其中有杭州市余杭区、绍兴市柯桥区和济南市）、申报指南（北京市经济和信息化局；南京市）、没有写明施行日期的方案（南京江北新区）、'
           '已废止、已到期或没有写明账单补贴比例的规定（其中有深圳市龙岗区，以及南昌市对省级奖励的配套）、未能读到文本或只有扫描件的规定（重庆市；杭州市西湖区）、以及征求意见稿。'
           f'换一种算法（规定数／补贴更多／只补贴国产／没有更高比例）：把{place(hz)}的两档读作国产和其他（已废止的规定就是这样分的），是{alt["hangzhou_more"]}；不计{place(hz)}，是{alt["hangzhou_out"]}。'
           '只对用国产芯片建设或购置的支持另算：北京市2024年至2027年的方案，按投资额的一定比例支持“采购自主可控GPU芯片开展智能算力服务的企业”。'
           f'对国产算力补贴更多的{len(ti)}项规定中，有{independent}项把适用较高比例的算力称为自主或自主可控，滨海新区的规定用的是自主信创。</p>',
           f'<div class="vgrp vb"><div class="vbtop"><div><h3>没有对国产算力规定更高的比例：{len(third)}个</h3>'
           f'<h4>按算力设施的类型分两档，规定没有写明类型：{len(two)}个</h4>' + ''.join(row(k) for k in two) + axis + '</div>'
           f'<div><h4>各类算力适用同一比例：{len(one)}个</h4><p class="vexpl">每条规定：地点、规定的年月（链接到所存文本），以及它唯一的补贴比例，以同一条0至60%刻度上的圆点表示。'
           f'†表示规定把这笔钱称为补贴、奖励或支持，而不称为券（{len(one)}个中有{nv}个）。字母表示列表下方的附注。'
           f'其中两项规定在写明比例的句子里提到国产，但只有一个比例：{listed([place(k) for k in sorted(adapt)])}（附注{"、".join(letters[k] for k in sorted(adapt))}）。'
           f'这{len(third)}项没有规定更高比例的规则中，有{len(other_support)}项通过其他条款支持国产算力。附注列出了其中大部分，上海市松江区、福州市和天津市河北区也有这类条款。</p></div></div>'
           f'<div class="vmini">{minis}</div><div class="vfoot">{notes}</div></div>', '</div>']
    return '\n'.join(out), len(ti), len(rows)


def bodies(evs):
    def P(*keys):
        return ''.join(pin(by(evs, k[0], k[1]) if isinstance(k, tuple) else by(evs, k)) for k in keys)
    held = [('国家网信办', P('cn-policy-cac-h20-original', ('man-cn-ft-20250821-regulators', 'BH'), 'cn-clips-alibaba-20f', 'man-cn-ft-20250917-6000d')),
            ('国家发展改革委', P(('man-cn-ft-20250821-regulators', 'BH'), 'cn-policy-ndrc-chip-adaptation-2026')),
            ('工业和信息化部', P('cn-factions-bloomberg-flexibility-202409-relay1', 'cn-le11-ft-h20justify-aggregoctt', ('man-cn-ft-20250821-regulators', 'BH'))),
            ('《华尔街日报》所说的丁薛祥牵头的芯片委员会', P('man-cn-factions-wsj-ding')),
            ('国家安全部', P('cn-acts-mss-xinhua-20250721')),
            ('官方媒体（玉渊谭天账号）', P('cn-le13-yuyuan-qq-20250810b')),
            ('海关', P('man-cn-ft-20251009-customs', 'cn-acts-reuters-customs-20260114')),
            ('财政部、工业和信息化部（党政机关及其直属或为其提供支持的事业单位台式计算机的采购规定）', P('cn-policy-desktop-2023'))]
    let = [('商务部', P('cn-policy-wang-nvidia', 'cn-policy-h20-mofcom', 'cn-tolerate-mof', 'cn-acts-mofcom-20261117')),
           ('国务院总理李强', P('cn-xi-round-f-6')),
           ('国务院副总理何立峰', P('cn-policy-he-welcomes')),
           ('路透社所说的工业和商务主管部门（原文：“industry and commerce ministries”）', P('cn-ga31-sv1-reuters-deepseek-yahoo')),      # record 23 (the open copy since core batch 12, Nov 25, 2026)
           ('工业和信息化部（The Information所报道的意向）', P('cn-acts-reuters-rtx5500-20260927'))]      # record 62 (core edit 7; the core's row of 03:00 UTC, Nov 25, 2026)
    firm = [('市场监管总局：针对英伟达公司本身的反垄断案件', P('cn-policy-samr-open-original', 'cn-policy-samr-further-original'))]
    col = lambda title, cls, rows: (f'<div class="bcol"><h4><i class="sw {cls}"></i>{title}</h4><ul>' + ''.join(f'<li><span>{esc(n)}</span><span class="pins">{p}</span></li>' for n, p in rows) + '</ul></div>')
    return ('<div class="bodies">' + col('限制英伟达，或引导买方转向国产芯片', 'away', held) + col('欢迎英伟达，或据报道放宽采购限制', 'toward', let) + '</div>'
            '<div class="bodies one">' + col('对英伟达公司本身采取行动', 'away', firm) + '</div>'
            '<p class="fine">英国《金融时报》（2026年11月13日）报道：国家网信办和国家安全部内部侧重安全的官员把对英伟达的依赖看作战略弱点（原文：“viewed dependence on Nvidia as a strategic vulnerability”），'
            '商务部倾向于进口（原文：“favoured imports”），据该报援引的未具名知情人士称，2025年晚些时候限制进口和使用性能较低的英伟达芯片的行动由国家发展改革委牵头（原文：“was led by the National Development and Reform Commission”）。'
            f'美国贸易代表2026年11月20日说（<a href="{url("cn-le01-greer-bbg-20261120-youtube")}">彭博电视</a>；机器字幕，未经人耳核对，01:06至01:35）：'
            '情况并不像人们让你以为的那样铁板一块（原文：“not as monolithic as people would have you believe”）；'
            '按他自己的分析（原文：“my own analysis”），有人想要获得美国芯片（原文：“we’d like to have access”），也有人认为反正不要美国芯片（原文：“others who think, well, we don’t want American chips anyway”）。'
            '两条字幕轨的断句不同，因此他是否把这一分歧放在政府内部，并无定论。</p>'
            '<p class="fine">一篇介绍市场监管总局党组工作的未署名文章把英伟达案与高通公司、杜邦中国集团的案件一并列在“坚决落实党中央重大决策部署”和“敢于斗争”之下'
            f'（<a href="{url("cn-media-party-samr-september")}">共产党员手机报，2026年9月24日</a>）。英伟达的报告说，初步调查结论涉及美国出口管制要求它向中国市场提供的降规产品（原文：“degraded products”）。'
            '有一项规定（如未解除）方向正相反：市场监管总局2020年附条件批准英伟达收购迈络思，条件之一是英伟达须“向中国市场继续供应英伟达GPU加速器”；'
            '交易双方可在条件生效6年后申请解除'
            f'（<a href="{url("cn-policy-mellanox-conditions")}">公告全文</a>）。</p>')


def ministry_review():
    census = (TB / 'spokespeople_answers_census.tsv').read_text(encoding='utf-8').splitlines()[0]
    match = re.search(r'The (\d+) regular press conferences of Sept 14 to Nov 25, 2026 were read whole by the same rule', census)
    assert match and 'no answer in them confirms or denies a restriction, an instruction or an approval.' in census, census
    n = int(match[1])
    assert n == 47, n
    return {'MFA_REVIEW_N': str(n), 'MFA_NOV12_URL': url('cn-acts-mfa-20261112-la')}


def state_media():
    """Count the later state-media sample by stance and subject. Count warnings in the eight weeks from the July
    summons and in the December-to-January H200 group. The January 2024 to June 2025 baseline is a separate search;
    use it for the longer warning count and its own comparison of outlets."""
    rows = table('state_media_items.tsv')
    baseline = table('state_media_baseline_2024_2025h1.tsv')
    st = Counter(r['stance'] for r in rows)
    subjects = Counter(r['subject'] for r in rows)
    warning_rows = [r for r in rows if r['stance'] == 'warns']
    warns = sorted((date.fromisoformat(r['date']), r['outlet']) for r in warning_rows)
    iso = sorted(date.fromisoformat(r['date']) for r in rows if re.fullmatch(r'\d{4}-\d\d-\d\d', r['date']))
    start, end = date(2025, 7, 31), date(2025, 9, 24)
    h200_start, h200_end = date(2025, 12, 9), date(2026, 1, 14)
    win = [d for d, _ in warns if start <= d <= end]
    h200 = [d for d, _ in warns if h200_start <= d <= h200_end]
    outside = len(warns) - len(win)
    early_outside = [d for d, _ in warns if d < h200_start and not start <= d <= end]
    last = [(d, outlet) for d, outlet in warns if d > h200_end]
    mixed_later = sum(r['stance'] == 'mixed' and r['date'] > '2025-09-30' for r in rows)
    ai_subject = 'chips for AI computing'
    other_warnings = [r for r in warning_rows if r['subject'] != ai_subject]
    forum_id = 'cn-media-stdaily-security-forum'
    assert [(r['saved_id'], r['date'], r['subject'], r['outlet']) for r in other_warnings] == [
        (forum_id, end.isoformat(), 'other', 'Science and Technology Daily'),
    ], other_warnings
    ai_warns = len(warning_rows) - len(other_warnings)
    ai_in_window = sum(r['subject'] == ai_subject and start.isoformat() <= r['date'] <= end.isoformat() for r in warning_rows)
    assert ai_in_window == len(win) - len(other_warnings) == 22, (ai_in_window, win, other_warnings)
    baseline_warns = [r for r in baseline if r['stance'] == 'warns']
    group = [r for r in baseline if r['note'].startswith('GROUP-PAPER')]
    comparable = len(baseline) - len(group)
    month = lambda d: f'{MON[d.month - 1]} {d.year}'
    # Argument points 4 and 18 and the two tables as of core batch 17.
    assert len(rows) == 297 and st == {'warns': 34, 'welcomes': 28, 'mixed': 14, 'neutral': 126, 'self-reliance': 74, 'other': 21}, st
    assert subjects == {'chips for AI computing': 219, 'a product with an Nvidia chip': 40, 'other': 30, 'Nvidia as a company': 8}, subjects
    months = month(iso[0]), month(iso[-1])
    assert months == ('Jul 2025', 'Nov 2026'), months
    assert len(win) == 23 and win[0] == start and win[-1] == end, win
    assert len(h200) == 6 and h200[0] == h200_start and h200[-1] == h200_end, h200
    assert outside == 11 and early_outside == [date(2025, 7, 24), date(2025, 11, 1)], early_outside
    assert len(last) == 3 and all(d.year == 2026 and outlet.startswith('Global Times') for d, outlet in last), last
    assert len(baseline) == 174 and comparable == 160 and len(group) == 14 and mixed_later == 10 and ai_warns == 33
    assert [r['saved_id'] for r in baseline_warns] == ['cn-ga31-mediabase-4'] and baseline_warns[0] not in group
    assert len(warns) + len(baseline_warns) == 35
    if not all(outlet.startswith('Global Times (English)') for _, outlet in last):
        sys.exit(f'An item from the last warning group is not from the English edition: {last}')
    return dict(SM_N=str(len(rows)), SM_W=str(len(warns)), SM_WIN=str(len(win)), SM_W0=fmt(win[0]), SM_W1=fmt(win[-1]),
                SM_AI_WIN=str(ai_in_window), SM_FORUM_URL=url(forum_id),
                SM_H200=str(len(h200)), SM_H0=fmt(h200[0]), SM_H1=fmt(h200[-1]), SM_OUTSIDE=str(outside),
                SM_EARLY=fmt(early_outside[0]), SM_NOV=fmt(early_outside[1]), SM_LAST=str(len(last)),
                SM_MIX=str(st['mixed']), SM_MIX_LATER=str(mixed_later), SM_FROM=f'{iso[0].year}年{iso[0].month}月', SM_TO=f'{iso[-1].year}年{iso[-1].month}月',
                SM_AI=str(subjects['chips for AI computing']), SM_AI_W=str(ai_warns), SM_PRODUCT=str(subjects['a product with an Nvidia chip']),
                SM_COMPANY=str(subjects['Nvidia as a company']), SM_OTHER=str(subjects['other']),
                SM_BASE=str(len(baseline)), SM_COMP=str(comparable), SM_GROUP=str(len(group)), SM_ALL_W=str(len(warns) + len(baseline_warns)),
                SM_BASE_URL=url(baseline_warns[0]['saved_id']))


def ledger(group, title):
    out = [f'<section class="lcol"><h3>{title}</h3><ol>']
    for e in group:
        src = f'<a href="{esc(e["url"], quote=True)}">{esc(e["S"])}</a>' if e['url'] else esc(e['S'])
        if e['also_url']:
            src += f' · <a href="{esc(e["also_url"], quote=True)}">{esc(e["also_source"])}</a>'
        out.append(f'<li id="e{e["n"]}" class="ev {e["dir"]}" data-n="{e["n"]}">{pin(e, tip=False)}<div><span class="when">{esc(e["when"])}</span> '
                   f'<span class="what">{esc(e["T"])}</span> <span class="src">{src}</span></div></li>')
    out.append('</ol></section>')
    return '\n'.join(out)


def main():
    evs, checks = load()
    bad = verify(evs, checks)
    if bad:
        print('\n'.join(bad)); sys.exit(f'{len(bad)} quotations or blocks failed; nothing written')
    mirror_check()
    # the same quotations as a quotes.tsv for the shared checker; stop if it fails
    with open(F / 'quotes.tsv', 'w', encoding='utf-8') as fh:
        fh.write('# saved id <TAB> the source\'s exact words. Written by cn_figure_build.py from figure_data.txt (Q lines, then ! lines).\n')
        for e in evs: fh.write(f"{e['sid']}\t{e['Q']}\n")
        for sid, q in checks: fh.write(f'{sid}\t{q}\n')
    r = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts' / 'cn_has.py'), str(F / 'quotes.tsv')], capture_output=True, text=True)
    print('cn_has.py:', (r.stdout.strip().splitlines() or ['(no output)'])[-1])
    if r.returncode != 0:
        print(r.stdout, r.stderr); sys.exit('cn_has.py failed on quotes.tsv; nothing written')
    b, c = number(evs)
    nolink = [e['sid'] for e in evs if not e['url']]
    tip = {e['n']: dict(w=e['when'], l=''.join(LANES[e['lane']][:2]), t=e['T'], q=e['Q'], z=e['Z'], s=' · '.join(filter(None, (e['S'], e['also_source']))), k=('有公开记录' if e['solid'] else '媒体报道，未具名消息人士')) for e in evs}
    page = (F / 'template.html').read_text(encoding='utf-8')
    bars_h, h = bars(evs)
    vouch_h, n_tiered, n_vouch = vouchers()
    parts = {'STRIP': strip(evs), 'BARS': bars_h, 'SHARE': share(), 'REVENUE': revenue(), 'PAPER': paper(evs), 'BODIES': bodies(evs), 'VOUCHERS': vouch_h,
             'LEDGER': ledger(b, '北京方面') + ledger(c, '企业'), 'EVJSON': json.dumps(tip, ensure_ascii=False).replace('</', '<\\/'),
             'N_EVENTS': str(len(evs)), 'N_SOLID': str(sum(e['solid'] for e in evs)), 'N_HOLLOW': str(sum(not e['solid'] for e in evs)),
             'HF_RWA': f'{h["rwa"][0]:,}', 'HF_ALL': f'{h["all"][0]:,}', 'HF_TENCENT': f'{h["tencent_chips"]:,}',
             **state_media(), **ministry_review()}
    for k, v in parts.items():
        assert f'%%{k}%%' in page, k
        page = page.replace(f'%%{k}%%', v)
    page = re.sub(r'%%REC:([a-z0-9-]+)%%', lambda m: str(by(evs, m.group(1))['n']), page)   # record numbers in the notes
    assert '%%' not in page, page[page.index('%%'):][:40]
    for e in evs:                                         # the records note types each fixed number (round 8): it must be the data's
        if e['N']: assert f'第{e["n"]}条记录是在这张图公开之后' in page, f'the records note does not name the fixed record number {e["n"]} ({e["sid"]})'
    assert '第61条记录是在这张图公开之后' not in page, 'control: a record number that is not fixed is named as fixed'
    assert 'href=""' not in page, 'an empty link'
    segs, loose = page_quotes_ok(page, evs, checks)
    if loose:
        print('\n'.join(loose)); sys.exit(f'{len(loose)} quoted passages on the page are not part of a checked quotation; nothing written')
    (F / f'{OUT}.html').write_text(page, encoding='utf-8')
    with open(F / 'figure_events_zh.tsv', 'w', encoding='utf-8') as fh:
        fh.write('n\tdate\tshown_as\tlane\tkind\tsource\taddress\tsaved_id\ttext\talso_source\talso_address\n')
        for e in sorted(evs, key=lambda e: e['n']):
            fh.write(f"{e['n']}\t{e['date']}\t{e['when']}\t{''.join(LANES[e['lane']][:2])}\t{e['kind']}\t{e['S']}\t{e['url'] or ''}\t{e['sid']}\t{e['T']}\t{e['also_source']}\t{e['also_url']}\n")
    per = {k: sum(e['lane'] == k for e in evs) for k in ORDER}
    nz = sum(bool(e['Z']) for e in evs)
    print(f'events {len(evs)} ({per}); on the record {parts["N_SOLID"]}, press reports {parts["N_HOLLOW"]}; quotations checked {len(evs) + len(checks)}, all found; control not found (as it must be)')
    print(f'tables: House table {h["all"][1]} rows ({h["all"][0]:,} chips; approved {h["appr"][0]:,}, Nvidia {h["appr_nv"][0]:,}; RWA {h["rwa"][0]:,}, Nvidia {h["rwa_nv"][0]:,}); '
          f'31 governments; evaluations {evaluations()[0]} AI chips; vouchers {n_tiered} of {n_vouch} tiered; state media {parts["SM_N"]} items, {parts["SM_W"]} warn, '
          f'{parts["SM_WIN"]} from {parts["SM_W0"]} to {parts["SM_W1"]}, {parts["SM_ALL_W"]} warnings with baseline')
    print(f'records with a Chinese source (original shown) {len(evs) - nz}; with an English source (my Chinese rendering beside the original) {nz}')
    print(f'quoted passages in the page text {len(segs)}, all part of a checked quotation; control fails (as it must); panels name the core\'s saved ids in the core\'s order')
    print('no address to link:', nolink or 'none')
    print('written', F / f'{OUT}.html', len(page), 'bytes')
    if '--png' in sys.argv:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            br = p.chromium.launch()
            pg = br.new_context(viewport={'width': 1500, 'height': 1000}, device_scale_factor=2, color_scheme='light', locale='zh-CN').new_page()
            pg.goto((F / f'{OUT}.html').as_uri()); pg.evaluate('document.fonts.ready.then(() => 1)'); pg.wait_for_timeout(900)
            for sel, name in (('#figure', f'{OUT}_full.png'), ('#hero', f'{OUT}_strip.png'), ('#top', f'{OUT}_top.png')):
                pg.locator(sel).screenshot(path=str(F / name)); print('image', F / name)
            br.close()


main()
