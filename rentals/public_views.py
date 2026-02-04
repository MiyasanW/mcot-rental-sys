# Standard library
from datetime import datetime

# Django
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.contrib.auth.models import User
from django.contrib import messages

# Local
from .models import Equipment, Studio, Product, Package, Booking, BookingItem, Notification
from .cart import Cart
from .forms import BookingAdminForm
from .services.notify import send_line_notify
from .services.availability import AvailabilityService


def home(request):
    """
    Landing page view.
    """
    # Fetch featured equipment (Top 4 active items, ordered by newest)
    featured_equipment = Product.objects.filter(is_active=True).order_by('-id')[:4]
    
    context = {
        'featured_equipment': featured_equipment,
    }
    return render(request, 'rentals/public/home.html', context)

def about(request):
    """
    หน้าเกี่ยวกับเรา (About Us)
    """
    return render(request, 'rentals/public/about.html')

def equipment_catalog(request):
    """
    หน้าแสดงรายการสินค้า (Products)
    รองรับการค้นหา (q) และกรองตามหมวดหมู่ (category)
    """
    query = request.GET.get('q', '')
    category = request.GET.get('category', '')
    
    # เริ่มต้นดึงข้อมูลสินค้าที่เปิดให้เช่า
    product_list = Product.objects.filter(is_active=True).order_by('name')
    
    # กรองตามคำค้นหา
    if query:
        product_list = product_list.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query)
        )
        
    # กรองตามหมวดหมู่
    if category:
        product_list = product_list.filter(category=category)
        
    # --- Date-Based Availability Logic ---
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # Default to Today if no date selected
    if not start_date or not end_date:
         today = timezone.localtime().date()
         start_date = today.strftime("%Y-%m-%d")
         end_date = today.strftime("%Y-%m-%d")
    
    # Validation Date
    search_start_date = None
    search_end_date = None
    
    if start_date and end_date:
        try:
            from django.db.models import Sum
            
            # Parse Date (Assuming format YYYY-MM-DD from HTML5 input)
            search_start_date = datetime.strptime(start_date, "%Y-%m-%d")
            # Set end_date to end of the day (23:59:59)
            search_end_date = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            
            # Calculate Remaining for EACH product in the list
            from rentals.services.availability import AvailabilityService
            for product in product_list:
                product.calculated_remaining = AvailabilityService.get_available_quantity(product, search_start_date, search_end_date)
                product.is_date_filtered = True
                
        except ValueError:
            pass # Invalid date format, ignore
            
    if not search_start_date:
        # Default case: Show TOTAL quantity if no date selected
        for product in product_list:
            product.calculated_remaining = product.quantity
            product.is_date_filtered = False
            
    context = {
        'equipment_list': product_list, 
        'categories': Product.CATEGORY_CHOICES,
        'current_category': category,
        'query': query,
        'start_date': start_date,
        'end_date': end_date,
    }
    return render(request, 'rentals/public/catalog.html', context)

def product_detail(request, product_id):
    """
    หน้ารายละเอียดสินค้า (Product Detail)
    รองรับการระบุวันที่เช่า (start_date, end_date) เพื่อเช็ค Available
    """
    product = get_object_or_404(Product, id=product_id)
    
    # --- Date-Based Availability Logic ---
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    search_start_date = None
    search_end_date = None
    
    # Default: Show "Total Available Now" if no date selected
    # But if date selected, calculate "Available in Range"
    product.calculated_remaining = product.remaining_quantity # Default fallback
    
    if start_date and end_date:
        try:
            from django.db.models import Sum
            
            search_start_date = datetime.strptime(start_date, "%Y-%m-%d")
            # Set end_date to end of the day (23:59:59)
            search_end_date = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            
            # Check overlap via Service
            from rentals.services.availability import AvailabilityService
            product.calculated_remaining = AvailabilityService.get_available_quantity(product, search_start_date, search_end_date)
            product.is_date_filtered = True
            
        except ValueError:
            pass 
    
    # Related products (Same category, exclude self)
    related_products = Product.objects.filter(
        category=product.category, 
        is_active=True
    ).exclude(id=product.id)[:4]
    
    context = {
        'product': product,
        'related_products': related_products,
        'start_date': search_start_date if search_start_date else start_date,
        'end_date': search_end_date if search_end_date else end_date,
    }
    
    if search_start_date and search_end_date:
        # Use .date() to avoid timezone/time difference issues affecting day count
        delta = search_end_date.date() - search_start_date.date()
        context['days'] = max(1, delta.days + 1)
    else:
        context['days'] = 1

    return render(request, 'rentals/public/product_detail.html', context)

def studios(request):
    """
    หน้าแสดงรายการสตูดิโอ (Studio List)
    """
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    studios = Studio.objects.all().order_by('name')
    
    if start_date and end_date:
        try:
            from datetime import datetime
            from rentals.services.availability import AvailabilityService
            
            s_dt = datetime.strptime(start_date, "%Y-%m-%d")
            e_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            
            for studio in studios:
                is_available, _ = AvailabilityService.check_resource_overlap('studios', studio, s_dt, e_dt)
                studio.is_available = is_available
                studio.is_date_filtered = True
                
        except ValueError:
            pass

    return render(request, 'rentals/public/studios.html', {
        'studios': studios,
        'start_date': start_date,
        'end_date': end_date
    })

def studio_detail(request, studio_id):
    """
    หน้ารายละเอียดสตูดิโอ (Studio Detail)
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    # --- Availability Logic ---
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    is_available = True
    
    if start_date and end_date:
        try:
            from datetime import datetime
            s_date = datetime.strptime(start_date, "%Y-%m-%d")
            # Set end_date to end of the day (23:59:59)
            e_date = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            
            # Check overlap logic
            # Excluding 'draft', 'completed', 'problem' from blocking availability? 
            # Or strict check? Usually 'quotation_sent' + locks slot.
            conflict = Booking.objects.filter(
                studios=studio,
                status__in=['quotation_sent', 'pending_deposit', 'approved', 'active'],
                start_time__lte=e_date,
                end_time__gte=s_date
            ).exists()
            
            if conflict:
                is_available = False
                
        except ValueError:
            pass
            
    return render(request, 'rentals/public/studio_detail.html', {
        'studio': studio,
        'start_date': start_date,
        'end_date': end_date,
        'is_available': is_available
    })

def studio_booking(request, studio_id):
    """
    หน้าจองสตูดิโอ (Direct Booking Form)
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    if request.method == 'POST':
        customer_name = request.POST.get('customer_name')
        customer_phone = request.POST.get('customer_phone')
        customer_email = request.POST.get('customer_email')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        start_time = request.POST.get('start_time', '09:00')
        end_time = request.POST.get('end_time', '18:00')
        
        try:
            from datetime import datetime
            # Parse date and time from form
            s_dt = datetime.strptime(f"{start_date} {start_time}", "%Y-%m-%d %H:%M")
            e_dt = datetime.strptime(f"{end_date} {end_time}", "%Y-%m-%d %H:%M")
            
            # 1. Validate Availability
            from rentals.services.availability import AvailabilityService
            is_valid, conflict = AvailabilityService.check_resource_overlap('studios', studio, s_dt, e_dt)
            
            if not is_valid:
                # Format conflict message
                conflict_msg = f"ขออภัย สตูดิโอไม่ว่างในช่วงเวลานี้ (ติดจอง Booking #{conflict.id})"
                return render(request, 'rentals/public/studio_booking.html', {
                    'studio': studio, 
                    'error': conflict_msg,
                    'start_date': start_date,
                    'end_date': end_date,
                    'start_time': start_time,
                    'end_time': end_time,
                    'initial_name': customer_name,
                    'initial_phone': customer_phone,
                    'initial_email': customer_email
                })

            # 2. Create Booking
            booking = Booking.objects.create(
                customer_name=customer_name,
                customer_phone=customer_phone,
                customer_email=customer_email,
                start_time=s_dt,
                end_time=e_dt,
                status='draft',
                created_by=request.user if request.user.is_authenticated else None
            )
            booking.studios.add(studio)
            
            # 3. Send Notification
            from rentals.services.notify import send_line_notify
            try:
                msg = f"\n📦 จองสตูดิโอใหม่ #{booking.id}\n" \
                      f"ลูกค้า: {booking.customer_name}\n" \
                      f"สตูดิโอ: {studio.name}\n" \
                      f"วันที่: {s_dt.strftime('%d/%m/%Y %H:%M')} - {e_dt.strftime('%H:%M')}\n" \
                      f"สถานะ: รอตรวจสอบ (Draft)"
                send_line_notify(msg)
            except Exception:
                pass # Fail silently for notification
            
            return render(request, 'rentals/public/booking_success.html', {'booking': booking})
            
        except ValueError as e:
            return render(request, 'rentals/public/studio_booking.html', {
                'studio': studio, 
                'error': "ข้อมูลวันที่หรือเวลาไม่ถูกต้อง กรุณาลองใหม่",
                'start_date': start_date,
                'end_date': end_date,
                'start_time': start_time,
                'end_time': end_time
            })
            
    # GET Request
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    context = {
        'studio': studio,
        'start_date': start_date,
        'end_date': end_date,
        'duration_days': 1
    }
    
    # Calculate Duration
    if start_date and end_date:
        try:
            from datetime import datetime
            s = datetime.strptime(start_date, "%Y-%m-%d")
            e = datetime.strptime(end_date, "%Y-%m-%d")
            delta = e - s
            context['duration_days'] = max(1, delta.days + 1)
        except ValueError:
            pass

    # Pre-fill user data
    if request.user.is_authenticated:
        context['initial_name'] = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
        context['initial_email'] = request.user.email
        if hasattr(request.user, 'profile'):
            context['initial_phone'] = request.user.profile.phone

    return render(request, 'rentals/public/studio_booking.html', context)

def packages(request):
    """
    หน้าแสดงแพ็คเกจราคา (Packages)
    """
    packages = Package.objects.filter(is_active=True).prefetch_related('items__product').order_by('price')
    return render(request, 'rentals/public/packages.html', {
        'packages': packages
    })

def vehicles(request):
    """
    แสดงรายการยานพาหนะกองถ่าย (Production Vehicles)
    """
    # 1. รับค่า Date Filter (เหมือน Catalog)
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    vehicles = Product.objects.filter(category='vehicle', is_active=True).order_by('name')
    
    # 2. Logic คำนวณจำนวนว่าง (Reused from Catalog)
    search_start_date = None
    search_end_date = None
    
    if not start_date or not end_date:
         today = timezone.localtime().date()
         start_date = today.strftime("%Y-%m-%d")
         end_date = today.strftime("%Y-%m-%d")

    if start_date and end_date:
        try:
            search_start_date = datetime.strptime(start_date, "%Y-%m-%d")
            search_end_date = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            
            from rentals.services.availability import AvailabilityService
            for v in vehicles:
                v.calculated_remaining = AvailabilityService.get_available_quantity(v, search_start_date, search_end_date)
                v.is_date_filtered = True
        except ValueError:
            pass
            
    if not search_start_date:
        for v in vehicles:
            v.calculated_remaining = v.quantity
            v.is_date_filtered = False

    return render(request, 'rentals/public/vehicles.html', {
        'vehicles': vehicles,
        'search_start_date': start_date,
        'search_end_date': end_date,
        'today_date': timezone.localtime().strftime("%Y-%m-%d")
    })

def portfolio(request):
    """
    หน้าผลงานที่ผ่านมา (Portfolio)
    """
    return render(request, 'rentals/public/portfolio.html')

def faq(request):
    """
    หน้าคำถามที่พบบ่อย (FAQ)
    """
    return render(request, 'rentals/public/faq.html')

def contact(request):
    """
    หน้าติดต่อเรา (Contact Us)
    """
    return render(request, 'rentals/public/contact.html')

# --- Cart System ---

@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))
    
    # Validation: Date is mandatory for rental
    start_date = request.POST.get('start_date')
    end_date = request.POST.get('end_date')
    
    if not start_date or not end_date:
        return redirect('product_detail', product_id=product.id)

    # --- Date Change Logic ---
    current_start = request.session.get('booking_start_date')
    current_end = request.session.get('booking_end_date')
    confirm_reset = request.POST.get('confirm_reset') == 'true'

    # If cart has items and dates mismatch, and not confirmed yet
    if len(cart) > 0 and current_start and (current_start != start_date or current_end != end_date):
        if not confirm_reset:
            # Render Confirmation Page
            context = {
                'product': product,
                'quantity': quantity,
                'old_start_date': current_start,
                'old_end_date': current_end,
                'new_start_date': start_date,
                'new_end_date': end_date,
                'form_action': reverse('cart_add', args=[product.id]),
            }
            return render(request, 'rentals/public/confirm_date_change.html', context)
        else:
            # Smart Migration: Try to keep items that are available
            removed_items = []
            kept_items = []
            
            # Parse new dates
            try:
                new_s = datetime.strptime(start_date, "%Y-%m-%d")
                new_e = datetime.strptime(end_date, "%Y-%m-%d")
                
                # Check Availability Service
                from rentals.services.availability import AvailabilityService
                
                # Iterate over a list of items to allow modification during iteration
                for item in list(cart):
                    if item.get('type') == 'package':
                        pkg = item['package']
                        is_available, _ = AvailabilityService.check_package_availability(pkg, new_s, new_e, item['quantity'])
                        if not is_available:
                            cart.remove(package=pkg)
                            removed_items.append(pkg.name)
                    else:
                        product = item['product']
                        is_available, _ = AvailabilityService.check_availability(product, new_s, new_e, item['quantity'])
                        
                        if not is_available:
                            cart.remove(product=product)
                            removed_items.append(product.name)
                        else:
                            kept_items.append(product.name)
                        
            except ValueError:
                # Should not happen if confirmed via form, but safety first
                pass

            # Global Message
            if removed_items:
                messages.warning(request, f"เปลี่ยนวันที่สำเร็จ: มีสินค้าบางรายการไม่ว่างในช่วงเวลาใหม่และถูกนำออก ({', '.join(removed_items)})")
            else:
                messages.success(request, "ดำเนินการเปลี่ยนวันที่เรียบร้อยแล้ว รายการสินค้าของคุณได้รับการอัปเดต")

    # Save dates to SESSION (Global Booking Period)
    request.session['booking_start_date'] = start_date
    request.session['booking_end_date'] = end_date
    
    # Check Stock using Centralized Service (Consistently ignores expired drafts)
    from rentals.services.availability import AvailabilityService
    
    # Parse dates for validation
    try:
        s_date = datetime.strptime(start_date, "%Y-%m-%d")
        e_date = datetime.strptime(end_date, "%Y-%m-%d")
        
        # Use Service to check availability
        is_available, error_msg = AvailabilityService.check_availability(product, s_date, e_date, quantity)
        
        if not is_available:
            messages.error(request, error_msg)
            # Redirect back with dates preserved
            return redirect(f"{redirect('product_detail', product_id=product.id).url}?start_date={start_date}&end_date={end_date}")
            
    except ValueError:
        # Invalid date format
        messages.error(request, "ข้อมูลวันที่ไม่ถูกต้อง")
        return redirect('product_detail', product_id=product.id)
        
    # Use update_quantity=True to REPLACE the quantity instead of adding to it
    # This prevents accidental "9x" if user clicks repeatedly
    cart.add(product=product, quantity=quantity, update_quantity=True)
    return redirect('cart_detail')

def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    return redirect('cart_detail')

def cart_detail(request):
    cart = Cart(request)
    # Pass persistent booking dates to template
    start_date = request.session.get('booking_start_date')
    end_date = request.session.get('booking_end_date')
    
    # Calculate Duration Days
    duration_days = 1
    if start_date and end_date:
        try:

            s = datetime.strptime(start_date, "%Y-%m-%d")
            e = datetime.strptime(end_date, "%Y-%m-%d")
            delta = e - s
            duration_days = max(1, delta.days + 1)
        except ValueError:
            pass

    return render(request, 'rentals/public/cart_detail.html', {
        'cart': cart,
        'start_date': start_date,
        'end_date': end_date,
        'duration_days': duration_days
    })

def checkout(request):

    cart = Cart(request)
    if len(cart) == 0:
        messages.warning(request, "ตะกร้าสินค้าว่างเปล่า กรุณาเลือกสินค้าก่อนทำการจอง")
        return redirect('equipment_catalog')
        
    if request.method == 'POST':
        # รับข้อมูลจากฟอร์ม Checkout (หรือใช้ข้อมูลจาก User ถ้าไม่ได้กรอก)
        customer_name = request.POST.get('customer_name')
        customer_phone = request.POST.get('customer_phone')
        customer_email = request.POST.get('customer_email')
        start_date = request.POST.get('start_date')
        start_time = request.POST.get('start_time')
        end_date = request.POST.get('end_date')
        end_time = request.POST.get('end_time')
        
        # Combine Date & Time
        try:
            start_dt = datetime.strptime(f"{start_date} {start_time}", "%Y-%m-%d %H:%M")
            end_dt = datetime.strptime(f"{end_date} {end_time}", "%Y-%m-%d %H:%M")

            # Validate required fields
            if not all([customer_name, customer_phone, customer_email]):
                 raise ValueError("กรุณากรอกข้อมูลให้ครบถ้วน")
            
            # Validate stock availability
            is_valid, error = AvailabilityService.validate_cart(cart, start_dt, end_dt)
            if not is_valid:
                # Calculate duration for re-render
                delta = end_dt - start_dt
                duration_days = max(1, delta.days + 1)
                
                context = {
                    'cart': cart,
                    'error': error,
                    'duration_days': duration_days,
                    'initial_start_date': start_date,
                    'initial_end_date': end_date,
                    'initial_name': customer_name,
                    'initial_phone': customer_phone,
                    'initial_email': customer_email,
                    # Pass times back so they don't reset if we had fields for them (though currently hidden/derived)
                }
                return render(request, 'rentals/public/checkout.html', context)
            
            # Create booking using service
            from rentals.services.booking_service import BookingService
            booking_data = {
                'customer_name': customer_name,
                'customer_phone': customer_phone,
                'customer_email': customer_email,
                'start_time': start_dt,
                'end_time': end_dt,
                'status': 'draft'
            }
            
            booking = BookingService.create_booking_from_cart(
                cart=cart,
                booking_data=booking_data,
                user=request.user if request.user.is_authenticated else None
            )
            
            # Clear cart
            cart.clear()

            
            return render(request, 'rentals/public/booking_success.html', {'booking': booking})
            
        except ValueError as e:
            # Handle Validation error (Missing fields or Date parsing)
            context = {
                'cart': cart,
                'error': str(e) if str(e) else "รูปแบบวันที่หรือเวลาไม่ถูกต้อง",
                'duration_days': 1,
                'initial_start_date': start_date,
                'initial_end_date': end_date,
                'initial_name': customer_name,
                'initial_phone': customer_phone,
                'initial_email': customer_email,
            }
            return render(request, 'rentals/public/checkout.html', context)
    
    # Pre-fill data for GET request
    context = {'cart': cart, 'today': timezone.now().date().isoformat()}

    # Pre-fill Booking Dates from Session if available
    context['initial_start_date'] = request.session.get('booking_start_date')
    context['initial_end_date'] = request.session.get('booking_end_date')

    # Calculate Duration Days for Display
    if context['initial_start_date'] and context['initial_end_date']:
        try:

            s = datetime.strptime(context['initial_start_date'], "%Y-%m-%d")
            e = datetime.strptime(context['initial_end_date'], "%Y-%m-%d")
            delta = e - s
            context['duration_days'] = max(1, delta.days + 1) # Inclusive
        except ValueError:
             context['duration_days'] = 1
    else:
        context['duration_days'] = 1

    if request.user.is_authenticated:
        context['initial_name'] = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
        context['initial_email'] = request.user.email
        # Try to get phone from Profile if exists
        if hasattr(request.user, 'profile'):
            context['initial_phone'] = request.user.profile.phone
        
    return render(request, 'rentals/public/checkout.html', context)

# --- Authentication & Legal ---
from .forms import RegisterForm
from django.contrib.auth import login

def register_view(request):
    """
    หน้าลงทะเบียนลูกค้าใหม่
    """
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user) # Auto login after register
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'rentals/public/register.html', {'form': form})

def terms_of_use(request):
    """
    หน้าเงื่อนไขการใช้งาน
    """
    return render(request, 'rentals/public/terms.html')

from django.contrib.auth.decorators import login_required

@login_required
def profile_view(request):
    """
    หน้าโปรไฟล์ผู้ใช้ แสดงประวัติการจองและสถานะ
    """
    # ดึงประวัติการจองของผู้ใช้ เรียงจากล่าสุดไปเก่าสุด
    bookings = Booking.objects.filter(created_by=request.user).order_by('-created_at')
    
    context = {
        'bookings': bookings,
    }
    return render(request, 'rentals/public/profile.html', context)

@login_required
def booking_detail(request, booking_id):
    """
    หน้าแสดงรายละเอียดการจองแบบเต็ม (Full Page)
    """
    booking = get_object_or_404(Booking, id=booking_id, created_by=request.user)
    
    # Mock Bank Details (In real app, move to Settings or Model)
    bank_details = {
        'name': 'ธนาคารกสิกรไทย (KBANK)',
        'account_name': 'บมจ. อสมท',
        'account_number': '012-3-45678-9',
        'branch': 'สาขาเซ็นทรัลพระราม 9'
    }

    context = {
        'booking': booking,
        'bank_details': bank_details
    }
    return render(request, 'rentals/public/booking_detail.html', context)

@login_required
@require_POST
def upload_slip(request, booking_id):
    """
    Handle payment slip upload for a booking.
    Transitions status: pending_deposit -> verification_pending
    """
    booking = get_object_or_404(Booking, id=booking_id, created_by=request.user)
    
    # Allow upload only if status is pending_deposit
    # Strict flow: only pending_deposit (Admin must approve first)
    allowed_statuses = ['pending_deposit']
    
    if booking.status not in allowed_statuses:
        from django.contrib import messages
        messages.error(request, "ไม่สามารถแจ้งชำระเงินได้ในสถานะนี้")
        return redirect('booking_detail', booking_id=booking.id)
        
    payment_slip = request.FILES.get('payment_slip')
    if payment_slip:
        booking.payment_slip = payment_slip
        booking.status = 'verification_pending'
        booking.save()
        
        # Send Notification (Admin)
        from rentals.services.notification_service import NotificationService
        NotificationService.send_notification(booking, 'verification_pending')
        
        from django.contrib import messages
        messages.success(request, f"อัปโหลดสลิปเรียบร้อยแล้ว (Booking #{booking.id}) เจ้าหน้าที่จะตรวจสอบยอดเงินและยืนยันสถานะเร็วๆ นี้")
    else:
        from django.contrib import messages
        messages.error(request, "กรุณาเลือกไฟล์รูปภาพ")
        
    return redirect('booking_detail', booking_id=booking.id)

@require_POST
def cart_add_package(request, package_id):
    """
    Add a package to the cart.
    Includes date validation and global date change logic.
    """
    cart = Cart(request)
    package = get_object_or_404(Package, id=package_id)
    quantity = int(request.POST.get('quantity', 1)) # Get quantity from form
    
    # 1. Get Dates from Form
    start_date = request.POST.get('start_date')
    end_date = request.POST.get('end_date')
    
    if not start_date or not end_date:
        messages.error(request, "กรุณาระบุวันรับและคืนอุปกรณ์")
        return redirect('package_detail', package_id=package.id)

    # 2. Check for Date Conflicts (Global Session)
    current_start = request.session.get('booking_start_date')
    current_end = request.session.get('booking_end_date')
    confirm_reset = request.POST.get('confirm_reset') == 'true'

    if len(cart) > 0 and current_start and (current_start != start_date or current_end != end_date):
        if not confirm_reset:
            # Render Confirmation Page (Generic Context)
            context = {
                'product': package, 
                'quantity': quantity, # Pass quantity
                'old_start_date': current_start,
                'old_end_date': current_end,
                'new_start_date': start_date,
                'new_end_date': end_date,
                'form_action': reverse('cart_add_package', args=[package.id]),
            }
            return render(request, 'rentals/public/confirm_date_change.html', context)
        else:
            # Smart Migration: Check if existing items are available in new dates
            removed_items = []
            
            try:
                new_s = datetime.strptime(start_date, "%Y-%m-%d")
                new_e = datetime.strptime(end_date, "%Y-%m-%d")
                
                # Check Availability Service
                from rentals.services.availability import AvailabilityService
                
                for item in list(cart):
                    # Handle both Product and Package types
                    if item.get('type') == 'package':
                        pkg = item['package']
                        is_valid, _ = AvailabilityService.check_package_availability(pkg, new_s, new_e, item['quantity'])
                        if not is_valid:
                            cart.remove(package=pkg)
                            removed_items.append(pkg.name)
                    else:
                        prod = item['product']
                        is_valid, _ = AvailabilityService.check_availability(prod, new_s, new_e, item['quantity'])
                        if not is_valid:
                            cart.remove(product=prod)
                            removed_items.append(prod.name)
                        
            except ValueError:
                pass

            if removed_items:
                messages.warning(request, f"เปลี่ยนวันที่สำเร็จ: มีรายการถูกนำออกเนื่องจากไม่ว่าง ({', '.join(removed_items)})")
            else:
                messages.success(request, "เปลี่ยนวันที่สำเร็จ")

    # 3. Update Session Dates
    request.session['booking_start_date'] = start_date
    request.session['booking_end_date'] = end_date
    
    # 4. Check Availability for THIS package
    from rentals.services.availability import AvailabilityService
    
    try:
        s_date = datetime.strptime(start_date, "%Y-%m-%d")
        e_date = datetime.strptime(end_date, "%Y-%m-%d")
        
        # Check against requested quantity
        is_valid, msg = AvailabilityService.check_package_availability(package, s_date, e_date, quantity)
        if not is_valid:
            messages.error(request, msg)
            return redirect('package_detail', package_id=package.id)
            
    except ValueError:
        messages.error(request, "รูปแบบวันที่ไม่ถูกต้อง")
        return redirect('package_detail', package_id=package.id)

    # 5. Add to Cart
    cart.add(package=package, quantity=quantity)
    messages.success(request, f"เพิ่มแพ็คเกจ '{package.name}' จำนวน {quantity} ชุด ลงในตะกร้าแล้ว")
    return redirect('cart_detail')

def cart_remove_package(request, package_id):
    cart = Cart(request)
    package = get_object_or_404(Package, id=package_id)
    cart.remove(package=package)
    return redirect('cart_detail')

def package_detail(request, package_id):
    """
    แสดงรายละเอียดแพ็คเกจ
    """
    package = get_object_or_404(Package, id=package_id)
    
    context = {
        'package': package,
        'initial_start_date': request.session.get('booking_start_date'),
        'initial_end_date': request.session.get('booking_end_date'),
    }
    return render(request, 'rentals/public/package_detail.html', context)

from django.http import JsonResponse

def check_package_availability_api(request, package_id):
    """
    API for checking availability of items in a package for a given date range.
    Returns JSON.
    """
    package = get_object_or_404(Package, id=package_id)
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    quantity = int(request.GET.get('quantity', 1)) # Support Quantity
    
    if not start_date or not end_date:
        return JsonResponse({'error': 'Missing dates'}, status=400)
        
    try:
        s_date = datetime.strptime(start_date, "%Y-%m-%d")
        e_date = datetime.strptime(end_date, "%Y-%m-%d")
        
        # End Date should be inclusive logic (End of Day)
        e_date = e_date.replace(hour=23, minute=59, second=59)

        from rentals.services.availability import AvailabilityService
        
        items_status = []
        all_available = True
        
        for item in package.items.all():
            # Calculate total required for this item based on package qty
            required_qty = item.quantity * quantity
            is_valid, msg = AvailabilityService.check_availability(item.product, s_date, e_date, required_qty)
            items_status.append({
                'product_id': item.product.id,
                'name': item.product.name,
                'is_available': is_valid,
                'message': msg
            })
            if not is_valid:
                all_available = False
                
        return JsonResponse({
            'available': all_available,
            'items': items_status
        })

    except ValueError:
        return JsonResponse({'error': 'Invalid date format'}, status=400)
