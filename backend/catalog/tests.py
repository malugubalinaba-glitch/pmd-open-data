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

