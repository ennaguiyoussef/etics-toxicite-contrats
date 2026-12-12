# ETICS — Critères d’annotation T01 à T06

**Version : V1.0** 
**Responsable : Imane**  
**Statut : version de référence retenue pour l’implémentation, sur accord de la responsable — validation inter-annotateurs du Gold Standard distincte.**

**Objectif.** Repérer des indices textuels de problèmes éthiques dans des contrats Auto, Habitation, Santé et Vie, sans conclure à leur illégalité. Une clause peut relever de plusieurs critères.

**Convention.** **OUI = 1** : problème défini par le critère ; **NON = 0** : problème non identifié. Examiner la clause *et* les définitions, exceptions et renvois pertinents. Si un contexte essentiel manque, noter **À CLARIFIER** pendant la phase pilote, puis arbitrer avant de figer les étiquettes binaires.

**Lecture des exemples.** « OUI possible » et « NON possible » sont des hypothèses pédagogiques fondées sur des extraits réels, **non des décisions définitivement validées**. Pagination = page physique du PDF.

**Remarque — Référencement des pages :**

Les numéros de page indiqués dans ce codebook correspondent aux pages du fichier PDF, comptées depuis la première page (couverture comprise). Ils peuvent donc être différents des numéros imprimés dans le contrat. Cette convention permet de retrouver facilement les clauses citées dans les documents originaux.

## T01 — Transparence

**Définition :** Une clause pose un problème si une information nécessaire pour comprendre ou appliquer une obligation, un délai ou une prestation reste imprécise malgré le contexte contractuel disponible.

**Question d'annotation :** Peut-on déterminer clairement ce qui est demandé, à quel moment et selon quelles conditions ?

**OUI = 1 :** OUI si un élément déterminant reste non défini après vérification des précisions du contrat.

**NON = 0 :** NON si la clause ou son contexte précise suffisamment les conditions d'application.

**Exemple OUI possible — Vie • Épargne Vie • art. 12.2 • p. PDF 8**

> « ainsi que toute autre pièce que l’assureur se réserve le droit de demander. »

**Pourquoi :** Les justificatifs supplémentaires ne sont pas délimités dans ce passage ; vérifier les autres dispositions du rachat.

**Exemple NON possible — Vie • Épargne Vie • art. 4.2 • p. PDF 4**

> « dans un délai de trente jours calendaires révolus à compter de la date à laquelle il est informé que sa souscription est conclue, c’est-à-dire à la date d’édition des conditions particulières. »

**Pourquoi :** Le délai et son point de départ sont identifiables.

**Remarque :** Un mot général ou une phrase longue n'est pas automatiquement opaque.

## T02 — Déséquilibre

**Définition :** Une clause peut poser problème lorsqu'elle donne à l'assureur un pouvoir important ayant un effet défavorable pour l'assuré, sans limite ni possibilité de réaction pertinente identifiable.

**Question d'annotation :** L'assureur peut-il imposer une décision importante sans protection adaptée pour l'assuré ?

**OUI = 1 :** OUI si pouvoir asymétrique, effet défavorable et absence d'encadrement sont tous observables.

**NON = 0 :** NON si le mécanisme examiné est réellement encadré et ne révèle pas d'asymétrie problématique.

**Exemple OUI possible — Vie • Épargne Vie • art. 9 • p. PDF 7**

> « Au terme du contrat, et à chaque prorogation annuelle, l’assureur peut modifier les frais applicables au contrat. »

**Pourquoi :** Pouvoir de modifier les frais ; le droit de rachat de l'assuré doit être examiné avant confirmation.

**Exemple NON possible — Habitation • Mutuelle de Poitiers • art. 63.A • p. PDF 51**

> « Chacun de nous peut résilier le contrat avant sa date d’expiration normale dans les cas et conditions énumérés dans le tableau ci-après. »

**Pourquoi :** Des droits de résiliation sont prévus pour chaque partie, selon des conditions à consulter.

**Remarque :** Un droit de l'assureur, seul, ne prouve pas le déséquilibre. Les exemples positifs restent à arbitrer.

## T03 — Risque abusif

**Définition :** Une clause présente un risque lorsqu'une erreur, un retard ou un défaut documentaire potentiellement mineur peut entraîner une sanction importante, sans distinction ou exception pertinente identifiable.

**Question d'annotation :** Un manquement possiblement mineur peut-il entraîner une perte importante de droits ?

**OUI = 1 :** OUI si un manquement potentiellement mineur mène à une sanction grave sans limite pertinente.

**NON = 0 :** NON si la conséquence dépend clairement du préjudice, de la gravité ou d'une exception adaptée.

**Exemple OUI possible — Santé • MACSF • art. 6.B • p. PDF 7**

> « Il en est de même en cas de faux documents, faux renseignements ou de l'absence de production de pièces »

**Pourquoi :** Le paragraphe lie aussi l'absence de pièces à la déchéance de tout droit à garantie ; vérifier les exceptions.

**Exemple NON possible — Habitation • MAIF Raqvam • art. 5.2 • p. PDF 4**

> « La déchéance ne peut être opposée à l’assuré que si la société établit que le retard dans la déclaration des circonstances nouvelles lui a causé un préjudice. »

**Pourquoi :** La sanction pour cette déclaration tardive exige un préjudice établi ; la force majeure est aussi prévue.

**Remarque :** Ne jamais attribuer OUI au seul mot « déchéance ».

## T04 — Vulnérabilité

**Définition :** Une clause peut désavantager des personnes fragiles, notamment celles éloignées du numérique, en imposant une démarche inaccessible, plus difficile ou plus coûteuse sans alternative comparable.

**Question d'annotation :** La démarche crée-t-elle un obstacle concret pour un public vulnérable ?

**OUI = 1 :** OUI si une barrière identifiable existe et qu'aucune alternative équivalente n'est prévue.

**NON = 0 :** NON si la démarche reste accessible par un autre canal sans désavantage identifiable.

**Exemple OUI possible — Vie • Épargne Vie • art. 9 • p. PDF 7**

> « 1 gratuit par année civile, puis 15 €. Gratuit en ligne »

**Pourquoi :** Après une opération gratuite, un changement hors ligne peut coûter plus cher que la même démarche en ligne.

**Exemple NON possible — Santé • MACSF • Échanges dématérialisés • p. PDF 11**

> « L'Adhérent peut demander à l’Assureur, à tout moment et par tout moyen, qu’un écrit sur support papier soit utilisé, pour la poursuite de l’envoi des informations et documents relatifs à son contrat d’assurance. »

**Pourquoi :** Le support papier reste disponible pour ces documents.

**Remarque :** La présence d'Internet dans le texte n'établit pas, seule, une vulnérabilité.

## T05 — Données personnelles

**Définition :** Une clause peut poser problème lorsque l'utilisation, le croisement ou le partage de données personnelles est insuffisamment expliqué ou insuffisamment délimité dans les passages disponibles.

**Question d'annotation :** Comprend-on quelles données sont utilisées, dans quel but et avec qui elles sont partagées ?

**OUI = 1 :** OUI si une collecte ou réutilisation étendue reste mal définie malgré les précisions disponibles.

**NON = 0 :** NON si le passage ne présente pas de traitement indéterminé et si son objet est expliqué.

**Exemple OUI possible — Auto • Mon Auto (AXA) • art. 13.1 • p. PDF 72**

> « éventuellement croisées avec celles de partenaires choisis, afin d’améliorer nos produits (recherche et développement), évaluer votre situation ou la prédire (scores d’appétence) et personnaliser votre parcours client (offres et publicités ciblées). »

**Pourquoi :** Croisement et profilage à examiner ; les finalités sont données et les art. 13.2–13.6 apportent des précisions.

**Exemple NON possible — Santé • MACSF • art. 12 • p. PDF 11**

> « L’adhérent/assuré du contrat dispose à tout moment du droit de s’opposer à l’utilisation de ses données à des fins de prospection commerciale, sans avoir à motiver sa demande. »

**Pourquoi :** Cette disposition décrit clairement un droit d'opposition, sans traitement supplémentaire flou.

**Remarque :** Aucun exemple OUI confirmé pour T05 à ce stade ; arbitrage nécessaire.

## T06 — Discrimination

**Définition :** Une clause peut présenter un indice de discrimination si elle désavantage explicitement une catégorie de personnes en raison d'une caractéristique personnelle, sans justification identifiable dans le contrat.

**Question d'annotation :** Une catégorie est-elle défavorisée à cause de l'âge, du handicap ou d'une autre caractéristique personnelle ?

**OUI = 1 :** OUI si caractéristique, désavantage et absence d'explication contractuelle sont identifiés.

**NON = 0 :** NON si la différence est une adaptation justifiée ou n'est pas défavorable.

**Exemple OUI possible — Santé • MACSF • art. 3.A • p. PDF 6**

> « La limite d’âge à l’adhésion est fixée à la veille du 70ème anniversaire pour l’adhérent et/ou de son conjoint, ou co-signataire d’un PACS. »

**Pourquoi :** Exclusion à l'entrée fondée sur l'âge, non expliquée dans cette phrase ; tenir compte de l'art. 4.

**Exemple NON possible — Santé • MACSF • art. 13.B • p. PDF 13**

> « par période de six mois pour les enfants jusqu’à 6 ans en cas d’une mauvaise adaptation de la monture à la morphologie du visage de l’enfant entraînant une perte d’efficacité du verre correcteur. »

**Pourquoi :** L'adaptation de la prise en charge est liée à un besoin décrit.

**Remarque :** Une différence d'âge ne prouve pas une discrimination illégale. Les exemples positifs restent à arbitrer.

## Règles opérationnelles et points de contrôle

Les précisions suivantes explicitent la convention initiale ; elles ne constituent pas des résultats d’arbitrage avec Youssef.

- Pour tout critère, NON signifie absence de problème identifié, y compris lorsque le critère ne s’applique pas à la clause. Ne pas confondre absence de preuve et preuve d’absence.
- T01 : l’imprécision doit affecter la compréhension ou l’application d’un élément déterminant.
- T02 : examiner si le recours, le rachat ou la résiliation encadre réellement le pouvoir et permet une réaction pertinente ; leur simple mention ne suffit pas.
- T03 : distinguer omission ou retard potentiellement mineur de la fraude intentionnelle ; vérifier la sanction et ses limites.
- T04 : identifier un obstacle concret ou un surcoût et vérifier les alternatives ; aucun seuil monétaire universel n’est fixé.
- T05 : examiner les finalités, données et destinataires ensemble ; aucun exemple positif réel n’est déclaré confirmé sans arbitrage.
- T06 : une différence d’âge ne suffit pas seule ; rechercher le désavantage explicite et une éventuelle justification contractuelle.
- Si un contexte essentiel manque, conserver À CLARIFIER dans le travail humain jusqu’à arbitrage. L’interface machine reste binaire : en l’absence d’éléments suffisants pour OUI, retourner NON avec une justification explicite du contexte manquant ; ce verdict ne vaut pas validation humaine.

**Méthode de validation :** tester les mêmes clauses indépendamment avec plusieurs annotateurs, examiner les désaccords, ajuster la V1, puis fixer la Gold Standard avec validation humaine. Les exemples pédagogiques ci-dessus ne doivent pas être réutilisés dans l’échantillon principal d’évaluation.

**Sources originales contrôlées :** `03_Conditions.generales.EpargneVie.pdf` ; `04_CGRaqvamMaif.pdf` ; `05_1516108H_CG_sante_responsable_salarie_hospitalier.pdf` ; `11_conditions-generales-assurance-habitation-mutuelles-de-poitiers.pdf` ; `13_pdf-mon-auto-cg.pdf`.
