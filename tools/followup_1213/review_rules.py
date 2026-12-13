# -*- coding: utf-8 -*-
"""ทบทวนค่ากฎ Follow up (13 ธ.ค. 2026) จากแชทจริงทั้งปี — พิมพ์แต่ตัวเลข ไม่พิมพ์ชื่อ/ข้อความลูกค้า
รันจาก root ของ repo หลัง unpack.py:  python3 tools/followup_1213/review_rules.py   (np/sp: python3 -c "exec(open(...).read()); main_np()")
1) FU_MAX: ถ้าปิดเคสเมื่อ "ตามครบ K รอบ + ลูกค้าเงียบ 7 วันหลังรอบสุดท้าย" จะปิดกี่ห้อง และในนั้นกี่ห้องที่โอนทีหลัง (ปิดผิด)
2) กองเกิน 90 วัน: ห้องที่ส่งสรุปยอดแล้วยังไม่โอนครบ 90 วัน — โอนทีหลังกี่ห้อง / ลูกค้ากลับมาพิมพ์กี่ห้อง
"""
import sys, os, json, glob, gc, collections, datetime
sys.path.insert(0, os.getcwd())
import build_pay as B

DAY = 1440


def load():
    TH = {}
    th = {}
    for p in sorted(glob.glob('src/fb_*.json')):
        mo = p[-12:-5]; f = json.load(open(p, encoding='utf-8')); t = B.tx_of(f['dict']); b = B.base(mo)
        for c in f['chats']:
            e = th.setdefault(str(c[19]), {'m': []})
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
            e = th.setdefault(str(c[19]), {'m': []})
            for m in c[18]:
                s = str(t(m[2])).strip()
                if B.SYS.search(s): continue
                e['m'].append((b + m[0], m[1] if m[1] in (0, 1) else 2, s))
    del ig; gc.collect(); TH['ig'] = th
    th = {}
    for p in sorted(glob.glob('src/line_*.json')):
        mo = p[-12:-5]; f = json.load(open(p, encoding='utf-8')); t = B.tx_of(f['dict']); y = int(mo[:4])
        for r in f['rooms']:
            e = th.setdefault(r['id'], {'m': []})
            for m in r['tr']:
                try: ts = int((datetime.datetime(y, int(m[0][:2]), int(m[0][3:5]), int(m[0][6:8]), int(m[0][9:11])) - B.T0).total_seconds() // 60)
                except Exception: continue
                w = m[1]; e['m'].append((ts, 0 if w == 'C' else (2 if w == 'B' else 1), str(t(m[2])).strip()))
        del f; gc.collect()
    TH['line'] = th
    for th in TH.values():
        for e in th.values(): e['m'].sort(key=lambda x: x[0])
    return TH


def main():
    F = json.load(open('src/followup.json', encoding='utf-8'))
    agg = json.load(open('src/agg.json', encoding='utf-8')); END = {'fb': agg.get('v4end'), 'ig': agg.get('v4end')}; del agg
    END['line'] = int((datetime.datetime.strptime(F['lend'], '%Y-%m-%d %H:%M') - B.T0).total_seconds() // 60)
    TH = load()
    B.NEW = True; B.PAYSMP = None; B.FU_MAX = 99; B.FU_MAX_PAY = {}   # อ่านสถานะดิบ ไม่ให้กฎปิดเองทำงาน
    KS = (1, 2, 3, 4)
    res = {ch: {k: collections.Counter() for k in KS} for ch in TH}
    old = {ch: collections.Counter() for ch in TH}
    fudist = {ch: collections.Counter() for ch in TH}     # ห้องที่โอน: โอนหลังตามรอบที่เท่าไร
    for ch, th in TH.items():
        end = END[ch]
        for tid, e in th.items():
            ms = e['m']
            if not ms or not any(x[1] == 0 for x in ms): continue
            QS = B.qset(ms)
            if not any(ms[i][1] != 0 for i in QS): continue
            pidx = B.paid_idx(ms); ptimes = [ms[i][0] for i in pidx]
            # จุดที่ต้องลองตัด: หลังข้อความแอดมินทุกครั้ง + 7 วัน และ +90 วันหลังทุกการส่งสรุปยอด
            adm = [x[0] for x in ms if x[1] == 1]
            cuts7 = sorted({t + B.FU_DUE + 1 for t in adm if t + B.FU_DUE + 1 <= end})
            # FU_MAX: หาเวลาแรกที่แต่ละ K จะปิด
            first = {}
            for c in cuts7:
                if len(first) == len(KS): break
                r, why = B.judge(ms, c, cut=c)
                if not r or why in ('paid', 'paid_fu'): continue
                if r['g'] in B.TODO and r['due'] == 1:
                    for k in KS:
                        if k not in first and r['nfu'] >= k: first[k] = (c, r['fus'][-1])
            for k, (c, lastfu) in first.items():
                R = res[ch][k]; R['closed'] += 1
                later = [p for p in ptimes if p > c]
                cl = [x for x in ms if x[0] > c and x[1] == 0 and B.real(x[2])]
                adm_after = [x for x in ms if x[0] > c and x[1] == 1]
                if later:
                    R['paid_later'] += 1
                    # โอนเองโดยลูกค้าทักกลับมาก่อน (ระบบเปิดเคสคืนเองอยู่แล้ว) หรือแอดมินตามต่อก่อนลูกค้าทัก
                    fc = cl[0][0] if cl else None; fa = adm_after[0][0] if adm_after else None
                    if fc is not None and fc <= later[0] and (fa is None or fc <= fa): R['paid_after_cust_came_back'] += 1
                    elif fa is not None and fa < later[0]: R['paid_after_more_fu'] += 1
                    else: R['paid_no_contact'] += 1
                    if later[0] - c <= 30 * DAY: R['paid_within_30d'] += 1
                elif cl: R['cust_came_back_no_pay'] += 1
            # กองเกิน 90 วัน: ตัดที่ (ส่งสรุปยอดครั้งสุดท้าย + 90 วัน)
            for i in sorted(QS):
                if ms[i][1] == 0: continue
                c = ms[i][0] + 90 * DAY
                if c > end: continue
                r, why = B.judge(ms, c, cut=c)
                if not r or why in ('paid', 'paid_fu'): continue
                if r['wait'] < 90: continue
                O = old[ch]; O['aged90'] += 1
                later = [p for p in ptimes if p > c]
                cl = [x for x in ms if x[0] > c and x[1] == 0 and B.real(x[2])]
                if later: O['paid_later'] += 1
                if later and later[0] - c <= 60 * DAY: O['paid_within_60d'] += 1
                if cl: O['cust_came_back'] += 1
                break
            # ห้องที่โอน (รอบสุดท้ายที่จ่าย): ตามไปกี่รอบก่อนโอน
            if pidx:
                r, why = B.judge(ms, ms[pidx[-1]][0], cut=ms[pidx[-1]][0])
                r2, why2 = B.judge(ms, end)
                if why2 in ('paid', 'paid_fu') and r2: fudist[ch][min(len(r2['fu']), 4)] += 1
        print(ch, 'done', file=sys.stderr)
    out = {'fu': {ch: {k: dict(v) for k, v in d.items()} for ch, d in res.items()}, 'old90': {ch: dict(v) for ch, v in old.items()},
           'paid_by_nfu': {ch: dict(v) for ch, v in fudist.items()}}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()


def main_np():
    """รายการ "แอดมินตอบแล้ว ยังไม่ส่งสรุปยอด" (np = แนบตัวอย่างแล้ว · sp = ยังไม่แนบ): ปิดเมื่อตามครบ K รอบ → ภายหลังได้สรุปยอด/โอนกี่ห้อง"""
    F = json.load(open('src/followup.json', encoding='utf-8'))
    agg = json.load(open('src/agg.json', encoding='utf-8')); END = {'fb': agg.get('v4end'), 'ig': agg.get('v4end')}; del agg
    END['line'] = int((datetime.datetime.strptime(F['lend'], '%Y-%m-%d %H:%M') - B.T0).total_seconds() // 60)
    TH = load()
    B.NEW = True; B.FU_MAX = 99
    KS = (1, 2, 3, 4)
    res = {}
    for smp in (True, False):
        for ch, th in TH.items():
            end = END[ch]; R0 = res.setdefault(('np' if smp else 'sp') + '_' + ch, {k: collections.Counter() for k in KS})
            for tid, e in th.items():
                ms = e['m']
                if not ms or not any(x[1] == 0 for x in ms): continue
                adm = [x[0] for x in ms if x[1] == 1]
                if not adm: continue
                cuts7 = sorted({t + B.FU_DUE + 1 for t in adm if t + B.FU_DUE + 1 <= end})
                first = {}
                for c in cuts7:
                    if len(first) == len(KS): break
                    r, why = B.judge_np(ms, c, cut=c, need_smp=smp)
                    if not r: continue
                    if r['g'] in ('A', 'B') and r['due'] == 1:
                        for k in KS:
                            if k not in first and r['nfu'] >= k: first[k] = c
                if not first: continue
                QS = B.qset(ms); pidx = B.paid_idx(ms)
                prog = sorted([ms[i][0] for i in QS if ms[i][1] != 0] + [ms[i][0] for i in pidx])
                for k, c in first.items():
                    R = R0[k]; R['closed'] += 1
                    later = [p for p in prog if p > c]
                    cl = [x for x in ms if x[0] > c and x[1] == 0 and B.real(x[2])]
                    adm_after = [x for x in ms if x[0] > c and x[1] == 1]
                    if later:
                        R['progressed'] += 1
                        fc = cl[0][0] if cl else None; fa = adm_after[0][0] if adm_after else None
                        if fc is not None and fc <= later[0] and (fa is None or fc <= fa): R['after_cust_came_back'] += 1
                        elif fa is not None and fa < later[0]: R['after_more_fu'] += 1
                        else: R['no_contact'] += 1
                        if any(p > c for p in [ms[i][0] for i in pidx]): R['paid_later'] += 1
                    elif cl: R['cust_came_back_no_progress'] += 1
            print(ch, smp, 'done', file=sys.stderr)
    print(json.dumps({k: {kk: dict(vv) for kk, vv in v.items()} for k, v in res.items()}, ensure_ascii=False, indent=1))
