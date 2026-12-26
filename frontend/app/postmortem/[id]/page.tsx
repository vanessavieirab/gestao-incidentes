"use client";

import { Printer } from "lucide-react";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Relatos } from "@/componentes/Detalhe";
import { api, data, duracao, mensagem, type Registro } from "@/lib/api";

export default function PostMortem() {
  const { id } = useParams<{ id: string }>();
  const [r, setR] = useState<Registro | null>(null);
  const [erro, setErro] = useState("");
  useEffect(() => {
    api<Registro>(`/registro/${encodeURIComponent(id)}`).then(setR, (e) => setErro(mensagem(e)));
  }, [id]);

  if (erro) return <main className="centro"><p role="alert" className="erro">{erro}</p></main>;
  if (!r) return <main className="centro"><p className="vazio">Carregando…</p></main>;

  const linhas: [string, string | null][] = [
    ["Prioridade", r.prioridade], ["Classificado como crise", r.crise ? "Sim" : "Não"],
    ["Divisão", r.divisao], ["Produto(s)", r.produtos.join(", ")], ["Estados", r.estados.join(", ")],
    ["Etapas afetadas", r.etapas.join(", ")], ["Origem", r.origem], ["Detectado por", r.detectado_por],
    ["Time de atuação", r.time_atuacao], ["Início", data(r.inicio)], ["Término", data(r.fim)],
    ["Duração", duracao(r.duracao_horas)], ["Aberto por", r.aberto_por], ["Encerrado por", r.encerrado_por],
  ];
  return (
    <main className="documento">
      <button className="botao primario nao-imprimir" onClick={() => window.print()}>
        <Printer size={15} /> Imprimir ou salvar em PDF
      </button>
      <p className="codigo">Relatório Post-Mortem · {r.tipo === "incidente" ? "Incidente" : "Problema"} #{r.codigo}</p>
      <h1>{r.titulo}</h1>
      {r.status === "Pendente" && <p className="alerta">Este registro ainda está pendente; o relatório está incompleto.</p>}
      <table><tbody>
        {linhas.map(([k, v]) => <tr key={k} className="sem-clique"><th scope="row">{k}</th><td>{v || "-"}</td></tr>)}
      </tbody></table>
      <h2>O que aconteceu</h2>
      <Relatos registro={r} />
      <h2>Ações imediatas</h2>
      <p>{r.acoes_imediatas}</p>
      <h2>Causa</h2>
      <p>{r.causa_detalhe || r.causa || "-"}</p>
      <h2>Solução final</h2>
      <p>{r.solucao_final || "-"}</p>
      <p><b>Conclusão:</b> {r.conclusao ?? "-"}</p>
      {r.comentarios.length > 0 && (
        <>
          <h2>Comentários</h2>
          <ul className="lista-comentarios">
            {r.comentarios.map((c) => <li key={c.id}><b>{c.autor}</b> <time>{data(c.criado_em)}</time><p>{c.texto}</p></li>)}
          </ul>
        </>
      )}
    </main>
  );
}
