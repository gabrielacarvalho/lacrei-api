from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from consultas.views import ConsultaViewSet
from profissionais.views import ProfissionalViewSet

router = DefaultRouter()
router.register("profissionais", ProfissionalViewSet, basename="profissional")
router.register("consultas", ConsultaViewSet, basename="consulta")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(router.urls)),
]