from django.db import models
from django.utils import timezone


class Quality(models.TextChoices):
    A = "A", "A — подтверждено"
    B = "B", "B — высокая вероятность"
    C = "C", "C — кандидат"


class Company(models.Model):
    SCALE_CHOICES = [
        ("large", "Крупная"),
        ("medium", "Средняя"),
        ("small", "Малая"),
        ("unknown", "Не определён"),
    ]
    STATUS_CHOICES = [
        ("active", "Действует"),
        ("inactive", "Не действует"),
        ("unknown", "Не проверен"),
    ]

    id = models.BigAutoField(primary_key=True)
    global_id = models.CharField("Global Company ID", max_length=24, unique=True, blank=True, editable=False)
    name = models.CharField("Название компании", max_length=255, db_index=True)
    legal_name = models.CharField("Юридическое название", max_length=255, blank=True)
    country = models.CharField("Страна", max_length=100, blank=True, db_index=True)
    city = models.CharField("Город", max_length=120, blank=True)
    address = models.TextField("Адрес", blank=True)
    website = models.URLField("Сайт", blank=True)
    registration_number = models.CharField("Регистрационный номер", max_length=100, blank=True, db_index=True)
    scale = models.CharField("Масштаб", max_length=12, choices=SCALE_CHOICES, default="unknown")
    status = models.CharField("Статус", max_length=12, choices=STATUS_CHOICES, default="unknown")
    data_quality = models.CharField("Достоверность компании", max_length=1, choices=Quality.choices, default=Quality.C)
    parent_company = models.ForeignKey("self", verbose_name="Материнская компания", null=True, blank=True, on_delete=models.SET_NULL, related_name="subsidiaries")
    notes = models.TextField("Примечания", blank=True)
    created_at = models.DateTimeField("Добавлена", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлена", auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Компания"
        verbose_name_plural = "Компании"
        indexes = [
            models.Index(fields=["country", "scale"], name="cmp_country_scale_idx"),
            models.Index(fields=["data_quality", "status"], name="cmp_quality_status_idx"),
        ]

    def save(self, *args, **kwargs):
        creating = self.pk is None
        super().save(*args, **kwargs)
        if creating and not self.global_id:
            self.global_id = f"CMP-{self.pk:07d}"
            type(self).objects.filter(pk=self.pk).update(global_id=self.global_id)

    def __str__(self):
        return f"{self.global_id or 'Новая компания'} — {self.name}"


class Material(models.Model):
    code = models.SlugField("Код материала", max_length=60, unique=True)
    name = models.CharField("Материал", max_length=180, db_index=True)
    name_en = models.CharField("Название на английском", max_length=180, blank=True)
    category = models.CharField("Направление", max_length=80, db_index=True)
    parent = models.ForeignKey("self", verbose_name="Родительская категория", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    aliases = models.TextField("Альтернативные названия", blank=True, help_text="Разделяйте названия точкой с запятой.")
    hs_codes = models.TextField("Коды HS", blank=True)
    description = models.TextField("Описание", blank=True)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        ordering = ["category", "name"]
        verbose_name = "Материал"
        verbose_name_plural = "Классификатор сырья"

    def __str__(self):
        return f"{self.name} ({self.code})"


class CompanyMaterial(models.Model):
    ROLE_CHOICES = [
        ("producer", "Производитель / добытчик"),
        ("processor", "Переработчик"),
        ("supplier", "Поставщик / продавец"),
        ("trader", "Трейдер / брокер"),
        ("exporter", "Экспортёр"),
        ("importer", "Импортёр"),
        ("buyer", "Покупатель"),
        ("distributor", "Дистрибьютор / оптовик"),
        ("aggregator", "Кооператив / агрегатор"),
        ("recycler", "Переработчик вторсырья"),
    ]
    company = models.ForeignKey(Company, verbose_name="Компания", on_delete=models.CASCADE, related_name="activities")
    material = models.ForeignKey(Material, verbose_name="Сырьё", on_delete=models.PROTECT, related_name="company_activities")
    role = models.CharField("Роль", max_length=20, choices=ROLE_CHOICES, db_index=True)
    product_form = models.CharField("Форма продукта", max_length=120, blank=True)
    grade = models.CharField("Марка / спецификация", max_length=180, blank=True)
    capacity = models.DecimalField("Мощность / объём", max_digits=18, decimal_places=3, null=True, blank=True)
    unit = models.CharField("Единица измерения", max_length=30, blank=True)
    period = models.CharField("Период", max_length=40, blank=True, help_text="Например: в месяц, в год; только при наличии источника.")
    operating_region = models.CharField("Регион деятельности", max_length=180, blank=True)
    data_quality = models.CharField("Достоверность связи", max_length=1, choices=Quality.choices, default=Quality.C)
    verified_at = models.DateField("Дата проверки", null=True, blank=True)
    notes = models.TextField("Примечания", blank=True)

    class Meta:
        ordering = ["company__name", "material__name", "role"]
        verbose_name = "Деятельность компании"
        verbose_name_plural = "Материалы и роли компаний"
        constraints = [
            models.UniqueConstraint(fields=["company", "material", "role"], name="uniq_company_material_role")
        ]
        indexes = [
            models.Index(fields=["material", "role"], name="cm_mat_role_idx"),
            models.Index(fields=["role", "data_quality"], name="cm_role_quality_idx"),
        ]

    def __str__(self):
        return f"{self.company.name} — {self.material.name} — {self.get_role_display()}"


class Source(models.Model):
    SOURCE_TYPES = [
        ("official", "Официальный сайт / отчёт"),
        ("government", "Государственный реестр"),
        ("industry", "Отраслевое объединение"),
        ("trade", "Торговая площадка / тендер"),
        ("news", "СМИ"),
        ("directory", "Каталог компаний"),
        ("other", "Другой источник"),
    ]
    company = models.ForeignKey(Company, verbose_name="Компания", null=True, blank=True, on_delete=models.CASCADE, related_name="sources")
    material = models.ForeignKey(Material, verbose_name="Материал", null=True, blank=True, on_delete=models.SET_NULL, related_name="sources")
    title = models.CharField("Название источника", max_length=255, blank=True)
    url = models.URLField("URL источника", max_length=1000)
    source_type = models.CharField("Тип источника", max_length=20, choices=SOURCE_TYPES, default="other")
    accessed_at = models.DateField("Дата получения", default=timezone.localdate)
    checked_at = models.DateField("Дата последней проверки", null=True, blank=True)
    data_quality = models.CharField("Достоверность", max_length=1, choices=Quality.choices, default=Quality.C)
    notes = models.TextField("Что подтверждает источник", blank=True)

    class Meta:
        ordering = ["-accessed_at"]
        verbose_name = "Источник"
        verbose_name_plural = "Источники"

    def __str__(self):
        return self.title or self.url


class Contact(models.Model):
    DEPARTMENT_CHOICES = [
        ("sales", "Продажи"),
        ("procurement", "Закупки"),
        ("export", "Экспорт"),
        ("import", "Импорт"),
        ("logistics", "Логистика"),
        ("general", "Общие контакты"),
        ("management", "Руководство"),
        ("other", "Другой отдел"),
    ]
    company = models.ForeignKey(Company, verbose_name="Компания", on_delete=models.CASCADE, related_name="contacts")
    department = models.CharField("Отдел", max_length=20, choices=DEPARTMENT_CHOICES, default="general")
    contact_name = models.CharField("Контактное лицо", max_length=180, blank=True)
    job_title = models.CharField("Должность", max_length=180, blank=True)
    email = models.EmailField("Email", blank=True, db_index=True)
    phone = models.CharField("Телефон", max_length=80, blank=True)
    is_primary = models.BooleanField("Основной контакт", default=False)
    is_verified = models.BooleanField("Контакт проверен", default=False)
    source = models.ForeignKey(Source, verbose_name="Источник контакта", null=True, blank=True, on_delete=models.SET_NULL, related_name="contacts")
    notes = models.TextField("Примечания", blank=True)

    class Meta:
        ordering = ["company__name", "department", "-is_primary"]
        verbose_name = "Контакт"
        verbose_name_plural = "Контакты"
        indexes = [models.Index(fields=["department", "is_verified"], name="contact_dept_ver_idx")]

    def __str__(self):
        return f"{self.company.name} — {self.get_department_display()} — {self.email or self.phone or self.contact_name}"


class ProductionAsset(models.Model):
    ASSET_TYPES = [
        ("field", "Месторождение"),
        ("mine", "Шахта"),
        ("quarry", "Карьер"),
        ("plant", "Завод / фабрика"),
        ("farm", "Ферма / хозяйство"),
        ("terminal", "Терминал / порт"),
        ("other", "Другой объект"),
    ]
    company = models.ForeignKey(Company, verbose_name="Компания", on_delete=models.CASCADE, related_name="assets")
    name = models.CharField("Название объекта", max_length=255)
    asset_type = models.CharField("Тип объекта", max_length=20, choices=ASSET_TYPES, default="other")
    country = models.CharField("Страна", max_length=100, blank=True)
    location = models.CharField("Регион / местоположение", max_length=180, blank=True)
    material = models.ForeignKey(Material, verbose_name="Сырьё", null=True, blank=True, on_delete=models.SET_NULL, related_name="assets")
    capacity = models.DecimalField("Мощность", max_digits=18, decimal_places=3, null=True, blank=True)
    unit = models.CharField("Единица", max_length=30, blank=True)
    period = models.CharField("Период мощности", max_length=40, blank=True)
    status = models.CharField("Статус объекта", max_length=120, blank=True)
    source = models.ForeignKey(Source, verbose_name="Источник", null=True, blank=True, on_delete=models.SET_NULL, related_name="assets")

    class Meta:
        ordering = ["company__name", "name"]
        verbose_name = "Производственный объект"
        verbose_name_plural = "Месторождения и объекты"

    def __str__(self):
        return f"{self.name} — {self.company.name}"


class CommercialRecord(models.Model):
    RECORD_TYPES = [
        ("offer", "Предложение о продаже"),
        ("demand", "Потребность в закупке"),
    ]
    STATUS_CHOICES = [
        ("current", "Актуально"),
        ("pending", "Требует проверки"),
        ("expired", "Истекло"),
        ("closed", "Закрыто"),
    ]
    FREQUENCY_CHOICES = [
        ("spot", "Разовая поставка"),
        ("daily", "Ежедневно"),
        ("monthly", "Ежемесячно"),
        ("quarterly", "Ежеквартально"),
        ("annual", "Ежегодно"),
        ("unknown", "Не указано"),
    ]
    company = models.ForeignKey(Company, verbose_name="Компания", on_delete=models.CASCADE, related_name="commercial_records")
    material = models.ForeignKey(Material, verbose_name="Сырьё", on_delete=models.PROTECT, related_name="commercial_records")
    record_type = models.CharField("Тип записи", max_length=10, choices=RECORD_TYPES, db_index=True)
    specification = models.CharField("Спецификация / марка", max_length=255, blank=True)
    quantity = models.DecimalField("Объём", max_digits=18, decimal_places=3, null=True, blank=True)
    unit = models.CharField("Единица измерения", max_length=30, blank=True)
    frequency = models.CharField("Периодичность", max_length=12, choices=FREQUENCY_CHOICES, default="unknown")
    incoterms = models.CharField("Incoterms", max_length=20, blank=True)
    location = models.CharField("Место отгрузки / доставки", max_length=180, blank=True)
    country = models.CharField("Страна", max_length=100, blank=True)
    price = models.DecimalField("Цена", max_digits=18, decimal_places=4, null=True, blank=True)
    price_currency = models.CharField("Валюта цены", max_length=3, blank=True)
    valid_until = models.DateField("Действительно до", null=True, blank=True)
    status = models.CharField("Статус", max_length=12, choices=STATUS_CHOICES, default="pending")
    data_quality = models.CharField("Достоверность", max_length=1, choices=Quality.choices, default=Quality.C)
    source = models.ForeignKey(Source, verbose_name="Источник", null=True, blank=True, on_delete=models.SET_NULL, related_name="commercial_records")
    notes = models.TextField("Примечания", blank=True)
    created_at = models.DateTimeField("Добавлено", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Предложение / потребность"
        verbose_name_plural = "Предложения и потребности"
        indexes = [
            models.Index(fields=["material", "record_type", "status"], name="cr_mat_kind_stat_idx"),
            models.Index(fields=["data_quality", "valid_until"], name="cr_quality_valid_idx"),
        ]

    def __str__(self):
        return f"{self.get_record_type_display()}: {self.company.name} — {self.material.name}"
