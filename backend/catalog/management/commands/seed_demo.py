import csv, io
from datetime import date
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from catalog.models import *

TOPICS=["Agriculture","Education","Finance","Diseases","Health","Fishing","Transport","Climate","Water","Energy"]
REGIONS=["National","Mwanza","Dar es Salaam","Arusha","Dodoma"]
class Command(BaseCommand):
    help="Create idempotent fictional demo catalog data. Use --activity to add sample download events."
    def handle(self,*args,**opts):
        user,_=User.objects.get_or_create(username="demo-owner",defaults={"email":"demo@example.test"}); user.set_unusable_password(); user.save(); UserProfile.objects.get_or_create(user=user)
        topics={n:Topic.objects.get_or_create(slug=n.lower().replace(" ","-"),defaults={"name":n})[0] for n in TOPICS}; regions={n:Region.objects.get_or_create(slug=n.lower().replace(" ","-"),defaults={"name":n})[0] for n in REGIONS}
        specs=[
            ("sokofresh-tomato-prices","SokoFresh tomato prices","Agriculture","National","TZS/kg", "price_tzs_per_kg"),
            ("lake-victoria-fish-landings","Lake Victoria fish landings","Fishing","Mwanza","kg", "landings_kg"),
            ("tanzania-school-attendance","Tanzania school attendance","Education","National","students", "attendance_count"),
            ("tanzania-market-credit","Tanzania market credit","Finance","Dar es Salaam","TZS", "credit_tzs"),
            ("tanzania-malaria-reports","Tanzania malaria reports","Diseases","Dodoma","cases", "reported_cases"),
            ("tanzania-clinic-visits","Tanzania clinic visits","Health","Arusha","visits", "visit_count"),
            ("tanzania-bus-routes","Tanzania bus routes","Transport","Dar es Salaam","routes", "route_count"),
            ("tanzania-rainfall","Tanzania rainfall","Climate","Mwanza","mm", "rainfall_mm"),
            ("tanzania-water-points","Tanzania water points","Water","Dodoma","points", "water_point_count"),
            ("tanzania-solar-output","Tanzania solar output","Energy","Arusha","kWh", "output_kwh"),
        ]
        for slug,title,topic,region,unit,column in specs:
            d,_=Dataset.objects.get_or_create(slug=slug,defaults={"title":title,"description":f"Fictional Tanzania-first demo data for {title}.","topic":topics[topic],"region":regions[region],"publisher":"PMD Open Data (fictional)","license_terms":"CC BY 4.0","collection_method":"Fictional monthly demonstration observations.","created_by":user})
            v,_=DatasetVersion.objects.get_or_create(dataset=d,version=1,defaults={"status":VersionStatus.PUBLISHED,"publication_date":date(2026,1,15),"submitted_by":user,"row_count":2,"preview_rows":[{"month":"2026-01","location":region,column:"120"},{"month":"2026-02","location":region,column:"135"}]})
            ColumnDefinition.objects.get_or_create(version=v,position=0,name="month",defaults={"data_type":"date"}); ColumnDefinition.objects.get_or_create(version=v,position=1,name="location"); ColumnDefinition.objects.get_or_create(version=v,position=2,name=column,defaults={"unit":unit,"data_type":"decimal"})
            if not v.csv_file:
                body=io.StringIO(); w=csv.writer(body); w.writerow(["month","location",column]); w.writerow(["2026-01",region,"120"]); w.writerow(["2026-02",region,"135"]); v.csv_file.save(f"{slug}-v1.csv",ContentFile(body.getvalue().encode()),save=True)
        if opts["activity"]:
            fishing=DatasetVersion.objects.get(dataset__slug="lake-victoria-fish-landings",version=1); DownloadEvent.objects.get_or_create(version=fishing,occurred_at__date=date.today(),defaults={"user":user})
        self.stdout.write(self.style.SUCCESS("Demo catalog ready (idempotent)."))
    def add_arguments(self,parser): parser.add_argument("--activity",action="store_true")

