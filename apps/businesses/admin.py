from django.contrib import admin, messages
from .models import Business


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):

    # =====================================
    # LIST DISPLAY
    # =====================================

    list_display = (
        'id',
        'name',
        'owner',
        'industry',
        'status',
        'created_at',
    )

    # =====================================
    # EDITABLE STATUS
    # =====================================

    list_editable = ('status',)

    # =====================================
    # FILTERS
    # =====================================

    list_filter = (
        'status',
        'industry',
        'created_at',
    )

    # =====================================
    # SEARCH
    # =====================================

    search_fields = (
        'name',
        'owner__username',
        'owner__email',
        'contact_person',
        'business_email',
        'phone_number',
    )

    ordering = ('-created_at',)

    date_hierarchy = 'created_at'

    list_per_page = 25

    # =====================================
    # ADMIN ACTIONS
    # =====================================

    actions = [
        'approve_businesses',
        'reject_businesses',
        'suspend_businesses',
        'activate_businesses',
    ]

    @admin.action(description='Approve selected businesses')
    def approve_businesses(self, request, queryset):

        updated = queryset.update(status='active')

        self.message_user(
            request,
            f'{updated} business account(s) approved successfully.',
            messages.SUCCESS
        )

    @admin.action(description='Reject selected businesses')
    def reject_businesses(self, request, queryset):

        updated = queryset.update(status='rejected')

        self.message_user(
            request,
            f'{updated} business account(s) rejected.',
            messages.WARNING
        )

    @admin.action(description='Suspend selected businesses')
    def suspend_businesses(self, request, queryset):

        updated = queryset.update(status='suspended')

        self.message_user(
            request,
            f'{updated} business account(s) suspended.',
            messages.WARNING
        )

    @admin.action(description='Activate selected businesses')
    def activate_businesses(self, request, queryset):

        updated = queryset.update(status='active')

        self.message_user(
            request,
            f'{updated} business account(s) activated.',
            messages.SUCCESS
        )

    # =====================================
    # DETAIL PAGE
    # =====================================

    readonly_fields = (
        'created_at',
    )

    fieldsets = (
        ('Business Information', {
            'fields': (
                'name',
                'industry',
                'contact_person',
                'phone_number',
                'business_email',
                'address',
            )
        }),

        ('Account Management', {
            'fields': (
                'owner',
                'status',
                'created_at',
            )
        }),
    )