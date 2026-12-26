"use client";

import { ExternalLink, Lock, TriangleAlert, Wrench } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, data, duracao, mensagem, paraCampo, type Registro, type Tipo } from "@/lib/api";
import { Campo, Modal, Prioridade, Selecao, usePainel } from "./base";
import { Formulario } from "./Formulario";

function Dado({ rotulo, valor, className = "c3" }: { rotulo: string; valor: string | null; className?: string }) {
  return (
    <div className={`dado ${className}`}>
      <dt>{rotulo}</dt>
      <dd>{valor || "-"}</dd>
    </div>
  );
}

export function Relatos({ registro }: { registro: Registro }) {
  return (
    <div className="relato">
      {registro.relatos.map((b, i) =>
        b.imagem_id ? (
          <a key={i} href={`/api/imagens/${b.imagem_id}`} target="_blank" rel="noreferrer">
            <img src={`/api/imagens/${b.imagem_id}`} alt={`Imagem ${i + 1} do relato`} />
          </a>
        ) : (
          <p key={i}>{b.texto}</p>
        ),
      )}
    </div>
  );
}

export function Fechar({ id, tipo, codigo, aoFechar, aoSalvar }: {
  id: number; tipo: Tipo; codigo: string; aoFechar: () => void; aoSalvar: (r: Registro) => void;
}) {
  const { catalogo: c } = usePainel();
  const [f, setF] = useState({
    fim: paraCampo(new Date()), causa: "", causa_detalhe: "", conclusao: "", solucao_final: "",
  });
  const [erro, setErro] = useState("");
  const [ocupado, setOcupado] = useState(false);

  async function salvar(e: FormEvent) {
    e.preventDefault();
    setOcupado(true);
    setErro("");
    try {
      aoSalvar(await api<Registro>(`/registro/${id}/fechar`, "POST", { ...f, fim: new Date(f.fim).toISOString() }));
    } catch (e) {
      setErro(mensagem(e));
      setOcupado(false);
    }
  }

  return (
    <Modal titulo={`Fechar ${tipo} #${codigo}`} icone={<Lock />} largura={620} aoFechar={aoFechar}>
      <form onSubmit={salvar} className="grade-form">
        <Campo rotulo="Data/Hora término" obrigatorio className="c6">
          <input type="datetime-local" required value={f.fim} max={paraCampo(new Date())}
            onChange={(e) => setF({ ...f, fim: e.target.value })} />
        </Campo>
        <Campo rotulo="Conclusão" obrigatorio className="c6">
          <Selecao required valor={f.conclusao} aoMudar={(conclusao) => setF({ ...f, conclusao })}
            opcoes={c.conclusoes[tipo]} vazio="Escolha a conclusão" />
        </Campo>
        <Campo rotulo="Causa" obrigatorio className="c12">
          <Selecao required valor={f.causa} aoMudar={(causa) => setF({ ...f, causa, causa_detalhe: "" })}
            opcoes={c.causas} vazio="Escolha a causa" />
        </Campo>
        {f.causa === c.causa_outro && (
          <Campo rotulo="Especifique a causa" obrigatorio className="c12">
            <input required maxLength={300} value={f.causa_detalhe}
              onChange={(e) => setF({ ...f, causa_detalhe: e.target.value })} />
          </Campo>
        )}
        <Campo rotulo="Solução final" obrigatorio className="c12">
          <textarea required rows={4} value={f.solucao_final}
            onChange={(e) => setF({ ...f, solucao_final: e.target.value })} />
        </Campo>
        <footer className="rodape-form">
          {erro && <p role="alert" className="erro">{erro}</p>}
          <button type="button" className="botao" onClick={aoFechar}>Cancelar</button>
          <button className="botao primario" disabled={ocupado}>Fechar {tipo}</button>
        </footer>
      </form>
    </Modal>
  );
}

export function Detalhe({ id, aoFechar, aoMudar }: { id: number; aoFechar: () => void; aoMudar: () => void }) {
  const { avisar } = usePainel();
  const [r, setR] = useState<Registro | null>(null);
  const [erro, setErro] = useState("");
  const [tela, setTela] = useState<"ver" | "editar" | "fechar" | "excluir">("ver");
  const [comentario, setComentario] = useState("");
  const [ocupado, setOcupado] = useState(false);

  const carregar = useCallback(() => api<Registro>(`/registro/${id}`).then(setR, (e) => setErro(mensagem(e))), [id]);
  useEffect(() => void carregar(), [carregar]);

  // O bug é criado em segundo plano; acompanha até ter uma resposta.
  const criandoBug = r?.azure.status === "pendente";
  useEffect(() => {
    if (!criandoBug) return;
    const relogio = setInterval(carregar, 2000);
    const limite = setTimeout(() => clearInterval(relogio), 30000);
    return () => {
      clearInterval(relogio);
      clearTimeout(limite);
    };
  }, [criandoBug, carregar]);

  async function executar(acao: () => Promise<void>) {
    setOcupado(true);
    try {
      await acao();
    } catch (e) {
      avisar(mensagem(e), true);
    } finally {
      setOcupado(false);
    }
  }

  function atualizado(novo: Registro, texto: string) {
    setR(novo);
    setTela("ver");
    avisar(texto);
    aoMudar();
  }

  if (!r) {
    return (
      <Modal titulo="Registro" aoFechar={aoFechar}>
        {erro ? <p role="alert" className="erro">{erro}</p> : <p className="vazio">Carregando…</p>}
      </Modal>
    );
  }
  if (tela === "editar") {
    return <Formulario tipo={r.tipo} registro={r} aoFechar={() => setTela("ver")}
      aoSalvar={(n) => atualizado(n, "Alterações salvas.")} />;
  }
  if (tela === "fechar") {
    return <Fechar id={r.id} tipo={r.tipo} codigo={r.codigo} aoFechar={() => setTela("ver")}
      aoSalvar={(n) => atualizado(n, `${n.tipo === "incidente" ? "Incidente" : "Problema"} encerrado.`)} />;
  }

  const nome = r.tipo === "incidente" ? "Incidente" : "Problema";
  return (
    <Modal
      icone={<Wrench />} aoFechar={aoFechar}
      titulo={<>{nome} <span className="codigo">#{r.codigo}</span> <Prioridade nome={r.prioridade} /></>}
    >
      {r.azure.status && (
        <div className={`azure ${r.azure.status}`}>
          <b>Azure DevOps</b>
          {r.azure.status === "criado" && (r.azure.url ? (
            <a href={r.azure.url} target="_blank" rel="noreferrer">Bug #{r.azure.id} <ExternalLink size={13} /></a>
          ) : <span>Bug #{r.azure.id}</span>)}
          {r.azure.status === "pendente" && <span>Criando o Bug…</span>}
          {r.azure.status === "erro" && (
            <>
              <span>{r.azure.erro}</span>
              {r.pode.notificar && (
                <button className="botao pequeno" disabled={ocupado}
                  onClick={() => executar(async () => setR(await api<Registro>(`/registro/${r.id}/azure`, "POST")))}>
                  Tentar novamente
                </button>
              )}
            </>
          )}
        </div>
      )}

      <div className="linha entre">
        <h3><TriangleAlert size={17} /> Dados de abertura</h3>
        <div className="linha">
          {r.status !== "Pendente" && (
            <a className="botao" href={`/postmortem/${r.id}`} target="_blank" rel="noreferrer">Relatório Post-Mortem</a>
          )}
          {r.pode.editar && <button className="botao primario" onClick={() => setTela("editar")}>Editar</button>}
          {r.pode.excluir && <button className="botao perigo" onClick={() => setTela("excluir")}>Excluir</button>}
        </div>
      </div>

      {tela === "excluir" && (
        <div className="confirmar" role="alert">
          <span>Excluir {r.tipo} #{r.codigo}? Isso não pode ser desfeito.</span>
          <button className="botao" onClick={() => setTela("ver")}>Cancelar</button>
          <button className="botao perigo" disabled={ocupado}
            onClick={() => executar(async () => {
              await api(`/registro/${r.id}`, "DELETE");
              avisar(`${nome} excluído.`);
              aoMudar();
              aoFechar();
            })}>
            Excluir {r.tipo}
          </button>
        </div>
      )}

      <dl className="grade-form">
        <Dado rotulo="Status" valor={r.status} className="c2" />
        <Dado rotulo="Título" valor={r.titulo} className="c8" />
        <Dado rotulo="Prioridade" valor={r.prioridade} className="c2" />
        <Dado rotulo="Data/Hora início" valor={data(r.inicio)} />
        <Dado rotulo="Aberto por" valor={r.aberto_por} className="c5" />
        <Dado rotulo="Origem" valor={r.origem} className="c2" />
        <Dado rotulo="Card" valor={r.card_id} className="c2" />
        <Dado rotulo="Time de atuação" valor={r.time_atuacao} />
        <Dado rotulo="Estados" valor={r.estados.join(", ")} />
        <Dado rotulo="Detectado por" valor={r.detectado_por} />
        <Dado rotulo="Classificado como crise?" valor={r.crise ? "Sim" : "Não"} />
        <Dado rotulo="Divisão" valor={r.divisao} />
        <Dado rotulo="Produto" valor={r.produtos.join(", ")} />
        <Dado rotulo="Etapas afetadas" valor={r.etapas.join(", ")} />
        {r.tipo === "incidente" && <Dado rotulo="Problema vinculado" valor={r.problema && `#${r.problema.codigo}`} />}
        <Dado rotulo="Thread" valor={r.thread} className="c12" />
        <div className="dado c12"><dt>Relato (análise/imagens)</dt><dd><Relatos registro={r} /></dd></div>
        <Dado rotulo="Ações imediatas" valor={r.acoes_imediatas} className="c12" />
      </dl>

      {r.pode.notificar && (
        <button className="link" disabled={ocupado}
          onClick={() => executar(async () => {
            await api(`/registro/${r.id}/reenviar-abertura`, "POST");
            avisar("E-mail de abertura reenviado.");
          })}>
          Reenviar e-mail de abertura
        </button>
      )}

      {r.status === "Pendente" ? (
        <div className="pendente">
          <p><TriangleAlert size={15} /> Este {r.tipo} ainda está pendente.</p>
          {r.pode.fechar && (
            <button className="botao suave" onClick={() => setTela("fechar")}><Lock size={14} /> Fechar {r.tipo}</button>
          )}
        </div>
      ) : (
        <>
          <h3><Lock size={16} /> Dados de encerramento</h3>
          <dl className="grade-form">
            <Dado rotulo="Data/Hora término" valor={data(r.fim)} />
            <Dado rotulo="Duração" valor={duracao(r.duracao_horas)} />
            <Dado rotulo="Encerrado por" valor={r.encerrado_por} className="c6" />
            <Dado rotulo="Causa" valor={r.causa_detalhe || r.causa} className="c6" />
            <Dado rotulo="Conclusão" valor={r.conclusao} className="c6" />
            <Dado rotulo="Solução final" valor={r.solucao_final} className="c12" />
          </dl>
        </>
      )}

      <form className="comentarios" onSubmit={(e) => {
        e.preventDefault();
        executar(async () => {
          setR(await api<Registro>(`/registro/${r.id}/comentarios`, "POST", { texto: comentario }));
          setComentario("");
        });
      }}>
        <Campo rotulo="Comentários">
          <textarea required rows={3} maxLength={5000} value={comentario}
            placeholder={`Adicione comentários para esse ${r.tipo}.`} onChange={(e) => setComentario(e.target.value)} />
        </Campo>
        <button className="botao primario" disabled={ocupado || !comentario.trim()}>Adicionar</button>
      </form>
      <ul className="lista-comentarios">
        {r.comentarios.map((c) => (
          <li key={c.id}><b>{c.autor}</b> <time>{data(c.criado_em)}</time><p>{c.texto}</p></li>
        ))}
      </ul>
    </Modal>
  );
}
