from django.db import models
from django.db.models import Q
from django.core.exceptions import ValidationError

# Create your models here.
class TimeStampedModel(models.Model):
	created_at = models.DateTimeField('Создано', auto_now_add=True)
	updated_at = models.DateTimeField('Обновлено', auto_now=True)

	class Meta:
		abstract = True


class Contract(TimeStampedModel):
	"""Договор с заказчиком."""

	class CompanyType(models.TextChoices):
		IP = 'IP', 'ИП'
		PB = 'PB', 'ПБ'

	class ContractType(models.TextChoices):
		TO = 'TO', 'ТО' 
		MT = 'MT',	'М'

	class Month(models.TextChoices):
		JAN = 'JAN', '01'
		FEB =	'FEB', '02'
		MAR = 'MAR', '03'
		APR = 'APR', '04'
		MAY = 'MAY', '05'
		JUN = 'JUN', '06'
		JUL = 'JUL', '07'
		AUG = 'AUG', '08'
		SEP = 'SEP', '09'
		OCT = 'OCT', '10'
		NOV = 'NOV', '11'
		DEC = 'DEC', '12'

	class NumberFormat(models.TextChoices):
		STANDARD = 'standard', 'Стандартный'
		LEGACY = 'legacy', 'Старый'

	class DocumentsTransfer(models.TextChoices):
		EDO = 'EDO', 'ЭДО'
		PAPER = 'PAPER', 'Бумага'

	class Status(models.TextChoices):
		ACTIVE = 'active', 'Рабочий'
		CLOSED = 'closed', 'Закрыт'		 	

	number_format = models.CharField(max_length=20, choices=NumberFormat.choices, default=NumberFormat.STANDARD, verbose_name='Формат номера')
	company_type = models.CharField(max_length=2, choices=CompanyType.choices, verbose_name='Компания')
	contract_type = models.CharField(max_length=2, choices=ContractType.choices, verbose_name='Вид договора')
	year = models.PositiveSmallIntegerField(null=True, verbose_name='Год')
	month = models.CharField(blank=True, null=True, max_length=3, choices=Month.choices, verbose_name='Месяц')
	number = models.PositiveSmallIntegerField(blank=True, null=True, verbose_name='Номер')
	legacy_number = models.CharField(max_length=30, blank=True, null=True, verbose_name='Старый формат')
	customer = models.ForeignKey(to='Customer', on_delete=models.PROTECT, verbose_name='Заказчик', related_name='contracts')
	date = models.DateField(verbose_name='Дата')
	price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Стоимость')
	documents_transfer = models.CharField(max_length=10, choices=DocumentsTransfer.choices, verbose_name='Отправка документов')
	status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE, verbose_name='Статус договора')
	full_number = models.CharField(max_length=50, unique=True, editable=False, verbose_name='Полный номер договора')

	class Meta:
		verbose_name = 'Договор'
		verbose_name_plural = 'Договоры'
		constraints = [
			models.CheckConstraint(
				name='contract_number_format_consistency',
				condition=(
					#Условие для стандартного формата.
					Q(
						number_format='standard',
						year__isnull=False,
						month__isnull=False,
						number__isnull=False,
						legacy_number__isnull=True,
					)
					|
					#Условие для старого формата.
					Q(
						number_format='legacy',
						year__isnull=False,
						month__isnull=True,
						number__isnull=True,
						legacy_number__isnull=False
					)
				),
			),
		]

	def build_full_number(self) -> str:
		if self.number_format == self.NumberFormat.LEGACY:
			return self.legacy_number
		return f'{self.get_company_type_display()}-{self.get_contract_type_display()}-{self.year}-{self.get_month_display()}-{self.number}'
	
	def clean(self):
		super().clean()
		if self.number_format == self.NumberFormat.LEGACY:
			if not self.legacy_number:
				raise ValidationError({"legacy_number": "Для старого формата нужен legacy-номер."})
			if any([self.month, self.number]):
				raise ValidationError({
					'month': "Для старого формата поля Месяц/Номер должны быть пусты.",
					'number': "Для старого формата поля Месяц/Номер должны быть пусты.",
					})
		else:
			if not all([self.year, self.month, self.number]):
				raise ValidationError("Для стандартного формата нужны год, месяц и номер.")
			if self.legacy_number:
				raise ValidationError({"legacy_number": "Для стандартного формата это поле должно быть пустым."})
		#Проверка уникальности full_number.
		full_number = self.build_full_number()
		if full_number:
			qs = Contract.objects.filter(full_number=full_number)
			if self.pk:
				qs = qs.exclude(pk=self.pk)
			if qs.exists():
				raise ValidationError({'legacy_number': f'Договор с номером "{full_number}" уже существует.'})			
	
	def save(self, *args, **kwargs):
		self.full_number = self.build_full_number()
		super().save(*args, **kwargs)

	def __str__(self):
		return self.full_number	


class Customer(TimeStampedModel):
	name = models.CharField(max_length=150, verbose_name='Название')
	inn = models.CharField(max_length=12, unique=True, verbose_name='ИНН')

	class Meta:
		verbose_name = 'Заказчик'
		verbose_name_plural = 'Заказчики'

	def __str__(self):
		return self.name


class ContractItem(TimeStampedModel):
	"""Позиция в договоре"""
	basic_contract = models.ForeignKey(to='Contract', on_delete=models.CASCADE, related_name='items', verbose_name='Договор')
	address = models.ForeignKey(to='Address', on_delete=models.PROTECT, related_name='contract_items', verbose_name='Адрес/объект')
	description = models.TextField(blank=True, null=True, verbose_name='Доп. описание')
	work_types = models.ManyToManyField(to='WorkType', verbose_name='Виды работ')

	class Meta:
		verbose_name = 'Позиция основного договора'
		verbose_name_plural = 'Позиции основного договора'


class Address(TimeStampedModel):
	address_name = models.CharField(max_length=150, verbose_name='Адрес/объект.')
	description = models.TextField(blank=True, verbose_name='Доп. информация по адресу.')
	foreman = models.ForeignKey(to='Foreman', on_delete=models.PROTECT, blank=True, null=True, verbose_name='Техник.')

	class Meta:
		verbose_name = 'Адрес'
		verbose_name_plural = 'Адреса'

	def __str__(self):
		return self.address_name
	

class WorkType(TimeStampedModel):
	class Purpose(models.TextChoices):
		SYSTEM = 'system', 'Противопожарная система'
		WORK = 'work', 'Ремонтные работы'
		NEW_ADDRESS = 'new_address', 'Добавление адреса'
		REMOVED_ADDRESS = 'removed_address', 'Удаление адреса'

	title = models.CharField(max_length=50, unique=True, verbose_name='Название')
	purpose = models.CharField(max_length=20, choices=Purpose.choices, default=Purpose.WORK, verbose_name='Назначение')

	class Meta:
		verbose_name = 'Вид работы'
		verbose_name_plural = 'Виды работ'

	def __str__(self):
		return self.title	


class Foreman(TimeStampedModel):
	name = models.CharField(max_length=30, verbose_name='Имя')
	surname = models.CharField(max_length=30, verbose_name='Фамилия')

	class Meta:
		verbose_name='Техник'
		verbose_name_plural = 'Техники'

	def __str__(self):
		return f'{self.surname} {self.name}'


class AdditionalContract(TimeStampedModel):
	basic_contract = models.ForeignKey(to='Contract', on_delete=models.CASCADE, related_name='additional_contracts', verbose_name='Основной контракт')
	number = models.PositiveIntegerField(verbose_name='Номер')
	start_date = models.DateField(verbose_name='Дата')
	is_repair = models.BooleanField(default=False, verbose_name='Ремонтные работы')
	is_price_change = models.BooleanField(default=False, verbose_name='Изменение цены')
	is_change_addresses_list = models.BooleanField(default=False, verbose_name='Изменение перечня объектов')
	is_others = models.BooleanField(default=False, verbose_name='Другое')
	duration_days = models.PositiveIntegerField(blank=True, null=True, verbose_name='Длительность')
	price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Стоимость')

	class Meta:
		verbose_name = 'Доп. контракт'
		verbose_name_plural = 'Доп. контракты'
		constraints = [
			models.UniqueConstraint(
				fields=['basic_contract', 'number'],
				name='uniq_additional_number_per_contracts',
			),
		]

	def __str__(self):
		return f'ДС №{self.number} к {self.basic_contract}'


class AdditionalContractItem(TimeStampedModel):
	additional_contract = models.ForeignKey(to='AdditionalContract', on_delete=models.CASCADE, related_name='additional_items', verbose_name='Дополнительный контракт')
	address = models.ForeignKey(to='Address', on_delete=models.PROTECT, related_name='additional_items', verbose_name='Адрес')
	description = models.TextField(blank=True, null=True, verbose_name='Дополнительное описание',)
	foreman = models.ForeignKey(to='Foreman', on_delete=models.PROTECT, null=True, blank=True, verbose_name='Техник')
	work_types = models.ManyToManyField(to='WorkType', verbose_name='Виды работ')

	class Meta:
		verbose_name = 'Позиция доп. соглашения'
		verbose_name_plural = 'Позиции доп. соглашения'					


class Phone(TimeStampedModel):
	number = models.CharField(max_length=25, blank=True, verbose_name='Номер телефона')
	owner = models.CharField(max_length=50, blank=True, verbose_name='Владелец номера')
	company = models.ForeignKey(to='Customer', on_delete=models.CASCADE, verbose_name='Компания')

	class Meta:
		verbose_name = 'Номер телефона'
		verbose_name_plural = 'Номера телефонов'


class Email(TimeStampedModel):
	email = models.EmailField(verbose_name='Почта', null=True)
	owner = models.CharField(max_length=50, blank=True, verbose_name='Владелец почты')
	company = models.ForeignKey(to='Customer', on_delete=models.CASCADE, verbose_name='Компания')

	class Meta:
		verbose_name = 'Почта'
		verbose_name_plural = 'Почта'
