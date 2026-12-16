
from datetime import datetime, timedelta
from django.db import models


class Barbeiro(models.Model):
    nome = models.CharField(max_length=100)
    especialidade = models.CharField(max_length=120, blank=True)
    whatsapp = models.CharField(
        max_length=20,
        help_text="Ex: 5588999999999 (somente números com DDI + DDD)",
    )
    ativo = models.BooleanField(default=True)

    def __str__(self):
        return self.nome


class Servico(models.Model):
    nome = models.CharField(max_length=100)
    preco = models.DecimalField(max_digits=8, decimal_places=2)
    duracao_minutos = models.PositiveIntegerField(
        default=30,
        help_text="Duração média em minutos (ex: 30, 45, 60)",
    )
    ativo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.nome} (R$ {self.preco})"


class Agendamento(models.Model):
    STATUS_CHOICES = [
        ("confirmado", "Confirmado"),
        ("concluido", "Concluído"),
        ("cancelado", "Cancelado"),
    ]

    barbeiro = models.ForeignKey(
        Barbeiro, on_delete=models.PROTECT, related_name="agendamentos"
    )
    servico = models.ForeignKey(Servico, on_delete=models.PROTECT)
    cliente_nome = models.CharField(max_length=120)
    cliente_whatsapp = models.CharField(
        max_length=20,
        help_text="Ex: 5588999999999 (somente números com DDI + DDD)",
    )
    data = models.DateField()
    horario_inicio = models.TimeField()
    horario_fim = models.TimeField(blank=True, null=True)
    status = models.CharField(
        max_length=15, choices=STATUS_CHOICES, default="confirmado"
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["data", "horario_inicio"]

    def save(self, *args, **kwargs):
        # Calcula automaticamente o horário de término com base na duração do serviço
        if self.data and self.horario_inicio and self.servico:
            inicio_dt = datetime.combine(self.data, self.horario_inicio)
            fim_dt = inicio_dt + timedelta(minutes=self.servico.duracao_minutos)
            self.horario_fim = fim_dt.time()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.data} {self.horario_inicio} - {self.cliente_nome} ({self.barbeiro.nome})"