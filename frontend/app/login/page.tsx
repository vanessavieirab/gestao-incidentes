"use client";

import Script from "next/script";
import { useCallback, useEffect, useRef, useState } from "react";
import { Logo } from "@/componentes/base";
import { api, mensagem, type Usuario } from "@/lib/api";

type Google = {
  accounts: { id: {
    initialize: (o: { client_id: string; callback: (r: { credential: string }) => void }) => void;
    renderButton: (el: HTMLElement, o: Record<string, string | number>) => void;
  } };
};
declare global {
  interface Window { google?: Google }
}

export default function Login() {
  const [opcoes, setOpcoes] = useState<{ google_client_id: string; demo: Usuario[] } | null>(null);
  const [pronto, setPronto] = useState(false);
  const [erro, setErro] = useState("");
  const botao = useRef<HTMLDivElement>(null);

  const entrar = useCallback(async (rota: string, corpo: object) => {
    setErro("");
    try {
      await api(`/acesso/${rota}`, "POST", corpo);
      window.location.href = "/incidentes";
    } catch (e) {
      setErro(mensagem(e));
    }
  }, []);

  useEffect(() => {
    api<NonNullable<typeof opcoes>>("/acesso/opcoes").then(setOpcoes, (e) => setErro(mensagem(e)));
  }, []);

  useEffect(() => {
    if (!pronto || !opcoes?.google_client_id || !botao.current || !window.google) return;
    window.google.accounts.id.initialize({
      client_id: opcoes.google_client_id,
      callback: (r) => entrar("google", { credencial: r.credential }),
    });
    window.google.accounts.id.renderButton(botao.current, {
      theme: "outline", size: "large", width: 300, text: "signin_with", locale: "pt-BR",
    });
  }, [pronto, opcoes, entrar]);

  return (
    <main className="login">
      <div className="login-arte" aria-hidden><Logo tamanho={132} /></div>
      <section>
        <h1>Entrar</h1>
        <p>Bem-vindo à <b>Gestão de Incidentes e Problemas</b></p>
        {opcoes?.google_client_id && (
          <>
            <Script src="https://accounts.google.com/gsi/client" onReady={() => setPronto(true)}
              onError={() => setErro("Não foi possível carregar o login do Google.")} />
            <div ref={botao} className="login-google" />
          </>
        )}
        {opcoes && !opcoes.google_client_id && !opcoes.demo.length && (
          <p className="alerta">O login com Google ainda não foi configurado. Defina GOOGLE_CLIENT_ID no servidor.</p>
        )}
        {!!opcoes?.demo.length && (
          <div className="pilha">
            <p className="ajuda">Ambiente de demonstração, com dados fictícios. Entrar como:</p>
            {opcoes.demo.map((u) => (
              <button key={u.id} className="botao" onClick={() => entrar("demo", { email: u.email })}>
                {u.nome} · {u.perfil}
              </button>
            ))}
          </div>
        )}
        {erro && <p role="alert" className="erro">{erro}</p>}
      </section>
    </main>
  );
}
