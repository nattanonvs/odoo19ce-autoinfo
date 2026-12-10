# od19_website — แผนย้ายเว็บ + ตาราง 301 Redirect (go-live)

> เอกสารอ้างอิงสำหรับ **go-live** (ย้ายโดเมนหลักไป `auto-info.co.th`)
> จัดทำ 2026-11-25 · ที่มา: crawl sitemap เว็บเดิม `www.auto-info.co.th` (81 URL) + เทียบโครงสร้างเว็บใหม่ `od19_website`
> สถานะ: **ยังไม่ใช้** — ใช้ตอน cut-over เท่านั้น (ตอนนี้ทดสอบบน `.com`)

---

## 1. บทสรุปการตรวจสอบ (Verification)

ตรวจ sitemap เว็บเดิมทั้ง **81 URL** ด้วย HTTP GET จริง:

| ผล | จำนวน | หมายเหตุ |
|---|---|---|
| HTTP 200 (ใช้งานได้จริง) | **81 / 81** | ไม่มี dead link, ไม่มี 404 |
| หน้าเนื้อหาหลัก (rich) | ~15 | home, contact, company, 3 สายงาน, references, job, faq, ฯลฯ |
| หน้าเนื้อหาบาง/เป็นลิสต์ (thin) | ~66 | blog index/โพสต์กิจกรรม/อัลบั้ม/ฟอร์ม — เนื้อหาจริงแต่บาง (template เดิม ๆ ~640 KB/หน้า) |

**ข้อสรุป**: URL เดิมทั้งหมด **มีข้อมูลจริงและถูกต้อง** (ไม่ใช่หน้าเปล่า/404)
แต่ **กลุ่ม `/categoryblog/<id>-<n>/<date>` (27 URL), `/categoryalbum/*`, `/category`, `/categoryblog-1`** เป็นหน้า *กิจกรรม/อัลบั้ม/ลิสต์* ที่เนื้อหาบางและซ้ำโครง — **ไม่ควร 301 แบบ 1:1** ให้รวมไปยังหน้าหมวดใหม่แทน

**ข้อสังเกตเชิงคุณภาพ (เว็บเดิม)**:
- meta description / og:title ว่างในหน้าที่สุ่มตรวจ (เว็บเดิมพึ่ง JS) — เว็บใหม่ใส่ครบแล้ว จึงได้เปรียบ SEO
- ชื่อเรื่องกลุ่มกิจกรรมเป็นแค่วันที่ (เช่น "21 December 2020") — คุณค่า SEO ต่ำ

---

## 2. โครงสร้างเว็บใหม่ (ปลายทาง 301)

หน้า `website.page` ที่มีจริงใน `odoo19_pdev`:

| URL ใหม่ | ชื่อ |
|---|---|
| `/` | Home |
| `/about-us` | About Us |
| `/industrial-automation` | Industrial Automation |
| `/building-automation` | Building Automation |
| `/terminal-automation` | Terminal Automation (รวม tank gauging/ATG) |
| `/products` | Products |
| `/quality-certifications` | Quality & Certifications |
| `/portfolio` | References |
| `/industries` | Industries |
| `/faq` | FAQ |
| `/contactus` | Contact Us |
| `/privacy` · `/terms-of-use` · `/cookie-policy` | Legal |
| `/careers` · `/careers/<job_id>` | Careers (controller) |
| `/blog` | Blog "News & Events" (website_blog) |

---

## 3. ตาราง 301 Redirect (81 URL → ปลายทางใหม่)

> `Status` = 301 (ถาวร) ทุกบรรทัด · ใช้ค่าในคอลัมน์ **Source Path** กรอกในตาราง `website.rewrite` (หรือ nginx) ตอน go-live

### 3.1 หน้าหลักธุรกิจ (map 1:1)

| # | Source Path (เดิม) | → Target (ใหม่) |
|---|---|---|
| 1 | `/` | `/` |
| 2 | `/company-1` | `/about-us` |
| 3 | `/industrial-control-systems` | `/industrial-automation` |
| 4 | `/industrial-automation-1` | `/industrial-automation` |
| 5 | `/building-management-systems` | `/building-automation` |
| 6 | `/building-automation-2` | `/building-automation` |
| 7 | `/tank-level-systems` | `/terminal-automation` |
| 8 | `/terminal-automation-2` | `/terminal-automation` |
| 9 | `/customer-references` | `/portfolio` |
| 10 | `/project-highlights` | `/portfolio` |
| 11 | `/contact` | `/contactus` |
| 12 | `/contact-us` | `/contactus` |
| 13 | `/job-opportunity` | `/careers` |
| 14 | `/categoryblog-1` | `/blog` |
| 15 | `/category` | `/blog` |

### 3.2 Blog — index / แท็ก

| # | Source Path (เดิม) | → Target (ใหม่) |
|---|---|---|
| 16 | `/categoryblog` | `/blog` |
| 17 | `/categoryblog/1085/news` | `/blog` |
| 18 | `/categoryblog/1530/events` | `/blog` |

### 3.3 Blog — โพสต์กิจกรรม (thin, title=วันที่) → รวมเข้า `/blog`

| # | Source Path (เดิม) |
|---|---|
| 19–45 | `/categoryblog/1530-75/6-7-january-2024` · `/categoryblog/1085-76/31-august-2023` · `/categoryblog/1085-77/23-august-2023` · `/categoryblog/1085-78/6-8-june-2023` · `/categoryblog/1085-79/7-june-2023` · `/categoryblog/1085-80/8-december-2022` · `/categoryblog/1085-81/12-july-2021` · `/categoryblog/1085-82/30-april-2021` · `/categoryblog/1530-83/27-may-2023` · `/categoryblog/1530-84/18-march-2023` · `/categoryblog/1530-85/23-december-2022` · `/categoryblog/1085-86/2-february-2021` · `/categoryblog/1085-87/29-february-2024` · `/categoryblog/1085-88/21-december-2020` · `/categoryblog/1530-103/18-may-2024` · `/categoryblog/1085-122/19-august-2024` · `/categoryblog/1085-127/4-december-2024` · `/categoryblog/1530-132/25-26-january-2025` · `/categoryblog/1530-142/6-september-2025` · `/categoryblog/1085-143/29-september-10-october-2025` · `/categoryblog/1085-144/1214-november-2025` · `/categoryblog/1530-145/17-18-january-2026` · `/categoryblog/1085-149/2324-march-2026` · `/categoryblog/1530-161/auto-virtual-run` · `/categoryblog/1085-163/11-june-2026` · `/categoryblog/1530-168/12-september-2026` · `/categoryblog/1530-170/27-october-2026` |
| → | **ทั้งหมด → `/blog`** |

### 3.4 Blog — บทความ (มีชื่อเรื่องจริง) → `/blog` (หรือ map เฉพาะเรื่องที่ตรง)

| # | Source Path (เดิม) | → Target (ใหม่) |
|---|---|---|
| 46 | `/blog/6990/...iso-90012015-quality-management-system` | `/blog` |
| 47 | `/blog/6991/...gpo-...ispe-foya-awards-competition-2018-and-2021` | `/blog` |
| 48 | `/blog/6992/2020-channel-partner-of-the-year-terminals...` | `/blog` |
| 49 | `/blog/6993/certified-iso-90012015-for-the-3rd-consecutive-year` | `/blog` |
| 50 | `/blog/6994/new-years-eve-party-2023` | `/blog` |
| 51 | `/blog/6995/auto-together-2023-10-1-elephants-world-kanchanaburi` | `/blog` |
| 52 | `/blog/6996/auto-together-2023-10-2-practice-first-aid...cpr` | `/blog` |
| 53 | `/blog/6997/the-auto-info-thailand-who-talks...siemens...` | `/blog` |
| 54 | `/blog/6998/siemens-building-products-asean-partner-conference-2023-danang-vietnam` | `/blog` |
| 55 | `/blog/6999/2023-asia-pacific-channel-partner-conference` | `/blog` |
| 56 | `/blog/7000/the-auto-info-partner-network-for-building-automation` | `/blog` |
| 57 | `/blog/7001/the-auto-info-annual-travel-2023-chaam-hua-hin...` | `/blog` |
| 58 | `/blog/7341/building-products-asean-partner-awards-2024-sales-excellence-comfort` | `/blog` |
| 59 | `/blog/7836/auto-together-2024-11-1-tawan-ron-beach...` | `/blog` |
| 60 | `/blog/8264/2023-channel-partner-of-the-year-terminals...` | `/blog` |
| 61 | `/blog/8598/certified-iso-90012015-for-the-5th-consecutive-year` | `/blog` |
| 62 | `/blog/8771/the-auto-info-annual-travel-2024-khao-yai...` | `/blog` |
| 63 | `/blog/9649/auto-together-2025-122-mangrove-reforestation...` | `/blog` |
| 64 | `/blog/9652/auto-info-co-ltd-has-been-awarded-...advanced-partner-building-automation...` | `/blog` |
| 65 | `/blog/9802/honeywell-enraf-channel-partner-training-2025` | `/blog` |
| 66 | `/blog/9952/siemens-smart-infrastructure-si-buildings-asean-partner-conference-2025` | `/blog` |
| 67 | `/blog/10177/the-auto-info-annual-travel-2025-kaeng-krachan...` | `/blog` |
| 68 | `/blog/10506/siemens-rxd-summit-2026` | `/blog` |
| 69 | `/blog/10691/auto-virtual-run-2026` | `/blog` |
| 70 | `/blog/10709/certified-alliance-partner-control-system-2026` | `/blog` |
| 71 | `/blog/11007/auto-together-2025-132-suan-lung-mong-nonthaburi` | `/blog` |
| 72 | `/blog/11146/auto-virtual-run-2026` | `/blog` |

### 3.5 อัลบั้มภาพ / ฟอร์ม / FAQ / ข้อกำหนด

| # | Source Path (เดิม) | → Target (ใหม่) |
|---|---|---|
| 73 | `/categoryalbum` | `/portfolio` |
| 74 | `/categoryalbum/282/กิจกรรม` | `/portfolio` |
| 75 | `/categoryalbum/283/iso` | `/quality-certifications` |
| 76 | `/form/668e10bebf6feaa8320ee946/ใบสมัครงาน` | `/careers` |
| 77 | `/form/669893cbeefd6199b30bd928/ใบสมัครงานออนไลน์` | `/careers` |
| 78 | `/faq` | `/faq` |
| 79 | `/faq/85/news` | `/faq` |
| 80 | `/faq/86/job` | `/careers` |
| 81 | `/termscondition` | `/terms-of-use` |

---

## 4. ลำดับขั้น go-live (ปลอดภัย)

1. **ก่อนวัน cut-over**: ตั้ง `website.domain = https://www.auto-info.co.th` + canonical = `www` (non-www 301 → www)
2. แก้ [odoo.conf](../../odoo.conf) `dbfilter` → DB เดียว (`^go_live$`) เพื่อให้ anonymous crawler เข้าถึงได้ (ตอนนี้ยังติด dbfilter 2 DB)
3. deploy โค้ด release ให้ตรงทุกไบต์ → restart instance
4. ชี้ DNS `auto-info.co.th` → server ใหม่
5. **สร้าง redirect** ตามตาราง §3 (แนะนำ: ตาราง `website.rewrite` ของ Odoo หรือ nginx `return 301`) — **ก่อน** เปิดเว็บใหม่จริง
6. verify: ยิง 301 ทุกแถว, เช็ค `sitemap.xml` ใหม่, ยืนยัน GSC/Bing/Baidu Webmaster
7. ตรวจว่าเว็บเดิมถูกถอด/หรืออยู่คนละโดเมนตามที่ตกลง

> **หมายเหตุความเสี่ยง**: ถ้าเว็บเดิม (MakeWebEasy) ยัง live บน `co.th` พร้อมเว็บใหม่บนโดเมนเดียวกัน → duplicate content และ canonical ชนกัน ต้องเลือกจุดเดียว

---

## 5. งานที่ยังต้องทำกับเว็บใหม่ (content)

| ช่องว่าง | สถานะปัจจุบัน | สิ่งที่ควรทำ |
|---|---|---|
| Blog | มี 5 โพสต์ | เพิ่มโพสต์จาก 27 บทความเดิม (ISO/partner/CSR) ให้เนื้อหาหลักครบ |
| Careers | มีแล้ว (8 ตำแหน่ง) `/careers` | ✅ ครบแล้ว |
| Terminal/Tank Level | รวมใน `/terminal-automation` | พิจารณาแยกหน้า `/tank-gauging` หากต้องการ SEO เฉพาะทาง |
| Customer Notices | ตาราง `od19_customer_notice` = 0 เรกคอร์ด | เพิ่มประกาศลูกค้าจริง (ตาม requirement) |
| `website_rewrite` | 0 แถว | ใส่ map §3 ตอน go-live |
