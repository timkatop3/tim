import random
from django import template

register = template.Library()

@register.simple_tag
def random_animated_icon():
    options = [
        # (icon, color, animation)
        ('fa-trophy', 'text-yellow-400', 'animate-bounce'),
        ('fa-award',  'text-orange-400', 'animate-pulse'),
        ('fa-gem',    'text-purple-400', 'animate-[wiggle_1s_ease-in-out_infinite]'),
        ('fa-crown',  'text-amber-400',  'animate-[float_3s_ease-in-out_infinite]'),
        ('fa-bolt',   'text-cyan-400',   'animate-pulse'),
        ('fa-star',   'text-yellow-300', 'animate-bounce'),
    ]
    icon, color, anim = random.choice(options)
    return f'fas {icon} {color} {anim}'