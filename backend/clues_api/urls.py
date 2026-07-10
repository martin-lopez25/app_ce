from django.urls import path

from .views import choices, consulta, descargar_excel, descargar_pptx, health

urlpatterns = [
    path("health/", health, name="health"),
    path("choices/", choices, name="choices"),
    path("consulta/", consulta, name="consulta"),
    path("descargar/excel/", descargar_excel, name="descargar_excel"),
    path("descargar/pptx/", descargar_pptx, name="descargar_pptx"),
]
