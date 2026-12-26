"use client";

import { CirclePlus, Download, FilterX, Lock, LockOpen } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api, data, mensagem, type Resumo, type Tipo } from "@/lib/api";
import { Prioridade, Selecao, usePainel } from "./base";
import { Detalhe, Fechar } from "./Detalhe";
import { Formulario } from "./Formulario";

const VAZIO = {
  codigo: "", palavra: "", problema_id: "", de: "", ate: "", crise: "", prioridade: "", divisao: "", status: "",
  produto: "", time_atuacao: "", detectado_por: "", estado: "", origem: "", causa: "", etapa: "",
  aberto_por: "", encerrado_por: "",
};
type Pagina = { total: number; paginas: number; itens: Resumo[] };

export function Lista({ tipo }: { tipo: Tipo }) {
  const { catalogo: c, avisar } = usePainel();
  const router = useRouter();
  const caminho = usePathname();
  const aberto = Number(useSearchParams().get("id")) || null;
  const [filtros, setFiltros] = useState(VAZIO);
  const [pagina, setPagina] = useState(1);
  const [dados, setDados] = useState<Pagina | null>(null);
  const [erro, setErro] = useState("");
  const [versao, setVersao] = useState(0);
  const [criando, setCriando] = useState(false);
  const [fechando, setFechando] = useState<Resumo | null>(null);
  const [problemas, setProblemas] = useState<{ id: number; codigo: string; titulo: string }[]>([]);

  const consulta = new URLSearchParams(Object.entries(filtros).filter(([, v]) => v)).toString();
  const recarregar = useCallback(() => setVersao((v) => v + 1), []);
  const abrir = (id: number | null) => router.push(id ? `${caminho}?id=${id}` : caminho, { scroll: false });

  useEffect(() => {
    let atual = true;
    // Espera a pessoa parar de digitar antes de consultar.
    const espera = setTimeout(() => {
      api<Pagina>(`/registros/${tipo}?${consulta}&pagina=${pagina}`).then(
        (d) => {
          if (!atual) return;
          setErro("");
          setDados(d);
          if (pagina > d.paginas) setPagina(d.paginas);
        },
        (e) => atual && setErro(mensagem(e)),
      );
    }, 250);
    return () => {
      atual = false;
      clearTimeout(espera);
    };
  }, [tipo, consulta, pagina, versao]);

  useEffect(() => {
    if (tipo === "incidente") api<typeof problemas>("/problemas-opcoes").then(setProblemas, () => {});
  }, [tipo, versao]);

  const mudar = (parte: Partial<typeof VAZIO>) => {
    setFiltros((f) => ({ ...f, ...parte }));
    setPagina(1);
  };
  const filtro = (campo: keyof typeof VAZIO, vazio: string, opcoes: Parameters<typeof Selecao>[0]["opcoes"]) => (
    <Selecao aria-label={vazio} vazio={vazio} valor={filtros[campo]} opcoes={opcoes} aoMudar={(v) => mudar({ [campo]: v })} />
  );
  const pessoas = c.pessoas.map((p) => ({ valor: String(p.id), nome: p.nome }));
  const produtos = filtros.divisao ? c.divisoes[filtros.divisao] : Object.values(c.divisoes).flat();
  const incidente = tipo === "incidente";

  return (
    <>
      <div className="topo-pagina">
        <h1>Gestão de Problemas e Incidentes</h1>
        <button className="botao suave" onClick={() => setCriando(true)}><CirclePlus size={16} /> Novo {tipo}</button>
      </div>

      <section className="cartao">
        <div className="filtros">
          <input aria-label="Pesquisar por ID" placeholder="Pesquisar por ID" value={filtros.codigo}
            onChange={(e) => mudar({ codigo: e.target.value })} />
          <input aria-label="Pesquisar pela palavra-chave" placeholder="Pesquisar pela palavra-chave" className="largo"
            value={filtros.palavra} onChange={(e) => mudar({ palavra: e.target.value })} />
          {incidente && filtro("problema_id", "Filtrar por problema vinculado",
            problemas.map((p) => ({ valor: String(p.id), nome: `#${p.codigo} ${p.titulo}` })))}
          <label className="periodo">De <input type="date" value={filtros.de} onChange={(e) => mudar({ de: e.target.value })} /></label>
          <label className="periodo">Até <input type="date" value={filtros.ate} onChange={(e) => mudar({ ate: e.target.value })} /></label>
          {filtro("prioridade", "Filtrar pela prioridade", c.prioridades)}
          <Selecao aria-label="Filtrar pela divisão" vazio="Filtrar pela divisão" valor={filtros.divisao}
            opcoes={Object.keys(c.divisoes)} aoMudar={(divisao) => mudar({ divisao, produto: "" })} />
          {filtro("produto", "Filtrar pelo produto", produtos)}
          {filtro("status", "Filtrar pelo status", c.status)}
          {filtro("time_atuacao", "Filtrar pelo time", c.times)}
          {filtro("detectado_por", "Detectado por", c.detectado_por)}
          {filtro("estado", "UF", c.estados)}
          {filtro("origem", "Filtrar pela origem", c.origens)}
          {filtro("causa", "Filtrar pela causa", c.causas)}
          {filtro("etapa", "Filtrar pela etapa", c.etapas)}
          {filtro("aberto_por", "Aberto por", pessoas)}
          {filtro("encerrado_por", "Encerrado por", pessoas)}
          <label className="marcar">
            <input type="checkbox" checked={!!filtros.crise} onChange={(e) => mudar({ crise: e.target.checked ? "true" : "" })} />
            Só crises
          </label>
        </div>
        <div className="linha entre barra">
          <span aria-live="polite">{dados ? `${dados.total} ${tipo}(s)` : "Carregando…"}</span>
          <div className="linha">
            <button className="botao pequeno" onClick={() => mudar(VAZIO)} disabled={!consulta}><FilterX size={14} /> Limpar</button>
            <a className="botao pequeno" href={`/api/registros/${tipo}/exportar?${consulta}`} download>
              <Download size={14} /> Baixar
            </a>
          </div>
        </div>

        {erro && <p role="alert" className="erro">{erro}</p>}
        <div className="rolagem">
          <table className="lista">
            <thead>
              <tr>
                <th>Status</th><th>ID</th><th>Prioridade</th>{incidente && <th>ID problema</th>}
                <th>Título</th><th>Divisão</th><th>Produto(s)</th><th>Time de atuação</th>
                <th>Criação</th><th>Início</th><th>Fechamento</th><th>Ações</th>
              </tr>
            </thead>
            <tbody>
              {dados?.itens.map((r) => (
                <tr key={r.id} onClick={() => abrir(r.id)}>
                  <td>
                    <span className={`cadeado ${r.status === "Pendente" ? "" : "fechado"}`} title={r.status}>
                      {r.status === "Pendente" ? <LockOpen size={14} /> : <Lock size={14} />}
                      <span className="so-leitor">{r.status}</span>
                    </span>
                  </td>
                  <td>{r.codigo}</td>
                  <td><Prioridade nome={r.prioridade} /></td>
                  {incidente && <td>{r.problema?.codigo}</td>}
                  <td className="titulo">
                    <button className="link-titulo" onClick={(e) => { e.stopPropagation(); abrir(r.id); }}>{r.titulo}</button>
                    {r.crise && <span className="etiqueta">Crise</span>}
                  </td>
                  <td>{r.divisao}</td><td>{r.produtos.join(", ")}</td><td>{r.time_atuacao}</td>
                  <td className="data">{data(r.criado_em)}</td><td className="data">{data(r.inicio)}</td>
                  <td className="data">{data(r.fim)}</td>
                  <td onClick={(e) => e.stopPropagation()}>
                    <Acao r={r} aoFechar={() => setFechando(r)} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {dados?.total === 0 && <p className="vazio">Nenhum {tipo} encontrado com esses filtros.</p>}
        {dados && dados.paginas > 1 && (
          <nav className="paginas" aria-label="Páginas">
            <button className="botao pequeno" disabled={pagina <= 1} onClick={() => setPagina(pagina - 1)}>Anterior</button>
            <span>Página {pagina} de {dados.paginas}</span>
            <button className="botao pequeno" disabled={pagina >= dados.paginas} onClick={() => setPagina(pagina + 1)}>Próxima</button>
          </nav>
        )}
      </section>

      {criando && (
        <Formulario tipo={tipo} aoFechar={() => setCriando(false)} aoSalvar={(r) => {
          setCriando(false);
          avisar(`${incidente ? "Incidente" : "Problema"} #${r.codigo} criado.`);
          recarregar();
          abrir(r.id);
        }} />
      )}
      {fechando && (
        <Fechar id={fechando.id} tipo={tipo} codigo={fechando.codigo} aoFechar={() => setFechando(null)} aoSalvar={() => {
          setFechando(null);
          avisar(`${incidente ? "Incidente" : "Problema"} encerrado.`);
          recarregar();
        }} />
      )}
      {aberto && <Detalhe key={aberto} id={aberto} aoFechar={() => abrir(null)} aoMudar={recarregar} />}
    </>
  );
}

function Acao({ r, aoFechar }: { r: Resumo; aoFechar: () => void }) {
  const { usuario } = usePainel();
  if (r.status !== "Pendente") {
    return <a className="botao pequeno escuro" href={`/postmortem/${r.id}`} target="_blank" rel="noreferrer">Post-Mortem</a>;
  }
  return usuario.perfil === "Padrão" ? null : (
    <button className="botao pequeno suave" onClick={aoFechar}>Fechar <Lock size={12} /></button>
  );
}
