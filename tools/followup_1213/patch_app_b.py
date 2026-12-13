# -*- coding: utf-8 -*-
"""แพตช์หน้าเว็บรอบ 2 (13 ธ.ค. 2026 · ผู้ใช้อนุมัติ ก + ค): ใช้ซ้ำได้ถ้า app.html ถูกเขียนทับ — รันหลัง patch_app.py
  ก) LINE "ส่งสรุปยอดแล้ว รอโอน" (pay / pz) ตามได้ 3 รอบก่อนปิดเคส — ปุ่ม "ตามแล้ว" ใช้เลขเดียวกับ build_pay.FU_MAX_PAY
  ค) คู่มือแท็ก/โน้ต: ห้องที่ลูกค้ากดปุ่มอย่างเดียว ติดแท็กสถานะก็ครบ (tn_update.py ไม่ใส่ห้องพวกนี้ในรายการ)
ใช้:  python3 tools/followup_1213/patch_app_b.py app.html app.html && cp app.html index.html
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()


def once(old, new, label):
    global s
    if new in s and old not in s:
        print('ข้าม (แก้แล้ว):', label); return
    assert s.count(old) >= 1, 'ไม่เจอ: ' + label
    s = s.replace(old, new, 1)
    print('แก้แล้ว:', label)


# ก) ปุ่ม "ตามแล้ว" — เลขรอบตามช่องทาง/หมวด
once("function puRows(k){",
     "const puFuMax=K=>((K==='pay'||K==='pz')&&CH==='line')?3:2;   /* ต้องตรงกับ build_pay.FU_MAX / FU_MAX_PAY */\nfunction puRows(k){",
     'puFuMax')
once("if((o.nfu||0)+1>=2){o.g='X';o.flags=o.flags.concat(['ตามครบ 2 รอบแล้ว ลูกค้าไม่ตอบ (รวมที่กดตามแล้ว)']);}",
     "if((o.nfu||0)+1>=puFuMax(K)){o.g='X';o.flags=o.flags.concat(['ตามครบ '+((o.nfu||0)+1)+' รอบแล้ว ลูกค้าไม่ตอบ (รวมที่กดตามแล้ว)']);}",
     'ปุ่มตามแล้ว')
# ก) คำอธิบายหมวดของรายการตามโอน (PU_GD = ข้อความชุดแรกในไฟล์)
once("ตามครบ 2 รอบแล้วยังเงียบ 7 วัน = ปิดเคสให้อัตโนมัติ", "ตามครบ 2 รอบ (LINE 3 รอบ) แล้วยังเงียบ 7 วัน = ปิดเคสให้อัตโนมัติ", 'คำอธิบาย F')
once("ตามครบ 2 รอบแล้วลูกค้าไม่ตอบ · หรือแอดมินย้ายเอง", "ตามครบ 2 รอบ (LINE 3 รอบ) แล้วลูกค้าไม่ตอบ · หรือแอดมินย้ายเอง", 'คำอธิบาย X')
# ค) คู่มือกลุ่ม Tx
once(" Tx:'ติดแท็กไว้แล้วแต่ยังไม่มีโน้ต — ",
     " Tx:'ติดแท็กไว้แล้วแต่ยังไม่มีโน้ต (ห้องที่ลูกค้ากดปุ่มอย่างเดียว ไม่ได้พิมพ์ ติดแท็กสถานะก็ครบ ไม่อยู่ในรายการนี้) — ",
     'คู่มือ Tx')
open(dst, 'w', encoding='utf-8').write(s)
