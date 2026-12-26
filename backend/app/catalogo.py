"""Listas de opções da aplicação (equivalentes aos "Option sets" do Bubble)."""

PRIORIDADES = ["Crítico", "Alto", "Médio", "Baixo"]
STATUS = ["Pendente", "Resolvido"]
ORIGENS = ["Interno", "Externo"]
DETECTADO_POR = ["Cliente", "NOC", "Suporte N1", "Suporte N2", "Infraestrutura", "Desenvolvedor"]
TIMES = ["Produto", "Desenvolvedor", "Infraestrutura", "Detran", "Fornecedor", "Suporte", "Cliente"]

DIVISOES = {
    "Soluções de Trânsito": [
        "Aula Prática", "Aula Teórica", "Exame Prático", "Exame Teórico", "Clínicas", "Renach Digital",
    ],
    "Biometria e Identidade": [
        "Civil/Criminal", "Onboarding Digital", "Onboarding Presencial", "Certificação/Verificação",
    ],
    "Suporte ao Cliente": ["Central de Atendimento"],
}
PRODUTOS = [p for produtos in DIVISOES.values() for p in produtos]

ETAPAS = [
    "Cadastro", "Execução", "Encerramento", "Agendamento", "Sincronização", "Pagamento", "Importação",
    "Envio", "Auditoria", "Retificação", "Captura Biométrica", "Matrícula", "Inicialização", "Validação",
    "Notificação", "Backoffice", "Atendimento", "Atualização", "Conferência", "Consulta", "Entrega",
]

ESTADOS = [
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA",
    "PB", "PE", "PI", "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
]

CAUSAS = [
    "API - Travamento ou sobrecarga",
    "API - OUTROS",
    "Atualização indevida",
    "Ausência de certificado ou certificado expirado",
    "Ausência de permissões ou acessos",
    "Campo com formato divergente",
    "Database - Demora na resposta",
    "Database - Erro no fluxo de dados",
    "Database - Travamento ou sobrecarga",
    "Database - OUTROS",
    "Detran - Indisponibilidade ou inconsistência",
    "Enfileiramento de JOB",
    "Front/BackEnd - Ausência de campo requerido",
    "Front/BackEnd - Erro no fluxo de implementação",
    "Front/BackEnd - OUTROS",
    "Indisponibilidade de VPN",
    "Indisponibilidade ou inconsistência no fornecedor",
    "Problema na rede local",
    "Não identificada pelo time de atuação",
    "Outro (Especifique)",
]
CAUSA_OUTRO = "Outro (Especifique)"

CONCLUSOES = {
    "incidente": ["Causa raiz", "Solução de contorno", "Restabelecimento", "Inviabilizado"],
    "problema": ["Em monitoramento", "Concluído"],
}

PERFIS = ["Padrão", "Analista", "Administrador"]


def como_dict() -> dict:
    return {
        "prioridades": PRIORIDADES,
        "status": STATUS,
        "origens": ORIGENS,
        "detectado_por": DETECTADO_POR,
        "times": TIMES,
        "divisoes": DIVISOES,
        "etapas": ETAPAS,
        "estados": ESTADOS,
        "causas": CAUSAS,
        "causa_outro": CAUSA_OUTRO,
        "conclusoes": CONCLUSOES,
        "perfis": PERFIS,
    }
