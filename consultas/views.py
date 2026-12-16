from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from .models import Consulta
from .serializers import ConsultaSerializer


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name="profissional",
                type=int,
                description="Filtra as consultas pelo ID da pessoa profissional.",
                required=False,
            )
        ]
    )
)
class ConsultaViewSet(viewsets.ModelViewSet):
    queryset = Consulta.objects.select_related("profissional")
    serializer_class = ConsultaSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        profissional_id = self.request.query_params.get("profissional")

        if profissional_id is not None:
            try:
                profissional_id = int(profissional_id)
            except ValueError:
                raise ValidationError({"profissional": "Informe um ID numérico válido."}) from None
            queryset = queryset.filter(profissional_id=profissional_id)

        return queryset
