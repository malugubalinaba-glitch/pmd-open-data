import csv, io, uuid
from datetime import timedelta
from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.contrib.auth import password_validation
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.http import FileResponse
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .forms import inspect_csv
from .models import *
from .permissions import role_for
from .serializers import *

def err(message, code="invalid", http=status.HTTP_400_BAD_REQUEST): return Response({"error": {"code": code, "message": message}}, status=http)

@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    s=AuthSerializer(data=request.data, context={"register": True})
    if not s.is_valid(): return Response({"errors": s.errors}, status=400)
    d=s.validated_data
    user=User.objects.create_user(username=d["username"], email=d["email"], password=d["password"], first_name=d["first_name"], last_name=d["last_name"])
    UserProfile.objects.create(user=user, phone_number=d["phone_number"], phone_country_code=d["phone_country_code"], nationality=d["nationality"])
    django_login(request, user)
    return Response(UserSerializer(user, context={"request":request}).data, status=201)

@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    s=AuthSerializer(data=request.data)
    if not s.is_valid(): return Response({"errors": s.errors}, status=400)
    identifier=s.validated_data.get("identifier") or s.validated_data.get("username")
    candidate=User.objects.filter(email__iexact=identifier).first() or User.objects.filter(username__iexact=identifier).first()
    user=authenticate(request, username=candidate.username if candidate else identifier, password=s.validated_data["password"])
    if not user: return err("Invalid username or password.", "authentication_failed", 401)
    django_login(request,user); return Response(UserSerializer(user, context={"request":request}).data)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request): django_logout(request); return Response({"detail":"Logged out."})

@api_view(["GET"])
@ensure_csrf_cookie
def me(request):
    if not request.user.is_authenticated: return err("Authentication required.", "not_authenticated", 401)
    return Response(UserSerializer(request.user, context={"request":request}).data)

@api_view(["GET"])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def csrf(request): return Response({"detail": "CSRF cookie set."})

@api_view(["GET"])
def topics(request): return Response(TopicSerializer(Topic.objects.order_by("name"), many=True).data)
@api_view(["GET"])
def regions(request): return Response(RegionSerializer(Region.objects.order_by("name"), many=True).data)

@api_view(["GET"])
def datasets(request):
    qs=Dataset.objects.filter(versions__status=VersionStatus.PUBLISHED).select_related("topic","region").distinct().order_by("title"); q=request.query_params.get("q","").strip()
    if q: qs=qs.filter(Q(title__icontains=q)|Q(description__icontains=q)|Q(publisher__icontains=q))
    if request.query_params.get("topic"): qs=qs.filter(Q(topic__slug=request.query_params["topic"])|Q(topic__name__iexact=request.query_params["topic"]))
    if request.query_params.get("region"): qs=qs.filter(Q(region__slug=request.query_params["region"])|Q(region__name__iexact=request.query_params["region"]))
    if request.query_params.get("saved","").lower()=="true":
        if not request.user.is_authenticated: return err("Authentication required for saved filtering.", "not_authenticated", 401)
        qs=qs.filter(saved_by__user=request.user)
    total=qs.count(); page=max(int(request.query_params.get("page","1") or 1),1); items=qs[(page-1)*20:page*20]
    return Response({"count":total,"page":page,"page_size":20,"results":DatasetSerializer(items,many=True,context={"request":request}).data})

@api_view(["GET"])
def trending(request):
    since=timezone.now()-timedelta(days=7); counts=DownloadEvent.objects.filter(successful=True,occurred_at__gte=since,version__status=VersionStatus.PUBLISHED).values("version__dataset").annotate(total=Count("id")).order_by("-total","version__dataset")[:3]; out=[]; today=timezone.localdate()
    for item in counts:
        dataset=Dataset.objects.select_related("topic","region").get(pk=item["version__dataset"]); daily=[]
        for offset in range(6,-1,-1):
            day=today-timedelta(days=offset); daily.append({"date":day.isoformat(),"count":DownloadEvent.objects.filter(version__dataset=dataset,successful=True,occurred_at__date=day).count()})
        out.append({"dataset":DatasetSerializer(dataset,context={"request":request}).data,"downloads":item["total"],"daily":daily})
    return Response({"count":len(out),"results":out})

def get_version(slug, number): return DatasetVersion.objects.select_related("dataset","dataset__topic","dataset__region").get(dataset__slug=slug, version=number)

@api_view(["GET"])
def dataset_detail(request, slug):
    try: dataset=Dataset.objects.select_related("topic","region").get(slug=slug)
    except Dataset.DoesNotExist: return err("Dataset not found.","not_found",404)
    if request.user.is_authenticated:
        DatasetHistory.objects.create(user=request.user, dataset=dataset, version=dataset.versions.filter(status=VersionStatus.PUBLISHED).first(), action=DatasetHistory.Action.VIEWED)
    return Response(DatasetSerializer(dataset,context={"request":request}).data)

@api_view(["GET"])
def version_detail(request, slug, version):
    try: v=get_version(slug,version)
    except DatasetVersion.DoesNotExist: return err("Version not found.","not_found",404)
    if v.status!=VersionStatus.PUBLISHED: return err("Version not found.","not_found",404)
    return Response(VersionSerializer(v).data)

@api_view(["GET"])
def preview(request, slug, version):
    try: v=get_version(slug,version)
    except DatasetVersion.DoesNotExist: return err("Version not found.","not_found",404)
    if v.status!=VersionStatus.PUBLISHED: return err("Version not found.","not_found",404)
    return Response({"version":v.version,"row_count":v.row_count,"columns":[c.name for c in v.columns.all()],"rows":v.preview_rows})

@api_view(["GET"])
def download(request, slug, version):
    try: v=get_version(slug,version)
    except DatasetVersion.DoesNotExist: return err("Version not found.","not_found",404)
    if v.status!=VersionStatus.PUBLISHED: return err("Version not found.","not_found",404)
    if not v.csv_file: return Response({"external_url":v.external_url,"resource_type":"external"})
    DownloadEvent.objects.create(version=v,user=request.user if request.user.is_authenticated else None,successful=True)
    if request.user.is_authenticated: DatasetHistory.objects.create(user=request.user, dataset=v.dataset, version=v, action=DatasetHistory.Action.DOWNLOADED)
    return FileResponse(v.csv_file.open("rb"),as_attachment=True,filename=f"{v.dataset.slug}-v{v.version}.csv")

@api_view(["POST", "DELETE"])
@permission_classes([IsAuthenticated])
def save_dataset(request, slug):
    try: dataset=Dataset.objects.get(slug=slug)
    except Dataset.DoesNotExist: return err("Dataset not found.","not_found",404)
    if request.method=="POST": SavedDataset.objects.get_or_create(user=request.user,dataset=dataset); return Response({"saved":True})
    SavedDataset.objects.filter(user=request.user,dataset=dataset).delete(); return Response({"saved":False})

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def submissions(request):
    if role_for(request.user) not in {"contributor","reviewer","admin"}: return err("Contributor access required.","forbidden",403)
    if request.method == "GET":
        mine=request.query_params.get("mine") == "true"
        if mine: rows = DatasetVersion.objects.filter(submitted_by=request.user).select_related("dataset", "submitted_by").order_by("-created_at")
        else:
            if role_for(request.user) not in {"reviewer", "admin"}: return err("Reviewer access required.", "forbidden", 403)
            rows = DatasetVersion.objects.filter(status=VersionStatus.PENDING).select_related("dataset", "submitted_by").order_by("created_at")
        return Response([{"id": v.id, "dataset": {"title": v.dataset.title, "slug": v.dataset.slug}, "version": v.version, "status": v.status, "submitted_by": v.submitted_by.username, "preview_rows": v.preview_rows, "feedback": v.feedback} for v in rows])
    required=["title","description","topic","region","publisher"]
    if any(not request.data.get(k) for k in required): return err("title, description, topic, region, and publisher are required.")
    try: topic=Topic.objects.get(slug=request.data["topic"]); region=Region.objects.get(slug=request.data["region"])
    except (Topic.DoesNotExist,Region.DoesNotExist): return err("Unknown topic or region.")
    dataset,_=Dataset.objects.get_or_create(slug=request.data.get("slug") or request.data["title"].lower().replace(" ","-"),defaults={"title":request.data["title"],"description":request.data["description"],"topic":topic,"region":region,"publisher":request.data["publisher"],"created_by":request.user})
    number=(dataset.versions.count() or 0)+1; v=DatasetVersion(dataset=dataset,version=number,status=VersionStatus.PENDING,submitted_by=request.user,external_url=request.data.get("external_url","")); upload=request.FILES.get("file")
    if upload:
        try: headers,rows=inspect_csv(upload)
        except ValidationError as e: return err(str(e))
        v.csv_file=upload; v.row_count=len(rows); v.preview_rows=rows[:25]
    v.save()
    if upload:
        for i,h in enumerate(headers): ColumnDefinition.objects.create(version=v,position=i,name=h)
    return Response({"id":v.id,"dataset":dataset.slug,"version":v.version,"status":v.status},status=201)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def decision(request, version_id):
    if role_for(request.user) not in {"reviewer","admin"}: return err("Reviewer access required.","forbidden",403)
    try: v=DatasetVersion.objects.get(pk=version_id)
    except DatasetVersion.DoesNotExist: return err("Submission not found.","not_found",404)
    result=request.data.get("decision")
    if result not in {"approve","request_changes"}: return err("decision must be approve or request_changes.")
    v.status=VersionStatus.PUBLISHED if result=="approve" else VersionStatus.CHANGES; v.reviewed_by=request.user; v.reviewed_at=timezone.now(); v.feedback=request.data.get("feedback",""); v.publication_date=timezone.localdate() if result=="approve" else None; v.save()
    Notification.objects.create(user=v.submitted_by, kind="submission", title="Submission approved" if result=="approve" else "Changes requested", message=f"{v.dataset.title} was {'approved for publication' if result=='approve' else 'returned for corrections'}.", link=f"/datasets/{v.dataset.slug}")
    return Response({"version":v.version,"status":v.status,"reviewed_by":request.user.username,"feedback":v.feedback})

@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def account(request):
    if request.method == "GET": return Response(UserSerializer(request.user, context={"request": request}).data)
    s=ProfileSerializer(instance=request.user, data=request.data, partial=True, context={"request": request})
    if not s.is_valid(): return Response({"errors": s.errors}, status=400)
    d=s.validated_data; user=request.user; profile=user.profile
    for field in ("first_name", "last_name", "username"):
        if field in d: setattr(user, field, d[field])
    email_changed="email" in d and d["email"].lower() != user.email.lower()
    if email_changed:
        EmailChangeRequest.objects.filter(user=user, verified_at__isnull=True).delete()
        change=EmailChangeRequest.objects.create(user=user, email=d["email"], token=uuid.uuid4().hex)
    if "phone_number" in d: profile.phone_number=d["phone_number"]
    if "phone_country_code" in d: profile.phone_country_code=d["phone_country_code"]
    if "nationality" in d: profile.nationality=d["nationality"]
    user.save(); profile.save()
    result=UserSerializer(user, context={"request": request}).data
    if email_changed: result["email_change"]={"status":"verification_required", "token":change.token}
    return Response(result)

@api_view(["POST"])
@permission_classes([AllowAny])
def verify_email_change(request, token):
    try: change=EmailChangeRequest.objects.get(token=token, verified_at__isnull=True)
    except EmailChangeRequest.DoesNotExist: return err("Email verification link is invalid or expired.", "not_found", 404)
    if User.objects.filter(email__iexact=change.email).exclude(pk=change.user_id).exists(): return err("This email address is already registered.", "duplicate", 409)
    change.user.email=change.email; change.user.save(update_fields=["email"]); change.verified_at=timezone.now(); change.save(update_fields=["verified_at"])
    return Response(UserSerializer(change.user, context={"request": request}).data)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def notifications(request):
    rows=Notification.objects.filter(user=request.user)
    return Response({"unread_count": rows.filter(read_at__isnull=True).count(), "results": NotificationSerializer(rows[:100], many=True).data})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_notification_read(request, notification_id):
    updated=Notification.objects.filter(pk=notification_id, user=request.user).update(read_at=timezone.now())
    if not updated: return err("Notification not found.", "not_found", 404)
    return Response({"read": True, "unread_count": Notification.objects.filter(user=request.user, read_at__isnull=True).count()})

@api_view(["GET", "DELETE"])
@permission_classes([IsAuthenticated])
def history(request):
    if request.method == "DELETE": DatasetHistory.objects.filter(user=request.user).delete(); return Response({"cleared": True})
    return Response(HistorySerializer(DatasetHistory.objects.filter(user=request.user)[:100], many=True).data)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def saved_datasets(request):
    rows=Dataset.objects.filter(saved_by__user=request.user).select_related("topic","region").order_by("-saved_by__created_at")
    return Response(DatasetSerializer(rows, many=True, context={"request": request}).data)

@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def settings_view(request):
    profile=request.user.profile
    if request.method == "PATCH":
        for key in ("email_notifications", "product_notifications"):
            if key in request.data: setattr(profile, key, bool(request.data[key]))
        profile.save(update_fields=["email_notifications", "product_notifications"])
    return Response({"email_notifications":profile.email_notifications, "product_notifications":profile.product_notifications})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password(request):
    current=request.data.get("current_password", ""); new=request.data.get("new_password", ""); confirm=request.data.get("new_password_confirm", "")
    errors={}
    if not request.user.check_password(current): errors["current_password"]="Current password is incorrect."
    if new != confirm: errors["new_password_confirm"]="Passwords do not match"
    if not errors:
        try: password_validation.validate_password(new, request.user)
        except ValidationError as e: errors["new_password"]=list(e.messages)
    if errors: return Response({"errors":errors}, status=400)
    request.user.set_password(new); request.user.save(update_fields=["password"]); django_login(request, request.user)
    return Response({"changed": True})

