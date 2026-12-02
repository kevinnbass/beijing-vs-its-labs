#!/usr/bin/env python3
# Repository copy. Unchanged from the working copy but for this line. It reads a working folder that is not part of this repository (README.md).
"""Verify what the builders left under research/cn_chip_policy_20261120/outputs/ (reads only; writes VERIFY.tsv there).

Run: python3 -I scripts/cn_outputs_verify.py [folder-name ...] [--root DIR] [--commands] [--table FILE]
     no names: every builder folder that holds a file of the outputs' table (scripts/cn_outputs_index.py T; since rel12,
     Nov 25, 2026: A13 too, whose page item 39 opens; until then the folders of STATUS.tsv, which missed it).
     --root DIR: verify the folders under DIR instead of outputs/ (a scratch copy, for the controls); a look recorded for
     outputs/<path> counts for DIR/<path>; nothing is written. --commands: after each STALE look, the command that renders
     the page again with the same --with list as its newest recorded look.
     --table FILE: write the table to FILE instead of outputs/VERIFY.tsv (a scratch copy, for the gap matrix's ladder); with
     --root nothing is written all the same.
The table VERIFY.tsv (one line a folder; the gap matrix takes its output units from it): a run WITHOUT names writes every
folder's line; a run WITH names replaces the lines of the folders it checked and keeps every other line as it stands (Dec 1,
2026, gap round 4: until then a named run wrote its folders only, and the matrix lost the other output units, 38 units for
50). The table is written to a temporary file in the same folder and moved into place (os.replace): other helpers run this
script while one works.
Since gap round 5 (Dec 1, 2026): every line carries its own check time, the LAST column checked_utc (UTC, the second the
check of that folder began); a line kept from an earlier run keeps its own time, and the gap matrix judges each folder by its
own line's time (until then by the table's file time, which a named run of another folder renewed, so a kept line of a
changed folder read fresh). A run WITH names REFUSES (exit 2, one line why, nothing written) when the table is not there or
its head line is not this script's (it could not keep the other lines); a name with a trailing slash is the same folder; a
name that is not one of the folders a run without names checks is refused (exit 2) before anything is checked.
For each builder's folder it reports:
  DONE.md        present or not
  base files     every *_base.txt checked again as scripts/cn_doc_build.py checks it (quotations in the saved copies),
                 with the references file plus any *refs*.tsv beside the base file; nothing is rebuilt
  quotes.tsv     every such file checked again as scripts/cn_has.py checks it
  looks          for every .html, .png, .jpg, .webp and .svg that is not inside a folder named frames*, stills*, tmp*, scratch* or archive*:
                 whether scripts/render_and_look.py holds a recorded look at exactly the present bytes
                 (LOOKED), only at other bytes (STALE), or none (NONE)
Exit 0 only if every folder asked for has DONE.md, no failing base file and no failing quotes file, AND (since Nov 25,
2026, key rel12: the fifth version went out with 24 stale looks that this script printed and did not count) no STALE look
outside outputs/A9_repository_and_tracker/31_source_repository (the staged repository, rewritten at every assembly by
make_repo.py: its stale looks, and its base files such as readme_build/README_base.txt that the next make_repo.py run
writes again from the core, are listed, not counted). The last line names that number. A stale look is made fresh by rendering the file
again with the same --with list as its last look, opening every screenshot, and recording --looked (see --commands).
A missing look is listed, not counted as a failure: some files are parts of a page that was looked at whole.
"""
import hashlib, json, os, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cn_argument_build as B
import cn_outputs_index as I

L = B.L
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research' / 'cn_chip_policy_20261120' / 'outputs'
LOOKS = ROOT / 'research' / 'looks'
SKIP_DIR = re.compile(r'^(frames|stills|tmp|scratch|archive|node_modules|__pycache__)', re.I)
# (Nov 26, 2026, key rel14) and archive folders (archive/, archive_round2_inputs, ...), which the release holds back as it does
# (cn_public_release.SKIP_DIR, ^archive): round 12 MOVES the old item 18 folder (18_where_the_chips_are) and item 42's old page
# (hongkong_stockpile.*) into their builders' archive/ folders; their pages' looks were recorded at the old paths, and an old base
# file there is no output. Before rel14 the archives read here were the staged repository's earlier builds (A9 item 31: listed,
# not counted) and two old pages of A5 (archive_before_public_20261123).
STAGED = ('A9_repository_and_tracker', '31_source_repository')      # rewritten at every assembly (make_repo.py): its stale looks and failing base files are listed, not counted
RAL = str(Path.home() / '.venvs' / 'memes' / 'bin' / 'python') + ' ' + str(ROOT / 'scripts' / 'render_and_look.py')      # no local path typed: make_repo.py refuses a script copy that holds one
HEAD = ('folder\tDONE.md\tbase files (ok/all)\tquotations in base files\tquotes.tsv files (ok/all)\tquotations in quotes.tsv\tpages and images LOOKED\tSTALE\tNONE'
        '\tchecked_utc')      # gap round 5: the last column, each line's own check time


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def look_index():
    """file path -> list of (key recorded, deps, looked?, rendered_utc, widths) from every LOOK.json."""
    idx = {}
    for lj in LOOKS.glob('*/run-*/LOOK.json'):
        try: r = json.loads(lj.read_text())
        except Exception: continue
        if str(OUT) not in str(r.get('file', '')): continue
        idx.setdefault(r['file'], []).append((r.get('key_sha256'), r.get('with', []), bool(r.get('looked')), str(r.get('rendered_utc', '')), r.get('widths')))
    return idx


def newest_with(f, idx):
    """(--with list, widths) of the newest recorded look (looked) of f, or of its newest render if none was looked at."""
    recs = sorted(idx.get(str(f), []), key=lambda r: (r[2], r[3]))
    return (recs[-1][1], recs[-1][4]) if recs else ([], None)


def look_state(f, idx, as_file=None):
    """as_file: the path under outputs/ whose looks count for f (--root); f's own bytes are hashed."""
    recs = idx.get(str(as_file or f))
    if not recs: return 'NONE'
    fs = sha(f)
    for key, deps, looked, *_ in recs:
        if not looked: continue
        h = hashlib.sha256(); h.update(bytes.fromhex(fs)); ok = True
        for d in deps:
            if not Path(d).is_file(): ok = False; break
            h.update(bytes.fromhex(sha(d)))
        if ok and h.hexdigest() == key: return 'LOOKED'
    return 'STALE'


def refs_for(base):
    refs = B.load_refs()
    refs.setdefault('clip-pottinger', {'kind': 'CLIP', 'label': 'machine transcript', 'addr': '-'})
    for x in sorted(set(base.parent.glob('*refs*.tsv')) | set(base.parent.parent.glob('*refs*.tsv'))):      # beside the base file, or one folder up
        for ln in x.read_text(encoding='utf-8').splitlines():
            if not ln.strip() or ln.startswith('#'): continue
            c = ln.split('\t')
            if len(c) >= 3 and c[1] in B.KIND: refs[c[0]] = {'kind': c[1], 'label': c[2].strip(), 'addr': c[3].strip() if len(c) > 3 else ''}
    return refs


def check_quotes(q):
    n = miss = 0
    for ln in q.read_text(encoding='utf-8').splitlines():
        if not ln.strip() or ln.startswith('#') or '\t' not in ln: continue
        sid, words = [x.strip() for x in ln.split('\t', 1)]
        n += 1
        if (not sid.startswith('clip-') and not (L.P / sid).is_dir()) or len(L.squash(words)) < 6 or not L.has(words, sid): miss += 1
    return n, miss


def read_table(table, head):
    """({folder: line}, why): the lines of the table as it stands; why (not empty) when it is not there, cannot be read, or its head
    line is not head: a run on named folders then cannot keep the other folders' lines and must not write (gap round 5)."""
    try:
        old = table.read_text(encoding='utf-8').split('\n')
    except FileNotFoundError:
        return {}, 'is not there'
    except (OSError, UnicodeDecodeError) as e:
        return {}, f'cannot be read ({e.__class__.__name__})'
    if old[0] != head:
        return {}, f'has another head line than this script writes ({len(old[0].split(chr(9)))} columns, this script {len(head.split(chr(9)))})'
    return {l.split('\t', 1)[0]: l for l in old[1:] if l.strip()}, ''


def write_table(table, head, lines, named):
    """VERIFY.tsv (gap round 4, Dec 1, 2026): without names, the lines of this run; with names, the lines of this run in place of
    the lines of the same folders, every other line kept as it stands, with its own check time (a 'no folder' line only
    replaces, never adds); written to a temporary file beside the table and moved into place. Returns ((lines written, lines
    kept from before), why): why (not empty) when a named run finds the table missing, unreadable or of another head line (gap
    round 5: until then it wrote its own folders only, and the other folders' lines were lost); nothing is written then."""
    new = {l.split('\t', 1)[0]: l for l in lines}
    kept = 0
    if named:
        have, why = read_table(table, head)
        if why:
            return None, why
        kept = len(set(have) - set(new))
        for k, l in new.items():
            if l.split('\t')[1:2] != ['no folder'] or k in have: have[k] = l
        new = have
    tmp = table.parent / f'.{table.name}.{os.getpid()}.tmp'
    tmp.write_text(head + '\n' + ''.join(new[k] + '\n' for k in sorted(new)), encoding='utf-8')
    os.replace(tmp, table)
    return (len(new), kept), ''


def refuse(why):
    """A refusal (gap round 5): one line on standard error, exit 2, nothing written."""
    print('REFUSED: ' + why, file=sys.stderr)
    sys.exit(2)


def main():
    av = sys.argv[1:]; root = OUT; table = OUT / 'VERIFY.tsv'
    if '--root' in av:
        i = av.index('--root')
        if i + 1 >= len(av): sys.exit('--root needs a folder')
        root = Path(av[i + 1]).absolute(); av = av[:i] + av[i + 2:]
    if '--table' in av:
        i = av.index('--table')
        if i + 1 >= len(av): sys.exit('--table needs a file')
        table = Path(av[i + 1]).absolute(); av = av[:i] + av[i + 2:]
    commands = '--commands' in av
    folders = sorted({m.group(1) for r in I.T for f in r[3].split('|') if (m := re.match(r'outputs/(A\d+_[A-Za-z_]+)/', f))})
    names = [a.rstrip('/') for a in av if not a.startswith('--')]      # (gap round 5) 'A13_x/' is the folder A13_x
    other = [a for a in names if a not in folders]
    if other:      # (gap round 5) a line of a folder no run without names checks would be a unit of the gap matrix until the next such run
        refuse(f'{", ".join(other)}: not one of the {len(folders)} folders a run without names checks ({", ".join(folders)}); nothing checked, nothing written')
    if names and root == OUT:
        _, why = read_table(table, HEAD)
        if why:
            refuse(f'{table} {why}: a run on named folders keeps the other folders\' lines and cannot keep them; run without names; nothing checked, nothing written')
    B.load_clip()
    if not B.controls(): sys.exit('controls failed: the checker cannot be trusted')
    want = names or folders
    idx = look_index()
    n_stale = n_staged = 0
    out, fail = [HEAD], 0
    for name in want:
        d = root / name
        t0 = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())      # (gap round 5) the line's own check time: before any file of the folder is read
        if not d.is_dir():
            print(f'{name}: NO FOLDER (under {root})'); fail += 1; out.append('\t'.join([name, 'no folder'] + [''] * (HEAD.count('\t') - 2) + [t0])); continue
        done = (d / 'DONE.md').is_file()
        bases = [p for p in sorted(d.rglob('*_base.txt')) if not any(SKIP_DIR.match(x) for x in p.relative_to(d).parts[:-1])]
        b_ok = b_q = 0; problems = []; staged_bad = 0
        stg = lambda x: x.relative_to(root).parts[:2] == STAGED      # noqa: E731
        for b in bases:
            bad, order, nq, nh = B.check(b.read_text(encoding='utf-8').splitlines(), refs_for(b), need_all=False)
            b_q += nq + nh
            if bad and stg(b): problems.append(f'  base FAILS {b.relative_to(root)} (the staged repository, rebuilt at assembly: not counted): {len(bad)} problem(s), first: {bad[0][:150]}'); staged_bad += 1
            elif bad: problems.append(f'  base FAILS {b.relative_to(root)}: {len(bad)} problem(s), first: {bad[0][:150]}')
            else: b_ok += 1
        qs = [p for p in sorted(d.rglob('quotes*.tsv')) if not any(SKIP_DIR.match(x) for x in p.relative_to(d).parts[:-1])]
        q_ok = q_n = 0
        for q in qs:
            n, miss = check_quotes(q); q_n += n
            if (miss or n == 0) and stg(q): problems.append(f'  quotes FAIL {q.relative_to(root)} (the staged repository: not counted): {miss} of {n} not found'); staged_bad += 1
            elif miss or n == 0: problems.append(f'  quotes FAIL {q.relative_to(root)}: {miss} of {n} not found' if n else f'  quotes EMPTY {q.relative_to(root)}')
            else: q_ok += 1
        st = {'LOOKED': [], 'STALE': [], 'NONE': []}
        for f in sorted(d.rglob('*')):
            if f.is_file() and f.suffix.lower() in ('.html', '.png', '.jpg', '.jpeg', '.webp', '.svg') and not any(SKIP_DIR.match(x) for x in f.relative_to(d).parts[:-1]):
                st[look_state(f, idx, OUT / f.relative_to(root))].append(f)
        bad_here = (not done) or b_ok + q_ok + staged_bad != len(bases) + len(qs)      # (rel12) a failure inside the staged repository is listed, not counted
        fail += bad_here
        print(f'{name}: DONE.md {"yes" if done else "MISSING"} | base files {b_ok}/{len(bases)} ok ({b_q} quotations and statements) | quotes.tsv {q_ok}/{len(qs)} ok ({q_n} quotations) | looks: {len(st["LOOKED"])} looked, {len(st["STALE"])} stale, {len(st["NONE"])} none')
        for p in problems: print(p)
        for f in st['STALE']:
            staged = f.relative_to(root).parts[:2] == STAGED
            n_staged += staged; n_stale += not staged
            print(f'  STALE look: {f.relative_to(root)}' + (' (the staged repository: not counted)' if staged else ''))
            if commands and not staged:
                w, wd = newest_with(OUT / f.relative_to(root), idx)
                print(f'    again: {RAL} {OUT / f.relative_to(root)}' + (' --with ' + ' '.join(w) if w else '') + ((' --widths ' + (wd if isinstance(wd, str) else ','.join(str(x) for x in wd)) + ' --max-tiles 60') if wd else '')      # Dec 1, 2026: the list was printed as [390, 1280], which the look tool refuses; the default of 8 tiles cuts a long page
                      + '; open every screenshot; then the same file and --with list with --looked --saw N --note "..."')
        for f in st['NONE']: print(f'  no look:    {f.relative_to(root)}')
        out.append(f'{name}\t{"yes" if done else "MISSING"}\t{b_ok}/{len(bases)}\t{b_q}\t{q_ok}/{len(qs)}\t{q_n}\t{len(st["LOOKED"])}\t{len(st["STALE"])}\t{len(st["NONE"])}\t{t0}')
    if root == OUT:
        got, why = write_table(table, out[0], out[1:], bool(names))
        if why:      # the table went missing or changed its form while this run checked
            refuse(f'{table} {why}: a run on named folders keeps the other folders\' lines and cannot keep them; run without names; nothing written')
        n_lines, n_kept = got
        print(f'wrote {table}: {n_lines} folder line(s)' + (f', {n_kept} of them kept as they stood (not checked in this run), each with its own check time' if names else ''))
    print(f'\n{len(want)} folder(s) checked; {fail} with something missing or failing; {n_stale} STALE look(s) outside outputs/{"/".join(STAGED)}'
          + (f' ({n_staged} in it, not counted)' if n_staged else '') + ('' if root == OUT else f' (root {root})'))
    sys.exit(1 if fail or n_stale else 0)


if __name__ == '__main__':
    main()
