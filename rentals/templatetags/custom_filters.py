from django import template
from rentals.models import Product

register = template.Library()

@register.filter
def get_category_label(value):
    """
    Returns the display label for a given category key.
    Usage: {{ product.category|get_category_label }}
    """
    for key, label in Product.CATEGORY_CHOICES:
        if key == value:
            return label
    return value

@register.filter
def get_category_icon(value):
    """
    Returns the fontawesome icon class for a given category key.
    Usage: {{ product.category|get_category_icon }}
    """
    icons = {
        'camera': 'fas fa-camera',
        'lens': 'fas fa-circle-notch',
        'lighting': 'fas fa-lightbulb',
        'sound': 'fas fa-microphone',
        'grip': 'fas fa-columns',
        'other': 'fas fa-box'
    }
    return icons.get(value, 'fas fa-box')

@register.filter
def multiply(value, arg):
    """
    Multiplies the value by the argument.
    Usage: {{ quantity|multiply:price }}
    """
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0
