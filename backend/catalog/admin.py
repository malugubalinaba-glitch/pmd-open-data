from django.contrib import admin
from .models import *
admin.site.register([UserProfile, Topic, Region, Dataset, DatasetVersion, ColumnDefinition, SavedDataset, DownloadEvent])

