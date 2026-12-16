from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    # Páginas do Cliente
    path("", views.agendar_view, name="agendar"),
    path("api/horarios/", views.api_horarios_disponiveis, name="api_horarios"),
    path("sucesso/<int:agendamento_id>/", views.sucesso_view, name="sucesso"),

    # Painel Administrativo do Barbeiro
    path("painel/", views.painel_view, name="painel"),
    path("painel/cadastros/", views.cadastros_view, name="cadastros"),
    path(
        "painel/cadastros/<str:tipo>/<int:objeto_id>/<str:acao>/",
        views.acao_cadastro_view,
        name="acao_cadastro",
    ),
    path("painel/status/<int:agendamento_id>/<str:novo_status>/", views.alterar_status_view, name="alterar_status"),

    # Login e Logout do Barbeiro
    path("login/", auth_views.LoginView.as_view(template_name="agenda/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    
    path(
        "painel/cancelar/<int:agendamento_id>/",
        views.cancelar_agendamento_view,
        name="cancelar_agendamento",
    ),
]