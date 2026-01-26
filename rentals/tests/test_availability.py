from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from rentals.models import Product, Package, PackageItem, Booking, BookingItem
from rentals.services.availability import AvailabilityService

class AvailabilityServiceTest(TestCase):
    def setUp(self):
        # Create Products
        self.camera = Product.objects.create(name="Camera", quantity=5, price=1000)
        self.tripod = Product.objects.create(name="Tripod", quantity=2, price=500)
        
        # Create Package (Set A: 1 Camera + 1 Tripod)
        self.package = Package.objects.create(name="Set A", price=1200)
        PackageItem.objects.create(package=self.package, product=self.camera, quantity=1)
        PackageItem.objects.create(package=self.package, product=self.tripod, quantity=1)
        
        # Date Range (Tomorrow)
        self.start_date = timezone.now() + timedelta(days=1)
        self.end_date = self.start_date + timedelta(days=1)

    def test_product_availability_success(self):
        """Test ว่าสินค้าว่างเมื่อยังไม่มีการจอง"""
        is_valid, msg = AvailabilityService.check_availability(self.camera, self.start_date, self.end_date, 1)
        self.assertTrue(is_valid)
        self.assertEqual(msg, "")

    def test_product_availability_fail_overbooking(self):
        """Test ว่าสินค้าไม่ว่างเมื่อถูกจองเต็ม"""
        # จองไปแล้ว 5 ชิ้น (เต็มสต็อก)
        booking = Booking.objects.create(
            customer_name="Test User", 
            start_time=self.start_date, 
            end_time=self.end_date, 
            status='approved'
        )
        BookingItem.objects.create(booking=booking, product=self.camera, quantity=5)
        
        # ลองเช็คอีก 1 ชิ้น -> ต้องไม่ว่าง
        is_valid, msg = AvailabilityService.check_availability(self.camera, self.start_date, self.end_date, 1)
        self.assertFalse(is_valid)
        self.assertIn("ไม่พอ", msg)

    def test_package_availability_success(self):
        """Test จองแพ็คเกจเมื่อของครบ"""
        is_valid, msg = AvailabilityService.check_package_availability(self.package, self.start_date, self.end_date, 1)
        self.assertTrue(is_valid)

    def test_package_availability_fail_partial_stock(self):
        """Test จองแพ็คเกจเมื่อสินค้าบางชิ้นขาด (Tripod หมด)"""
        # จอง Tripod จนหมด (2 ชิ้น)
        booking = Booking.objects.create(
            customer_name="Test User", 
            start_time=self.start_date, 
            end_time=self.end_date, 
            status='approved'
        )
        BookingItem.objects.create(booking=booking, product=self.tripod, quantity=2)
        
        # ลองจองแพ็คเกจ 1 ชุด (ต้องใช้ Tripod 1 อัน) -> ต้องไม่ได้
        is_valid, msg = AvailabilityService.check_package_availability(self.package, self.start_date, self.end_date, 1)
        self.assertFalse(is_valid)
        self.assertIn("Tripod", msg)

    def test_package_availability_error_accumulation(self):
        """Test 'แฉหมดเปลือก' - ต้องโชว์ Error ทุกรายการที่ขาด"""
        # จอง Camera จนหมด
        booking1 = Booking.objects.create(
            customer_name="User 1", 
            start_time=self.start_date, 
            end_time=self.end_date, 
            status='approved'
        )
        BookingItem.objects.create(booking=booking1, product=self.camera, quantity=5)
        
        # จอง Tripod จนหมด
        booking2 = Booking.objects.create(
            customer_name="User 2", 
            start_time=self.start_date, 
            end_time=self.end_date, 
            status='approved'
        )
        BookingItem.objects.create(booking=booking2, product=self.tripod, quantity=2)
        
        # ลองจองแพ็คเกจ -> ต้องฟ้องว่าขาดทั้ง Camera และ Tripod
        is_valid, msg = AvailabilityService.check_package_availability(self.package, self.start_date, self.end_date, 1)
        
        self.assertFalse(is_valid)
        self.assertIn("Camera", msg)
        self.assertIn("Tripod", msg) # ต้องมีทั้งคู่
