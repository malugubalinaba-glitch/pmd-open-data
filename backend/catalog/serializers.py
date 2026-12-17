import re
from django.contrib.auth import password_validation
from django.contrib.auth.models import User
from rest_framework import serializers
from .models import *

def normalize_phone(value, country_code):
    code = "+" + re.sub(r"\D", "", country_code or "255")
    digits = re.sub(r"\D", "", value or "")
    code_digits = code[1:]
    if value.strip().startswith("+"):
        normalized = "+" + digits
    elif digits.startswith(code_digits):
        normalized = "+" + digits
    else:
        normalized = code + digits.lstrip("0")
    if not re.fullmatch(r"\+[1-9]\d{6,14}", normalized):
        raise serializers.ValidationError({"phone_number": "Enter a valid phone number for the selected country."})
    return normalized

class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="profile.role", read_only=True)
    phone_number = serializers.CharField(source="profile.phone_number", read_only=True)
    phone_country_code = serializers.CharField(source="profile.phone_country_code", read_only=True)
    nationality = serializers.CharField(source="profile.nationality", read_only=True)
    class Meta:
        model = User
        fields = ["id", "first_name", "last_name", "username", "email", "phone_number", "phone_country_code", "nationality", "role"]

class ProfileSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    username = serializers.CharField(required=False, max_length=150)
    email = serializers.EmailField(required=False)
    phone_number = serializers.CharField(required=False, allow_blank=True, max_length=40)
    phone_country_code = serializers.CharField(required=False, max_length=8)
    nationality = serializers.CharField(required=False, allow_blank=True, max_length=100)
    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exclude(pk=self.context["request"].user.pk).exists():
            raise serializers.ValidationError("This username is already registered.")
        return value
    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exclude(pk=self.context["request"].user.pk).exists():
            raise serializers.ValidationError("This email address is already registered.")
        return value
    def validate(self, attrs):
        if "phone_number" in attrs:
            attrs["phone_number"] = normalize_phone(attrs["phone_number"], attrs.get("phone_country_code", self.instance.profile.phone_country_code))
        return attrs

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
    identifier = serializers.CharField(required=False)
    username = serializers.CharField(required=False)
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    email = serializers.EmailField(required=False)
    phone_number = serializers.CharField(required=False, allow_blank=True)
    phone_country_code = serializers.CharField(required=False, default="+255")
    nationality = serializers.CharField(required=False, allow_blank=True, max_length=100)
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, required=False)
    def validate(self, attrs):
        if self.context.get("register"):
            for field in ("first_name", "last_name", "username", "email", "phone_number", "nationality", "password_confirm"):
                if not attrs.get(field):
                    raise serializers.ValidationError({field: "This field is required."})
            if attrs["password"] != attrs["password_confirm"]:
                raise serializers.ValidationError({"password_confirm": "Passwords do not match"})
            if User.objects.filter(username__iexact=attrs["username"]).exists():
                raise serializers.ValidationError({"username": "This username is already registered."})
            if User.objects.filter(email__iexact=attrs["email"]).exists():
                raise serializers.ValidationError({"email": "This email address is already registered."})
            attrs["phone_number"] = normalize_phone(attrs["phone_number"], attrs["phone_country_code"])
            password_validation.validate_password(attrs["password"], User(username=attrs["username"], email=attrs["email"]))
        elif not attrs.get("identifier") and not attrs.get("username"):
            raise serializers.ValidationError({"identifier": "Enter your username or email."})
        return attrs

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification; fields = ["id", "title", "message", "kind", "link", "read_at", "created_at"]
class HistorySerializer(serializers.ModelSerializer):
    dataset = serializers.SerializerMethodField()
    version_number = serializers.IntegerField(source="version.version", read_only=True)
    class Meta:
        model = DatasetHistory; fields = ["id", "action", "occurred_at", "version_number", "dataset"]
    def get_dataset(self, obj): return {"slug": obj.dataset.slug, "title": obj.dataset.title}
