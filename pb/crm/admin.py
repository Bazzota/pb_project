from django.contrib import admin
from . import models
# Register your models here.
class ContractItemInline(admin.TabularInline):
	model = models.ContractItem
	extra = 0
	fields = ['address', 'work_types']


class AdditionalContractItenInline(admin.TabularInline):
	model = models.AdditionalContractItem
	extra = 0
	fields = ['address', 'foreman', 'work_types']	


@admin.register(models.Contract)
class ContractAdmin(admin.ModelAdmin):
	list_display = ['__str__']
	inlines = [ContractItemInline]


@admin.register(models.Customer)
class CustomerAdmin(admin.ModelAdmin):
	list_display = ['__str__']


@admin.register(models.ContractItem)
class ContractItemAdmin(admin.ModelAdmin):
	list_display = ['__str__']


@admin.register(models.Address)
class AddressAdmin(admin.ModelAdmin):
	list_display = ['__str__']


@admin.register(models.WorkType)
class WorkTypeAdmin(admin.ModelAdmin):
	list_display = ['__str__']


@admin.register(models.Foreman)
class ForemanAdmin(admin.ModelAdmin):
	list_display = ['__str__']


@admin.register(models.AdditionalContract)
class AdditionalContractAdmin(admin.ModelAdmin):
	list_display = ['__str__']
	inlines = [AdditionalContractItenInline]
