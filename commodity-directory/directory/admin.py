from django.contrib import admin
from .models import Company, CompanyMaterial, CommercialRecord, Contact, Material, ProductionAsset, Source


class ContactInline(admin.TabularInline):
    model = Contact
    extra = 0


class CompanyMaterialInline(admin.TabularInline):
    model = CompanyMaterial
    extra = 0


class SourceInline(admin.TabularInline):
    model = Source
    extra = 0
    fields = ("title", "url", "source_type", "accessed_at", "checked_at", "data_quality")


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("global_id", "name", "country", "city", "scale", "data_quality", "status")
    list_filter = ("country", "scale", "data_quality", "status")
    search_fields = ("global_id", "name", "legal_name", "country", "registration_number", "website")
    readonly_fields = ("global_id", "created_at", "updated_at")
    inlines = [CompanyMaterialInline, ContactInline, SourceInline]


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "name_en", "category", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("code", "name", "name_en", "aliases", "hs_codes")


@admin.register(CompanyMaterial)
class CompanyMaterialAdmin(admin.ModelAdmin):
    list_display = ("company", "material", "role", "data_quality", "capacity", "unit", "verified_at")
    list_filter = ("role", "material__category", "data_quality")
    search_fields = ("company__name", "company__global_id", "material__name", "operating_region")


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("company", "department", "contact_name", "email", "phone", "is_verified", "is_primary")
    list_filter = ("department", "is_verified", "is_primary", "company__country")
    search_fields = ("company__name", "contact_name", "job_title", "email", "phone")


@admin.register(CommercialRecord)
class CommercialRecordAdmin(admin.ModelAdmin):
    list_display = ("company", "material", "record_type", "quantity", "unit", "frequency", "status", "data_quality")
    list_filter = ("record_type", "status", "data_quality", "material__category", "country")
    search_fields = ("company__name", "material__name", "specification", "location")


@admin.register(ProductionAsset)
class ProductionAssetAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "asset_type", "country", "location", "material", "capacity", "unit")
    list_filter = ("asset_type", "country", "material__category")
    search_fields = ("name", "company__name", "country", "location")


@admin.register(Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "material", "source_type", "accessed_at", "checked_at", "data_quality")
    list_filter = ("source_type", "data_quality", "accessed_at")
    search_fields = ("title", "url", "company__name", "notes")
