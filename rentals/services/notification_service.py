from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from rentals.models import Notification
from rentals.services.notify import send_line_notify
from decimal import Decimal

class NotificationService:
    @staticmethod
    def send_notification(booking, event_type):
        """
        Send notifications via multiple channels based on event type.
        
        Event Types:
        - 'pending_deposit': Admin approved & sent quote. Customer needs to pay.
        - 'verification_pending': Customer uploaded slip. Admin needs to check.
        - 'approved': Admin confirmed payment.
        """
        
        # 1. Create Web Notification
        if event_type == 'pending_deposit':
            msg = f"Booking #{booking.id}: เจ้าหน้าที่สรุปราคาแล้ว กรุณาชำระเงิน"
            link = f"/rentals/booking/{booking.id}/"
            Notification.objects.create(recipient=booking.created_by, message=msg, link=link, notification_type='info')
            
            # Send Email
            total_price = booking.calculate_total_price() or 0
            deposit_amount = total_price * Decimal('0.3')
            context = {
                'booking': booking,
                'deposit_amount': f"{deposit_amount:,.2f}",
                'domain': 'http://127.0.0.1:8000' # TODO: Get from settings
            }
            NotificationService.send_email(booking, "แจ้งสรุปยอดชำระเงิน (Payment Required)", "rentals/emails/pending_deposit.html", context)
            
        elif event_type == 'verification_pending':
            # Notify Admin (Line)
            msg = f"💸 แจ้งโอนเงินใหม่: Booking #{booking.id} ({booking.customer_name}) รอตรวจสอบสลิป"
            send_line_notify(msg)
            
        elif event_type == 'approved':
            msg = f"Booking #{booking.id}: ยืนยันการจองเรียบร้อยแล้ว เตรียมรับของได้เลย"
            link = f"/rentals/booking/{booking.id}/"
            Notification.objects.create(recipient=booking.created_by, message=msg, link=link, notification_type='success')
            
            # Send Email
            context = {
                'booking': booking,
                'domain': 'http://127.0.0.1:8000'
            }
            NotificationService.send_email(booking, "ยืนยันการจอง (Booking Confirmed)", "rentals/emails/booking_approved.html", context)

    @staticmethod
    def send_email(booking, subject, template_path, context=None):
        if not booking.customer_email:
            return
            
        if context is None:
            context = {'booking': booking}
            
        try:
            html_message = render_to_string(template_path, context)
            plain_message = strip_tags(html_message)
            
            send_mail(
                subject=f"[MCOT Rental] {subject} #{booking.id}",
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.customer_email],
                html_message=html_message,
                fail_silently=False,
            )
        except Exception as e:
            print(f"Error sending email: {e}")
