import os
import django
from django.conf import settings
from django.test import RequestFactory
from django.contrib.sessions.middleware import SessionMiddleware

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mcot_rental.settings')
django.setup()

from rentals.public_views import checkout
from rentals.cart import Cart

# Mock Product to ensure it exists
from rentals.models import Product
if not Product.objects.filter(id=1).exists():
    Product.objects.create(id=1, name="Test Product", price=100.00, quantity=10, is_active=True)

# Create POST request
factory = RequestFactory()
data = {
    'customer_name': 'Test User',
    'customer_phone': '0812345678',
    'customer_email': 'test@example.com',
    'start_date': '2026-02-01',
    'start_time': '09:00',
    'end_date': '2026-02-02', 
    'end_time': '18:00'
}
request = factory.post('/rentals/checkout/', data)

# Add session
middleware = SessionMiddleware(lambda x: None)
middleware.process_request(request)

# Populate session with a fake cart
cart_id = getattr(settings, 'CART_SESSION_ID', 'cart')
request.session[cart_id] = {'1': {'quantity': 1, 'price': '100.00'}}
request.session.save()

# Add user
from django.contrib.auth.models import AnonymousUser
request.user = AnonymousUser()

# Add messages
from django.contrib.messages.storage.fallback import FallbackStorage
setattr(request, 'session', request.session)
messages = FallbackStorage(request)
setattr(request, '_messages', messages)

print("Calling checkout view (POST)...")
try:
    response = checkout(request)
    print("Success status:", response.status_code)
except Exception as e:
    print("Caught exception:")
    import traceback
    traceback.print_exc()
