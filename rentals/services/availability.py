from django.utils import timezone
from django.db.models import Sum, Q
from django.core.cache import cache
from datetime import timedelta

# Import models inside functions to avoid circular imports if strictly necessary, 
# but usually service layers are imported by views/forms, so importing models here is fine.
from rentals.models import BookingItem, Booking

class AvailabilityService:
    """
    Centralized service for checking product availability and stock.
    Replaces ad-hoc logic in views and models.
    """

    @staticmethod
    def get_booked_quantity(product, start_time, end_time, exclude_booking_id=None):
        """
        Calculates how many units of a product are booked/reserved 
        during the specified time range.
        
        Args:
            product: The Product instance.
            start_time: datetime object (inclusive start).
            end_time: datetime object (exclusive end).
            exclude_booking_id: (Optional) ID of a booking to ignore (for edit mode).
            
        Returns:
            int: Total quantity booked.
        """
        if not start_time or not end_time:
            return 0

        # Query for overlapping bookings
        # Status that consumes availability:
        # - draft (temporarily locks stock)
        # - quotation_sent
        # - pending_deposit
        # - approved
        # - active
        # (completed/problem/cancelled do NOT consume stock for future dates, usually)
        # Note: 'problem' items might need manual check, but for now we assume they are returned or handled separately.
        
        # Passive Expiry Logic:
        # - Drafts expire after 6 HOURS.
        # - Confirmed bookings (quotation_sent, etc) do NOT expire automatically here.
        
        expiry_time = timezone.now() - timedelta(hours=6)
        
        # Valid bookings are:
        # 1. Status is 'draft' AND created AFTER expiry_time (Fresh Drafts)
        # 2. Status is NOT 'draft' (Approved/Active etc)
        
        status_filter = Q(booking__status='draft', booking__created_at__gte=expiry_time) | \
                        Q(booking__status__in=['pending_deposit', 'approved', 'active'])
        
        query = status_filter & \
                Q(product=product) & \
                Q(booking__start_time__lt=end_time) & \
                Q(booking__end_time__gt=start_time)

        if exclude_booking_id:
            query &= ~Q(booking__id=exclude_booking_id)

        booked_qty = BookingItem.objects.filter(query).aggregate(Sum('quantity'))['quantity__sum'] or 0
        return booked_qty

    @staticmethod
    def get_available_quantity(product, start_time, end_time, exclude_booking_id=None):
        """
        Returns the actual number of items available for booking in the given range.
        
        Formula: Total Stock - Max(Booked Quantity in overlap)
        
        **Real-time check** (Cache removed to prevent race conditions).
        """
        booked_qty = AvailabilityService.get_booked_quantity(product, start_time, end_time, exclude_booking_id)
        available = max(0, product.quantity - booked_qty)
        
        return available

    @staticmethod
    def invalidate_availability_cache(product_id):
        """
        Clears cache for a product.
        Note: Since keys depend on dates, exact clearing is hard.
        For V1, we accept that cache might be stale for 60s.
        But we can try to clear simple keys if we had them or use a versioning strategy.
        
        For now, this is a placeholder/noop because our keys are complex (date-based).
        Real-time booking validation always bypasses cache by re-calculation.
        """
        pass

    @staticmethod
    def check_availability(product, start_time, end_time, requested_quantity=1, exclude_booking_id=None):
        """
        Checks if a specific quantity can be booked.
        
        Returns:
            (bool, str): (True, "") if available, (False, "Error message") if not.
        """
        available = AvailabilityService.get_available_quantity(product, start_time, end_time, exclude_booking_id)
        if available >= requested_quantity:
            return True, ""
        
        msg = f"สินค้า '{product.name}' ไม่พอสำหรับการจองในช่วงเวลานี้ (เหลือ {available} ชิ้น)"
        return False, msg

    @staticmethod
    def check_resource_overlap(resource_field, resource_instance, start_time, end_time, exclude_booking_id=None):
        """
        Checks if a specific resource (Equipment, Studio, Staff) is booked in the given range.
        
        Args:
            resource_field: Field name in Booking model (e.g., 'equipment', 'studios', 'staff')
            resource_instance: The specific object instance.
            start_time, end_time: datetime range.
            exclude_booking_id: ID to exclude.
            
        Returns:
            (bool, Booking/None): (True, None) if available.
                                  (False, ConflictingBooking) if overlapping.
        """
        # Statuses that block resources
        blocking_statuses = ['approved', 'active', 'pending_deposit', 'verification_pending'] 
        
        query = Q(status__in=blocking_statuses) & \
                Q(start_time__lt=end_time) & \
                Q(end_time__gt=start_time)

        # Dynamic field lookup
        kwargs = {resource_field: resource_instance}
        query &= Q(**kwargs)

        if exclude_booking_id:
            query &= ~Q(id=exclude_booking_id)

        conflict = Booking.objects.filter(query).first()
        if conflict:
            return False, conflict
            
        return True, None

    @staticmethod
    def check_package_availability(package, start_time, end_time, requested_quantity=1, exclude_booking_id=None):
        """
        Checks if a package can be booked by checking availability of ALL its contents.
        """
        for pkg_item in package.items.all():
            required_qty = pkg_item.quantity * requested_quantity
            is_valid, msg = AvailabilityService.check_availability(
                pkg_item.product, 
                start_time, 
                end_time, 
                required_qty, 
                exclude_booking_id
            )
            if not is_valid:
                return False, f"แพ็คเกจไม่พร้อม: {msg}"
        
        return True, ""

    @staticmethod
    def validate_cart(cart, start_time, end_time):
        """
        Validates an entire cart against the requested time range.
        Handles both Products and Packages.
        """
        if not start_time or not end_time:
            return False, "กรุณาระบุวันเวลารับ-คืนของ"
            
        for item in cart:
            quantity = item['quantity']
            
            if item.get('type') == 'package':
                # Handle Package
                package = item['package']
                is_valid, error_msg = AvailabilityService.check_package_availability(package, start_time, end_time, quantity)
            else:
                # Handle Product (Default)
                product = item['product']
                is_valid, error_msg = AvailabilityService.check_availability(product, start_time, end_time, quantity)

            if not is_valid:
                return False, error_msg
                
        return True, ""
