from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Company, CompanyMaterial, Material


class CompanyDirectoryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="tester", email="tester@example.com", password="StrongTestPassword-12345"
        )
        self.category = Material.objects.create(code="ENE", name="Нефть и газ", category="ENE")
        self.crude = Material.objects.create(
            code="ENE-CRUDE", name="Сырая нефть", name_en="Crude oil",
            category="ENE", parent=self.category
        )
        self.company = Company.objects.create(name="Test Oil Producer", country="Kazakhstan")
        CompanyMaterial.objects.create(company=self.company, material=self.crude, role="producer", data_quality="A")

    def test_company_global_id_is_generated(self):
        self.company.refresh_from_db()
        self.assertRegex(self.company.global_id, r"^CMP-\d{7}$")

    def test_category_filter_returns_child_material_companies(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("search"), {"material": self.category.pk, "role": "producer"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Oil Producer")

    def test_xlsx_export_works_for_filtered_results(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("export_xlsx"), {"material": self.category.pk})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    def test_search_requires_authentication(self):
        response = self.client.get(reverse("search"))
        self.assertEqual(response.status_code, 302)
