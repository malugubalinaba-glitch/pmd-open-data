from django.urls import path
from . import views
urlpatterns = [
    path("auth/register/", views.register), path("auth/login/", views.login), path("auth/logout/", views.logout), path("auth/me/", views.me), path("auth/csrf/", views.csrf),
    path("account/", views.account), path("account/verify-email/<str:token>/", views.verify_email_change),
    path("notifications/", views.notifications), path("notifications/<int:notification_id>/read/", views.mark_notification_read),
    path("history/", views.history), path("saved-datasets/", views.saved_datasets), path("settings/", views.settings_view), path("settings/password/", views.change_password),
    path("topics/", views.topics), path("regions/", views.regions), path("datasets/", views.datasets), path("datasets/trending/", views.trending),
    path("datasets/<slug:slug>/", views.dataset_detail), path("datasets/<slug:slug>/versions/<int:version>/", views.version_detail),
    path("datasets/<slug:slug>/versions/<int:version>/preview/", views.preview), path("datasets/<slug:slug>/versions/<int:version>/download/", views.download),
    path("datasets/<slug:slug>/save/", views.save_dataset), path("submissions/", views.submissions), path("submissions/<int:version_id>/decision/", views.decision),
]

