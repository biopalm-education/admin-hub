# -*- coding: utf-8 -*-
"""ข้อ 2 (14 ธ.ค. 2026) — การ์ด "ปลุกครั้งเดียว": แชทที่แอดมินยังไม่ตอบและรอเกิน 90 วัน แยกออกจากการ์ด 30+
  · การ์ด/ช่อง 30+ เหลือ 30–89 วัน (เป้า 0 ดูได้จริง) · กอง 90+ = การ์ดแยก ไม่ย้ายออกอัตโนมัติ
    (ทั้งปีไปตอบหลัง 90 วันแล้วยังปิดได้ 8 ห้อง — review_rules.py) · แอดมินตอบแล้วห้องออกเอง
  · ▲▼ ของการ์ด 30–89 ใช้ hist ช่องใหม่ท้ายแถว [.., fb90, ig90, ln90] (build_fu.py) — แถวเก่าไม่มี = ไม่แสดง ▲▼

ใช้:  python3 tools/followup_1213/patch_app_c.py app.html <out.html>
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()


def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        raise SystemExit('pattern x%d (want %d): %s' % (c, n, a[:90]))
    s = s.replace(a, b)


# ---- CSS: 4 การ์ด ----
rep(".fucards.c3{grid-template-columns:repeat(3,minmax(0,1fr))} @media(max-width:760px){.fucards.c3{grid-template-columns:1fr}}",
    ".fucards.c3{grid-template-columns:repeat(3,minmax(0,1fr))} @media(max-width:760px){.fucards.c3{grid-template-columns:1fr}}\n"
    ".fucards.c4{grid-template-columns:repeat(4,minmax(0,1fr))} @media(max-width:1000px){.fucards.c4{grid-template-columns:repeat(2,minmax(0,1fr))}} @media(max-width:620px){.fucards.c4{grid-template-columns:1fr}}\n"
    ".fucard.wake{border-color:#AFA9EC} .fucard.wake .v{color:#534AB7}")

# ---- ช่วงวัน ----
rep("function fuInB(o,b){return b==='all'?true:(b==='7'?(o.wait>=7&&o.wait<30):(b==='30'?o.wait>=30:o.wait<7));}",
    "function fuInB(o,b){return b==='all'?true:(b==='7'?(o.wait>=7&&o.wait<30):(b==='30'?(o.wait>=30&&o.wait<90):(b==='90'?o.wait>=90:o.wait<7)));}")
rep("(FU_B==='30'?'ค้าง30วันขึ้นไป':(FU_B==='all'?'ทุกช่วง':'ค้าง7-29วัน'))",
    "(FU_B==='30'?'ค้าง30-89วัน':(FU_B==='90'?'ปลุกครั้งเดียว-90วันขึ้นไป':(FU_B==='all'?'ทุกช่วง':(FU_B==='0'?'ยังไม่ถึง7วัน':'ค้าง7-29วัน'))))")
rep(" const bl=FU_B==='all'?'ทุกช่วงเวลา':(FU_B==='30'?'ค้าง 30 วันขึ้นไป':(FU_B==='0'?'ยังไม่ถึง 7 วัน':'ค้าง 7–29 วัน'));",
    " const bl=FU_B==='all'?'ทุกช่วงเวลา':(FU_B==='30'?'ค้าง 30–89 วัน':(FU_B==='90'?'ปลุกครั้งเดียว (รอ 90 วันขึ้นไป)':(FU_B==='0'?'ยังไม่ถึง 7 วัน':'ค้าง 7–29 วัน')));")

# ---- Follow up › บอทตอบ: การ์ด 30–89 + ปลุกครั้งเดียว ----
rep(" const c90=base.filter(o=>o.wait>=90).length;\n const cards=fuModeBar()+`<div class=\"fucards c3\">`+",
    " const c90=base.filter(o=>fuInB(o,'90')).length;\n"
    " const i90=CH==='ig'?8:(LN?9:7), p30=prevH&&prevH[i90]!=null&&prevH[hi+1]!=null?prevH[hi+1]-prevH[i90]:null;\n"
    " const cards=fuModeBar()+`<div class=\"fucards c4\">`+")
rep("card('30','risk',gl+' · 30 วันขึ้นไป',c30,(c90?'ในนี้เกิน 90 วัน '+nf(c90)+' แชท (ส่งข้อความปลุกครั้งเดียวแล้วย้ายไปไม่ต้องตาม) · ':'')+(FU_G==='skip'?'':'เป้าหมาย = 0 · ')+(LN?'ตอบแล้วแชทจะหายเมื่อดึงข้อมูล LINE เดือนถัดไป':'ตอบแล้วแชทจะหายจากรายการในรอบอัปเดตถัดไป'),noD?'':dd(c30,prevH&&prevH[hi+1]))+",
    "card('30','risk',gl+' · 30–89 วัน',c30,(FU_G==='skip'?'':'เป้าหมาย = 0 · ')+(LN?'ตอบแล้วแชทจะหายเมื่อดึงข้อมูล LINE เดือนถัดไป':'ตอบแล้วแชทจะหายจากรายการในรอบอัปเดตถัดไป'),noD?'':dd(c30,p30))+\n"
    "  card('90','wake',gl+' · '+(FU_G==='skip'?'90 วันขึ้นไป':'ปลุกครั้งเดียว (90 วันขึ้นไป)'),c90,FU_G==='skip'?'ลูกค้าทักล่าสุดเกิน 90 วัน':'ลูกค้ารอเกิน 90 วัน · ส่งข้อความปลุกครั้งเดียวเป็นชุด แอดมินตอบแล้วแชทออกจากรายการเอง · ไม่ย้ายออกอัตโนมัติ (ปีนี้ไปตอบหลัง 90 วันแล้วยังปิดได้ 8 ห้อง)','')+")

# ---- ภาพรวม › แชทที่แอดมินยังไม่ตอบ: 4 ช่วง ----
rep("const AGEB=[['0','ยังไม่ถึง 7 วัน','#B4B2A9'],['7','7–29 วัน','var(--warn-bar)'],['30','30 วันขึ้นไป','var(--risk)']];",
    "const AGEB=[['0','ยังไม่ถึง 7 วัน','#B4B2A9'],['7','7–29 วัน','var(--warn-bar)'],['30','30–89 วัน','var(--risk)'],['90','ปลุกครั้งเดียว (90 วันขึ้นไป)','#7F77DD']];")
rep("const ageIx=w=>w<7?0:(w<30?1:2);", "const ageIx=w=>w<7?0:(w<30?1:(w<90?2:3));")
rep("function pendSum(ch,all){const o={n:0,b:[0,0,0],", "function pendSum(ch,all){const o={n:0,b:[0,0,0,0],")
rep("const pendBlank=()=>({n:0,b:[0,0,0],", "const pendBlank=()=>({n:0,b:[0,0,0,0],")
rep("${cell(tot?'':c,tot?'':'30',x.b[2],x.b[2]?'sphot':'spdim',x.old?`<div class=\"spsm\">เกิน 90 วัน ${nf(x.old)}</div>`:'')}",
    "${cell(tot?'':c,tot?'':'30',x.b[2],x.b[2]?'sphot':'spdim')}${cell(tot?'':c,tot?'':'90',x.b[3],x.b[3]?'':'spdim')}")
rep("เป้าหมาย: ช่อง <b style=\"color:var(--risk)\">30 วันขึ้นไป</b> = 0 · กอง “เกิน 90 วัน” = ส่งข้อความปลุกครั้งเดียวแล้วย้ายไป “ไม่ต้องตาม” · ไม่นับ:",
    "เป้าหมาย: ช่อง <b style=\"color:var(--risk)\">30–89 วัน</b> = 0 · ช่อง <b style=\"color:#534AB7\">ปลุกครั้งเดียว</b> (รอเกิน 90 วัน) = ส่งข้อความปลุกครั้งเดียวเป็นชุด แอดมินตอบแล้วห้องออกจากรายการเอง ไม่ย้ายออกอัตโนมัติ · ไม่นับ:")
rep("· 30 วันขึ้นไป <b style=\"color:var(--risk)\">${nf(x.b[2])}</b></div>",
    "· 30–89 วัน <b style=\"color:var(--risk)\">${nf(x.b[2])}</b>${x.b[3]?' · ปลุกครั้งเดียว '+nf(x.b[3]):''}</div>")

open(dst, 'w', encoding='utf-8').write(s)
print('patched ->', dst)
