"use client";

import { useEffect, useState } from "react";
import {
  Bar, BarChart, CartesianGrid, LabelList, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { Campo, Multipla, Selecao, usePainel } from "@/componentes/base";
import { api, mensagem, numero } from "@/lib/api";

type Ponto = { nome: string; valor: number };
type Bloco = {
  total: number; ativos: number; crises: number; crises_ativas: number; tempo_medio_horas: number; aging_horas: number;
  por_origem: Ponto[]; por_produto: Ponto[]; por_causa: Ponto[]; percentual_prioridade: Ponto[];
  tempo_por_prioridade: Ponto[]; tempo_por_time: Ponto[];
};
type Indicadores = {
  problema: Bloco; incidente: Bloco; evolucao_mensal: { mes: string; incidentes: number; problemas: number }[];
};

const INICIAL = {
  divisao: "", origem: "", prioridade: "", estado: "", time_atuacao: "", etapa: "", causa: "", de: "", ate: "",
  produto: [] as string[],
};
const AZUL = "#1d5fb8";
const LARANJA = "#d9730d";
const mesCurto = (m: string) =>
  new Date(`${m}-15T12:00`).toLocaleDateString("pt-BR", { month: "short", year: "2-digit" }).replace(" de ", "/");

export default function PaginaIndicadores() {
  const { catalogo: c } = usePainel();
  const [f, setF] = useState(INICIAL);
  const [dados, setDados] = useState<Indicadores | null>(null);
  const [erro, setErro] = useState("");
  const mudar = (parte: Partial<typeof f>) => setF((a) => ({ ...a, ...parte }));

  const parametros = new URLSearchParams();
  for (const [k, v] of Object.entries(f)) {
    if (Array.isArray(v)) v.forEach((x) => parametros.append(k, x));
    else if (v) parametros.set(k, v);
  }
  const consulta = parametros.toString();

  useEffect(() => {
    let atual = true;
    api<Indicadores>(`/indicadores?${consulta}`).then(
      (d) => {
        if (!atual) return;
        setDados(d);
        setErro("");
      },
      (e) => atual && setErro(mensagem(e)),
    );
    return () => {
      atual = false;
    };
  }, [consulta]);

  const filtro = (campo: "origem" | "prioridade" | "estado" | "time_atuacao" | "etapa" | "causa", rotulo: string, opcoes: string[]) => (
    <Campo rotulo={rotulo}>
      <Selecao vazio="Todos" valor={f[campo]} opcoes={opcoes} aoMudar={(v) => mudar({ [campo]: v })} />
    </Campo>
  );

  return (
    <>
      <div className="topo-pagina"><h1>Indicadores</h1></div>
      <section className="cartao">
        <div className="filtros com-rotulo">
          <Campo rotulo="Divisão">
            <Selecao vazio="Todas" valor={f.divisao} opcoes={Object.keys(c.divisoes)}
              aoMudar={(divisao) => mudar({ divisao, produto: [] })} />
          </Campo>
          <Multipla rotulo="Produto" vazio="Todos" valores={f.produto} aoMudar={(produto) => mudar({ produto })}
            opcoes={f.divisao ? c.divisoes[f.divisao] : Object.values(c.divisoes).flat()} />
          {filtro("origem", "Origem", c.origens)}
          {filtro("prioridade", "Prioridade", c.prioridades)}
          {filtro("estado", "UF", c.estados)}
          {filtro("time_atuacao", "Time de atuação", c.times)}
          {filtro("etapa", "Etapa afetada", c.etapas)}
          {filtro("causa", "Causa", c.causas)}
          <Campo rotulo="De"><input type="date" value={f.de} onChange={(e) => mudar({ de: e.target.value })} /></Campo>
          <Campo rotulo="Até"><input type="date" value={f.ate} onChange={(e) => mudar({ ate: e.target.value })} /></Campo>
          <button className="botao primario" onClick={() => setF(INICIAL)}>Limpar filtros</button>
        </div>
        {erro && <p role="alert" className="erro">{erro}</p>}
        {!dados && !erro && <p className="vazio">Carregando…</p>}
        {dados && (
          <>
            <Quadro titulo="Evolução mensal dos registros" classe="evolucao">
              {dados.evolucao_mensal.length ? (
                <ResponsiveContainer width="100%" height={260}>
                  <LineChart data={dados.evolucao_mensal} margin={{ top: 8, right: 16, left: -16 }}>
                    <CartesianGrid vertical={false} stroke="#d9e1ee" />
                    <XAxis dataKey="mes" tickFormatter={mesCurto} tick={{ fontSize: 12 }} tickLine={false} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} tickLine={false} axisLine={false} />
                    <Tooltip labelFormatter={(m) => mesCurto(String(m))} />
                    <Legend />
                    <Line name="Incidentes" dataKey="incidentes" stroke={AZUL} strokeWidth={2.5} isAnimationActive={false} />
                    <Line name="Problemas" dataKey="problemas" stroke={LARANJA} strokeWidth={2.5} strokeDasharray="6 3"
                      isAnimationActive={false} />
                  </LineChart>
                </ResponsiveContainer>
              ) : <p className="vazio">Sem dados no período.</p>}
            </Quadro>
            <div className="colunas">
              <Coluna nome="Incidentes" b={dados.incidente} />
              <Coluna nome="Problemas" b={dados.problema} />
            </div>
          </>
        )}
      </section>
    </>
  );
}

function Coluna({ nome, b }: { nome: string; b: Bloco }) {
  const n = nome.toLowerCase();
  return (
    <section aria-label={nome} className="pilha">
      <h2>{nome}</h2>
      <div className="numeros">
        <Numero rotulo={`Total de ${n}`} valor={numero(b.total)} />
        <Numero rotulo={`${nome} ativos`} valor={numero(b.ativos)} />
        <Numero rotulo="Crises" valor={numero(b.crises)} />
        <Numero rotulo="Crises ativas" valor={numero(b.crises_ativas)} />
        <Numero rotulo="Tempo médio de resolução" valor={`${numero(b.tempo_medio_horas, 1)} h`} />
        <Numero rotulo="Aging médio dos pendentes" valor={`${numero(b.aging_horas, 1)} h`} />
      </div>
      <Quadro titulo={`${nome} por origem`}><Barras dados={b.por_origem} /></Quadro>
      <Quadro titulo="Tempo médio de resolução por prioridade (horas)"><Barras dados={b.tempo_por_prioridade} casas={1} /></Quadro>
      <Quadro titulo="Tempo médio de resolução por time (horas)"><Barras dados={b.tempo_por_time} casas={1} /></Quadro>
      <Quadro titulo="% por prioridade"><Barras dados={b.percentual_prioridade} casas={1} sufixo="%" /></Quadro>
      <Quadro titulo={`${nome} por causa (10 maiores)`}><Barras dados={b.por_causa} largura={215} /></Quadro>
      <Quadro titulo={`${nome} por produto`}><Barras dados={b.por_produto} largura={160} /></Quadro>
    </section>
  );
}

const Numero = ({ rotulo, valor }: { rotulo: string; valor: string }) => (
  <div className="numero"><span>{rotulo}</span><b>{valor}</b></div>
);

const Quadro = ({ titulo, classe = "", children }: { titulo: string; classe?: string; children: React.ReactNode }) => (
  <figure className={`quadro ${classe}`}><figcaption>{titulo}</figcaption>{children}</figure>
);

function Barras({ dados, casas = 0, sufixo = "", largura = 110 }: {
  dados: Ponto[]; casas?: number; sufixo?: string; largura?: number;
}) {
  if (!dados.some((d) => d.valor)) return <p className="vazio">Sem dados.</p>;
  const texto = (v: unknown) => `${numero(Number(v), casas)}${sufixo}`;
  return (
    <ResponsiveContainer width="100%" height={dados.length * 30 + 12}>
      <BarChart data={dados} layout="vertical" margin={{ top: 2, right: 56, left: 0, bottom: 2 }}>
        <XAxis type="number" hide />
        <YAxis type="category" dataKey="nome" width={largura} tick={{ fontSize: 12 }} tickLine={false} axisLine={false} interval={0} />
        <Tooltip formatter={(v) => [texto(v), "Valor"]} cursor={{ fill: "#dbe5f5" }} />
        <Bar dataKey="valor" fill={AZUL} radius={[0, 4, 4, 0]} barSize={16} isAnimationActive={false}>
          <LabelList dataKey="valor" position="right" formatter={texto} style={{ fontSize: 12, fill: "#24324a" }} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
