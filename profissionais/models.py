from django.core.validators import RegexValidator
from django.db import models

cep_validator = RegexValidator(
    regex=r"^\d{8}$",
    message="O CEP deve conter exatamente 8 dígitos, sem traço.",
)

telefone_validator = RegexValidator(
    regex=r"^\d{10,11}$",
    message="O telefone deve conter DDD + número (10 ou 11 dígitos), só números.",
)

uf_validator = RegexValidator(
    regex=r"^[A-Z]{2}$",
    message="A UF deve ter 2 letras maiúsculas (ex.: SP).",
)


class Profissional(models.Model):
    # Identificação
    nome_social = models.CharField(max_length=150)
    profissao = models.CharField(max_length=100)

    # Endereço
    logradouro = models.CharField(max_length=200)
    complemento = models.CharField(max_length=100, blank=True)
    bairro = models.CharField(max_length=100)
    cidade = models.CharField(max_length=100)
    uf = models.CharField(max_length=2, validators=[uf_validator])
    cep = models.CharField(max_length=8, validators=[cep_validator])

    # Contato
    email = models.EmailField(unique=True)
    telefone = models.CharField(max_length=11, validators=[telefone_validator])

    # Controle
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nome_social"]
        verbose_name = "profissional"
        verbose_name_plural = "profissionais"

    def __str__(self):
        return f"{self.nome_social} ({self.profissao})"
