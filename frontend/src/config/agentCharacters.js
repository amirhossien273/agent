// Display-only identities for the dedicated Webo agents. Their API kinds, tasks,
// permissions and existing configurable agent names are unchanged.
export const agentCharacters = {
  workflowAgent: { id: 'arco', kind: 'workflow', tone: 'violet' },
  assistant: { id: 'nico', kind: 'content', tone: 'orange' },
  seoAgent: { id: 'zumo', kind: 'seo', tone: 'blue' },
  growthAgent: { id: 'rizo', kind: 'growth', tone: 'mint' },
  strategyAgent: { id: 'pelo', kind: 'strategy', tone: 'teal' },
}

export function characterName(t, key) {
  return t('characterNames.' + agentCharacters[key].id)
}
