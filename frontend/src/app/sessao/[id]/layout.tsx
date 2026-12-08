import { ModoParticipante } from "@/componentes/participante/ModoParticipante";

/** Toda rota /sessao/[id]/* roda no modo participante, com as preferências dele. */
export default async function LayoutSessao({ children, params }: LayoutProps<"/sessao/[id]">) {
  const { id } = await params;
  return <ModoParticipante sessaoId={id}>{children}</ModoParticipante>;
}
