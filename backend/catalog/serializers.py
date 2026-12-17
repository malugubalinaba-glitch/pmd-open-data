from django.contrib.auth.models import User
from rest_framework import serializers
from .models import *
class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="profile.role", read_only=True)
    class Meta: model = User; fields = ["id", "username", "email", "role"]
class TopicSerializer(serializers.ModelSerializer):
    class Meta: model = Topic; fields = ["name", "slug"]
class RegionSerializer(serializers.ModelSerializer):
    class Meta: model = Region; fields = ["name", "slug"]
class ColumnSerializer(serializers.ModelSerializer):
    class Meta: model = ColumnDefinition; exclude = ["id", "version"]
class VersionSerializer(serializers.ModelSerializer):
    columns = ColumnSerializer(many=True, read_only=True)
    class Meta: model = DatasetVersion; fields = ["version", "status", "publication_date", "external_url", "row_count", "columns", "feedback"]
class DatasetSerializer(serializers.ModelSerializer):
    topic = TopicSerializer(read_only=True); region = RegionSerializer(read_only=True)
    versions = serializers.SerializerMethodField(); saved = serializers.SerializerMethodField()
    class Meta: model = Dataset; fields = ["slug", "title", "description", "topic", "region", "publisher", "original_source", "license_terms", "collection_method", "coverage_start", "coverage_end", "versions", "saved"]
    def get_versions(self, obj): return VersionSerializer(obj.versions.filter(status=VersionStatus.PUBLISHED), many=True).data
    def get_saved(self, obj):
        u = self.context["request"].user
        return bool(u.is_authenticated and obj.saved_by.filter(user=u).exists())
class AuthSerializer(serializers.Serializer):
    username = serializers.CharField(); password = serializers.CharField(write_only=True); email = serializers.EmailField(required=False, allow_blank=True)

