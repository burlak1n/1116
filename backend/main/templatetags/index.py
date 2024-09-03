from django import template


register = template.Library()


@register.filter
def index(indexable, i):
    return indexable[int(i)]


@register.filter(name="to")
def to(value, arg):
    return range(value, arg + 1)
