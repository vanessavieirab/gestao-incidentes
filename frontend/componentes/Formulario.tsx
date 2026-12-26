"use client";

import { FileText, ImagePlus, Trash2, Wrench } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { api, mensagem, paraCampo, type BlocoRelato, type Registro, type Tipo } from "@/lib/api";
import { Campo, Modal, Multipla, Selecao, usePainel } from "./base";

type Problema = { id: number; codigo: string; titulo: string };

export function Formulario({ tipo, registro, aoFechar, aoSalvar }: {
  tipo: Tipo; registro?: Registro; aoFechar: () => void; aoSalvar: (r: Registro) => void;
}) {
  const { usuario, catalogo: c } = usePainel();
  const nome = tipo === "incidente" ? "Incidente" : "Problema";
  const [f, setF] = useState(() => ({
    titulo: registro?.titulo ?? "",
    prioridade: registro?.prioridade ?? "",
    divisao: registro?.divisao ?? "",
    produtos: registro?.produtos ?? [],
    inicio: paraCampo(registro ? new Date(registro.inicio) : new Date()),
    detectado_por: registro?.detectado_por ?? "",
    origem: registro?.origem ?? "",
    time_atuacao: registro?.time_atuacao ?? "",
    thread: registro?.thread ?? "",
    estados: registro?.estados ?? [],
    card_id: registro?.card_id ?? "",
    etapas: registro?.etapas ?? [],
    problema_id: registro?.problema ? String(registro.problema.id) : "",
    acoes_imediatas: registro?.acoes_imediatas ?? "",
    crise: registro?.crise ?? false,
  }));
  const [blocos, setBlocos] = useState<(BlocoRelato & { chave: number })[]>(() =>
    (registro?.relatos ?? [{ texto: "", imagem_id: null }]).map((b, chave) => ({ ...b, chave })),
  );
  const [vincular, setVincular] = useState(!!registro?.problema);
  const [problemas, setProblemas] = useState<Problema[]>([]);
  const [erro, setErro] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const proxima = useRef(1000);
  const arquivo = useRef<HTMLInputElement>(null);
  const inicioOriginal = useRef(f.inicio);

  const mudar = (parte: Partial<typeof f>) => setF((a) => ({ ...a, ...parte }));

  useEffect(() => {
    if (tipo === "incidente") api<Problema[]>("/problemas-opcoes").then(setProblemas, (e) => setErro(mensagem(e)));
  }, [tipo]);

  async function anexar(lista: FileList | null) {
    if (!lista?.[0]) return;
    setErro("");
    setOcupado(true);
    try {
      const dados = new FormData();
      dados.append("arquivo", lista[0]);
      const { id } = await api<{ id: string }>("/imagens", "POST", dados);
      setBlocos((b) => [...b, { texto: "", imagem_id: id, chave: proxima.current++ }]);
    } catch (e) {
      setErro(mensagem(e));
    } finally {
      setOcupado(false);
      if (arquivo.current) arquivo.current.value = "";
    }
  }

  async function salvar(e: FormEvent) {
    e.preventDefault();
    const relatos = blocos.filter((b) => b.imagem_id || b.texto.trim()).map(({ texto, imagem_id }) => ({ texto, imagem_id }));
    const faltando = [
      !f.produtos.length && "Produto", !f.estados.length && "Estados", !f.etapas.length && "Etapas afetadas",
      !relatos.length && "Relato", vincular && !f.problema_id && "Problema vinculado",
    ].filter(Boolean);
    if (faltando.length) return setErro(`Preencha: ${faltando.join(", ")}.`);
    setErro("");
    setOcupado(true);
    try {
      const corpo = {
        ...f,
        // O campo não tem segundos; se a data não mudou, mantém o valor original.
        inicio: registro && f.inicio === inicioOriginal.current ? registro.inicio : new Date(f.inicio).toISOString(),
        problema_id: vincular && f.problema_id ? Number(f.problema_id) : null,
        relatos,
      };
      aoSalvar(
        registro
          ? await api<Registro>(`/registro/${registro.id}`, "PUT", corpo)
          : await api<Registro>(`/registros/${tipo}`, "POST", corpo),
      );
    } catch (e) {
      setErro(mensagem(e));
      setOcupado(false);
    }
  }

  return (
    <Modal
      titulo={registro ? `Editar ${nome} #${registro.codigo}` : `Criar ${nome}`} icone={<Wrench />} largura={1120}
      aoFechar={aoFechar}
    >
      <form onSubmit={salvar} className="grade-form">
        <Campo rotulo="Título" obrigatorio className="c5">
          <input required maxLength={200} value={f.titulo} placeholder="Digite aqui um título"
            onChange={(e) => mudar({ titulo: e.target.value })} />
        </Campo>
        <Campo rotulo="Prioridade" obrigatorio className="c3">
          <Selecao required valor={f.prioridade} aoMudar={(prioridade) => mudar({ prioridade })}
            opcoes={c.prioridades} vazio="Escolha a prioridade" />
        </Campo>
        <Campo rotulo="Tipo" className="c4">
          <input value={nome} disabled />
        </Campo>

        <Campo rotulo="Divisão" obrigatorio className="c4">
          <Selecao required valor={f.divisao} aoMudar={(divisao) => mudar({ divisao, produtos: [] })}
            opcoes={Object.keys(c.divisoes)} vazio="Escolha a divisão" />
        </Campo>
        <div className="c4">
          <Multipla rotulo="Produto" obrigatorio valores={f.produtos} aoMudar={(produtos) => mudar({ produtos })}
            opcoes={c.divisoes[f.divisao] ?? []} disabled={!f.divisao}
            vazio={f.divisao ? "Escolha o(s) produto(s)" : "Escolha antes a divisão"} />
        </div>
        <Campo rotulo="Time de atuação" obrigatorio className="c4">
          <Selecao required valor={f.time_atuacao} aoMudar={(time_atuacao) => mudar({ time_atuacao })}
            opcoes={c.times} vazio="Escolha o time" />
        </Campo>

        <Campo rotulo="Data/Hora início" obrigatorio className="c3">
          <input type="datetime-local" required value={f.inicio} max={paraCampo(new Date())}
            onChange={(e) => mudar({ inicio: e.target.value })} />
        </Campo>
        <Campo rotulo="Aberto por" className="c4">
          <input value={registro?.aberto_por ?? usuario.email} disabled />
        </Campo>
        <Campo rotulo="Detectado por" obrigatorio className="c3">
          <Selecao required valor={f.detectado_por} aoMudar={(detectado_por) => mudar({ detectado_por })}
            opcoes={c.detectado_por} vazio="Escolha quem detectou" />
        </Campo>
        <Campo rotulo="Origem" obrigatorio className="c2">
          <Selecao required valor={f.origem} aoMudar={(origem) => mudar({ origem })} opcoes={c.origens} vazio="Escolha" />
        </Campo>

        <Campo rotulo="Thread" className="c5">
          <input maxLength={500} value={f.thread} placeholder="Link da conversa"
            onChange={(e) => mudar({ thread: e.target.value })} />
        </Campo>
        <div className="c4">
          <Multipla rotulo="Estados" obrigatorio valores={f.estados} aoMudar={(estados) => mudar({ estados })}
            opcoes={c.estados} vazio="Escolha os estados" />
        </div>
        <Campo rotulo="Card" className="c3">
          <input maxLength={60} value={f.card_id} placeholder="ID do card"
            onChange={(e) => mudar({ card_id: e.target.value })} />
        </Campo>

        <div className="c7 pilha">
          <Multipla rotulo="Etapas afetadas" obrigatorio valores={f.etapas} aoMudar={(etapas) => mudar({ etapas })}
            opcoes={c.etapas} vazio="Escolha as etapas afetadas" />
          <div className="campo">
            <span>Relato (análise/imagens)<b className="asterisco"> *</b></span>
            {blocos.map((b, i) => (
              <div key={b.chave} className="bloco">
                {b.imagem_id ? (
                  <img src={`/api/imagens/${b.imagem_id}`} alt={`Imagem ${i + 1} do relato`} />
                ) : (
                  <textarea rows={4} value={b.texto} placeholder="Adicione o conteúdo da análise"
                    aria-label={`Texto ${i + 1} do relato`}
                    onChange={(e) =>
                      setBlocos((bs) => bs.map((x) => (x.chave === b.chave ? { ...x, texto: e.target.value } : x)))
                    } />
                )}
                {blocos.length > 1 && (
                  <button type="button" className="botao-icone" aria-label={`Remover bloco ${i + 1}`}
                    onClick={() => setBlocos((bs) => bs.filter((x) => x.chave !== b.chave))}>
                    <Trash2 size={16} />
                  </button>
                )}
              </div>
            ))}
            <div className="linha">
              <button type="button" className="botao pequeno"
                onClick={() => setBlocos((b) => [...b, { texto: "", imagem_id: null, chave: proxima.current++ }])}>
                <FileText size={14} /> Adicionar texto
              </button>
              <button type="button" className="botao pequeno" disabled={ocupado} onClick={() => arquivo.current?.click()}>
                <ImagePlus size={14} /> Adicionar imagem
              </button>
              <input ref={arquivo} type="file" hidden accept="image/png,image/jpeg,image/webp"
                onChange={(e) => anexar(e.target.files)} />
            </div>
          </div>
        </div>

        <div className="c5 pilha">
          {tipo === "incidente" && (
            <div className="campo">
              <label className="marcar">
                <input type="checkbox" checked={vincular} onChange={(e) => setVincular(e.target.checked)} />
                Vincular a um problema
              </label>
              <Selecao aria-label="Problema vinculado" disabled={!vincular} valor={vincular ? f.problema_id : ""}
                aoMudar={(problema_id) => mudar({ problema_id })} vazio="Escolha um problema para vincular"
                opcoes={problemas.map((p) => ({ valor: String(p.id), nome: `#${p.codigo} ${p.titulo}` }))} />
            </div>
          )}
          <Campo rotulo="Ações imediatas" obrigatorio>
            <textarea required rows={3} value={f.acoes_imediatas} placeholder="Digite aqui"
              onChange={(e) => mudar({ acoes_imediatas: e.target.value })} />
          </Campo>
          <label className="marcar">
            <input type="checkbox" checked={f.crise} onChange={(e) => mudar({ crise: e.target.checked })} />
            Classificar como crise
          </label>
        </div>

        <footer className="rodape-form">
          {erro && <p role="alert" className="erro">{erro}</p>}
          <button type="button" className="botao" onClick={aoFechar}>Cancelar</button>
          <button className="botao primario" disabled={ocupado}>{registro ? "Salvar alterações" : `Criar ${nome.toLowerCase()}`}</button>
        </footer>
      </form>
    </Modal>
  );
}
