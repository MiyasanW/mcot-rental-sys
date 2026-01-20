def studio_detail(request, studio_id):
    """
    หน้ารายละเอียดสตูดิโอ (Studio Detail)
    """
    studio = get_object_or_404(Studio, id=studio_id)
    
    # --- Availability Logic ---
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    is_available = True
    booking_conflict = None
    
    if start_date and end_date:
        try:
            from datetime import datetime
            s_date = datetime.strptime(start_date, "%Y-%m-%d")
            e_date = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            
            # Use Service to check (Assuming extended AvailabilityService or direct check)
            # For simplicity: Direct check here or new service method
            # Reusing Booking Check logic
            conflict = Booking.objects.filter(
                studios=studio,
                status__in=['quotation_sent', 'pending_deposit', 'approved', 'active'],
                start_time__lte=e_date,
                end_time__gte=s_date
            ).first()
            
            if conflict:
                is_available = False
                booking_conflict = conflict
                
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
        
        try:
            from datetime import datetime
            # Default times: 09:00 - 18:00
            s_dt = datetime.strptime(f"{start_date} 09:00", "%Y-%m-%d %H:%M")
            e_dt = datetime.strptime(f"{end_date} 18:00", "%Y-%m-%d %H:%M")
            
            # Validations...
            
            # Create Booking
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
            
            return render(request, 'rentals/public/booking_success.html', {'booking': booking})
            
        except ValueError as e:
            return render(request, 'rentals/public/studio_booking.html', {
                'studio': studio, 
                'error': str(e),
                'start_date': start_date,
                'end_date': end_date
            })
            
    # GET
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    initial_data = {
        'cart': None, # Reuse layout if possible
        'studio': studio,
        'start_date': start_date,
        'end_date': end_date
    }
    
    if request.user.is_authenticated:
        initial_data['initial_name'] = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
        initial_data['initial_email'] = request.user.email
        if hasattr(request.user, 'profile'):
            initial_data['initial_phone'] = request.user.profile.phone

    return render(request, 'rentals/public/studio_booking.html', initial_data)
