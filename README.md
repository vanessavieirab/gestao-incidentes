# Gestão de Incidentes e Problemas

Aplicação para registrar, acompanhar e encerrar incidentes e problemas, com painel de indicadores, exportação de dados e criação automática de Bugs no Azure DevOps.

- **API:** Python, FastAPI e SQLAlchemy (SQLite no desenvolvimento, PostgreSQL recomendado em produção)
- **Interface:** Next.js, React e TypeScript

## Funcionalidades

- Registro de incidentes e problemas, com relato em blocos de texto e imagem
- Fechamento com causa, conclusão e solução, e cálculo da duração
- Relatório Post-Mortem para imprimir ou salvar em PDF
- Filtros combináveis e exportação em CSV (abre no Excel)
- Indicadores: quantidade, crises, tempo médio de resolução, aging e evolução mensal
- Relatório de pendências com envio de notificação por e-mail
- Login com conta Google e três perfis de acesso
- Criação de Work Item do tipo Bug no Azure DevOps, com regras por equipe

## Como rodar no Windows

Requisitos: Python 3.13 e Node.js 24. Prefira uma pasta de caminho curto, como `C:\projetos`: caminhos muito longos impedem o Windows de carregar parte das bibliotecas.

**API**, em um terminal:

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Abra o `.env`, cole o valor gerado em `SEGREDO_SESSAO` e, para experimentar sem configurar o Google, use `LOGIN_DEMO=true`. Depois:

```powershell
.\.venv\Scripts\python.exe popular.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

O `popular.py` é opcional e cria dados fictícios. A documentação da API fica em http://localhost:8000/docs.

**Interface**, em outro terminal:

```powershell
cd frontend
npm install
npm run dev
```

Acesse http://localhost:3000.

**Testes da API:**

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

## Configuração

Todas as opções ficam em `backend/.env`; veja `backend/.env.example`.

### Login com Google

1. No Google Cloud Console, crie um ID do cliente OAuth do tipo **Aplicativo da Web**.
2. Em **Origens JavaScript autorizadas**, inclua `http://localhost`, `http://localhost:3000` e o endereço de produção.
3. Preencha `GOOGLE_CLIENT_ID`, `DOMINIOS_PERMITIDOS` (ex.: `empresa.com.br`) e `ADMIN_EMAILS`.

Sem `DOMINIOS_PERMITIDOS`, o ambiente de desenvolvimento aceita qualquer conta Google. Quem está em `ADMIN_EMAILS` recebe o perfil Administrador a cada login.

### Azure DevOps

1. Crie um token de acesso pessoal (PAT) com a permissão **Work Items (Read & write)**.
2. Preencha `AZURE_ORG` e `AZURE_PAT`.
3. Na aplicação, em **Equipes**, ative a integração de cada time e informe o projeto, a Area Path e o tipo de registro.

O Bug é criado logo após a abertura do registro. Se houver falha, o registro é mantido, e o motivo aparece na tela com a opção de tentar novamente. Processos que exigem outros campos obrigatórios no Bug precisam de ajuste em `backend/app/azure.py`.

### E-mail

Preencha as variáveis `SMTP_*` e cadastre os destinatários de cada time em **Equipes**.

## Perfis de acesso

| Ação | Padrão | Analista | Administrador |
|---|:-:|:-:|:-:|
| Consultar, exportar, abrir e comentar | ✓ | ✓ | ✓ |
| Editar | só os próprios pendentes | ✓ | ✓ |
| Fechar, notificar e reenviar ao Azure | | ✓ | ✓ |
| Excluir | | | ✓ |
| Gerenciar usuários e equipes | | | ✓ |

## Produção

- Use `AMBIENTE=producao`, HTTPS e PostgreSQL. Nesse modo o login de demonstração é recusado e o cookie só trafega por HTTPS.
- Defina `BACKEND_URL` antes do `npm run build`: o endereço da API é gravado no build.
- As tabelas são criadas na primeira execução. Para alterar o modelo depois, adote uma ferramenta de migração, como o Alembic.

## Estrutura

```
backend/app/catalogo.py   listas de opções (produtos, times, causas...)
backend/app/rotas/        endpoints
backend/app/azure.py      integração com o Azure DevOps
backend/tests/            testes
frontend/app/             páginas
frontend/componentes/     lista, formulário, detalhe e configurações
```
