# -*- coding: utf-8 -*-
"""13 ธ.ค. 2026 — feedback ทีมแอดมิน (หน้าเว็บ)
  1. ภาพรวม › แชทที่แอดมินยังไม่ตอบ: ช่อง "ยังไม่ถึง 7 วัน" กดเปิดรายชื่อได้ · ช่อง 30 วันขึ้นไป แยกบอก "เกิน 90 วัน"
  2. Follow up › บอทตอบ: การ์ดใหม่ "ยังไม่ถึง 7 วัน" (รับลิงก์จากข้อ 1) · การ์ด 30 วันบอกจำนวนเกิน 90 วัน
  3. Follow up › ตามโอน/สรุปยอด/ตัวอย่าง: ปิดเคสอัตโนมัติเมื่อตามครบ 2 รอบ (คำอธิบาย + ปุ่ม "ตามแล้ว" ที่กดเอง) · เหตุผลใหม่ "ตามแล้ว ยังไม่โอน · ปิดเคส"
  4. Follow up › LINE ติดแท็ก/โน้ต: กล่องคู่มือ use case + แจ้งว่าข้อมูลแท็ก/โน้ตเก่ากี่วัน
  5. หน้า preview เท่านั้น: ปุ่มไม่บันทึกลงชีตกลางจริง + แถบบอกว่าเป็นหน้าทดลอง
ใช้:  python3 tools/followup_1213/patch_app.py app.html preview/index.html --preview   (หน้าทดลอง โหลดข้อมูลชุดของ preview/ เอง)
      python3 tools/followup_1213/patch_app.py app.html app.html                      (ขึ้นหน้าจริงเมื่ออนุมัติ)
ทุกจุดต้องเจอครั้งเดียว ไม่งั้นไม่เขียนไฟล์
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
PREVIEW = '--preview' in sys.argv
s = open(src, encoding='utf-8').read()
R = []
def rep(old, new, n=1):
    c = s.count(old)
    if c != n: raise SystemExit('ไม่เจอ (%d/%d): %s' % (c, n, old[:90]))
    R.append((old, new))

# ---- 1. overview pending table ----
rep("function pendSum(ch,all){const o={n:0,b:[0,0,0],never:0,prior:0,skip:0,done:0};\n for(const x of pendRows(ch,all)){if(x.q==='C'){o.skip++;continue;}if(x.q==='D'){o.done++;continue;}o.n++;o.b[ageIx(x.wait)]++;x.prior?o.prior++:o.never++;}",
    "function pendSum(ch,all){const o={n:0,b:[0,0,0],never:0,prior:0,skip:0,done:0,old:0};\n for(const x of pendRows(ch,all)){if(x.q==='C'){o.skip++;continue;}if(x.q==='D'){o.done++;continue;}o.n++;o.b[ageIx(x.wait)]++;if(x.wait>=90)o.old++;x.prior?o.prior++:o.never++;}")
rep("function pendAdd(t,x){t.n+=x.n;x.b.forEach((v,i)=>t.b[i]+=v);",
    "function pendAdd(t,x){t.n+=x.n;t.old=(t.old||0)+(x.old||0);x.b.forEach((v,i)=>t.b[i]+=v);")
rep("const pendBlank=()=>({n:0,b:[0,0,0],never:0,prior:0,skip:0,done:0});",
    "const pendBlank=()=>({n:0,b:[0,0,0],never:0,prior:0,skip:0,done:0,old:0});")
rep(" const cell=(c,b,v,cls)=>`<td class=\"n${cls?' '+cls:''}\">${v&&b?`<button data-fuj=\"${c}|${b}\" title=\"เปิดรายชื่อใน Follow up\"><div class=\"spbig\">${nf(v)}</div></button>`:`<div class=\"spbig\">${nf(v)}</div>`}</td>`;",
    " const cell=(c,b,v,cls,sub)=>`<td class=\"n${cls?' '+cls:''}\">${v&&b?`<button data-fuj=\"${c}|${b}\" title=\"เปิดรายชื่อใน Follow up\"><div class=\"spbig\">${nf(v)}</div></button>`:`<div class=\"spbig\">${nf(v)}</div>`}${sub||''}</td>`;")
rep("  ${cell(c,'',x.b[0])}${cell(tot?'':c,tot?'':'7',x.b[1],x.b[1]?'':'spdim')}${cell(tot?'':c,tot?'':'30',x.b[2],x.b[2]?'sphot':'spdim')}",
    "  ${cell(tot?'':c,tot?'':'0',x.b[0])}${cell(tot?'':c,tot?'':'7',x.b[1],x.b[1]?'':'spdim')}${cell(tot?'':c,tot?'':'30',x.b[2],x.b[2]?'sphot':'spdim',x.old?`<div class=\"spsm\">เกิน 90 วัน ${nf(x.old)}</div>`:'')}")
rep("เป้าหมาย: ช่อง <b style=\"color:var(--risk)\">30 วันขึ้นไป</b> = 0 · ไม่นับ:",
    "เป้าหมาย: ช่อง <b style=\"color:var(--risk)\">30 วันขึ้นไป</b> = 0 · กอง “เกิน 90 วัน” = ส่งข้อความปลุกครั้งเดียวแล้วย้ายไป “ไม่ต้องตาม” · ไม่นับ:")

# ---- 2. Follow up › บอทตอบ: การ์ด < 7 วัน ----
rep(" const cards=fuModeBar()+`<div class=\"fucards\">`+\n  card('7','warn',gl+' · 7–29 วัน',c7,",
    " const c90=base.filter(o=>o.wait>=90).length;\n const cards=fuModeBar()+`<div class=\"fucards c3\">`+\n  card('0','',gl+' · ยังไม่ถึง 7 วัน',c0,'ลูกค้าทักล่าสุดไม่ถึง 7 วัน · ตอบตอนนี้ก่อนหลุดเข้ากอง 7 วัน','')+\n  card('7','warn',gl+' · 7–29 วัน',c7,")
rep("card('30','risk',gl+' · 30 วันขึ้นไป',c30,(FU_G==='skip'?'':'เป้าหมาย = 0 · ')+",
    "card('30','risk',gl+' · 30 วันขึ้นไป',c30,(c90?'ในนี้เกิน 90 วัน '+nf(c90)+' แชท (ส่งข้อความปลุกครั้งเดียวแล้วย้ายไปไม่ต้องตาม) · ':'')+(FU_G==='skip'?'':'เป้าหมาย = 0 · ')+")
rep(" const bl=FU_B==='all'?'ทุกช่วงเวลา':(FU_B==='30'?'ค้าง 30 วันขึ้นไป':'ค้าง 7–29 วัน');",
    " const bl=FU_B==='all'?'ทุกช่วงเวลา':(FU_B==='30'?'ค้าง 30 วันขึ้นไป':(FU_B==='0'?'ยังไม่ถึง 7 วัน':'ค้าง 7–29 วัน'));")

# ---- 3. ตามโอน / สรุปยอด / ตัวอย่าง: ตามครบ 2 รอบ = ปิดเคส ----
rep("ครบ 7 วันยังเงียบ แชทกลับไปรายการที่ต้องตามพร้อมป้าย “ครบกำหนดตามรอบถัดไป”'",
    "ครบ 7 วันยังเงียบ แชทกลับไปรายการที่ต้องตามพร้อมป้าย “ครบกำหนดตามรอบถัดไป” · ตามครบ 2 รอบแล้วยังเงียบ 7 วัน = ปิดเคสให้อัตโนมัติ (ย้ายไป “ไม่ต้องตาม”)'", 3)
rep("X:'ลูกค้าบอกว่าโอนแล้ว · ดูเป็นนักเรียนแล้ว · ปฏิเสธ/ขอคิดก่อน · ย้ายไปคุย LINE · หรือแอดมินย้ายเอง'",
    "X:'ลูกค้าบอกว่าโอนแล้ว · ดูเป็นนักเรียนแล้ว · ปฏิเสธ/ขอคิดก่อน/บอกยังไม่สมัครรอบนี้ · ย้ายไปคุย LINE · ตามครบ 2 รอบแล้วลูกค้าไม่ตอบ · หรือแอดมินย้ายเอง'", 3)
rep("const PU_WHY=['โอนแล้ว / สมัครแล้ว (ทางอื่น)',",
    "const PU_WHY=['โอนแล้ว / สมัครแล้ว (ทางอื่น)','ตามแล้ว ยังไม่โอน · ปิดเคส',")
rep("if(age<7&&o.g!=='X'&&o.g!=='R'){o.g='F';o.due=0;}else if(o.g!=='X'&&o.g!=='R'){o.g=o.bg==='F'?'C':o.bg;o.due=1;}}",
    "if(age<7&&o.g!=='X'&&o.g!=='R'){o.g='F';o.due=0;}else if(o.g!=='X'&&o.g!=='R'){if((o.nfu||0)+1>=2){o.g='X';o.flags=o.flags.concat(['ตามครบ 2 รอบแล้ว ลูกค้าไม่ตอบ (รวมที่กดตามแล้ว)']);}else{o.g=o.bg==='F'?'C':o.bg;o.due=1;}}}")

# ---- 4. LINE ติดแท็ก/โน้ต: คู่มือ use case + อายุข้อมูล ----
rep(" el.innerHTML=fuModeBar()+head+grp+warn+why+vernote+chips+list+store+help;",
    """ const ageD=Math.floor((Date.now()-new Date(D.stampUtc||now).getTime())/864e5);
 const stale=ageD>=2?`<p class="tnlate">⏳ แท็ก/โน้ตชุดนี้ดึงเมื่อ <b>${esc(now)}</b> (${nf(ageD)} วันก่อน) — ห้องที่แอดมินติดแท็ก/เขียนโน้ตหลังเวลานั้น <b>ยังไม่หายจนกว่าจะดึง LINE รอบถัดไป</b> · ทำเสร็จแล้วกด <b>✓ ทำแล้ว</b> ห้องจะออกจากรายการทันที</p>`:'';
 const guide=`<details class="fhelp tnguide" open><summary>คู่มือ: ทำแบบไหนห้องถึงหลุดจากรายการ (ใช้เทรนทีม)</summary>
  <div class="tw"><table><thead><tr><th>กรณีในห้องแชท</th><th>แท็กสถานะที่ต้องติด</th><th>โน้ต</th><th>ตัวอย่าง</th></tr></thead><tbody>
  <tr><td>ลูกค้ากดปุ่ม/เมนูอย่างเดียว ไม่พิมพ์ ไม่มีแอดมินคุย</td><td><b>Q-ถามกับระบบ</b></td><td>สั้น ๆ 1 บรรทัด เช่น “กดเมนูคอร์ส ม.ต้น ไม่พิมพ์ต่อ”</td><td>มีแค่แท็ก “แก๊งค์” = ยังนับว่าไม่ได้ติดแท็ก</td></tr>
  <tr><td>ถามเรื่องคอร์ส ยังไม่ตัดสินใจ / ยังไม่โอน</td><td><b>Q-ยังไม่สมัคร</b> (+ แท็กคอร์สที่สนใจ)</td><td>ชั้น · คอร์ส · ติดอะไร · นัดตามเมื่อไหร่</td><td>มีแท็กแต่ไม่มีโน้ต = ยังค้างกลุ่ม ②</td></tr>
  <tr><td>โอนแล้ว / ส่งฟอร์มลงทะเบียนแล้ว</td><td><b>Q-สมัครแล้ว</b> (เอา Q-ยังไม่สมัคร ออก)</td><td>ต้องมีรหัส <b>G</b> ของคอร์ส เช่น “G178 ม.4 เทอม 2 online” (G000 = เทป)</td><td>นับเป็นยอดลงทะเบียนจากโน้ตที่มีรหัส G</td></tr>
  <tr><td>นักเรียนเดิมถามเรื่องลิงก์/ไฟล์/เข้าเรียน</td><td>ใช้แท็กเดิม <b>Q-สมัครแล้ว</b></td><td>ถ้ามีโน้ตแล้วไม่ต้องเพิ่ม</td><td>—</td></tr>
  <tr><td>สแปม · ส่งผิด · คนในทีม · ทักครั้งเดียวไม่มีข้อมูล</td><td>ไม่ต้องติด</td><td>ไม่ต้อง</td><td>กด <b>ไม่ต้องทำ</b> + เลือกเหตุผล (ถาวร)</td></tr>
  </tbody></table></div>
  <ul class="nsm">
   <li>นับเฉพาะแท็กสถานะ 3 ตัว (Q-สมัครแล้ว / Q-ยังไม่สมัคร / Q-ถามกับระบบ) · แท็ก “แก๊งค์” กับแท็กคอร์สอย่างเดียว <b>ไม่นับ</b> ว่าติดแท็กแล้ว</li>
   <li>ต้องมี <b>ทั้งแท็กสถานะและโน้ตอย่างน้อย 1 ใบ</b> ห้องถึงหลุด — มีอย่างใดอย่างหนึ่งยังค้าง</li>
   <li>ติดแท็ก/เขียนโน้ต <b>ไม่ได้ลบห้องออกจาก “แชทที่ยังไม่ตอบ”</b> — รายการนั้นหลุดเมื่อแอดมินพิมพ์ตอบหลังข้อความล่าสุดของลูกค้า (หรือกด ✓ ตอบแล้ว / ไม่ต้องตาม)</li>
   <li>ข้อมูล LINE อัปเดตเมื่อดึง LINE รอบใหม่เท่านั้น (ไม่ใช่ทุกเช้าแบบ FB/IG)</li></ul></details>`;
 el.innerHTML=fuModeBar()+head+stale+grp+warn+why+vernote+guide+chips+list+store+help;""")

if PREVIEW:
    # ---- 5. preview only: own data set, no writes to the shared sheet ----
    rep("const DBASE=/\\/preview\\/?$|\\/preview\\/index\\.html$/.test(location.pathname)?'../':'./';",
        "const DBASE='./';   /* preview 13 ธ.ค. 2026: ใช้ข้อมูลชุดของ preview/ เอง (กฎใหม่) */")
    rep(" if(OVURL){fetch(OVURL,{method:'POST',",
        " if(OVURL&&window.PV_WRITE){fetch(OVURL,{method:'POST',")
    rep(" else{try{localStorage.setItem('bp_ov',JSON.stringify(OV));}catch(e){}}",
        " else if(!OVURL){try{localStorage.setItem('bp_ov',JSON.stringify(OV));}catch(e){}}\n else setTimeout(()=>toast('หน้าทดลอง: ไม่ได้บันทึกลงชีตกลางจริง (หายเมื่อรีเฟรช)'),1800);")
    rep("<body>",
        "<body>\n<div style=\"position:sticky;top:0;z-index:999;background:#7a2e0e;color:#fff;font:600 13px/1.5 system-ui,sans-serif;padding:7px 14px;text-align:center\">หน้าทดลอง (preview 13 ธ.ค. 2026) · ข้อมูล FB/IG ถึง 12 ธ.ค. 19:20 · LINE ถึง 7 ธ.ค. · กฎใหม่: ฟอร์มลงทะเบียน = โอนแล้ว · ตามครบ 2 รอบ = ปิดเคส · ลูกค้าบอกยังไม่สมัคร = ไม่ต้องตาม · <u>กดปุ่มในหน้านี้ไม่บันทึกจริง</u></div>")

for old, new in R: s = s.replace(old, new)
open(dst, 'w', encoding='utf-8').write(s)
print('patched %d points -> %s%s' % (len(R), dst, ' (preview)' if PREVIEW else ''))
