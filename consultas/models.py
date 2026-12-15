from django.db import models

from profissionais.models import Profissional


class Consulta(models.Model):
    class Status(models.TextChoices):
        AGENDADA = "agendada", "Agendada"
        REALIZADA = "realizada", "Realizada"
        CANCELADA = "cancelada", "Cancelada"

    profissional = models.ForeignKey(
        Profissional,
        on_delete=models.PROTECT,
        related_name="consultas",
    )
    data_hora = models.DateTimeField()
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.AGENDADA,
    )

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["data_hora"]
        constraints = [
            models.UniqueConstraint(
                fields=["profissional", "data_hora"],
                name="consulta_unica_por_profissional_e_horario",
            )
        ]

    def __str__(self):
        return f"Consulta com {self.profissional.nome_social} em {self.data_hora:%d/%m/%Y %H:%M}"
