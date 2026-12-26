"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Prioridade, usePainel } from "@/componentes/base";
import { api, data, mensagem, type Tipo } from "@/lib/api";

type Pendencia = {
  id: number; codigo: string; prioridade: string; time_atuacao: string; descricao: string;
  ultima_notificacao: string | null; inicio: string; aging_dias: number;
};

export default function Relatorios() {
  const { usuario, avisar } = usePainel();
  const [tipo, setTipo] = useState<Tipo>("incidente");
  const [itens, setItens] = useState<Pendencia[] | null>(null);
  const [enviando, setEnviando] = useState<number | null>(null);

  useEffect(() => {
    let atual = true;
    setItens(null);
    api<Pendencia[]>(`/relatorios/${tipo}`).then((d) => atual && setItens(d), (e) => atual && avisar(mensagem(e), true));
    return () => {
      atual = false;
    };
  }, [tipo, avisar]);

  async function notificar(p: Pendencia) {
    setEnviando(p.id);
    try {
      const { ultima_notificacao } = await api<{ ultima_notificacao: string }>(`/registro/${p.id}/notificar`, "POST");
      setItens((l) => l && l.map((x) => (x.id === p.id ? { ...x, ultima_notificacao } : x)));
      avisar(`Notificação de #${p.codigo} enviada.`);
    } catch (e) {
      avisar(mensagem(e), true);
    } finally {
      setEnviando(null);
    }
  }

  return (
    <>
      <div className="topo-pagina"><h1>Relatórios</h1></div>
      <section className="cartao">
        <div className="linha entre barra">
          <select aria-label="Tipo de registro" value={tipo} onChange={(e) => setTipo(e.target.value as Tipo)} style={{ width: 220 }}>
            <option value="incidente">Incidente</option>
            <option value="problema">Problema</option>
          </select>
          <span aria-live="polite">{itens ? `${itens.length} ${tipo}(s) pendente(s)` : "Carregando…"}</span>
        </div>
        <div className="rolagem">
          <table>
            <thead>
              <tr>
                <th>ID</th><th>Prioridade</th><th>Descrição</th><th>Time de atuação</th><th>Última notificação</th>
                <th>Início</th><th>Aging</th>{usuario.perfil !== "Padrão" && <th>Ações</th>}
              </tr>
            </thead>
            <tbody>
              {itens?.map((p) => (
                <tr key={p.id} className="sem-clique">
                  <td><Link href={`/${tipo}s?id=${p.id}`}>{p.codigo}</Link></td>
                  <td><Prioridade nome={p.prioridade} /></td>
                  <td className="titulo">{p.descricao}</td>
                  <td>{p.time_atuacao}</td>
                  <td className="data">{data(p.ultima_notificacao)}</td>
                  <td className="data">{data(p.inicio)}</td>
                  <td className="curto">{p.aging_dias} {p.aging_dias === 1 ? "dia" : "dias"}</td>
                  {usuario.perfil !== "Padrão" && (
                    <td>
                      <button className="botao pequeno suave" disabled={enviando === p.id} onClick={() => notificar(p)}>
                        Enviar notificação
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {itens?.length === 0 && <p className="vazio">Nenhuma pendência.</p>}
      </section>
    </>
  );
}
