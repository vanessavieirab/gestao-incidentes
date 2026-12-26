"use client";

import { X } from "lucide-react";
import { createContext, useContext, useEffect, useId, useRef, useState, type ReactNode } from "react";
import type { Catalogo, Usuario } from "@/lib/api";

type Contexto = { usuario: Usuario; catalogo: Catalogo; avisar: (texto: string, erro?: boolean) => void };
export const PainelContexto = createContext<Contexto | null>(null);

export function usePainel() {
  const contexto = useContext(PainelContexto);
  if (!contexto) throw new Error("usePainel fora do painel");
  return contexto;
}

export function Modal({
  titulo,
  icone,
  largura = 820,
  aoFechar,
  children,
}: {
  titulo: ReactNode;
  icone?: ReactNode;
  largura?: number;
  aoFechar: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    const dialogo = ref.current!;
    if (!dialogo.open) dialogo.showModal();
    return () => dialogo.close();
  }, []);
  return (
    <dialog
      ref={ref}
      className="modal"
      style={{ maxWidth: largura }}
      aria-labelledby={id}
      onCancel={(e) => {
        // O seletor de arquivos também dispara "cancel"; só interessa o do próprio diálogo.
        if (e.target !== e.currentTarget) return;
        e.preventDefault();
        aoFechar();
      }}
    >
      <header className="modal-topo">
        {icone && <span className="modal-icone">{icone}</span>}
        <h2 id={id}>{titulo}</h2>
        <button type="button" className="botao-icone" onClick={aoFechar} aria-label="Fechar janela">
          <X size={18} />
        </button>
      </header>
      <div className="modal-corpo">{children}</div>
    </dialog>
  );
}

export function Campo({ rotulo, obrigatorio, className = "", children }: {
  rotulo: string; obrigatorio?: boolean; className?: string; children: ReactNode;
}) {
  return (
    <label className={`campo ${className}`}>
      <span>
        {rotulo}
        {obrigatorio && <b className="asterisco"> *</b>}
      </span>
      {children}
    </label>
  );
}

export function Selecao({ valor, aoMudar, opcoes, vazio, ...resto }: {
  valor: string; aoMudar: (v: string) => void; opcoes: (string | { valor: string; nome: string })[]; vazio: string;
  required?: boolean; disabled?: boolean; "aria-label"?: string;
}) {
  return (
    <select value={valor} onChange={(e) => aoMudar(e.target.value)} data-vazio={!valor} {...resto}>
      <option value="">{vazio}</option>
      {opcoes.map((o) => {
        const { valor: v, nome } = typeof o === "string" ? { valor: o, nome: o } : o;
        return <option key={v} value={v}>{nome}</option>;
      })}
    </select>
  );
}

/** Escolha múltipla: um botão que abre a lista de caixas de seleção. */
export function Multipla({ rotulo, valores, aoMudar, opcoes, vazio, obrigatorio, disabled }: {
  rotulo: string; valores: string[]; aoMudar: (v: string[]) => void; opcoes: string[]; vazio: string;
  obrigatorio?: boolean; disabled?: boolean;
}) {
  const [aberto, setAberto] = useState(false);
  const caixa = useRef<HTMLDivElement>(null);
  const botao = useRef<HTMLButtonElement>(null);
  const id = useId();
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: PointerEvent) => !caixa.current?.contains(e.target as Node) && setAberto(false);
    document.addEventListener("pointerdown", fora);
    return () => document.removeEventListener("pointerdown", fora);
  }, [aberto]);
  return (
    <div
      className="campo multipla"
      ref={caixa}
      onKeyDown={(e) => {
        if (e.key !== "Escape" || !aberto) return;
        e.preventDefault(); // fecha só a lista, não o diálogo
        setAberto(false);
        botao.current?.focus();
      }}
    >
      <span id={id}>
        {rotulo}
        {obrigatorio && <b className="asterisco"> *</b>}
      </span>
      <button
        type="button" ref={botao} disabled={disabled} aria-expanded={aberto} data-vazio={!valores.length}
        aria-label={`${rotulo}: ${valores.join(", ") || vazio}`} onClick={() => setAberto(!aberto)}
      >
        {valores.join(", ") || vazio}
      </button>
      {aberto && (
        <div className="multipla-lista" role="group" aria-labelledby={id}>
          {opcoes.map((o) => (
            <label key={o}>
              <input
                type="checkbox" checked={valores.includes(o)}
                onChange={(e) => aoMudar(e.target.checked ? [...valores, o] : valores.filter((v) => v !== o))}
              />
              {o}
            </label>
          ))}
        </div>
      )}
    </div>
  );
}

const CLASSE: Record<string, string> = { Crítico: "critico", Alto: "alto", Médio: "medio", Baixo: "baixo" };

export function Prioridade({ nome, comTexto }: { nome: string; comTexto?: boolean }) {
  return (
    <span className="prioridade" title={nome}>
      <i className={`bolinha ${CLASSE[nome]}`} aria-hidden />
      <span className={comTexto ? "" : "so-leitor"}>{nome}</span>
    </span>
  );
}

export function Logo({ tamanho = 56 }: { tamanho?: number }) {
  return (
    <svg width={tamanho} height={tamanho} viewBox="0 0 56 56" aria-hidden>
      <rect width="56" height="56" rx="14" fill="#1d4fa3" />
      <path d="M28 13 45 43H11Z" fill="none" stroke="#fff" strokeWidth="4" strokeLinejoin="round" />
      <path d="M28 24v9" stroke="#fff" strokeWidth="4" strokeLinecap="round" />
      <circle cx="28" cy="38" r="2.2" fill="#fff" />
    </svg>
  );
}
