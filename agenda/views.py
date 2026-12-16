
import re
from datetime import datetime, time, date, timedelta
from decimal import Decimal
from urllib.parse import quote

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models.deletion import ProtectedError
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone

from .forms import CadastroBarbeiroForm, CadastroServicoForm
from .models import Agendamento, Barbeiro, Servico


HORA_ABERTURA = time(8, 0)
HORA_FECHAMENTO = time(19, 0)
ALMOCO_INICIO = time(12, 0)
ALMOCO_FIM = time(13, 0)
PASSO_MINUTOS = 30
WHATSAPP_BARBEARIA_PADRAO = "5588999999999"


def limpar_telefone(telefone):
    digitos = re.sub(r"\D", "", telefone or "")
    if not digitos:
        return WHATSAPP_BARBEARIA_PADRAO
    if len(digitos) in (10, 11) and not digitos.startswith("55"):
        return f"55{digitos}"
    return digitos


def _para_minutos(t):
    return t.hour * 60 + t.minute


def _para_time(minutos):
    h, m = divmod(minutos, 60)
    return time(h, m)


def calcular_horarios_disponiveis(barbeiro, servico, data_alvo):
    if not barbeiro or not servico or not data_alvo:
        return []

    # Bloqueia domingos (0 = segunda ... 6 = domingo no Python weekday)
    if data_alvo.weekday() == 6:
        return []

    hoje = timezone.localdate()
    if data_alvo < hoje:
        return []

    duracao = servico.duracao_minutos
    inicio_min = _para_minutos(HORA_ABERTURA)
    fim_min = _para_minutos(HORA_FECHAMENTO)
    almoco_ini_min = _para_minutos(ALMOCO_INICIO)
    almoco_fim_min = _para_minutos(ALMOCO_FIM)

    agendamentos_dia = Agendamento.objects.filter(
        barbeiro=barbeiro,
        data=data_alvo,
    ).exclude(status="cancelado")

    ocupados = [
        (_para_minutos(ag.horario_inicio), _para_minutos(ag.horario_fim))
        for ag in agendamentos_dia
    ]

    agora_local = timezone.localtime()
    min_atual_hoje = _para_minutos(agora_local.time()) if data_alvo == hoje else -1

    horarios_livres = []
    atual = inicio_min

    while atual + duracao <= fim_min:
        slot_ini = atual
        slot_fim = atual + duracao

        # Ignora horários já passados quando for hoje
        if data_alvo == hoje and slot_ini <= min_atual_hoje:
            atual += PASSO_MINUTOS
            continue

        # Evita sobreposição com intervalo de almoço
        cruza_almoco = (slot_ini < almoco_fim_min) and (slot_fim > almoco_ini_min)

        # Evita sobreposição com agendamentos existentes
        cruza_agendamento = any(
            (slot_ini < oc_fim) and (slot_fim > oc_ini)
            for oc_ini, oc_fim in ocupados
        )

        if not cruza_almoco and not cruza_agendamento:
            horarios_livres.append(_para_time(slot_ini).strftime("%H:%M"))

        atual += PASSO_MINUTOS

    return horarios_livres


def api_horarios_disponiveis(request):
    barbeiro_id = request.GET.get("barbeiro_id")
    servico_id = request.GET.get("servico_id")
    data_str = request.GET.get("data")

    if not barbeiro_id or not servico_id or not data_str:
        return JsonResponse({"horarios": []})

    try:
        data_alvo = date.fromisoformat(data_str)
    except ValueError:
        return JsonResponse({"horarios": []})

    barbeiro = Barbeiro.objects.filter(id=barbeiro_id, ativo=True).first()
    servico = Servico.objects.filter(id=servico_id, ativo=True).first()

    if not barbeiro or not servico:
        return JsonResponse({"horarios": []})

    horarios = calcular_horarios_disponiveis(barbeiro, servico, data_alvo)
    return JsonResponse({"horarios": horarios})


def agendar_view(request):
    barbeiros = Barbeiro.objects.filter(ativo=True).order_by("nome")
    servicos = Servico.objects.filter(ativo=True).order_by("nome")
    hoje = timezone.localdate()
    expediente_encerrado = timezone.localtime().time() >= HORA_FECHAMENTO
    hoje_str = hoje.isoformat()
    erro = None

    if request.method == "POST":
        barbeiro_id = request.POST.get("barbeiro")
        servico_id = request.POST.get("servico")
        data_str = request.POST.get("data")
        horario_str = request.POST.get("horario")
        cliente_nome = (request.POST.get("cliente_nome") or "").strip()
        cliente_whatsapp = (request.POST.get("cliente_whatsapp") or "").strip()

        barbeiro = Barbeiro.objects.filter(id=barbeiro_id, ativo=True).first()
        servico = Servico.objects.filter(id=servico_id, ativo=True).first()

        try:
            data_obj = date.fromisoformat(data_str)
            horario_obj = datetime.strptime(horario_str, "%H:%M").time()
        except (ValueError, TypeError):
            data_obj = None
            horario_obj = None

        if not all([barbeiro, servico, data_obj, horario_obj, cliente_nome, cliente_whatsapp]):
            erro = "Preencha todos os campos obrigatórios e escolha um horário disponível."
        else:
            livres = calcular_horarios_disponiveis(barbeiro, servico, data_obj)
            if horario_obj.strftime("%H:%M") not in livres:
                erro = "Esse horário não está mais disponível. Selecione outro horário livre."
            else:
                inicio_min = _para_minutos(horario_obj)
                fim_obj = _para_time(inicio_min + servico.duracao_minutos)

                agendamento = Agendamento.objects.create(
                    barbeiro=barbeiro,
                    servico=servico,
                    data=data_obj,
                    horario_inicio=horario_obj,
                    horario_fim=fim_obj,
                    cliente_nome=cliente_nome,
                    cliente_whatsapp=cliente_whatsapp,
                    status="confirmado",
                )

                return redirect("sucesso", agendamento_id=agendamento.id)

    return render(
        request,
        "agenda/agendar.html",
        {
            "barbeiros": barbeiros,
            "servicos": servicos,
            "hoje_str": hoje_str,
            "expediente_encerrado": expediente_encerrado,
            "erro": erro,
        },
    )


def sucesso_view(request, agendamento_id):
    agendamento = get_object_or_404(
        Agendamento.objects.select_related("barbeiro", "servico"),
        id=agendamento_id,
    )
    tel_destino = limpar_telefone(
        agendamento.barbeiro.whatsapp or WHATSAPP_BARBEARIA_PADRAO
    )
    msg_barbeiro = (
        f"Olá, *{agendamento.barbeiro.nome}*! Acabei de agendar um horário pelo sistema:\n"
        f"• *Serviço:* {agendamento.servico.nome}\n"
        f"• *Data:* {agendamento.data.strftime('%d/%m/%Y')}\n"
        f"• *Horário:* {agendamento.horario_inicio.strftime('%H:%M')}\n"
        f"• *Cliente:* {agendamento.cliente_nome} ({agendamento.cliente_whatsapp})"
    )
    link_whatsapp_barbeiro = (
        f"https://wa.me/{tel_destino}?text={quote(msg_barbeiro, encoding='utf-8')}"
    )
    return render(
        request,
        "agenda/sucesso.html",
        {
            "agendamento": agendamento,
            "link_whatsapp_barbeiro": link_whatsapp_barbeiro,
        },
    )


@login_required
def painel_view(request):
    hoje = timezone.localdate()
    amanha = hoje + timedelta(days=1)

    data_param = request.GET.get("data") or hoje.isoformat()
    barbeiro_param = request.GET.get("barbeiro") or ""

    try:
        data_filtro = date.fromisoformat(data_param)
    except ValueError:
        data_filtro = hoje

    barbeiros = Barbeiro.objects.filter(ativo=True).order_by("nome")
    qs = Agendamento.objects.select_related("barbeiro", "servico").filter(data=data_filtro)

    if barbeiro_param:
        qs = qs.filter(barbeiro_id=barbeiro_param)

    agendamentos = list(qs.order_by("horario_inicio"))

    for ag in agendamentos:
        tel_cliente = limpar_telefone(ag.cliente_whatsapp)
        msg_cliente = (
            f"Olá, *{ag.cliente_nome}*! Aqui é da barbearia (com *{ag.barbeiro.nome}*). "
            f"Confirmando seu agendamento de *{ag.servico.nome}* para o dia "
            f"*{ag.data.strftime('%d/%m/%Y')}* às *{ag.horario_inicio.strftime('%H:%M')}*."
        )
        ag.link_whatsapp_cliente = f"https://wa.me/{tel_cliente}?text={quote(msg_cliente, encoding='utf-8')}"

    ativos = [ag for ag in agendamentos if ag.status != "cancelado"]
    total_clientes = len(ativos)
    faturamento_previsto = sum((ag.servico.preco for ag in ativos), Decimal("0.00"))

    return render(
        request,
        "agenda/painel.html",
        {
            "agendamentos": agendamentos,
            "barbeiros": barbeiros,
            "data_filtro": data_filtro.isoformat(),
            "data_exibicao": data_filtro.strftime("%d/%m/%Y"),
            "barbeiro_filtro": barbeiro_param,
            "hoje_str": hoje.isoformat(),
            "amanha_str": amanha.isoformat(),
            "total_clientes": total_clientes,
            "faturamento_previsto": faturamento_previsto,
        },
    )


@login_required
def cadastros_view(request):
    barbeiro_form = CadastroBarbeiroForm(prefix="barbeiro")
    servico_form = CadastroServicoForm(prefix="servico")

    if request.method == "POST":
        tipo = request.POST.get("tipo")
        if tipo == "barbeiro":
            barbeiro_form = CadastroBarbeiroForm(request.POST, prefix="barbeiro")
            if barbeiro_form.is_valid():
                barbeiro_form.save()
                messages.success(request, "Barbeiro cadastrado com sucesso.")
                return redirect("cadastros")
        elif tipo == "servico":
            servico_form = CadastroServicoForm(request.POST, prefix="servico")
            if servico_form.is_valid():
                servico_form.save()
                messages.success(request, "Serviço cadastrado com sucesso.")
                return redirect("cadastros")

    return render(
        request,
        "agenda/cadastros.html",
        {
            "barbeiro_form": barbeiro_form,
            "servico_form": servico_form,
            "barbeiros": Barbeiro.objects.order_by("nome"),
            "servicos": Servico.objects.order_by("nome"),
        },
    )


@login_required
@require_POST
def acao_cadastro_view(request, tipo, objeto_id, acao):
    modelos = {"barbeiro": Barbeiro, "servico": Servico}
    modelo = modelos.get(tipo)
    if modelo is None or acao not in ("alternar-status", "excluir"):
        raise Http404

    objeto = get_object_or_404(modelo, id=objeto_id)

    if acao == "alternar-status":
        objeto.ativo = not objeto.ativo
        objeto.save(update_fields=["ativo"])
        status = "ativado" if objeto.ativo else "desativado"
        messages.success(request, f"{tipo.capitalize()} {status} com sucesso.")
    else:
        possui_agendamentos = (
            objeto.agendamentos.exists()
            if tipo == "barbeiro"
            else Agendamento.objects.filter(servico=objeto).exists()
        )
        if possui_agendamentos:
            messages.error(
                request,
                f"Não é possível excluir este {tipo}: há agendamentos vinculados. "
                "Desative-o para impedir novos agendamentos.",
            )
        else:
            try:
                objeto.delete()
            except ProtectedError:
                messages.error(
                    request,
                    f"Não é possível excluir este {tipo}: há agendamentos vinculados. "
                    "Desative-o para impedir novos agendamentos.",
                )
            else:
                messages.success(request, f"{tipo.capitalize()} excluído com sucesso.")

    return redirect("cadastros")


@login_required
def alterar_status_view(request, agendamento_id, novo_status):
    agendamento = get_object_or_404(Agendamento, id=agendamento_id)
    if novo_status in ("confirmado", "concluido", "cancelado"):
        agendamento.status = novo_status
        agendamento.save()
    return redirect(f"/painel/?data={agendamento.data.isoformat()}")


@login_required
def cancelar_agendamento_view(request, agendamento_id):
    agendamento = get_object_or_404(Agendamento, id=agendamento_id)
    link_whatsapp_cancelamento = None
    motivo_informado = ""

    if request.method == "POST":
        motivo_escolhido = (request.POST.get("motivo_opcao") or "").strip()
        motivo_extra = (request.POST.get("motivo_texto") or "").strip()

        if motivo_escolhido == "Outro":
            motivo_informado = motivo_extra or "um imprevisto na agenda"
        else:
            motivo_informado = motivo_escolhido or motivo_extra or "um imprevisto na agenda"

        agendamento.status = "cancelado"
        agendamento.save()

        data_br = agendamento.data.strftime("%d/%m/%Y")
        hora_br = agendamento.horario_inicio.strftime("%H:%M")

        msg_cancelamento = (
            f"Olá *{agendamento.cliente_nome}*, aqui é da barbearia (falo com *{agendamento.barbeiro.nome}*). "
            f"Infelizmente precisamos *cancelar* o seu agendamento de *{agendamento.servico.nome}* "
            f"marcado para o dia *{data_br}* às *{hora_br}*.\n\n"
            f"• *Motivo:* {motivo_informado}.\n\n"
            f"Pedimos desculpas pelo transtorno! Se quiser escolher outro horário, é só nos avisar por aqui."
        )

        tel_cliente = limpar_telefone(agendamento.cliente_whatsapp)
        link_whatsapp_cancelamento = f"https://wa.me/{tel_cliente}?text={quote(msg_cancelamento, encoding='utf-8')}"

    return render(
        request,
        "agenda/cancelar.html",
        {
            "agendamento": agendamento,
            "link_whatsapp_cancelamento": link_whatsapp_cancelamento,
            "motivo_informado": motivo_informado,
        },
    )


@login_required
def lembrete_retorno_view(request, agendamento_id):
    agendamento = get_object_or_404(Agendamento, id=agendamento_id)
    link_whatsapp_lembrete = None
    dias_retorno = 15
    data_sugerida_str = ""

    if request.method == "POST":
        opcao_dias = (request.POST.get("dias_opcao") or "15").strip()
        dias_custom = (request.POST.get("dias_personalizado") or "").strip()

        raw_dias = dias_custom if opcao_dias == "outro" else opcao_dias
        try:
            dias_retorno = max(1, min(180, int(raw_dias)))
        except (ValueError, TypeError):
            dias_retorno = 15

        data_sugerida = agendamento.data + timedelta(days=dias_retorno)
        data_sugerida_str = data_sugerida.strftime("%d/%m/%Y")

        msg_lembrete = (
            f"Fala *{agendamento.cliente_nome}*, tudo bem? Aqui é da barbearia (com *{agendamento.barbeiro.nome}*). "
            f"Passando para lembrar que já se completam *{dias_retorno} dias* do seu último *{agendamento.servico.nome}* "
            f"(em {agendamento.data.strftime('%d/%m/%Y')}).\n\n"
            f"• Que tal renovar o visual por volta de *{data_sugerida_str}*? "
            f"Se quiser garantir seu horário, é só chamar por aqui!"
        )

        tel_cliente = limpar_telefone(agendamento.cliente_whatsapp)
        link_whatsapp_lembrete = f"https://wa.me/{tel_cliente}?text={quote(msg_lembrete, encoding='utf-8')}"

    return render(
        request,
        "agenda/lembrete.html",
        {
            "agendamento": agendamento,
            "dias_retorno": dias_retorno,
            "data_sugerida_str": data_sugerida_str,
            "link_whatsapp_lembrete": link_whatsapp_lembrete,
        },
    )