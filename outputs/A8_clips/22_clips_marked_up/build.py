#!/usr/bin/env python3
"""Build the two clips marked up, sentence by sentence (idea 22).

Run: python3 -I build.py
Reads   ../40_checked_by_ear/compared.json   the clips cut into sentences and parts, with the first speech pass's words and times
        marks.txt                             the verdict and the reason for each part (hand-written; see its header)
        extra_refs.tsv                        sources that the project's own references file does not list
Writes  clips_marked_up_base.txt, then runs scripts/cn_doc_build.py on it, which writes clips_marked_up.md and .html only
        if every quotation and every hidden statement is found in the saved copy of a source cited beside it.
The sentence words, the times and every count in the document come from the data, not from typing.
"""
import csv, json, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
DATA = HERE.parent / '40_checked_by_ear' / 'compared.json'
TABLE = HERE.parents[2] / 'tables' / 'house_licence_table.tsv'
LABEL = {'A': 'Borne out by the record', 'AB': 'Borne out on direction; too flat as worded', 'B': 'Too flat',
         'C': 'Not established by any saved source', 'D': 'Outside what this project checked'}
SHORT = {'A': 'Borne out'}
ORDER = ['A', 'AB', 'B', 'C', 'D']
LEFT_CODE = 'X'                        # round 7 (OB10): a part whose words this project leaves out: no verdict, no text
NUM = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']


def clock(t):
    return f'{int(t // 60)}:{int(t % 60):02d}'


def length_words(sec):
    m, s = divmod(int(sec), 60)
    return f'{m} minute{"s" if m != 1 else ""} {s} seconds' if m else f'{s} seconds'


def load_marks():
    marks, cur = {}, None
    for ln in (HERE / 'marks.txt').read_text(encoding='utf-8').splitlines():
        if ln.startswith('#') or not ln.strip(): continue
        if ln.startswith('@ '):
            parts = [x.strip() for x in ln[2:].split('|')]
            if parts[1] not in LABEL and parts[1] != LEFT_CODE: sys.exit(f'marks.txt: unknown code in: {ln}')
            if parts[0] in marks: sys.exit(f'marks.txt: {parts[0]} twice')
            cur = marks[parts[0]] = {'code': parts[1], 'qual': parts[2] if len(parts) > 2 else '', 'text': [], 'hidden': [], 'own': ''}
        elif cur is None: sys.exit(f'marks.txt: text before the first entry: {ln[:60]}')
        elif ln.startswith('= '):                                  # the part's words, quoted from another saved source than the first speech pass
            if cur['text'] or cur['own']: sys.exit(f'marks.txt: a "= " line must come straight after its "@" line: {ln[:60]}')
            cur['own'] = ln[2:].strip()
        elif ln.startswith('!!'): cur['hidden'].append(ln)
        else: cur['text'].append(ln.strip())
    return marks


def label(m):
    if m['qual']: return f'{SHORT.get(m["code"], LABEL[m["code"]])}, {m["qual"]}'
    return LABEL[m['code']]


def clip_lines(clip, c, marks):
    out = []
    units = [u for u in c['units'] if u['in_transcript']]
    sentences = []
    for u in units:
        if not sentences or sentences[-1][0] != u['sentence']: sentences.append((u['sentence'], []))
        sentences[-1][1].append(u)
    for sid, us in sentences:
        head = f'Sentence {sid} · {clock(us[0]["start"])} to {clock(us[-1]["end"])}'
        if clip == 'pottinger': head += f' · {us[0]["speaker"]}'
        out += [f'**{head}**', '']
        for u in us:
            m = marks[u['id']]
            if '"' in u['text']: sys.exit(f'{u["id"]}: the transcript words hold a straight double quote')
            when = f'**{clock(u["start"])} to {clock(u["end"])}.** ' if len(us) > 1 else ''
            if u.get('left_out'):                                  # round 7: words the project leaves out (../40_checked_by_ear/compare.py, LEAVE)
                if m['own'] or not u['text'].startswith('[') or '"' in u['text']: sys.exit(f'{u["id"]}: a left-out part must show only the bracket')
                if m['code'] != LEFT_CODE or m['text'] or m['hidden']: sys.exit(f'{u["id"]}: a left-out part takes code {LEFT_CODE}, with no verdict and no text')
                out.append(f'{when}{u["text"]}'); out.append('')   # OB10: only the bracket: no verdict, no description
                continue
            if m['code'] == LEFT_CODE: sys.exit(f'{u["id"]}: code {LEFT_CODE} is only for a part whose words are left out')
            else:
                words = m['own'] or f'"{u["text"]}" [{c["cite"]}]'
            out.append(f'{when}{words} **{label(m)}.** {" ".join(m["text"])}')
            out += m['hidden'] + ['']
    return out, len(sentences), len(units)


def table_numbers():
    """Sums over the project's copy of the licence table the House Foreign Affairs Committee released (status on May 11, 2026)."""
    rows = list(csv.DictReader((l for l in TABLE.read_text(encoding='utf-8').splitlines() if not l.startswith('#')), delimiter='\t'))
    n = lambda r: int(r['chip_count'].replace(',', ''))
    tot = sum(n(r) for r in rows)
    if tot != 3444160: sys.exit(f'STOPPED: the table sums to {tot:,}, not the 3,444,160 the committee\'s summary states')
    nv = [r for r in rows if r['exporter'] == 'Nvidia' and r['status'] == 'Approved, not shipped']
    if any(r['status'] != 'Approved, not shipped' for r in rows if r['status'].startswith('Approved')): sys.exit('STOPPED: an approved application is not marked "Approved, not shipped"')
    rwa = sum(n(r) for r in rows if r['status'] == 'RWA')
    # round 9 (core edit 8b): the column is the chips' ultimate location, and marks.txt says "applications to ship Nvidia chips" there
    # and that every approved application has China as its ultimate location
    if any(r['location'] != 'China' for r in rows if r['status'].startswith('Approved')): sys.exit('STOPPED: an approved application has an ultimate location other than China')
    sea = [r for r in rows if r['location'] in ('Malaysia', 'Indonesia', 'Thailand')]
    if not sea or any(r['status'] != 'RWA' for r in sea): sys.exit('STOPPED: an application for Malaysia, Indonesia or Thailand is not marked RWA')
    if any(r['exporter'] != 'Nvidia' for r in sea): sys.exit('STOPPED: an application for Malaysia, Indonesia or Thailand is not Nvidia\'s')
    # round 13 (both readers of the eighth version, lead 1): the summary's count is of three exporters' applications, not
    # the two companies' alone; each exporter's sum must stand in the argument's own row "| All | 3,444,160 |"
    by = {}
    for r in rows: by.setdefault(r['exporter'], []).append(r)
    third = [e for e in by if e not in ('Nvidia', 'AMD')]
    if set(by) - set(third) != {'Nvidia', 'AMD'} or len(third) != 1: sys.exit(f'STOPPED: the table no longer names Nvidia, AMD and one third exporter: {sorted(by)}')
    word = lambda k: NUM[k] if k < len(NUM) else str(k)
    ex = {'NV_ALL': f"{sum(n(r) for r in by['Nvidia']):,}", 'NV_ALL_APPS': str(len(by['Nvidia'])),
          'AMD_ALL': f"{sum(n(r) for r in by['AMD']):,}", 'AMD_APPS': word(len(by['AMD'])),
          'THIRD_EXP': third[0], 'THIRD_CHIPS': f"{sum(n(r) for r in by[third[0]]):,}", 'THIRD_APPS': word(len(by[third[0]]))}
    row = [l for l in (ROOT / 'research' / 'cn_chip_policy_20261120' / 'argument' / 'argument_base.txt').read_text(encoding='utf-8').splitlines() if l.startswith('| All | 3,444,160 |')]
    want = f"Nvidia {ex['NV_ALL']} in {len(by['Nvidia'])}; AMD {ex['AMD_ALL']} in {len(by['AMD'])}; {third[0]}, a third exporter in the table, {ex['THIRD_CHIPS']} in {len(by[third[0]])}"
    if len(row) != 1 or want not in row[0]: sys.exit(f'STOPPED: the argument\'s row of all applications does not say: {want}')
    return {'NV_APPROVED': f'{sum(n(r) for r in nv):,}', 'NV_APPS': str(len(nv)), 'RWA_CHIPS': f'{rwa:,}', 'RWA_PCT': str(round(100 * rwa / tot)),
            'SEA_CHIPS': f'{sum(n(r) for r in sea):,}', 'SEA_APPS': NUM[len(sea)], **ex}


def main():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    marks = load_marks()
    nums = table_numbers()
    for uid, m in marks.items():
        m['text'] = [re.sub(r'\{([A-Z_]+)\}', lambda x: nums[x.group(1)], t) for t in m['text']]
        if any('{' in t or '}' in t for t in m['text']): sys.exit(f'marks.txt: {uid}: a brace is left in the text')
    diff_rows = [l.split('\t') for l in (DATA.parent / 'differences.tsv').read_text(encoding='utf-8').splitlines()[1:] if l.strip()]
    n_other = sum(1 for r in diff_rows if r[5] != 'spelling only')         # places where another reading has other words
    ids = [u['id'] for c in data['clips'].values() for u in c['units'] if u['in_transcript']]
    if sorted(ids) != sorted(marks): sys.exit(f'marks.txt and the clips do not match: {sorted(set(ids) ^ set(marks))}')
    L, P = data['clips']['luckey'], data['clips']['pottinger']
    lefts = [u for c in (L, P) for u in c['units'] if u.get('left_out')]
    n_left = len(lefts)
    LEFT = lefts[0]['text'] if lefts else ''
    if any(u['text'] != LEFT for u in lefts): sys.exit('STOPPED: the left-out parts do not show one and the same bracket')
    body_l, ns_l, nu_l = clip_lines('luckey', L, marks)
    body_p, ns_p, nu_p = clip_lines('pottinger', P, marks)
    count = lambda c, code: sum(1 for u in c['units'] if u['in_transcript'] and marks[u['id']]['code'] == code)
    asked = sum(1 for u in P['units'] if u['speaker'] == 'Amanpour')
    d_l = L['counts']['published_transcript_differences']
    like = [n for u in L['units'] if u['id'] == 'L3' for n in u['notes'] if n['witness'] == 'second pass' and n['other'] == 'Like']
    if not like: sys.exit('STOPPED: the second pass no longer has the word Like after sentence L3; the note on L4 would be wrong')
    W2_AT = 'cnpol-x-overton-2123392702821580811 | Like there are Chinese companies that want to buy Nvidia GPUs.'
    today = datetime.now(timezone.utc)
    o = ['# The two clips, sentence by sentence',
         f"@deck Every sentence of Palmer Luckey's {length_words(L['duration'])} and of Matt Pottinger's {length_words(P['duration'])} with Christiane Amanpour, each part with a verdict and its sources" + (f", but for {NUM[n_left]} whose words this project leaves out." if n_left else '.'),
         # round 13 (a reader of the eighth version, lead 3): the deck no longer promises a verdict for the parts left out
         '',
         # round 10: "Built" read as a working word to two readers of the public page; the byline stays the project's own
         # round 11 (the session's ruling, outputs/ROUND11.md): the credit keeps only "Draft by Claude, Anthropic's model." and the version's date
         f'@note Draft by Claude, Anthropic\'s model. This version: {today.strftime("%b")} {today.day}, {today.year} (UTC).',
         # round 10: the pointer to the listening sheet (held back from the public copy) is gone from the page
         "@note The words of both clips are a speech program's transcripts [clip-luckey] [clip-pottinger], but for one sentence of Luckey's (L4), which is quoted from the text of the post that carries the clip. Nobody has checked any of them by ear. Times are minutes and seconds into each clip.",
         f"@note {NUM[n_left].capitalize()} parts are shown only as {LEFT}: this project leaves their words out, and they carry no verdict." if n_left else '',
         "@note Anthropic has argued in public for controls on chip exports to China (that is from the model's general knowledge; no saved page is cited for it), so judge this note by its sources.",
         '',
         '## How to read the verdicts',
         '',
         '- **Borne out by the record.** A saved source states it. Where that source is a press report citing unnamed people, the line says so.',
         '- **Too flat.** The direction is right, but the wording says more than the record shows.',
         "- **Not established by any saved source.** Nothing saved for this project states it.",  # OB10: the clause on allegation lines went with the last such line (L7, left out)
         '- **Outside what this project checked.** A question, an opinion, a forecast, or a matter this project did not look into.',
         '',
         "The verdicts follow the project's assessment of the two clips and its referenced argument. They do not go beyond them. Words between quotation marks were found in the saved copy by a script. Where Chinese words are quoted, the English beside them is ours, not an official translation.",
         '',
         # round 15 (fix round 21, the argument's answer at argument_base.txt:13 and prep2/SCRIPT_TOUCHES2.tsv line 2): the guidance is the
         # guidance "that the press reported", in the same words as marks.txt :40 (row R21B-OUT-02); before: archive_before_r21/build.py
         "The argument's answer to Luckey's claim is yes on direction, with five limits. Beijing was not one actor. The pressure came as public warnings, unpublished guidance that the press reported and published texts that favour home-made computing. No published ban was found. Nvidia's own filings report licensed sales to China, and Reuters reported, citing people it did not name, that some purchases were approved (point 19) [man-ms-sec-10q-2026-07] [cn-ga31-sv1-reuters-deepseek-yahoo]. The companies had reasons of their own, and American curbs and conditions pushed too. What Beijing meant by it is not settled. Sentences L3 to L5 below give the sources.",
         '',
         f'The speech program punctuated the clips into {ns_l} and {ns_p} sentences. Long sentences are cut into parts so that each part gets one verdict: {nu_l} parts and {nu_p} parts.',
         '']
    # a list, not a table: at phone width the page drops a table's header row, and the two columns of numbers lose their names
    # round 9 (the session's ruling on note fg4): a part of verdict A whose qualifier names a press report is counted with A, and the line says how many
    press_only = lambda c: sum(1 for u in c['units'] if u['in_transcript'] and marks[u['id']]['code'] == 'A' and 'press report' in marks[u['id']]['qual'])
    pl, pp = press_only(L), press_only(P)
    # round 10 (a reader of the public page): the count of A also holds parts borne out only in part; the line says how many
    in_part = lambda c: sum(1 for u in c['units'] if u['in_transcript'] and marks[u['id']]['code'] == 'A'
                            and marks[u['id']]['qual'].partition('.')[0] == 'in part')
    il, ip = in_part(L), in_part(P)
    for code in ORDER:
        tail = ''
        if code == 'A' and (pl or pp):
            tail = f" Of these, {NUM[pl]} of Luckey's and {NUM[pp]} of Pottinger's rest on one press report alone, as {'its line says' if pl + pp == 1 else 'their lines say'}."
        if code == 'A' and (il or ip):
            who = ' and '.join(f"{NUM[n]} of {name}'s" for n, name in ((il, 'Luckey'), (ip, 'Pottinger')) if n)
            tail += f" {who[0].upper() + who[1:]} {'is' if il + ip == 1 else 'are'} borne out only in part."
        o.append(f"- **{LABEL[code]}:** {count(L, code)} of the {nu_l} parts of Luckey's clip, {count(P, code)} of the {nu_p} parts of Pottinger's.{tail}")
    if count(L, LEFT_CODE) or count(P, LEFT_CODE):         # round 7 (OB10): counted apart, not as a verdict
        o.append(f"- **Left out of this project, with no verdict:** {count(L, LEFT_CODE)} of the {nu_l} parts of Luckey's clip, {count(P, LEFT_CODE)} of the {nu_p} parts of Pottinger's.")
    for c, n in ((L, nu_l), (P, nu_p)):
        if sum(count(c, k) for k in ORDER + [LEFT_CODE]) != n: sys.exit('STOPPED: the counts by verdict do not add up to the parts')
    o += ['',
          f"**Read with care.** These are counts of parts of sentences, not of weight. Of the {count(P, 'D')} parts of Pottinger's clip marked outside, {NUM[asked]} are the interviewer's question and the rest are opinions and forecasts.",
          '',
          f"## 1. Palmer Luckey ({length_words(L['duration'])})",
          '',
          f"Posted on X by @overton_news on Nov 19, 2026 [clip-luckey]. The clip is part of a talk with Andrew Ross Sorkin at the DealBook Summit 2026; the saved transcript gives no day for the talk. That transcript, published by The Singju Post, holds the clip's passage with {NUM[d_l]} small differences of wording [cn-clips-singju-luckey]. One of them lies between his two main sentences. There the transcript has \"Chinese companies like this\", and the text of the post has \"Like there are Chinese companies\" [cnpol-x-overton-2123392702821580811]. A second speech pass has the word Like there too; the first speech pass has no word there. So the second of the two sentences (L4) is quoted below from the text of the post. The GPUs he speaks of are graphics processing units, the chips this note is about. Jensen is Jensen Huang, Nvidia's chief executive, whom its board reinstated on Nov 22, 2026 [cn-ga06-nvda-8k-20261123-pdf].",
          '!! cn-clips-singju-luckey | Palmer Luckey joined Andrew Ross Sorkin at the DealBook Summit 2026',
          '!! cn-usdocs-uscc-2025-ch1 | advanced graphics processing units (GPUs)',          # round 10: GPU spelled out for a stranger
          f'!! {W2_AT}',
          # round 12 (the session's ruling on line 10 of round12_work/A8_clips_rulings.tsv): who Jensen is, by the board's filing; nothing
          # else of the filing or its release is taken (outputs/ROUND8 ruling R2)
          "!! cn-ga06-nvda-8k-20261123-pdf | On November 22, 2026, the Board of Directors of NVIDIA Corporation reinstated Jen-Hsun Huang as NVIDIA's President, Chief Executive Officer",
          '!! cn-ga06-nvda-8k-20261123-pdf | Jensen Huang has been reinstated as President and Chief Executive Officer',
          ''] + body_l + [
          '**What the clip leaves out**', '',
          'In the published transcript of the whole talk he says, just before the words of the clip: "I don\'t think that we should be exporting chips to China" [cn-clips-singju-luckey]. The clip alone does not show that.',
          '',
          f"## 2. Matt Pottinger with Christiane Amanpour ({length_words(P['duration'])})",
          '',
          f"Posted on X by @amanpour on Nov 18, 2026 [clip-pottinger]. The first {NUM[len({u['sentence'] for u in P['units'] if u['speaker'] == 'Amanpour'})]} sentences are the interviewer's question. Who speaks each sentence is judged from the words.",
          ''] + body_p + [
          '## How the two clips fit together',
          '',
          # round 10 (two readers of the public page): the two claims need not clash, and the record bears out only a narrower part of each
          # round 13 (readers of the eighth version, leads 7, 8, 12): no claim that the two are about different chips and years; the
          # table's approved applications at their status on May 11, 2026; Hopper glossed in the words the argument cites (Reuters)
          # round 12 (a reader of the public page): Luckey's claim in his own words (sentence L3), not the wider "kept Nvidia's chips out"
          "Pottinger blames Jensen Huang for China's AI models. Luckey says that \"China doesn't want NVIDIA to sell GPUs to Chinese companies\" (sentence L3) [clip-luckey]. The two need not clash, and the record bears out only a narrower part of each: that Chinese companies used Nvidia chips, not who is to blame for their models; and that from 2024 Beijing pressed its companies to move away from Nvidia chips, not that it kept them all out. DeepSeek's own technical report describes its use of Nvidia chips for training (sentence P4). The Financial Times reported that Chinese companies trained on Nvidia chips abroad and, citing two people it did not name, named Alibaba and ByteDance among the companies training there (sentence P12d). By Washington's own table, none of the Nvidia chips in the approved applications it lists, at their status on May 11, 2026, had shipped (sentence P12). On the H200 chips at issue in 2026, Nvidia's report for the quarter to Jul 26, 2026 says shipments under the H200 licences \"account for less than 1% of Data Center revenue in our most recent quarter\" [man-ms-sec-10q-2026-07]. On its results call for the quarter ended Oct 25, 2026 it said: \"Q3 sales of licensed Hopper Data Center products to China was $2.4 billion\" (Reuters, reporting the call: \"The Hopper family includes the H200\" [cn-acts-reuters-halt-20261118-relay2]), and then \"we are no longer shipping licensed Hopper Data Center products to China\" [cn-o38-nvda-q3fy27-call-transcript-pdf]. Nvidia gave no reason for ending shipments. Its sales figure gives no count of chips.",
          '!! man-ms-sec-10q-2026-07 | For the quarterly period ended July 26, 2026',
          '!! cn-o38-nvda-q3fy27-call-transcript-pdf | Q3 2027 Earnings Call',
          '',
          '## What this note does not show',
          '',
          '- Neither clip has been checked by ear. If a word changes, the verdict on its sentence may need another look.',
          # round 10: no pointer to the listening sheet, which the public copy holds back
          f'- Other machine readings and published texts of the two clips have other words in {n_other} places; nobody has listened to settle which is right. Each was read against its verdict here, and none changes one.',
          '- The pages on the outages and on attacks (sentences P6 to P11) were saved on Nov 20, 2026, days after the events. Later accounts may differ.',
          '- It says nothing on whether any law was broken.',
          '!! cn-clips-whitehouse-outages | FETCHED: 2026-11-20',
          '']
    base = HERE / 'clips_marked_up_base.txt'
    base.write_text('\n'.join(o), encoding='utf-8')
    r = subprocess.run(['python3', '-I', str(ROOT / 'scripts' / 'cn_doc_build.py'), str(base), '--refs', str(HERE / 'extra_refs.tsv'),
                        '--title', 'Two Clips Marked Up', '--eyebrow', 'China chip policy · the two clips'], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr.strip()); sys.exit('STOPPED: cn_doc_build.py did not pass; nothing was written')
    print('verdicts by clip (parts): ' + '; '.join(f'{LABEL[c]}: {count(L, c)} + {count(P, c)}' for c in ORDER) + f'; left out, no verdict: {count(L, LEFT_CODE)} + {count(P, LEFT_CODE)}')


if __name__ == '__main__':
    main()
