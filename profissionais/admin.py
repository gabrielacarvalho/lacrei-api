from django.contrib import admin

from .models import Profissional


@admin.register(Profissional)
class ProfissionalAdmin(admin.ModelAdmin):
    list_display = ["nome_social", "profissao", "cidade", "uf", "email"]
    search_fields = ["nome_social", "profissao", "cidade"]
