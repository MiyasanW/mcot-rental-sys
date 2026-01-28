
import os
import django
import random

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mcot_rental.settings')
django.setup()

from django.contrib.auth.models import User
from rentals.models import Product, Equipment, Studio, Package, PackageItem, ProductionVehicle

def create_seed_data():
    print("🌱 Starting Database Seeding...")

    # 1. Create Superuser
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser('admin', 'admin@example.com', 'admin1234')
        print("✅ Superuser 'admin' created.")

    # 2. Create Studios
    studios_data = [
        {'name': 'Studio 1 (Large Cyclorama)', 'rate': 15000, 'desc': 'สตูดิโอขนาดใหญ่พร้อมฉาก Cyclorama 3 ด้าน เหมาะสำหรับถ่ายทำโฆษณาและ MV'},
        {'name': 'Studio 2 (Green Screen)', 'rate': 12000, 'desc': 'สตูดิโอขนาดกลางพร้อมฉาก Green Screen มาตรฐานสากล'},
        {'name': 'Studio 3 (interview Room)', 'rate': 8000, 'desc': 'ห้องสตูดิโอสำหรับถ่ายรายการสัมภาษณ์ จัดแสงสวยงาม เงียบสงบ'},
    ]
    
    for s in studios_data:
        Studio.objects.get_or_create(
            name=s['name'],
            defaults={'daily_rate': s['rate'], 'description': s['desc']}
        )
    print(f"✅ Created {len(studios_data)} Studios.")

    # 3. Create Products & Equipment
    products_data = [
        # Cameras
        {'name': 'Sony A7S III', 'cat': 'camera', 'price': 1500, 'qty': 5, 'prefix': 'A7S'},
        {'name': 'Sony FX3 Cinema Line', 'cat': 'camera', 'price': 1800, 'qty': 3, 'prefix': 'FX3'},
        {'name': 'Arri Alexa Mini LF', 'cat': 'camera', 'price': 15000, 'qty': 2, 'prefix': 'ALX'},
        # Lenses
        {'name': 'Sony GM 24-70mm f/2.8', 'cat': 'lens', 'price': 800, 'qty': 5, 'prefix': 'GM24'},
        {'name': 'Sony GM 70-200mm f/2.8', 'cat': 'lens', 'price': 900, 'qty': 4, 'prefix': 'GM70'},
        {'name': 'Arri Master Prime Set', 'cat': 'lens', 'price': 25000, 'qty': 1, 'prefix': 'AMP'},
        # Lighting
        {'name': 'Aputure 1200d Pro', 'cat': 'lighting', 'price': 2500, 'qty': 4, 'prefix': 'AP1200'},
        {'name': 'Aputure 600c Pro (RGB)', 'cat': 'lighting', 'price': 1800, 'qty': 6, 'prefix': 'AP600'},
        {'name': 'Nanlite PavoTube II 30X', 'cat': 'lighting', 'price': 600, 'qty': 8, 'prefix': 'PAVO'},
        # Sound
        {'name': 'Sennheiser MKH 416 Boom Set', 'cat': 'sound', 'price': 1200, 'qty': 4, 'prefix': 'MKH'},
        {'name': 'Sennheiser G4 Wireless Set', 'cat': 'sound', 'price': 800, 'qty': 6, 'prefix': 'G4'},
        # Grip
        {'name': 'C-Stand Avenger', 'cat': 'grip', 'price': 150, 'qty': 20, 'prefix': 'CST'},
        {'name': 'Dana Dolly Kit', 'cat': 'grip', 'price': 1500, 'qty': 2, 'prefix': 'DANA'},
        # Vehicles (Special Category)
        {'name': 'OB Truck (Medium)', 'cat': 'vehicle', 'price': 25000, 'qty': 2, 'prefix': 'OBM'},
        {'name': 'Generator Truck 100kW', 'cat': 'vehicle', 'price': 8000, 'qty': 3, 'prefix': 'GEN'},
    ]

    created_products = {}

    for p in products_data:
        product, created = Product.objects.get_or_create(
            name=p['name'],
            defaults={
                'category': p['cat'],
                'price': p['price'],
                'quantity': p['qty'],
                'description': f"High quality {p['name']} for professional production."
            }
        )
        created_products[p['name']] = product
        
        # Create Serial Numbers (Equipment instances)
        if created:
            for i in range(1, p['qty'] + 1):
                Equipment.objects.create(
                    product=product,
                    serial_number=f"{p['prefix']}-{i:03d}", # e.g. A7S-001
                    status='available'
                )
    
    print(f"✅ Created {len(products_data)} Products with Inventory items.")

    # 4. Create Packages
    packages_data = [
        {
            'name': 'Beginner Filmmaker Set',
            'price': 2500,
            'desc': 'ชุดเริ่มต้นสำหรับถ่าย Vlog หรือหนังสั้น',
            'items': [
                {'name': 'Sony A7S III', 'qty': 1},
                {'name': 'Sony GM 24-70mm f/2.8', 'qty': 1},
                {'name': 'Sennheiser G4 Wireless Set', 'qty': 1}
            ]
        },
        {
            'name': 'Interview Lighting Kit',
            'price': 4500,
            'desc': 'ชุดไฟจัดแสงสำหรับการสัมภาษณ์สวยๆ',
            'items': [
                {'name': 'Aputure 600c Pro (RGB)', 'qty': 2},
                {'name': 'Nanlite PavoTube II 30X', 'qty': 2},
                {'name': 'C-Stand Avenger', 'qty': 4}
            ]
        },
        {
            'name': 'Full Production Package',
            'price': 35000,
            'is_highlight': True,
            'desc': 'ชุดใหญ่ไฟกระพริบ สำหรับกองถ่ายโฆษณา (ไม่รวมรถ)',
            'items': [
                {'name': 'Arri Alexa Mini LF', 'qty': 1},
                {'name': 'Arri Master Prime Set', 'qty': 1},
                {'name': 'Aputure 1200d Pro', 'qty': 2},
                {'name': 'Sennheiser MKH 416 Boom Set', 'qty': 1},
                {'name': 'C-Stand Avenger', 'qty': 10}
            ]
        }
    ]

    for pkg in packages_data:
        package, created = Package.objects.get_or_create(
            name=pkg['name'],
            defaults={
                'price': pkg['price'],
                'description': pkg['desc'],
                'is_highlight': pkg.get('is_highlight', False)
            }
        )
        
        if created:
            for item in pkg['items']:
                if item['name'] in created_products:
                    PackageItem.objects.create(
                        package=package,
                        product=created_products[item['name']],
                        quantity=item['qty']
                    )
    
    print(f"✅ Created {len(packages_data)} Packages.")
    print("🎉 Database Seeding Completed Successfully!")

if __name__ == '__main__':
    create_seed_data()
