from django.urls import path
from . import views

urlpatterns = [
    path("search/", views.search, name="search"),
    path("companies/<int:pk>/", views.company_detail, name="company_detail"),
    path("export.xlsx", views.export_xlsx, name="export_xlsx"),
    path("initial-setup/", views.initial_setup, name="initial_setup"),
]
