export type Tipo = "incidente" | "problema";
export type Usuario = { id: number; email: string; nome: string; perfil: string };

export type Catalogo = {
  prioridades: string[];
  status: string[];
  origens: string[];
  detectado_por: string[];
  times: string[];
  divisoes: Record<string, string[]>;
  etapas: string[];
  estados: string[];
  causas: string[];
  causa_outro: string;
  conclusoes: Record<Tipo, string[]>;
  perfis: string[];
  pessoas: { id: number; nome: string }[];
};

export type Resumo = {
  id: number;
  tipo: Tipo;
  codigo: string;
  titulo: string;
  status: string;
  prioridade: string;
  divisao: string;
  produtos: string[];
  time_atuacao: string;
  crise: boolean;
  criado_em: string;
  inicio: string;
  fim: string | null;
  duracao_horas: number | null;
  problema: { id: number; codigo: string } | null;
};

export type BlocoRelato = { texto: string; imagem_id: string | null };

export type Registro = Resumo & {
  origem: string;
  detectado_por: string;
  estados: string[];
  etapas: string[];
  thread: string;
  card_id: string;
  acoes_imediatas: string;
  aberto_por: string;
  encerrado_por: string | null;
  causa: string | null;
  causa_detalhe: string;
  conclusao: string | null;
  solucao_final: string;
  ultima_notificacao: string | null;
  relatos: BlocoRelato[];
  comentarios: { id: number; texto: string; autor: string; criado_em: string }[];
  azure: { status: string | null; id: number | null; url: string | null; erro: string | null };
  pode: { editar: boolean; fechar: boolean; excluir: boolean; notificar: boolean };
};

export async function api<T = void>(caminho: string, metodo = "GET", corpo?: unknown): Promise<T> {
  const arquivo = corpo instanceof FormData;
  let resposta: Response;
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      headers: corpo && !arquivo ? { "Content-Type": "application/json" } : undefined,
      body: arquivo ? corpo : corpo ? JSON.stringify(corpo) : undefined,
    });
  } catch {
    throw new Error("Sem conexão com o servidor. Tente novamente.");
  }
  if (resposta.status === 401 && !caminho.startsWith("/acesso")) {
    window.location.href = "/login";
    return new Promise<T>(() => {}); // a página está saindo
  }
  if (!resposta.ok) {
    const dados = await resposta.json().catch(() => null);
    throw new Error(dados?.detail ?? "O servidor não respondeu como esperado. Tente novamente.");
  }
  return resposta.status === 204 ? (undefined as T) : resposta.json();
}

export const mensagem = (erro: unknown) => (erro instanceof Error ? erro.message : "Algo deu errado.");

export function data(iso: string | null, comHora = true) {
  if (!iso) return "-";
  return new Date(iso).toLocaleString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    ...(comHora && { hour: "2-digit", minute: "2-digit" }),
  }).replace(",", "");
}

/** Converte para o formato do campo datetime-local, no fuso do navegador. */
export function paraCampo(d: Date) {
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export function duracao(horas: number | null) {
  if (horas === null) return "-";
  const minutos = Math.round(horas * 60);
  const d = Math.floor(minutos / 1440);
  const h = Math.floor((minutos % 1440) / 60);
  const m = minutos % 60;
  return [d && `${d} d`, h && `${h} h`, m && `${m} min`].filter(Boolean).join(" ") || "0 min";
}

export const numero = (n: number, casas = 0) =>
  n.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
