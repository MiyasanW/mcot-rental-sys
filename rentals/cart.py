from decimal import Decimal
from django.conf import settings
from .models import Product, Package

class Cart:
    def __init__(self, request):
        """
        Initialize the cart.
        """
        self.session = request.session
        cart = self.session.get(settings.CART_SESSION_ID)
        if not cart:
            # save an empty cart in the session
            cart = self.session[settings.CART_SESSION_ID] = {}
        self.cart = cart

    def add(self, product=None, package=None, quantity=1, update_quantity=False):
        """
        Add a product OR package to the cart or update its quantity.
        """
        if product:
            item_id = str(product.id)
            price = str(product.price)
        elif package:
            item_id = f"pkg_{package.id}"
            price = str(package.price)
        else:
            return

        if item_id not in self.cart:
            self.cart[item_id] = {'quantity': 0, 'price': price}
        
        if update_quantity:
            self.cart[item_id]['quantity'] = quantity
        else:
            self.cart[item_id]['quantity'] += quantity
        self.save()

    def remove(self, product=None, package=None):
        """
        Remove a product OR package from the cart.
        """
        if product:
            item_id = str(product.id)
        elif package:
            item_id = f"pkg_{package.id}"
        else:
            return

        if item_id in self.cart:
            del self.cart[item_id]
            self.save()

    def __iter__(self):
        """
        Iterate over the items in the cart and get the products/packages from the database.
        """
        cart_keys = self.cart.keys()
        
        # Separate keys
        product_ids = [k for k in cart_keys if not k.startswith('pkg_')]
        package_ids = [k.replace('pkg_', '') for k in cart_keys if k.startswith('pkg_')]
        
        products = Product.objects.filter(id__in=product_ids)
        packages = Package.objects.filter(id__in=package_ids)
        
        # Helper to find object in lists
        def get_obj(obj_list, obj_id):
            return next((obj for obj in obj_list if str(obj.id) == str(obj_id)), None)

        cart_data = self.cart.copy()
        
        for item_id, item_data in cart_data.items():
            item_obj = None
            is_package = item_id.startswith('pkg_')
            
            if is_package:
                pkg_id = item_id.replace('pkg_', '')
                item_obj = get_obj(packages, pkg_id)
            else:
                item_obj = get_obj(products, item_id)
            
            if item_obj:
                item = {
                    'product': item_obj if not is_package else None,
                    'package': item_obj if is_package else None,
                    'type': 'package' if is_package else 'product',
                    'quantity': item_data['quantity'],
                    'price': Decimal(item_data['price']),
                    'total_price': Decimal(item_data['price']) * item_data['quantity']
                }
                yield item

    def __len__(self):
        """
        Count all items in the cart.
        """
        return sum(item['quantity'] for item in self.cart.values())

    def get_total_price(self):
        return sum(Decimal(item['price']) * item['quantity'] for item in self.cart.values())

    def clear(self):
        # remove cart from session
        del self.session[settings.CART_SESSION_ID]
        self.save()

    def save(self):
        # mark the session as "modified" to make sure it gets saved
        self.session.modified = True
