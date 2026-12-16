from django.db.models import ProtectedError
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from consultas.serializers import ConsultaSerializer

from .models import Profissional
from .serializers import ProfissionalSerializer


class ProfissionalViewSet(viewsets.ModelViewSet):
    queryset = Profissional.objects.all()
    serializer_class = ProfissionalSerializer

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
                       return Response(
                {
                    "detail": (
                        "Não é possível excluir: este profissional "
                        "possui consultas vinculadas."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

    @extend_schema(
        summary="Busca as consultas de um profissional",
        responses=ConsultaSerializer(many=True),
    )
    @action(detail=True, methods=["get"])
    def consultas(self, request, pk=None):
        """Busca as consultas de um profissional pelo ID dele."""
        profissional = self.get_object()
        consultas = profissional.consultas.select_related("profissional")
        serializer = ConsultaSerializer(consultas, many=True)
        return Response(serializer.data)
