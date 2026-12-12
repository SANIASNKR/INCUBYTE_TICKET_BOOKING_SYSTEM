from django.contrib import admin

from .models import Booking, Event, GiftCard, Offer

admin.site.register(Event)
admin.site.register(Booking)
admin.site.register(Offer)
admin.site.register(GiftCard)
