from crm.models import Address, Customer, Contract


def get_actual_addresses(customer: Customer) -> list[Address]: 
	addresses: dict[int, Address] = {}
	for contract in customer.contracts.all():
		if contract.contract_type == Contract.ContractType.TO:
			contract_items = contract.items.all()
			add_contracts = contract.additional_contracts.all()
			#Поиск адресов из основныз Договоров.
			for item in contract_items:
				addresses[item.address.pk] = item.address
			#Добавлениеи и удаление адресов из Доп. соглашений
			for add_contract in add_contracts:
				add_items = add_contract.additional_items.all()
				if add_contract.is_add_address:
					for item in add_items:
						addresses[item.address.pk] = item.address
				if add_contract.is_remove_address:
					for item in add_items:
						addresses.pop(item.address.pk, None)
	return list(addresses.values())							
