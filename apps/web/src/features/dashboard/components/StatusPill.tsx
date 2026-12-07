const labels: Record<string, string> = {
  draft: 'Rascunho', assigned: 'Atribuída', in_progress: 'Em andamento', in_review: 'Em revisão',
  changes_requested: 'Ajustes solicitados', approved: 'Aprovada · aguardando Jira',
  completed: 'Concluída', cancelled: 'Cancelada',
}

export function StatusPill({ state }: { state: string }) {
  return <span className={`status status-${state}`}>{labels[state] || state}</span>
}
