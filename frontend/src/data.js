export const criteria = [
  { id: 'T01', label: 'Transparence', color: '#290044' },
  { id: 'T02', label: 'Équité', color: '#500071' },
  { id: 'T03', label: 'Clause abusive', color: '#8A2A78' },
  { id: 'T04', label: 'Vulnérabilité', color: '#500071' },
  { id: 'T05', label: 'Données', color: '#8A2A78' },
  { id: 'T06', label: 'Discrimination', color: '#290044' },
];

export const clauses = [
  { id: 'c1', criterion: 'T03', level: 'Élevé', source: 'CG', article: 'Article 12.4', page: 18, quote: '« L’assureur se réserve le droit de modifier unilatéralement les garanties et les franchises à tout moment, sans préavis. »', explanation: 'Cette clause accorde à l’assureur un pouvoir de modification sans mécanisme de notification ni droit de résiliation pour l’assuré.' },
  { id: 'c2', criterion: 'T01', level: 'Modéré', source: 'CG', article: 'Article 16.2', page: 24, quote: '« Le remboursement intervient après application du coefficient contractuel en vigueur. »', explanation: 'Le coefficient mentionné n’est ni défini ni accessible dans les conditions générales transmises.' },
  { id: 'c3', criterion: 'T04', level: 'À surveiller', source: 'CG', article: 'Article 21.1', page: 31, quote: '« Toute déclaration tardive entraîne la déchéance de garantie, quelle qu’en soit la cause. »', explanation: 'L’absence d’exception pour un motif légitime peut pénaliser de manière disproportionnée un assuré vulnérable.' },
  { id: 'c4', criterion: 'T05', level: 'Modéré', source: 'CP', article: 'Article 4 — Données', page: 3, quote: '« Les données de l’assuré peuvent être partagées avec les partenaires de l’assureur. »', explanation: 'Les partenaires destinataires et les finalités de partage ne sont pas précisés dans le document.' },
];

export const insurers = [
  { name: 'AXA', clauses: 82 }, { name: 'Allianz', clauses: 65 }, { name: 'MAIF', clauses: 54 }, { name: 'MMA', clauses: 39 }, { name: 'Generali', clauses: 30 },
];

export const criteriaDistribution = criteria.map((criterion, index) => ({
  name: criterion.id,
  label: criterion.label,
  value: [26, 21, 17, 14, 13, 9][index],
  fill: criterion.color,
}));
