from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from . import models
# Register your models here.
class ContractItemInline(admin.TabularInline):
	model = models.ContractItem
	extra = 0
	fields = ['address', 'work_types']


class AdditionalContractItemInline(admin.TabularInline):
	model = models.AdditionalContractItem
	extra = 0
	fields = ['address', 'foreman', 'work_types']	


@admin.register(models.Contract)
class ContractAdmin(admin.ModelAdmin):
	list_display = ['__str__', 'get_customer_link', 'date', 'status']
	inlines = [ContractItemInline]
	search_fields = ['full_number',]
	list_filter = ['company_type', 'contract_type', 'year']
	list_select_related = ['customer']

	def get_customer_link(self, obj):
		url = reverse('admin:crm_customer_change', args=[obj.customer.id])
		link = format_html('<a href="{}">{}</a>', url, obj.customer)
		return link
	get_customer_link.short_description = 'Заказчик'


@admin.register(models.Customer)
class CustomerAdmin(admin.ModelAdmin):
	list_display = ['__str__', 'get_all_contracts', 'get_all_add_contracts', 'get_all_actual_addresses']
	search_fields = ['name']

	def get_queryset(self, request):
		qs = super().get_queryset(request).prefetch_related('contracts__additional_contracts')
		return qs
	
	@admin.display(description='Договоры:')
	def get_all_contracts(self, obj):
		all_contracts = obj.contracts.all()
		if not all_contracts:
			return '-'
		contracts_list = []
		for contract in all_contracts:
			url = reverse('admin:crm_contract_change', args=[contract.id])
			link = format_html('<a href="{}">{}</a>', url, contract)
			contracts_list.append(link)
		return format_html('<br>'.join(contracts_list))

	@admin.display(description='Доп. соглашения:')
	def get_all_add_contracts(self, obj):
		all_contracts = obj.contracts.all()
		if not all_contracts:
			return '-'
		add_list_result = []
		for contract in all_contracts:
			all_add_contracts = contract.additional_contracts.all()
			if not all_add_contracts:
				pass
			for add in all_add_contracts:
				url = reverse('admin:crm_additionalcontract_change', args=[add.id])
				link = format_html('<a href="{}">{}</a>', url, add)
				add_list_result.append(link)
		return	format_html('<br>'.join(add_list_result))

	@admin.display(description='Адреса на ТО:')
	def get_all_actual_addresses(self, obj):
		all_contracts = obj.contracts.all()
		if not all_contracts:
			return '-'
		result_addresses_list = []
		for contract in all_contracts:
			if contract.contract_type == models.Contract.ContractType.TO:
				contract_items = contract.items.all()
				add_contracts = contract.additional_contracts.all()
				#Поиск адресов из основных Договоров.
				for item in contract_items:
					result_addresses_list.append(item.address.address_name)
				#Добавление и удаление адресов из Доп. соглашений.
				for add_contract in add_contracts:
					add_items = add_contract.additional_items.all()
					if add_contract.is_add_address == True:
						for item in add_items:
							result_addresses_list.append(item.address.address_name)
					if add_contract.is_remove_address == True:
						for item in add_items:
							result_addresses_list.remove(item.address.address_name)
		result_addresses_list.append(f'Всего объектов: {len(result_addresses_list)}')					
		return format_html('<br>'.join(result_addresses_list))		


@admin.register(models.ContractItem)
class ContractItemAdmin(admin.ModelAdmin):
	list_display = ['__str__']

	def has_change_permission(self, request, obj = None):
		return False


@admin.register(models.Address)
class AddressAdmin(admin.ModelAdmin):
	list_display = ['__str__', 'foreman', 'get_all_related_contracts', 'get_all_related_addcontracts']
	search_fields = ['address']
	list_filter = ['foreman']

	#Нужно добавить еще одну свзять для доп.контрактов.
	def get_queryset(self, request):
		qs = super().get_queryset(request).prefetch_related('contract_items')
		return qs

	@admin.display(description='Связанные договоры:')
	def get_all_related_contracts(self, obj):
		all_contract_items = obj.contract_items.all()
		result_list = []
		if not all_contract_items:
			return '-'
		for item in all_contract_items:
			url = reverse('admin:crm_contract_change', args=[item.basic_contract.id])
			link = format_html('<a href="{}">{}</a>', url, item.basic_contract)
			result_list.append(link)
		return format_html('<br'.join(result_list))
	
	@admin.display(description='Связанные ДС:')
	def get_all_related_addcontracts(self, obj):
		all_additional_items = obj.additional_items.all()
		result_list = []
		if not all_additional_items:
			return '-'
		for item in all_additional_items:
			url = reverse('admin:crm_additionalcontract_change', args=[item.additional_contract.id])
			link = format_html('<a href="{}">{}</a>', url, item.additional_contract)
			result_list.append(link)
		return format_html('<br>'.join(result_list))	


@admin.register(models.WorkType)
class WorkTypeAdmin(admin.ModelAdmin):
	list_display = ['__str__']


@admin.register(models.Foreman)
class ForemanAdmin(admin.ModelAdmin):
	list_display = ['__str__']


@admin.register(models.AdditionalContract)
class AdditionalContractAdmin(admin.ModelAdmin):
	list_display = ['__str__', 'get_related_addresses', 'get_all_active_kinds'] 
	inlines = [AdditionalContractItemInline]
	list_select_related = ['basic_contract']

	def get_queryset(self, request):
		return super().get_queryset(request).prefetch_related('additional_items__address')

	@admin.display(description='Адреса в доп. соглашении')
	def get_related_addresses(self, obj):
		all_add_contracts = obj.additional_items.all()
		result_list = []
		for add_item in all_add_contracts:
			url = reverse('admin:crm_address_change', args=[add_item.address.id])
			link = format_html('<a href="{}">{}</a>', url, add_item.address)
			result_list.append(link)
		return format_html('<br>'.join(result_list))
	
	@admin.display(description='Виды работ в ДС')
	def get_all_active_kinds(self, obj:models.AdditionalContract):
		fields_name = [
			'is_repair',
			'is_price_change',
			'is_add_address',
			'is_remove_address'
		]

		result = [ obj._meta.get_field(name).verbose_name
			for name in fields_name
			if getattr(obj, name)
		]
		return format_html('<br>'.join(result))


@admin.register(models.AdditionalContractItem)
class AdditionalContractItemAdmin(admin.ModelAdmin):
	list_display = ['__str__']

	def has_change_permission(self, request, obj = None):
		return False