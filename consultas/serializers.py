from django.utils import timezone
from rest_framework import serializers

from .models import Consulta


class ConsultaSerializer(serializers.ModelSerializer):
    profissional_nome = serializers.CharField(
        source="profissional.nome_social",
        read_only=True,
    )

    class Meta:
        model = Consulta
        fields = [
            "id",
            "profissional",
            "profissional_nome",
            "data_hora",
            "status",
            "criado_em",
            "atualizado_em",
        ]
        read_only_fields = ["id", "criado_em", "atualizado_em"]

    def validate_data_hora(self, value):
        # Só bloqueia datas passadas ao CRIAR. Ao editar uma consulta antiga
        # (ex.: marcar como "realizada"), a data já está no passado.
        if self.instance is None and value < timezone.now():
            raise serializers.ValidationError(
                "Não é possível agendar uma consulta no passado."
            )
        return value