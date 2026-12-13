from django.conf import settings
from django.db import models


class Business(models.Model):

    # Supported Industries
    INDUSTRY_CHOICES = [
        ('retail', 'Retail'),
        ('restaurant', 'Restaurant'),
    ]

    # Business Account Status
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('rejected', 'Rejected'),
        ('suspended', 'Suspended'),
    ]

    # Business Owner
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='businesses'
    )

    # Business Information
    name = models.CharField(
        max_length=200
    )

    contact_person = models.CharField(
        max_length=150,
        blank=True
    )

    phone_number = models.CharField(
        max_length=20,
        blank=True
    )

    business_email = models.EmailField(
        blank=True
    )

    address = models.TextField(
        blank=True
    )

    # Industry
    industry = models.CharField(
        max_length=20,
        choices=INDUSTRY_CHOICES
    )

    # Account Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    # Registration Date
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.name