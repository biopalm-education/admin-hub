# -*- coding: utf-8 -*-
"""ตัวเช็ก: แชทที่ระบบนับว่า "ส่งสรุปยอดแล้ว ยังไม่โอน" แต่ลูกค้ามีชื่ออยู่ในชีตคำตอบแบบฟอร์มลงทะเบียน (13 ธ.ค. 2026)

ฟอร์มลงทะเบียน = "Qn_YYYY_สมัครเรียน Onsite & Online" ของบัญชี admin@biopalmedu.com (ฟอร์มใหม่ทุกไตรมาส ลิงก์จึงเปลี่ยนทุก ~3 เดือน)
ใครกรอกฟอร์มแล้วแต่ยังค้างในรายการ "ยังไม่โอน" = ระบบพลาด (ไม่มีสลิปจากบอท และแอดมินไม่ได้ส่งฟอร์มในแชทนั้น)

ใช้ (หลัง unpack.py ที่ root ของ repo):
    python3 tools/followup_1213/regcheck.py <Qx.xlsx> [<Qy.xlsx> ...] [--apply] [--out รายงาน.json]
      ไม่ใส่ --apply = รายงานตัวเลขอย่างเดียว ไม่แก้ไฟล์
      --apply        = ติดป้าย "พบในฟอร์มลงทะเบียน …" ให้แถวในรายการ pay / pz ของ src/followup.json (ไม่ย้ายหมวด แอดมินเช็กยอดเอง)
      --out          = เขียนรายการที่จับคู่ได้ (รหัสห้อง + เหตุผล + แถวฟอร์ม) ลงไฟล์ — มีข้อมูลส่วนตัว เก็บนอก repo เท่านั้น

จับคู่ยังไง (ฟอร์มต้องส่งหลังการ์ดสรุปยอดใบแรกของรอบ −1 วัน และไม่เกิน 60 วัน):
  แน่น     เบอร์โทร / อีเมลที่ลูกค้าพิมพ์ในแชท ตรงกับฟอร์ม · หรือชื่อแชทตรงทั้งชื่อและนามสกุลในฟอร์ม
  กลาง     ชื่อแชทตรงบางส่วน (ชื่อ / นามสกุล / ชื่อเล่น / อีเมล / Line ID) + รหัสคอร์ส G### ในการ์ดตรงกับฟอร์ม และเข้าได้แถวเดียว
  อ่อน     ชื่อตรงบางส่วนอย่างเดียว — นับในรายงาน ไม่ติดป้าย
ข้อจำกัด: ชื่อ FB มักเป็นชื่อผู้ปกครองหรือภาษาอังกฤษ ส่วนฟอร์มเป็นชื่อนักเรียนภาษาไทย → จับได้ไม่ครบ (ตัวเลขนี้คือขั้นต่ำของความพลาด)
log พิมพ์แต่ตัวเลข (repo public) · ห้าม commit ไฟล์ฟอร์มหรือไฟล์ --out
"""
import sys, os, re, json, glob, gc, datetime, collections
sys.path.insert(0, os.getcwd())
import build_pay as B

DAY = 1440
WIN_BEFORE, WIN_AFTER = 1 * DAY, 60 * DAY
FLAG = 'พบในฟอร์มลงทะเบียน %s (เช็กยอด ถ้าโอนแล้วกด "โอนแล้ว")'
PH = re.compile(r'(?<!\d)(?:\+?66|0)[\s-]?[689]\d[\s-]?\d{3}[\s-]?\d{4}(?!\d)')
EM = re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+')
CODE = re.compile(r'\bG\s?(\d{3})\b', re.I)
TITLE = re.compile(r'^(?:นาย|นางสาว|นาง|น\.ส\.|ด\.ช\.|ด\.ญ\.|เด็กชาย|เด็กหญิง|mr\.?|mrs\.?|ms\.?|miss)\s*', re.I)
NONLET = re.compile(r'[^a-z฀-๿]+')


def phone_key(s):
    d = re.sub(r'\D', '', str(s or ''))
    if d.startswith('66') and len(d) == 11: d = '0' + d[2:]
    return d[-9:] if len(d) >= 9 else ''


def toks(s, n=3):
    s = TITLE.sub('', str(s or '').strip().lower())
    return {t for t in NONLET.split(s) if len(t) >= n}


def flat(s):
    return NONLET.sub('', TITLE.sub('', str(s or '').strip().lower()))


# ---------------- ฟอร์ม ----------------
def _ts(v):
    if isinstance(v, datetime.datetime): return v
    if isinstance(v, (int, float)):                       # serial date ของ Excel
        return datetime.datetime(1899, 12, 30) + datetime.timedelta(days=float(v))
    v = str(v or '').strip()
    for f in ('%Y-%m-%d %H:%M:%S', '%m/%d/%Y %H:%M:%S', '%d/%m/%Y %H:%M:%S', '%Y-%m-%d %H:%M'):
        try: return datetime.datetime.strptime(v.split('.')[0], f)
        except ValueError: pass
    return None


def load_forms(paths):
    """อ่าน xlsx ที่ export จากชีตคำตอบ (แท็บ Form Responses) ด้วย openpyxl — ไม่ใช้ pandas (รอบอัปเดตบน Actions ลงแค่ openpyxl)"""
    import openpyxl
    rows = []
    for p in paths:
        q = re.search(r'Q[1-4]', os.path.basename(p)); q = q.group(0) if q else os.path.basename(p)
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        sh = next((n for n in wb.sheetnames if 'Form Responses' in n or 'การตอบกลับ' in n), wb.sheetnames[0])
        it = wb[sh].iter_rows(values_only=True)
        try: cols = [str(c or '').strip() for c in next(it)]
        except StopIteration: continue
        def col(*keys, exact=False):
            for i, c in enumerate(cols):
                if any((c == k) if exact else (k in c) for k in keys): return i
            return None
        its = col('Timestamp', 'ประทับเวลา'); its = 0 if its is None else its
        ie1, ie2 = col('Email Address', 'ที่อยู่อีเมล'), col('ระบุ Email')
        inick, ifirst, ilast = col('ชื่อเล่น'), col('ชื่อ', exact=True), col('นามสกุล', exact=True)
        iline, iphone = col('Line ID', 'ID Line'), col('เบอร์โทร')
        icodes = [i for i, c in enumerate(cols) if 'รหัสคอร์ส' in c]
        for v in it:
            g = lambda i: (str(v[i]).strip() if i is not None and i < len(v) and v[i] is not None else '')
            ts = _ts(v[its] if its < len(v) else None)
            if not ts: continue
            mi = int((ts.replace(tzinfo=None) - B.T0).total_seconds() // 60)
            first, last, nick = g(ifirst), g(ilast), g(inick)
            emails = {e.lower() for e in (g(ie1), g(ie2)) if '@' in e}
            codes = set()
            for i in icodes: codes |= set(CODE.findall(g(i)))
            rows.append(dict(q=q, t=mi, first=flat(first), last=flat(last), nick=flat(nick),
                             ftok=toks(first) | toks(last), ntok=toks(nick, 2), emails=emails,
                             eloc={e.split('@')[0] for e in emails}, line=flat(g(iline)), phone=phone_key(g(iphone)), codes=codes))
        wb.close()
    return rows


# ---------------- แชท ----------------
def load_threads():
    TH = {}
    th = {}
    for p in sorted(glob.glob('src/fb_*.json')):
        mo = p[-12:-5]; f = json.load(open(p, encoding='utf-8')); t = B.tx_of(f['dict']); b = B.base(mo)
        for c in f['chats']:
            e = th.setdefault(str(c[19]), {'n': '', 'm': []}); e['n'] = c[0] or e['n']
            for m in c[18]:
                s = str(t(m[2])).strip()
                if B.SYS.search(s): continue
                e['m'].append((b + m[0], m[1] if m[1] in (0, 1) else 2, s))
        del f; gc.collect()
    TH['fb'] = th
    ig = json.load(open('src/ig_all.json', encoding='utf-8')); t = B.tx_of(ig['dict']); th = {}
    for mo in sorted(ig['months']):
        b = B.base(mo)
        for c in ig['months'][mo]['leads']:
            e = th.setdefault(str(c[19]), {'n': '', 'm': []}); e['n'] = c[0] or e['n']
            for m in c[18]:
                s = str(t(m[2])).strip()
                if B.SYS.search(s): continue
                e['m'].append((b + m[0], m[1] if m[1] in (0, 1) else 2, s))
    del ig; gc.collect(); TH['ig'] = th
    th = {}
    for p in sorted(glob.glob('src/line_*.json')):
        mo = p[-12:-5]; f = json.load(open(p, encoding='utf-8')); t = B.tx_of(f['dict']); y = int(mo[:4])
        for r in f['rooms']:
            e = th.setdefault(r['id'], {'n': '', 'm': []}); e['n'] = r.get('n') or e['n']
            for m in r['tr']:
                try: ts = int((datetime.datetime(y, int(m[0][:2]), int(m[0][3:5]), int(m[0][6:8]), int(m[0][9:11])) - B.T0).total_seconds() // 60)
                except Exception: continue
                w = m[1]; e['m'].append((ts, 0 if w == 'C' else (2 if w == 'B' else 1), str(t(m[2])).strip()))
        del f; gc.collect()
    TH['line'] = th
    for th in TH.values():
        for e in th.values(): e['m'].sort(key=lambda x: x[0])
    return TH


def unpaid_rounds(TH):
    """ห้องที่การ์ดสรุปยอดใบล่าสุดยังไม่มีสลิป/ฟอร์มตามมา (= ระบบนับว่ายังไม่โอน) — คืนข้อมูลที่ใช้จับคู่"""
    B.NEW = True
    out = []
    for ch, th in TH.items():
        for tid, e in th.items():
            ms = e['m']
            if not ms: continue
            QS = sorted(i for i in B.qset(ms) if ms[i][1] != 0)
            if not QS: continue
            pidx = B.paid_idx(ms); last_paid = pidx[-1] if pidx else -1
            open_q = [i for i in QS if i > last_paid]
            if not open_q: continue
            cust = ' '.join(x[2] for x in ms if x[1] == 0)
            codes = set()
            for i in open_q: codes |= set(CODE.findall(ms[i][2]))
            out.append(dict(ch=ch, tid=tid, t0=ms[open_q[0]][0], t1=ms[open_q[-1]][0], codes=codes,
                            ntok=toks(e['n']), nflat=flat(e['n']),
                            phones={phone_key(p) for p in PH.findall(cust)} - {''},
                            emails={x.lower() for x in EM.findall(cust)}))
    return out


def match(u, F):
    """คืน (rank, ระดับ, แถวฟอร์ม, เหตุผล) ที่ดีที่สุด · ชื่อบางส่วน+รหัสคอร์สที่เข้าได้หลายแถว = อ่อน (กันจับผิดคน)"""
    cand = []
    for f in F:
        if not (u['t0'] - WIN_BEFORE <= f['t'] <= u['t0'] + WIN_AFTER): continue
        why = []
        if f['phone'] and f['phone'] in u['phones']: why.append('เบอร์โทร')
        if u['emails'] & f['emails']: why.append('อีเมล')
        full = bool(f['first'] and f['last'] and (f['first'] + f['last'] == u['nflat'] or
                                                    (f['first'] in u['ntok'] and f['last'] in u['ntok'])))
        part = bool(u['ntok'] & (f['ftok'] | f['ntok'])) or any(len(t) >= 5 and (any(t in l for l in f['eloc']) or (f['line'] and t in f['line'])) for t in u['ntok'])
        course = bool(u['codes'] & f['codes'])
        if why or full: rank, lvl = 3, 'แน่น'; why += ['ชื่อ-นามสกุล'] if full else []
        elif part and course: rank, lvl = 2, 'กลาง'; why += ['ชื่อบางส่วน', 'รหัสคอร์ส']
        elif part: rank, lvl = 1, 'อ่อน'; why += ['ชื่อบางส่วน']
        else: continue
        cand.append((rank, lvl, f, why))
    if not cand: return None
    cand.sort(key=lambda c: (-c[0], abs(c[2]['t'] - u['t0'])))
    best = cand[0]
    if best[0] == 2 and sum(1 for c in cand if c[0] == 2) > 1:
        best = (1, 'อ่อน', best[2], best[3] + ['เข้าได้หลายแถว'])
    return best


def main():
    args = [a for a in sys.argv[1:]]
    apply = '--apply' in args
    outp = args[args.index('--out') + 1] if '--out' in args else None
    paths = [a for a in args if a.lower().endswith('.xlsx')]
    if not paths: print(__doc__); sys.exit(1)
    F = load_forms(paths)
    print('ฟอร์ม', len(F), 'แถว ·', ', '.join('%s %d' % (q, n) for q, n in sorted(collections.Counter(f['q'] for f in F).items())))
    TH = load_threads()
    U = unpaid_rounds(TH); del TH; gc.collect()
    fmin = min(f['t'] for f in F) if F else 0
    U = [u for u in U if u['t0'] >= fmin - WIN_BEFORE]               # เฉพาะรอบที่ฟอร์มชุดนี้ครอบคลุม
    FU = json.load(open('src/followup.json', encoding='utf-8'))
    listed = {}
    for k in ('pay', 'pz'):
        for ch, L in FU.get(k, {}).items():
            for r in L:
                if r[2] in B.TODO and 1 <= r[3] < 90: listed[(ch, str(r[0]))] = k
    stat = collections.defaultdict(collections.Counter); found = []
    for u in U:
        key = (u['ch'], u['tid']); onlist = key in listed
        S = stat[u['ch']]; S['ยังไม่โอน (ทั้งช่วง)'] += 1
        if onlist: S['อยู่ในรายการตอนนี้'] += 1
        m = match(u, F)
        if not m: continue
        S['ฟอร์ม·' + m[1]] += 1
        if onlist: S['ในรายการ·' + m[1]] += 1
        found.append(dict(ch=u['ch'], tid=u['tid'], level=m[1], why=m[3], q=m[2]['q'], days=round((m[2]['t'] - u['t0']) / DAY, 1), onlist=onlist))
    print(json.dumps({ch: dict(v) for ch, v in stat.items()}, ensure_ascii=False))
    if outp:
        json.dump(found, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if apply:
        hit = {(x['ch'], x['tid']): x for x in found if x['onlist'] and x['level'] in ('แน่น', 'กลาง')}
        n = 0
        for k in ('pay', 'pz'):
            for ch, L in FU.get(k, {}).items():
                for r in L:
                    x = hit.get((ch, str(r[0])))
                    r[16] = [f for f in (r[16] or []) if not f.startswith('พบในฟอร์มลงทะเบียน')]
                    if x: r[16].append(FLAG % x['q']); n += 1
        FU['regcheck'] = {'at': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).strftime('%Y-%m-%d %H:%M'),
                          'forms': sorted({f['q'] for f in F}), 'stat': {ch: dict(v) for ch, v in stat.items()}}
        json.dump(FU, open('src/followup.json.tmp', 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
        os.replace('src/followup.json.tmp', 'src/followup.json')
        print('ติดป้าย', n, 'แถว')


if __name__ == '__main__':
    main()
