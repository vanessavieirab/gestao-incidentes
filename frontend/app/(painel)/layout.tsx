"use client";

import { ChartColumn, FolderOpen, LogOut, UserRound, Users, Workflow } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Logo, PainelContexto } from "@/componentes/base";
import { EquipesConfig, Perfil, Usuarios } from "@/componentes/Configuracoes";
import { api, mensagem, type Catalogo, type Usuario } from "@/lib/api";

export default function PainelLayout({ children }: { children: ReactNode }) {
  const caminho = usePathname();
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [catalogo, setCatalogo] = useState<Catalogo | null>(null);
  const [erro, setErro] = useState("");
  const [janela, setJanela] = useState<"perfil" | "usuarios" | "equipes" | null>(null);
  const [aviso, setAviso] = useState<{ texto: string; erro?: boolean } | null>(null);
  const relogio = useRef<ReturnType<typeof setTimeout>>(undefined);
  const caixaAviso = useRef<HTMLDivElement>(null);

  const avisar = useCallback((texto: string, erro?: boolean) => {
    setAviso({ texto, erro });
    clearTimeout(relogio.current);
    relogio.current = setTimeout(() => setAviso(null), 6000);
  }, []);

  useEffect(() => {
    Promise.all([api<Usuario>("/eu"), api<Catalogo>("/catalogo")]).then(
      ([u, c]) => {
        setUsuario(u);
        setCatalogo(c);
      },
      (e) => setErro(mensagem(e)),
    );
  }, []);

  // Como popover, o aviso aparece acima de um diálogo aberto.
  useEffect(() => {
    const caixa = caixaAviso.current;
    if (!caixa) return;
    if (caixa.matches(":popover-open")) caixa.hidePopover();
    if (aviso) caixa.showPopover();
  }, [aviso]);

  if (erro) return <main className="centro"><p role="alert" className="erro">{erro}</p></main>;
  if (!usuario || !catalogo) return <main className="centro"><p className="vazio">Carregando…</p></main>;

  const item = (rota: string, nome: string, icone?: ReactNode) => (
    <Link href={rota} aria-current={caminho === rota ? "page" : undefined}>{icone}{nome}</Link>
  );
  const admin = usuario.perfil === "Administrador";

  return (
    <PainelContexto.Provider value={{ usuario, catalogo, avisar }}>
      <div className="painel">
        <aside>
          <Logo />
          <nav aria-label="Principal">
            {item("/incidentes", "Incidentes")}
            {item("/problemas", "Problemas")}
            <hr />
            <button onClick={() => setJanela("perfil")}><UserRound size={15} />Perfil</button>
            {admin && <button onClick={() => setJanela("usuarios")}><Users size={15} />Usuários</button>}
            {admin && <button onClick={() => setJanela("equipes")}><Workflow size={15} />Equipes</button>}
            {item("/relatorios", "Relatórios", <FolderOpen size={15} />)}
            {item("/indicadores", "Indicadores", <ChartColumn size={15} />)}
            <button onClick={async () => {
              try {
                await api("/acesso/sair", "POST");
                window.location.href = "/login";
              } catch (e) {
                avisar(mensagem(e), true);
              }
            }}><LogOut size={15} />Sair</button>
          </nav>
          <p className="quem">{usuario.nome}<small>{usuario.perfil}</small></p>
        </aside>
        <main>{children}</main>
      </div>
      {janela === "perfil" && (
        <Perfil aoFechar={() => setJanela(null)} aoSalvar={(u) => {
          setUsuario(u);
          setJanela(null);
          avisar("Perfil atualizado.");
        }} />
      )}
      {janela === "usuarios" && <Usuarios aoFechar={() => setJanela(null)} />}
      {janela === "equipes" && <EquipesConfig aoFechar={() => setJanela(null)} />}
      <div ref={caixaAviso} popover="manual" role="status" className={`aviso ${aviso?.erro ? "falha" : ""}`}>
        {aviso?.texto}
      </div>
    </PainelContexto.Provider>
  );
}
