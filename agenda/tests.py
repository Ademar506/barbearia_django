from datetime import date, datetime, time
from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from .models import Agendamento, Barbeiro, Servico


class AgendarViewTests(TestCase):
    @patch("agenda.views.timezone.localtime")
    def test_shows_notice_after_closing_time(self, localtime):
        localtime.return_value = timezone.make_aware(
            datetime(2026, 12, 15, 19, 0),
            timezone.get_current_timezone(),
        )

        response = self.client.get(reverse("agendar"))

        self.assertContains(response, "O expediente de hoje já terminou.")

    @patch("agenda.views.timezone.localtime")
    def test_does_not_show_notice_before_closing_time(self, localtime):
        localtime.return_value = timezone.make_aware(
            datetime(2026, 12, 15, 18, 59),
            timezone.get_current_timezone(),
        )

        response = self.client.get(reverse("agendar"))

        self.assertNotContains(response, "O expediente de hoje já terminou.")


class CancelarAgendamentoViewTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="barbeiro", password="senha-teste")
        self.client.force_login(user)
        barbeiro = Barbeiro.objects.create(nome="Carlos", whatsapp="5588999999999")
        servico = Servico.objects.create(nome="Corte", preco="35.00", duracao_minutos=30)
        self.agendamento = Agendamento.objects.create(
            barbeiro=barbeiro,
            servico=servico,
            cliente_nome="João",
            cliente_whatsapp="5588988888888",
            data=date(2026, 12, 10),
            horario_inicio=time(10, 0),
        )
        self.url = reverse("cancelar_agendamento", args=[self.agendamento.id])

    def test_get_displays_cancel_confirmation(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "agenda/cancelar.html")
        self.assertContains(response, "Confirmar cancelamento")
        self.agendamento.refresh_from_db()
        self.assertEqual(self.agendamento.status, "confirmado")

    def test_post_cancels_and_displays_whatsapp_link(self):
        response = self.client.post(
            self.url,
            {"motivo_opcao": "Conflito de horário", "motivo_texto": ""},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Avisar cliente no WhatsApp")
        self.assertContains(response, "wa.me/5588988888888")
        self.agendamento.refresh_from_db()
        self.assertEqual(self.agendamento.status, "cancelado")


class CadastrosViewTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="admin-teste", password="senha-teste")
        self.client.force_login(user)

    def test_page_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse("cadastros"))

        self.assertRedirects(response, f"{reverse('login')}?next={reverse('cadastros')}")

    def test_page_shows_forms_and_existing_records(self):
        Barbeiro.objects.create(nome="Carlos", whatsapp="5588999999999")
        Servico.objects.create(nome="Corte", preco="35.00", duracao_minutos=30)

        response = self.client.get(reverse("cadastros"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "agenda/cadastros.html")
        self.assertContains(response, "Carlos")
        self.assertContains(response, "Corte")

    def test_post_creates_barber_and_service(self):
        barbeiro_response = self.client.post(
            reverse("cadastros"),
            {
                "tipo": "barbeiro",
                "barbeiro-nome": "Rafael",
                "barbeiro-especialidade": "Barba",
                "barbeiro-whatsapp": "5588999999998",
                "barbeiro-ativo": "on",
            },
        )
        servico_response = self.client.post(
            reverse("cadastros"),
            {
                "tipo": "servico",
                "servico-nome": "Barba",
                "servico-preco": "25.00",
                "servico-duracao_minutos": "30",
                "servico-ativo": "on",
            },
        )

        self.assertRedirects(barbeiro_response, reverse("cadastros"))
        self.assertRedirects(servico_response, reverse("cadastros"))
        self.assertTrue(Barbeiro.objects.filter(nome="Rafael", ativo=True).exists())
        self.assertTrue(Servico.objects.filter(nome="Barba", preco="25.00", ativo=True).exists())

    def test_invalid_service_keeps_form_errors(self):
        response = self.client.post(
            reverse("cadastros"),
            {
                "tipo": "servico",
                "servico-nome": "Serviço sem preço",
                "servico-preco": "-2.00",
                "servico-duracao_minutos": "30",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["servico_form"].errors)
        self.assertFalse(Servico.objects.filter(nome="Serviço sem preço").exists())

    def test_can_toggle_status_and_delete_unlinked_records(self):
        barbeiro = Barbeiro.objects.create(nome="Carlos", whatsapp="5588999999999")
        servico = Servico.objects.create(nome="Corte", preco="35.00", duracao_minutos=30)

        for tipo, objeto in (("barbeiro", barbeiro), ("servico", servico)):
            self.client.post(
                reverse("acao_cadastro", args=[tipo, objeto.id, "alternar-status"])
            )
            objeto.refresh_from_db()
            self.assertFalse(objeto.ativo)

            self.client.post(
                reverse("acao_cadastro", args=[tipo, objeto.id, "alternar-status"])
            )
            objeto.refresh_from_db()
            self.assertTrue(objeto.ativo)

            self.client.post(
                reverse("acao_cadastro", args=[tipo, objeto.id, "excluir"])
            )
            self.assertFalse(type(objeto).objects.filter(id=objeto.id).exists())

    def test_cannot_delete_records_with_appointments(self):
        barbeiro = Barbeiro.objects.create(nome="Carlos", whatsapp="5588999999999")
        servico = Servico.objects.create(nome="Corte", preco="35.00", duracao_minutos=30)
        Agendamento.objects.create(
            barbeiro=barbeiro,
            servico=servico,
            cliente_nome="João",
            cliente_whatsapp="5588988888888",
            data=date(2026, 12, 20),
            horario_inicio=time(10, 0),
        )

        for tipo, objeto in (("barbeiro", barbeiro), ("servico", servico)):
            response = self.client.post(
                reverse("acao_cadastro", args=[tipo, objeto.id, "excluir"]),
                follow=True,
            )
            self.assertContains(response, "há agendamentos vinculados")
            self.assertTrue(type(objeto).objects.filter(id=objeto.id).exists())
