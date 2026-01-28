
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mcot_rental.settings')
django.setup()

from rentals.models import Product, Equipment

def seed():
    print("🚚 Creating Production Vehicles Mockup Data...")
    
    # 1. OB Truck
    ob, created = Product.objects.get_or_create(
        name="รถถ่ายทอดสด 4KOB1 (OB Truck)",
        category='vehicle',
        defaults={
            'description': 'รถถ่ายทอดสดความละเอียด 4K รองรับกล้องสูงสุด 12 ตัว พร้อมระบบเสียง Dolby 5.1\n- รองรับ 12 กล้อง\n- ระบบ Playback 4 Channel\n- เครื่องปั่นไฟในตัว',
            'price': 50000,
            'quantity': 1,
            'is_active': True
        }
    )
    if not created:
        print(f"  - Updated {ob.name}")
        ob.quantity = 1
        ob.save()
    else:
        print(f"  - Created {ob.name}")

    # Add Plate Number (Serial) for OB
    Equipment.objects.filter(product=ob).delete() # Reset existing
    Equipment.objects.create(product=ob, serial_number="1กก-9999", status='available')
    print("    - Added 1กก-9999")

    # 2. Generator Truck
    gen, created = Product.objects.get_or_create(
        name="รถปั่นไฟ 500KW (Generator Truck)",
        category='vehicle',
        defaults={
            'description': 'รถปั่นไฟขนาดใหญ่ 500KW สำหรับงานคอนเสิร์ตหรือกองถ่ายขนาดใหญ่\n- จ่ายไฟเสถียร\n- เสียงเงียบ (Silent Type)\n- พร้อมสายไฟยาว 100 เมตร',
            'price': 15000,
            'quantity': 1,
            'is_active': True
        }
    )
    if not created:
        print(f"  - Updated {gen.name}")
        gen.quantity = 1
        gen.save()
    else:
        print(f"  - Created {gen.name}")

    # Add Plate Number (Serial) for Generator
    Equipment.objects.filter(product=gen).delete()
    Equipment.objects.create(product=gen, serial_number="2ขข-8888", status='available')
    print("    - Added 2ขข-8888")

    print("✅ Mockup Data Created Successfully!")

if __name__ == '__main__':
    seed()
