import io
from datetime import timedelta
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from .models import *

class CatalogTests(TestCase):
    def setUp(self):
        self.client=APIClient(); self.owner=User.objects.create_user("owner","", "password123"); UserProfile.objects.create(user=self.owner,role=Role.REVIEWER)
        self.researcher=User.objects.create_user("researcher","", "password123"); UserProfile.objects.create(user=self.researcher)
        self.fishing=Topic.objects.create(name="Fishing",slug="fishing"); self.mwanza=Region.objects.create(name="Mwanza",slug="mwanza"); self.other=Region.objects.create(name="Arusha",slug="arusha")
        self.d=Dataset.objects.create(slug="victoria-fish",title="Lake Victoria fish landings",description="Victoria landings",topic=self.fishing,region=self.mwanza,publisher="Fictional",created_by=self.owner)
        self.v=DatasetVersion.objects.create(dataset=self.d,version=1,status=VersionStatus.PUBLISHED,submitted_by=self.owner,row_count=1,preview_rows=[{"lake":"Victoria"}]); ColumnDefinition.objects.create(version=self.v,name="lake")
    def test_combined_filters_and_preview(self):
        r=self.client.get("/api/v1/datasets/?q=Victoria&topic=fishing&region=mwanza"); self.assertEqual(r.status_code,200); self.assertEqual(r.data["count"],1)
        self.assertEqual(self.client.get("/api/v1/datasets/victoria-fish/versions/1/preview/").data["rows"][0]["lake"],"Victoria")
    def test_per_user_bookmark(self):
        self.client.force_authenticate(self.researcher); self.client.post("/api/v1/datasets/victoria-fish/save/"); self.assertTrue(self.client.get("/api/v1/datasets/?saved=true").data["count"]==1); self.client.delete("/api/v1/datasets/victoria-fish/save/"); self.assertEqual(self.client.get("/api/v1/datasets/?saved=true").data["count"],0)
    def test_download_and_trending(self):
        f=SimpleUploadedFile("x.csv",b"lake,kg\nVictoria,10\n",content_type="text/csv"); self.v.csv_file=f; self.v.save(); self.client.get("/api/v1/datasets/victoria-fish/versions/1/download/"); self.assertEqual(self.client.get("/api/v1/datasets/trending/").data["count"],1)
    def test_unpublished_and_older_versions(self):
        DatasetVersion.objects.create(dataset=self.d,version=2,status=VersionStatus.DRAFT,submitted_by=self.owner); self.assertEqual(self.client.get("/api/v1/datasets/victoria-fish/versions/2/").status_code,404); self.assertEqual(self.client.get("/api/v1/datasets/victoria-fish/versions/1/").status_code,200)
    def test_review_permission(self):
        self.client.force_authenticate(self.researcher); self.assertEqual(self.client.post("/api/v1/submissions/",{"title":"Draft","description":"d","topic":"fishing","region":"mwanza","publisher":"p"}).status_code,403)
        self.client.force_authenticate(self.owner); r=self.client.post("/api/v1/submissions/",{"title":"Draft","description":"d","topic":"fishing","region":"mwanza","publisher":"p","file":SimpleUploadedFile("d.csv",b"a,b\n1,2\n",content_type="text/csv")},format="multipart"); self.assertEqual(r.status_code,201); self.client.force_authenticate(self.researcher); self.assertEqual(self.client.post(f"/api/v1/submissions/{r.data['id']}/decision/",{"decision":"approve"}).status_code,403)

class AccountTests(TestCase):
    def register_payload(self, **overrides):
        payload={"first_name":"Neema","last_name":"Mushi","username":"neema","email":"neema@example.com","phone_country_code":"255","phone_number":"0712 345 678","nationality":"Tanzanian","password":"A-longer-safe-pass-9","password_confirm":"A-longer-safe-pass-9"}
        payload.update(overrides); return payload
    def setUp(self):
        self.owner=User.objects.create_user("owner", "owner@example.com", "Password-3-long"); UserProfile.objects.create(user=self.owner)
        self.topic=Topic.objects.create(name="Water", slug="water"); self.region=Region.objects.create(name="Mwanza", slug="mwanza")
        self.dataset=Dataset.objects.create(slug="water-data",title="Water data",description="water",topic=self.topic,region=self.region,publisher="PMD",created_by=self.owner)
        self.client=APIClient()
    def test_registration_normalizes_phone_and_password_is_hashed(self):
        response=self.client.post("/api/v1/auth/register/", self.register_payload(), format="json"); self.assertEqual(response.status_code, 201)
        user=User.objects.get(username="neema"); self.assertEqual(user.profile.phone_number, "+255712345678"); self.assertEqual(user.profile.nationality, "Tanzanian"); self.assertTrue(user.check_password("A-longer-safe-pass-9")); self.assertNotEqual(user.password, "A-longer-safe-pass-9")
        self.client.post("/api/v1/auth/logout/"); response=self.client.post("/api/v1/auth/login/", {"identifier":"neema@example.com","password":"A-longer-safe-pass-9"}, format="json")
        self.assertEqual(response.status_code, 200); self.assertEqual(response.data["role"], "researcher")
    def test_registration_errors_are_field_specific(self):
        self.client.post("/api/v1/auth/register/", self.register_payload(), format="json")
        duplicate=self.client.post("/api/v1/auth/register/", self.register_payload(email="other@example.com"), format="json"); self.assertIn("username", duplicate.data["errors"])
        duplicate_email=self.client.post("/api/v1/auth/register/", self.register_payload(username="other"), format="json"); self.assertIn("email", duplicate_email.data["errors"])
        mismatch=self.client.post("/api/v1/auth/register/", self.register_payload(username="third", email="third@example.com", password_confirm="different"), format="json"); self.assertEqual(mismatch.data["errors"]["password_confirm"][0], "Passwords do not match")
        intl=self.client.post("/api/v1/auth/register/", self.register_payload(username="fourth", email="fourth@example.com", phone_number="+255712345678"), format="json"); self.assertEqual(intl.status_code, 201); self.assertEqual(User.objects.get(username="fourth").profile.phone_number, "+255712345678")
    def test_private_account_resources_are_isolated(self):
        one=User.objects.create_user("one", "one@example.com", "Password-1-long"); UserProfile.objects.create(user=one)
        two=User.objects.create_user("two", "two@example.com", "Password-2-long"); UserProfile.objects.create(user=two)
        Notification.objects.create(user=one, title="Private", message="Only one"); DatasetHistory.objects.create(user=one, dataset=self.dataset, action=DatasetHistory.Action.VIEWED); SavedDataset.objects.create(user=one, dataset=self.dataset)
        self.client.force_authenticate(two); self.assertEqual(self.client.get("/api/v1/notifications/").data["results"], []); self.assertEqual(self.client.get("/api/v1/history/").data, []); self.assertEqual(self.client.get("/api/v1/saved-datasets/").data, []); self.assertEqual(self.client.get("/api/v1/account/").data["username"], "two")

