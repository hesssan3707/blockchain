from django.contrib import admin
from blockchain.models import Blockchain
from currency.models import Currency
from .models import User


class UserAdmin(admin.ModelAdmin):
    list_display = ("identifier", "priority")
    search_fields = ("identifier",)


admin.site.register(User, UserAdmin)

@admin.register(Blockchain)
class BlockchainAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)
    list_editable = ('is_active',)

    fieldsets = (
        ('Blockchain Information', {
            'fields': ('name', 'extra_info', 'is_active')
        }),
    )

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if obj is None:
            form.base_fields['extra_info'].required = False
        return form



@admin.register(Currency)
class CurrencyAdmin(admin.ModelAdmin):
    list_display = ("symbol", "blockchain", "type", "is_active")
    search_fields = ("symbol", "type")
    list_filter = ("is_active", "type")

