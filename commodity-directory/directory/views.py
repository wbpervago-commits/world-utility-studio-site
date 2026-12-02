from io import BytesIO
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.crypto import constant_time_compare
from django.db.models import Q
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from .models import (
    Company, CompanyMaterial, CommercialRecord, Contact, Material,
    ProductionAsset, Source,
)


def selected_material_ids(request):
    raw_id = request.GET.get("material", "").strip()
    if not raw_id:
        return None
    try:
        selected = Material.objects.get(pk=raw_id, is_active=True)
    except (Material.DoesNotExist, ValueError):
        return []
    if selected.parent_id is None:
        return list(selected.children.filter(is_active=True).values_list("id", flat=True))
    return [selected.id]


def filtered_companies(request):
    qs = Company.objects.all()
    query = request.GET.get("q", "").strip()
    material_ids = selected_material_ids(request)
    role = request.GET.get("role", "").strip()
    country = request.GET.get("country", "").strip()
    scale = request.GET.get("scale", "").strip()
    quality = request.GET.get("quality", "").strip()
    contact_type = request.GET.get("contact", "").strip()

    if query:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(legal_name__icontains=query)
            | Q(global_id__icontains=query)
            | Q(country__icontains=query)
            | Q(city__icontains=query)
            | Q(website__icontains=query)
            | Q(activities__material__name__icontains=query)
        )
    if material_ids is not None:
        if material_ids:
            qs = qs.filter(activities__material_id__in=material_ids)
        else:
            return Company.objects.none()
    if role:
        qs = qs.filter(activities__role=role)
    if country:
        qs = qs.filter(country__iexact=country)
    if scale:
        qs = qs.filter(scale=scale)
    if quality:
        qs = qs.filter(data_quality=quality)
    if contact_type == "email":
        qs = qs.filter(contacts__email__gt="")
    elif contact_type == "phone":
        qs = qs.filter(contacts__phone__gt="")
    elif contact_type == "both":
        qs = qs.filter(contacts__email__gt="", contacts__phone__gt="")
    return qs.distinct().order_by("name")


@login_required
def search(request):
    qs = filtered_companies(request).prefetch_related("contacts", "activities__material")
    paginator = Paginator(qs, 30)
    page_obj = paginator.get_page(request.GET.get("page"))
    query_params = request.GET.copy()
    query_params.pop("page", None)
    context = {
        "page_obj": page_obj,
        "materials": Material.objects.filter(is_active=True, parent__isnull=True).order_by("category", "name"),
        "leaf_materials": Material.objects.filter(is_active=True, parent__isnull=False).select_related("parent").order_by("category", "name"),
        "roles": CompanyMaterial.ROLE_CHOICES,
        "countries": Company.objects.exclude(country="").values_list("country", flat=True).distinct().order_by("country"),
        "querystring": query_params.urlencode(),
        "filters": request.GET,
        "total": paginator.count,
    }
    return render(request, "directory/search.html", context)


@login_required
def company_detail(request, pk):
    company = get_object_or_404(
        Company.objects.prefetch_related(
            "activities__material", "contacts", "commercial_records__material",
            "assets__material", "sources",
        ),
        pk=pk,
    )
    return render(request, "directory/company_detail.html", {"company": company})


@login_required
def export_xlsx(request):
    companies = list(filtered_companies(request))
    company_ids = [item.pk for item in companies]

    workbook = Workbook()
    companies_sheet = workbook.active
    companies_sheet.title = "Компании"
    companies_rows = [[
        "Global Company ID", "Название", "Юридическое название", "Страна",
        "Город", "Адрес", "Сайт", "Регистрационный номер", "Масштаб",
        "Статус", "Достоверность", "Примечания",
    ]]
    for company in companies:
        companies_rows.append([
            company.global_id, company.name, company.legal_name, company.country,
            company.city, company.address, company.website, company.registration_number,
            company.get_scale_display(), company.get_status_display(),
            company.data_quality, company.notes,
        ])
    write_sheet(companies_sheet, companies_rows)

    material_ids = selected_material_ids(request)
    activities = CompanyMaterial.objects.filter(company_id__in=company_ids).select_related("company", "material")
    if material_ids is not None:
        activities = activities.filter(material_id__in=material_ids)
    if request.GET.get("role"):
        activities = activities.filter(role=request.GET["role"])
    rows = [["Global Company ID", "Компания", "Сырьё", "Код материала", "Роль", "Форма", "Марка", "Объём / мощность", "Единица", "Период", "Регион", "Достоверность", "Дата проверки"]]
    for item in activities:
        rows.append([item.company.global_id, item.company.name, item.material.name, item.material.code, item.get_role_display(), item.product_form, item.grade, item.capacity, item.unit, item.period, item.operating_region, item.data_quality, item.verified_at])
    write_sheet(workbook.create_sheet("Материалы и роли"), rows)

    contacts = Contact.objects.filter(company_id__in=company_ids).select_related("company", "source")
    rows = [["Global Company ID", "Компания", "Отдел", "Контактное лицо", "Должность", "Email", "Телефон", "Основной", "Проверен", "Источник"]]
    for item in contacts:
        rows.append([item.company.global_id, item.company.name, item.get_department_display(), item.contact_name, item.job_title, item.email, item.phone, "Да" if item.is_primary else "Нет", "Да" if item.is_verified else "Нет", item.source.url if item.source else ""])
    write_sheet(workbook.create_sheet("Контакты"), rows)

    records = CommercialRecord.objects.filter(company_id__in=company_ids).select_related("company", "material", "source")
    rows = [["Global Company ID", "Компания", "Тип", "Сырьё", "Спецификация", "Количество", "Единица", "Периодичность", "Incoterms", "Место", "Страна", "Цена", "Валюта", "Действительно до", "Статус", "Достоверность", "Источник"]]
    for item in records:
        rows.append([item.company.global_id, item.company.name, item.get_record_type_display(), item.material.name, item.specification, item.quantity, item.unit, item.get_frequency_display(), item.incoterms, item.location, item.country, item.price, item.price_currency, item.valid_until, item.get_status_display(), item.data_quality, item.source.url if item.source else ""])
    write_sheet(workbook.create_sheet("Предложения и спрос"), rows)

    assets = ProductionAsset.objects.filter(company_id__in=company_ids).select_related("company", "material", "source")
    rows = [["Global Company ID", "Компания", "Объект", "Тип объекта", "Страна", "Местоположение", "Сырьё", "Мощность", "Единица", "Период", "Статус", "Источник"]]
    for item in assets:
        rows.append([item.company.global_id, item.company.name, item.name, item.get_asset_type_display(), item.country, item.location, item.material.name if item.material else "", item.capacity, item.unit, item.period, item.status, item.source.url if item.source else ""])
    write_sheet(workbook.create_sheet("Объекты"), rows)

    sources = Source.objects.filter(company_id__in=company_ids).select_related("company", "material")
    rows = [["Global Company ID", "Компания", "Сырьё", "Название источника", "URL", "Тип", "Дата получения", "Дата проверки", "Достоверность", "Что подтверждает"]]
    for item in sources:
        rows.append([item.company.global_id if item.company else "", item.company.name if item.company else "", item.material.name if item.material else "", item.title, item.url, item.get_source_type_display(), item.accessed_at, item.checked_at, item.data_quality, item.notes])
    write_sheet(workbook.create_sheet("Источники"), rows)

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    response = HttpResponse(
        output.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="global_raw_materials_export.xlsx"'
    return response


def write_sheet(sheet, rows):
    for row in rows:
        sheet.append([str(value) if value is not None else "" for value in row])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    header_fill = PatternFill(fill_type="solid", fgColor="173B65")
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for column_cells in sheet.columns:
        max_length = max((len(str(cell.value or "")) for cell in column_cells), default=12)
        sheet.column_dimensions[get_column_letter(column_cells[0].column)].width = min(max(max_length + 2, 12), 42)


def initial_setup(request):
    User = get_user_model()
    if User.objects.filter(is_superuser=True).exists():
        raise Http404
    expected_token = getattr(settings, "INITIAL_SETUP_TOKEN", "")
    if not expected_token:
        return HttpResponse("Первичная настройка пока не включена.", status=503)

    if request.method == "POST":
        token = request.POST.get("token", "")
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        password_confirm = request.POST.get("password_confirm", "")
        if not constant_time_compare(token, expected_token):
            messages.error(request, "Код первичной настройки неверен.")
        elif not username or not email or not password:
            messages.error(request, "Заполните все поля.")
        elif password != password_confirm:
            messages.error(request, "Пароли не совпадают.")
        else:
            try:
                validate_password(password)
            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)
            else:
                if User.objects.filter(username=username).exists():
                    messages.error(request, "Такое имя пользователя уже существует.")
                else:
                    User.objects.create_superuser(username=username, email=email, password=password)
                    messages.success(request, "Учётная запись создана. Войдите в программу.")
                    return redirect("login")
    return render(request, "registration/initial_setup.html")
