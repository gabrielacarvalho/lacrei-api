import re
from collections.abc import Mapping

from django.utils.html import strip_tags
from rest_framework import serializers

from .models import Profissional


def limpar_texto(valor: str) -> str:
    """Remove tags HTML e espaços duplicados/sobrando."""
    return " ".join(strip_tags(valor).split())


def somente_digitos(valor: str) -> str:
    """Mantém só os números: '(81) 99999-0000' vira '81999990000'."""
    return re.sub(r"\D", "", valor)


class ProfissionalSerializer(serializers.ModelSerializer):
    CAMPOS_TEXTO = [
        "nome_social",
        "profissao",
        "logradouro",
        "complemento",
        "bairro",
        "cidade",
    ]

    class Meta:
        model = Profissional
        fields = [
            "id",
            "nome_social",
            "profissao",
            "logradouro",
            "complemento",
            "bairro",
            "cidade",
            "uf",
            "cep",
            "email",
            "telefone",
            "criado_em",
            "atualizado_em",
        ]
        read_only_fields = ["id", "criado_em", "atualizado_em"]

    def to_internal_value(self, data):
        """Sanitiza os dados ANTES da validação."""
        if not isinstance(data, Mapping):
            return super().to_internal_value(data)

        data = data.copy()

        for campo in self.CAMPOS_TEXTO:
            if isinstance(data.get(campo), str):
                data[campo] = limpar_texto(data[campo])

        for campo in ("cep", "telefone"):
            if isinstance(data.get(campo), str):
                data[campo] = somente_digitos(data[campo])

        if isinstance(data.get("uf"), str):
            data["uf"] = data["uf"].strip().upper()

        if isinstance(data.get("email"), str):
            data["email"] = data["email"].strip().lower()

        return super().to_internal_value(data)
