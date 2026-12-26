"use client";

import { Settings, UserRound, Workflow } from "lucide-react";
import { useEffect, useState } from "react";
import { api, mensagem, type Usuario } from "@/lib/api";
import { Campo, Modal, usePainel } from "./base";

export function Perfil({ aoFechar, aoSalvar }: { aoFechar: () => void; aoSalvar: (u: Usuario) => void }) {
  const { usuario, avisar } = usePainel();
  const [nome, setNome] = useState(usuario.nome);
  return (
    <Modal titulo="Perfil" icone={<UserRound />} largura={460} aoFechar={aoFechar}>
      <form className="grade-form" onSubmit={async (e) => {
        e.preventDefault();
        try {
          aoSalvar(await api<Usuario>("/eu", "PATCH", { nome }));
        } catch (e) {
          avisar(mensagem(e), true);
        }
      }}>
        <Campo rotulo="Nome" className="c12">
          <input required minLength={2} maxLength={200} value={nome} onChange={(e) => setNome(e.target.value)} />
        </Campo>
        <Campo rotulo="E-mail" className="c8"><input disabled value={usuario.email} /></Campo>
        <Campo rotulo="Perfil de acesso" className="c4"><input disabled value={usuario.perfil} /></Campo>
        <footer className="rodape-form"><button className="botao primario">Salvar</button></footer>
      </form>
    </Modal>
  );
}

export function Usuarios({ aoFechar }: { aoFechar: () => void }) {
  const { usuario, catalogo, avisar } = usePainel();
  const [busca, setBusca] = useState("");
  const [pagina, setPagina] = useState(1);
  const [dados, setDados] = useState<{ paginas: number; itens: Usuario[] } | null>(null);

  useEffect(() => {
    let atual = true;
    const espera = setTimeout(() => {
      api<NonNullable<typeof dados>>(`/usuarios?${new URLSearchParams({ busca, pagina: String(pagina) })}`)
        .then((d) => atual && setDados(d), (e) => atual && avisar(mensagem(e), true));
    }, 250);
    return () => {
      atual = false;
      clearTimeout(espera);
    };
  }, [busca, pagina, avisar]);

  async function alterar(alvo: Usuario, perfil: string) {
    try {
      const novo = await api<Usuario>(`/usuarios/${alvo.id}`, "PATCH", { perfil });
      setDados((d) => d && { ...d, itens: d.itens.map((u) => (u.id === novo.id ? novo : u)) });
      avisar(`${novo.nome} agora é ${novo.perfil}.`);
    } catch (e) {
      avisar(mensagem(e), true);
    }
  }

  return (
    <Modal titulo="Usuários" icone={<Settings />} largura={560} aoFechar={aoFechar}>
      <input type="search" aria-label="Pesquisar pelo nome" placeholder="Pesquisar pelo nome ou e-mail" value={busca}
        onChange={(e) => { setBusca(e.target.value); setPagina(1); }} />
      <ul className="usuarios">
        {dados?.itens.map((u) => (
          <li key={u.id}>
            <div><b>{u.nome}</b><small>{u.email}</small></div>
            <select aria-label={`Perfil de ${u.nome}`} value={u.perfil} disabled={u.id === usuario.id}
              onChange={(e) => alterar(u, e.target.value)}>
              {catalogo.perfis.map((p) => <option key={p}>{p}</option>)}
            </select>
          </li>
        ))}
      </ul>
      {dados?.itens.length === 0 && <p className="vazio">Ninguém encontrado.</p>}
      {dados && (
        <nav className="paginas" aria-label="Páginas de usuários">
          <button className="botao pequeno" disabled={pagina <= 1} onClick={() => setPagina(pagina - 1)}>Anterior</button>
          <span>Página {pagina} de {dados.paginas}</span>
          <button className="botao pequeno" disabled={pagina >= dados.paginas} onClick={() => setPagina(pagina + 1)}>Próxima</button>
        </nav>
      )}
    </Modal>
  );
}

type Equipe = {
  time: string; azure_ativo: boolean; azure_projeto: string; azure_area: string; azure_tipos: string; emails: string;
};
type Equipes = { azure_configurado: boolean; email_configurado: boolean; equipes: Equipe[] };

export function EquipesConfig({ aoFechar }: { aoFechar: () => void }) {
  const { avisar } = usePainel();
  const [dados, setDados] = useState<Equipes | null>(null);
  useEffect(() => {
    api<Equipes>("/equipes").then(setDados, (e) => avisar(mensagem(e), true));
  }, [avisar]);
  return (
    <Modal titulo="Equipes e integrações" icone={<Workflow />} largura={720} aoFechar={aoFechar}>
      <p className="ajuda">Ao abrir um registro para uma equipe com a integração ativa, um Bug é criado no Azure DevOps.</p>
      {dados && !dados.azure_configurado && (
        <p className="alerta">O servidor ainda não tem as credenciais do Azure DevOps (AZURE_ORG e AZURE_PAT).</p>
      )}
      {dados && !dados.email_configurado && (
        <p className="alerta">O servidor ainda não tem o envio de e-mail configurado (SMTP_HOST e SMTP_REMETENTE).</p>
      )}
      {dados?.equipes.map((e) => <EquipeForm key={e.time} inicial={e} />)}
    </Modal>
  );
}

function EquipeForm({ inicial }: { inicial: Equipe }) {
  const { avisar } = usePainel();
  const [e, setE] = useState(inicial);
  const mudar = (parte: Partial<Equipe>) => setE({ ...e, ...parte });
  return (
    <details className="equipe">
      <summary><b>{e.time}</b><span>{e.azure_ativo ? "Azure ativo" : "Azure inativo"}</span></summary>
      <form className="grade-form" onSubmit={async (ev) => {
        ev.preventDefault();
        try {
          setE(await api<Equipe>(`/equipes/${encodeURIComponent(e.time)}`, "PUT", e));
          avisar(`Equipe ${e.time} salva.`);
        } catch (erro) {
          avisar(mensagem(erro), true);
        }
      }}>
        <label className="marcar c6">
          <input type="checkbox" checked={e.azure_ativo} onChange={(x) => mudar({ azure_ativo: x.target.checked })} />
          Criar Bug automaticamente
        </label>
        <Campo rotulo="Criar para" className="c6">
          <select value={e.azure_tipos} onChange={(x) => mudar({ azure_tipos: x.target.value })}>
            <option value="ambos">Incidentes e problemas</option>
            <option value="incidente">Só incidentes</option>
            <option value="problema">Só problemas</option>
          </select>
        </Campo>
        <Campo rotulo="Projeto" obrigatorio={e.azure_ativo} className="c6">
          <input required={e.azure_ativo} value={e.azure_projeto} onChange={(x) => mudar({ azure_projeto: x.target.value })} />
        </Campo>
        <Campo rotulo="Area Path" className="c6">
          <input value={e.azure_area} placeholder="Projeto\Equipe" onChange={(x) => mudar({ azure_area: x.target.value })} />
        </Campo>
        <Campo rotulo="E-mails de notificação (separados por vírgula)" className="c12">
          <input value={e.emails} onChange={(x) => mudar({ emails: x.target.value })} />
        </Campo>
        <footer className="rodape-form"><button className="botao primario">Salvar equipe</button></footer>
      </form>
    </details>
  );
}
