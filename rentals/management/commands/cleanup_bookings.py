from django.core.management.base import BaseCommand
from django.utils import timezone
from rentals.models import Booking
from datetime import timedelta

class Command(BaseCommand):
    help = 'Auto-cancel unpaid bookings older than 24 hours (Anti-Hoarding)'

    def handle(self, *args, **options):
        # 1. Cancel "Pending Deposit" (Waiting for Payment) > 24 Hours
        # This is the Anti-Hoarding logic
        expiry_time = timezone.now() - timedelta(hours=24)
        
        expired_bookings = Booking.objects.filter(
            status='pending_deposit',
            updated_at__lt=expiry_time # Use updated_at (time since admin sent quote)
        )
        
        count = expired_bookings.count()
        if count > 0:
            self.stdout.write(self.style.WARNING(f"Found {count} expired bookings (Pending Deposit > 24h). Cancelling..."))
            
            for booking in expired_bookings:
                booking.status = 'cancelled'
                booking.save()
                self.stdout.write(f"- Cancelled Booking #{booking.id} ({booking.customer_name})")
                
            self.stdout.write(self.style.SUCCESS(f"Successfully cancelled {count} bookings."))
        else:
            self.stdout.write("No expired bookings found.")
            
        # 2. (Optional) cleanup old Drafts > 48 Hours? 
        # AvailabilityService already ignores them after 6h, but we can hard-delete or cancel them here to clean DB.
        draft_expiry = timezone.now() - timedelta(hours=48)
        old_drafts = Booking.objects.filter(status='draft', created_at__lt=draft_expiry)
        draft_count = old_drafts.update(status='cancelled')
        if draft_count > 0:
             self.stdout.write(self.style.SUCCESS(f"Cleaned up {draft_count} old drafts (>48h)."))
