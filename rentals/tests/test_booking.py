from django.test import TestCase
from django.utils import timezone
from datetime import timedelta, datetime
from rentals.models import Product, Package, Booking, BookingItem, BookingPackage
from rentals.services.booking_service import BookingService
from django.contrib.auth.models import User

class BookingServiceTest(TestCase):
    def setUp(self):
        self.camera = Product.objects.create(name="Camera", quantity=5, price=1000)
        self.user = User.objects.create_user(username="testuser", password="password")
        self.start_time = timezone.now() + timedelta(days=1)
        self.end_time = self.start_time + timedelta(days=1)

    def test_create_booking_from_cart_success(self):
        """Test สร้าง Booking จาก Cart ได้สำเร็จ"""
        # Mock Cart items
        cart_items = [
            {
                'type': 'product',
                'product': self.camera,
                'quantity': 2,
                'price': 1000
            }
        ]
        
        booking_data = {
            'customer_name': "John Doe",
            'customer_phone': "0999999999",
            'customer_email': "john@example.com",
            'start_time': self.start_time,
            'end_time': self.end_time
        }
        
        booking = BookingService.create_booking_from_cart(cart_items, booking_data, self.user)
        
        self.assertIsNotNone(booking.id)
        self.assertEqual(booking.customer_name, "John Doe")
        self.assertEqual(booking.status, "draft")
        self.assertEqual(booking.items.count(), 1)
        self.assertEqual(booking.items.first().quantity, 2)
        
    def test_create_booking_fail_empty_cart(self):
        """Test ว่าถ้าตะกร้าว่างต้อง Error"""
        cart_items = []
        booking_data = {
            'customer_name': "John",
            'start_time': self.start_time,
            'end_time': self.end_time
        }
        
        with self.assertRaises(ValueError):
            BookingService.create_booking_from_cart(cart_items, booking_data)

    def test_create_booking_fail_overbooking(self):
        """Test ว่าถ้าจองเกินสต็อกในขณะ Create ต้อง Error (Double Check)"""
        # จองไปแล้ว 5 (เต็ม)
        BookingItem.objects.create(
            booking=Booking.objects.create(start_time=self.start_time, end_time=self.end_time, status='approved'), 
            product=self.camera, 
            quantity=5
        )
        
        cart_items = [{'type': 'product', 'product': self.camera, 'quantity': 1, 'price': 1000}]
        booking_data = {
            'customer_name': "John",
            'customer_phone': "099", 
            'customer_email': "a@b.com",
            'start_time': self.start_time, 
            'end_time': self.end_time
        }
        
        # ต้อง Error เพราะ AvailabilityService จะถูกเรียกใน Transaction
        with self.assertRaisesRegex(ValueError, "Booking Error"):
            BookingService.create_booking_from_cart(cart_items, booking_data)
