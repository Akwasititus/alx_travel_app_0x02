from django.contrib import admin

# Register your models here.

from django.contrib import admin
from .models import Listing
from django.db import models
from django.utils import timezone

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'location', 'price', 'created_at')
    list_filter = ('location', 'created_at')
    search_fields = ('title', 'description', 'location')

    class Payment(models.Model):
    booking_reference = models.CharField(max_length=100, unique=True)
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, default='Pending')
    email = models.EmailField()
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.booking_reference} - {self.status}"