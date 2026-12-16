from django import forms

from .models import Barbeiro, Servico


class CadastroBarbeiroForm(forms.ModelForm):
    class Meta:
        model = Barbeiro
        fields = ("nome", "especialidade", "whatsapp", "ativo")
        labels = {
            "nome": "Nome",
            "especialidade": "Especialidade",
            "whatsapp": "WhatsApp",
            "ativo": "Disponível para agendamentos",
        }
        widgets = {
            "nome": forms.TextInput(attrs={"class": "cadastro-input", "placeholder": "Ex.: Carlos Silva"}),
            "especialidade": forms.TextInput(attrs={"class": "cadastro-input", "placeholder": "Ex.: Corte e barba"}),
            "whatsapp": forms.TextInput(attrs={"class": "cadastro-input", "placeholder": "Ex.: 5588999999999"}),
            "ativo": forms.CheckboxInput(attrs={"class": "h-4 w-4 rounded border-slate-600 bg-slate-950 text-amber-500 focus:ring-amber-400"}),
        }


class CadastroServicoForm(forms.ModelForm):
    preco = forms.DecimalField(
        min_value=0,
        max_digits=8,
        decimal_places=2,
        widget=forms.NumberInput(
            attrs={
                "class": "cadastro-input",
                "placeholder": "35,00",
                "min": "0",
                "step": "0.01",
            }
        ),
    )

    class Meta:
        model = Servico
        fields = ("nome", "preco", "duracao_minutos", "ativo")
        labels = {
            "nome": "Nome do serviço",
            "preco": "Preço (R$)",
            "duracao_minutos": "Duração (minutos)",
            "ativo": "Disponível para agendamentos",
        }
        widgets = {
            "nome": forms.TextInput(attrs={"class": "cadastro-input", "placeholder": "Ex.: Corte de cabelo"}),
            "duracao_minutos": forms.NumberInput(attrs={"class": "cadastro-input", "min": "1", "step": "1"}),
            "ativo": forms.CheckboxInput(attrs={"class": "h-4 w-4 rounded border-slate-600 bg-slate-950 text-amber-500 focus:ring-amber-400"}),
        }
