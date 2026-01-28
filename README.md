# MCOT Rental System

ระบบบริหารจัดการเช่าอุปกรณ์และสตูดิโอ (MCOT Rental System) พัฒนาด้วย Django Framework

## 📋 ความต้องการของระบบ (Prerequisites)

- Python 3.8 หรือสูงกว่า
- pip (Python Package Installer)
- Git
- Database (SQLite เริ่มต้น, หรือ MySQL/MariaDB สำหรับ Production)

## ✨ คุณสมบัติหลัก (Key Features)

- **Equipment Rental**: ระบบจองอุปกรณ์ถ่ายทำ กล้อง ไฟ เสียง พร้อมเช็คสต็อก Real-time
- **Studio Booking**: ระบบจองสตูดิโอ (Studio 1, 2, 3) พร้อมกำหนดเวลาเช่า
- **Packages**: ระบบจองแพ็คเกจสุดคุ้ม (Bundle) ที่รวมอุปกรณ์หลายชิ้นในคลิกเดียว
- **Production Vehicles**: [New] ระบบจองรถ OB และรถปั่นไฟ (Generators)
- **Quotation System**: ระบบออกใบเสนอราคาและติดตามสถานะ (Pending -> Approved -> Paid)
- **Notification**: แจ้งเตือนสถานะการจองผ่าน Email และ Web Dashboard


## 🛠️ การติดตั้งและเริ่มต้นใช้งาน (Installation)

1. **Clone Project**
   ```bash
   git clone https://github.com/MiyasanW/mcot-rental-sys.git
   cd mcot-rental-sys
   ```

2. **สร้าง Virtual Environment**
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

3. **ติดตั้ง Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **ตั้งค่า Database & Google Drive (Optional)**
   - สร้างไฟล์ `.env` (ถ้ามีการกำหนดค่า Environment Variables)
   - หากใช้ค่า default จะเป็น SQLite

5. **Run Migration & Create Superuser**
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. **Run Server**
   ```bash
   python manage.py runserver
   ```
   เข้าใช้งานได้ที่: `http://127.0.0.1:8000`

---

## 💾 คู่มือการย้ายฐานข้อมูล (Database Migration Guide)
### จาก SQLite ไปยัง MySQL / phpMyAdmin

หากต้องการนำระบบขึ้น Server จริง หรือเปลี่ยนไปใช้ MySQL/MariaDB ให้ทำตามขั้นตอนดังนี้:

### 1. Dump ข้อมูลจาก SQLite (Backup)
ก่อนทำการย้าย *ต้องทำการ Export ข้อมูลปัจจุบันออกมาก่อน* เพื่อป้องกันข้อมูลสูญหาย

```bash
# สร้างโฟลเดอร์สำหรับเก็บไฟล์ backup
mkdir -p backups

# Export ข้อมูลทั้งหมดออกมาเป็น JSON (ไม่รวม ContentTypes และ Sessions เพื่อป้องกัน Error)
python manage.py dumpdata --exclude auth.permission --exclude contenttypes --exclude admin.logentry --exclude sessions --indent 2 > backups/data_dump.json
```

---

### 2. ตั้งค่า MySQL/MariaDB (บน Server หรือ Localhost)
1. เข้าไปที่ **phpMyAdmin** หรือ MySQL CLI
2. สร้าง Database ใหม่ เช่น `mcot_rental_db`
3. เลือก Collation เป็น `utf8mb4_unicode_ci` (เพื่อรองรับภาษาไทย)

---

### 3. ตั้งค่า `settings.py`
แก้ไขไฟล์ `mcot_rental/settings.py` เพื่อเชื่อมต่อกับ Database ใหม่:

> **แนะนำ:** ติดตั้ง Library สำหรับ MySQL ก่อน
> `pip install mysqlclient` (หรือ `pymysql`)

```python
# mcot_rental/settings.py

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'mcot_rental_db',      # ชื่อ Database ที่สร้าง
        'USER': 'root',                # Username (เช่น root)
        'PASSWORD': 'your_password',   # Password
        'HOST': 'localhost',           # หรือ IP ของ Server
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            'charset': 'utf8mb4',
        },
    }
}
```

---

### 4. Import ข้อมูลเข้า MySQL
เมื่อตั้งค่า Database ใหม่เสร็จแล้ว ให้ทำตามลำดับนี้:

1. **สร้าง Tables ใหม่ (ว่าง)** บน MySQL
   ```bash
   python manage.py migrate
   ```

2. **เคลียร์ข้อมูลเบื้องต้น** (ลบ ContentTypes ที่ถูกสร้างอัตโนมัติ เพื่อป้องกัน ID ชนกัน)
   ```bash
   python manage.py shell
   # พิมพ์คำสั่งใน Shell:
   >>> from django.contrib.contenttypes.models import ContentType
   >>> ContentType.objects.all().delete()
   >>> exit()
   ```

3. **Import ข้อมูลจากไฟล์ JSON**
   ```bash
   python manage.py loaddata backups/data_dump.json
   ```

**✅ เสร็จสิ้น!** ข้อมูลทั้งหมดจะถูกย้ายมาที่ MySQL/phpMyAdmin เรียบร้อยแล้ว

---

## 📦 โครงสร้างโปรเจกต์ (Project Structure)

- `mcot_rental/` - Project Settings
- `rentals/` - Main Application
  - `models.py` - Database Schema
  - `views.py` - Controller Logic
  - `templates/` - HTML Files
  - `static/` - CSS/JS/Images
- `media/` - User Uploaded Files (Payment Slips, Product Images)

## 🔑 Default User (สำหรับทดสอบ)
(หากนำเข้าข้อมูลจาก dump file เดิม)
- **User:** `admin`
- **Pass:** `admin1234`
- **Database Reset:** หากต้องการล้างข้อมูล (Reset Database) ให้ใช้คำสั่ง:
  ```bash
  rm db.sqlite3
  python manage.py migrate
  python seed_data.py
  ```
