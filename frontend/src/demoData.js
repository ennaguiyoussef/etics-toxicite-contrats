export const demoReport = {
  mode: 'demo',
  score_moyen_clauses: 0.8,
  nb_clauses_totales: 10,
  nb_clauses_prioritaires: 2,
  pourcentage_prioritaires: 20,
  niveau_risque_global: 'MODERE',
  top_clauses: [
    {
      id_clause: 'a-01', categorie: 'Garantie · T03 Risque abusif', score: 2, page: 14,
      extrait: 'L’assuré doit déclarer tout sinistre dans les délais indiqués, sous peine de limitation de la garantie.',
      explication: 'La déchéance potentielle sans tenir compte de la cause du retard peut produire un effet disproportionné.',
    },
    {
      id_clause: 'a-02', categorie: 'Garantie · T04 Vulnérabilité', score: 1, page: 18,
      extrait: 'Toute déclaration tardive entraîne la déchéance de garantie, quelle qu’en soit la cause.',
      explication: 'La rédaction ne prévoit pas d’aménagement explicite pour une situation de vulnérabilité.',
    },
  ],
  limites: [
    'Les métriques sont calculées par le module Python à partir des indicateurs T01 à T06.',
    'Données de démonstration générées localement ; elles ne proviennent pas du contrat fourni.',
    'Ce rapport n’est pas un avis juridique.',
  ],
};

const insurers = ['AXA', 'Allianz', 'Generali', 'MAIF'];
const products = ['Habitation', 'Auto', 'Santé', 'Vie'];
const criteria = [
  ['T01', 'Transparence', 24], ['T02', 'Équité', 18], ['T03', 'Abusif', 31],
  ['T04', 'Vulnérabilité', 12], ['T05', 'Données', 16], ['T06', 'Discrimination', 7],
];

export const demoAnalytics = {
  mode: 'demo',
  clauses_par_assureur: insurers.flatMap((assureur, index) => products.map((produit, productIndex) => ({
    assureur, produit, prioritaires: 9 + index * 3 + productIndex * 2, total: 72 + index * 10 + productIndex * 8,
  }))),
  signaux_par_critere: insurers.flatMap((assureur, insurerIndex) => products.flatMap(produit => criteria.map(([critere, label, oui]) => ({
    assureur, produit, critere, label, oui: oui + insurerIndex * 2,
  })))),
  anomalies_par_theme: insurers.flatMap(assureur => products.map((theme, index) => ({
    assureur, produit: theme, theme, anomalies: [42, 31, 24, 17][index],
  }))),
};

export function answerDemoQuestion(question) {
  const waterRelated = /fuite|eau|cave|dégât|degat/i.test(question);
  return {
    mode: 'demo',
    reponse: waterRelated
      ? 'En mode démonstration, la garantie dégâts des eaux est présentée comme incluse. La prise en charge d’une fuite en cave dépend des exclusions, franchises et conditions exactes ; vérifiez-les avant de conclure que le dommage est couvert.'
      : 'Cette réponse de démonstration vous invite à vérifier la garantie concernée, ses exclusions et ses franchises dans les documents contractuels.',
    citations: [{
      source: 'CG (exemple démo)',
      article: waterRelated ? 'Article 5.1 — Dégâts des eaux' : 'Article 4.2 — Étendue des garanties',
      page: waterRelated ? 18 : 12,
    }],
  };
}
