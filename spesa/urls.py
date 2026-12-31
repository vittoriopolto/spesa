from django.urls import path

from lista import views

urlpatterns = [
    path("", views.lista, name="lista"),
    path("admin/", views.admin, name="admin"),
    path("manifest.webmanifest", views.manifest, name="manifest"),
    path("api/stato/", views.api_stato, name="api_stato"),
    path("api/azione/", views.api_azione, name="api_azione"),
]
