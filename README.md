# Ibarber — Sistema de Agendamento

Este projeto foi desenvolvido em **Django** e permite que clientes agendem horários e que barbeiros gerenciem os atendimentos por meio de um painel protegido por login.

O projeto utiliza:

- Django 6.1;
- Banco de dados SQLite;
- Templates HTML;
- Sistema de autenticação do Django;
- Integração com links do WhatsApp.

## Estrutura da pasta do projeto

```text
barbearia_django/
|-- agenda/
|   |-- migrations/
|   |-- templates/
|   |   `-- agenda/
|   |-- admin.py
|   |-- models.py
|   |-- tests.py
|   |-- urls.py
|   `-- views.py
|-- core/
|   |-- settings.py
|   |-- urls.py
|   `-- wsgi.py
|-- db.sqlite3
|-- manage.py
`-- README.md
```

## 1. Instalar o Python

Instale uma versão do Python compatível com Django 6.1. Para confirmar a instalação, abra o PowerShell ou o Prompt de Comando e execute:

```powershell
python --version
```

## 2. Criar a pasta do projeto

Crie ou acesse a pasta principal do projeto:

```powershell
cd C:\Users\Albuquerque\Desktop
mkdir barbearia_django
cd barbearia_django
```

Caso a pasta já exista, basta entrar nela:

```powershell
cd C:\Users\Albuquerque\Desktop\barbearia_django
```

## 3. Criar o ambiente virtual

O ambiente virtual mantém as bibliotecas do projeto separadas dos demais projetos Python.

```powershell
python -m venv venv
```

Ative o ambiente virtual no Windows:

**PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

**Prompt de Comando**

```bat
venv\Scripts\activate.bat
```

Após a ativação, o nome `(venv)` aparecerá no início da linha de comando.

Para desativar o ambiente virtual:

```powershell
deactivate
```

## 4. Instalar o Django

Com o ambiente virtual ativado, instale o Django:

```powershell
python -m pip install --upgrade pip
python -m pip install django
```

Confirme a instalação:

```powershell
python -m django --version
```

Para uma instalação mais organizada, o ambiente virtual pode ser utilizado junto com um arquivo `requirements.txt`, mas este projeto já possui o código e o banco configurados.

## 5. Preparar o banco de dados

Na pasta que contém o arquivo `manage.py`, crie ou atualize as tabelas do banco:

```powershell
python manage.py makemigrations
python manage.py migrate
```

O banco de dados usado é o SQLite e fica armazenado em `db.sqlite3`.

## 6. Criar um usuário administrativo

Para acessar o painel administrativo do Django e cadastrar barbeiros e serviços, crie um superusuário:

```powershell
python manage.py createsuperuser
```

Informe usuário, e-mail e senha quando solicitado.

## 7. Executar o servidor

Inicie o servidor de desenvolvimento:

```powershell
python manage.py runserver
```

No navegador, acesse:

- Sistema de agendamento: http://127.0.0.1:8000/
- Painel administrativo Django: http://127.0.0.1:8000/admin/
- Login do painel da barbearia: http://127.0.0.1:8000/login/
- Painel da barbearia: http://127.0.0.1:8000/painel/
- Cadastro de barbeiros e serviços: http://127.0.0.1:8000/painel/cadastros/

Para encerrar o servidor, pressione `Ctrl+C` no terminal.

## Funcionamento do sistema

### Cadastro de barbeiros e serviços

Após entrar no sistema, acesse **Cadastros** pelo painel ou abra `/painel/cadastros/`. A página permite cadastrar barbeiros com:

- Nome do barbeiro;
- Especialidade;
- Número de WhatsApp;
- Situação ativa ou inativa.

Na mesma página, cadastre serviços com:

- Nome;
- Preço;
- Duração em minutos;
- Situação ativa ou inativa.

Somente barbeiros e serviços ativos aparecem para o cliente. O acesso à página de cadastros exige login. O Django Admin em `/admin/` continua disponível para a administração completa dos registros.

### Agendamento pelo cliente

Na página inicial, o cliente escolhe:

- Barbeiro;
- Serviço;
- Data;
- Horário disponível;
- Nome;
- WhatsApp.

O sistema consulta os horários disponíveis por meio da API `/api/horarios/`.

### Regras dos horários

O cálculo dos horários considera:

- Horário de funcionamento das 08:00 às 19:00;
- Intervalo de almoço das 12:00 às 13:00;
- Intervalo padrão de 30 minutos entre os horários;
- Duração real de cada serviço;
- Datas anteriores;
- Horários que já passaram no mesmo dia;
- Serviços agendados em conflito;
- Agendamentos cancelados não bloqueiam horários;
- Domingos são bloqueados.

Ao salvar um agendamento, o sistema calcula automaticamente o horário de término com base na duração do serviço.

### Confirmação

Após o agendamento ser confirmado, o sistema mostra uma página de sucesso com os dados da reserva.

Essa página também gera um link do WhatsApp contendo uma mensagem automática para o barbeiro escolhido.

### Painel do barbeiro

As páginas do painel exigem login.

No painel `/painel/`, o barbeiro pode:

- Filtrar os agendamentos por data;
- Filtrar os agendamentos por barbeiro;
- Visualizar o total de clientes ativos;
- Visualizar o faturamento previsto;
- Abrir o WhatsApp do cliente;
- Confirmar, concluir ou cancelar agendamentos.

Os dados considerados ativos no painel são os agendamentos que não estão cancelados.

### Cancelamento

Na opção de cancelamento, o sistema permite informar:

- Motivo como conflito de horário;
- Outro motivo personalizado;
- Observação adicional.

Ao concluir o cancelamento, o agendamento fica com o status `cancelado` e o sistema gera uma mensagem pronta para envio ao cliente pelo WhatsApp.

### Status dos agendamentos

Cada agendamento pode possuir um destes status:

- `confirmado`: agendamento ativo;
- `concluido`: atendimento já realizado;
- `cancelado`: horário liberado e atendimento cancelado.

## Executar os testes

Para verificar se os testes estão funcionando:

```powershell
python manage.py test
```

## Resumo dos comandos

```powershell
cd C:\Users\Albuquerque\Desktop\barbearia_django
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install django
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
