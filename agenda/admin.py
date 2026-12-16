from django.contrib import admin
from .models import Agendamento, Barbeiro, Servico


@admin.register(Barbeiro)
class BarbeiroAdmin(admin.ModelAdmin):
    list_display = ("nome", "especialidade", "whatsapp", "ativo")
    list_filter = ("ativo",)
    search_fields = ("nome", "especialidade")


@admin.register(Servico)
class ServicoAdmin(admin.ModelAdmin):
    list_display = ("nome", "preco", "duracao_minutos", "ativo")
    list_filter = ("ativo",)
    search_fields = ("nome",)


@admin.register(Agendamento)
class AgendamentoAdmin(admin.ModelAdmin):
    list_display = (
        "data",
        "horario_inicio",
        "horario_fim",
        "cliente_nome",
        "barbeiro",
        "servico",
        "status",
    )
    list_filter = ("data", "status", "barbeiro")
    search_fields = ("cliente_nome", "cliente_whatsapp")