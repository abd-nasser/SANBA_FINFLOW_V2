# Plan Stratégique de Refonte — SANBA STRUCTURE METALIQUE ET DECO

Ce document synthétise les décisions métier, l’architecture cible, les rôles, les flux financiers et la feuille de route de refonte de la plateforme **SANBA STRUCTURE METALIQUE ET DECO** (ERP métier + PWA + séparation E-commerce).  
Il sert de **source de vérité fonctionnelle et technique** (sans code) pour cadrer l’implémentation.

---

## 1. Vision & Principes Directeurs

* **Repartir sur une base saine** : abandon de l’ancien modèle `Personnel` / `Post` trop rigide (`on_delete=CASCADE`, mélange auth/RH) au profit d’une architecture modulaire neuve.
* **Séparation stricte ERP / E-commerce** : deux systèmes distincts et **deux caisses séparées**. Les encaissements e-commerce ne doivent jamais être mélangés à la trésorerie opérationnelle de l’ERP.
* **Source de vérité unique** : séparation nette entre l’authentification (`User`), les entités internes (`Employé`/`Poste`) et les entités externes (`Client` chantier ou acheteur).
* **Zéro friction terrain** : un chantier peut être créé avec un client « nom seul » (sans compte ni mot de passe).
* **Charte graphique unifiée** : **Blanc**, **Gris**, **Noir/anthracite**, **Rouge SANBA** (abandon des anciens codes bleu/vert).

---

## 2. Stack Technique Cible

| Couche | Technologies | Rôle |
| :--- | :--- | :--- |
| **Backend** | Django | Logique métier, ORM, permissions, services/workflows |
| **Frontend dynamique** | HTMX + Alpine.js | Fragments réactifs, filtres, modales, états locaux |
| **UI / Design System** | Tailwind CSS + DaisyUI | Interface mobile-first, palette Blanc / Gris / Noir / Rouge |
| **Temps réel** | Django Channels + Redis | Mise à jour des files de validation et du solde de caisse |
| **Asynchrone** | Celery + Redis | Génération PDF, traitements d’images, relances, envois push |
| **Notifications & PWA** | PyWebPush + Service Worker | Alertes ciblées par rôle, accès rapide mobile |

---

## 3. Utilisateurs, Rôles & Gouvernance

* **Directeur Général (DG — Superuser)** : accès total, création des chantiers et choix du chef de chantier, approvisionnement de la caisse, validation/refus des décaissements, **validation unique des rapports de dépenses** (*Valider* / *Demander modifications* / *Refuser*).
* **Comptable** : approvisionnement de la caisse, validation/refus des demandes de décaissement, consultation/audit/exports des rapports (sans double validation bloquante sur les rapports).
* **Secrétaire / Caissière** : initiation des demandes de décaissement, gestion courante. Peut soumettre un rapport de dépenses **uniquement** si une demande de décaissement lui est personnellement assignée, validée par le DG et décaissée.
* **Chef de chantier** : assigné par le DG à la création d’un chantier, suivi terrain, rapports de dépenses liés à ses décaissements.
* **Employé / Poseur / Responsable de service** : consultation des missions, soumission des rapports de dépenses liés à ses décaissements (chantier ou service hors-chantier).
* **Magasinier / Commercial** : gestion du catalogue, des stocks et des devis.
* **Clients (multi-profils)** :
  * *Particulier* ou *Professionnel / BTP / Architecte* avec portail client **optionnel** (lecture seule sur l’avancement, les notifications et le contrat).
  * *Client « nom seul » (sans compte)* : aucun accès portail requis pour ouvrir et exécuter un chantier.

---

## 4. Architecture Fonctionnelle & Modèles Conceptuels

### 4.1 Identité & Clients
* **Compte Utilisateur (`User`)** : authentification unique avec séparation stricte `INTERNE` vs `CLIENT` (et rotation obligatoire du mot de passe temporaire).
* **Fiche Client (`Client`)** : **nom obligatoire seul** ; téléphone/WhatsApp, email, type (particulier/pro) et lien `User` **optionnels** (activable plus tard sans recréer le chantier).

### 4.2 Chantiers & Contrats (Flux Standard)
* **Chantier** : pivot opérationnel lié à **1 Client**, **1 Contrat** (et avenants éventuels) et **1 Chef de chantier** (choisi par le DG à la création).
* **Contrat** : porte le périmètre, les jalons, les documents et l’état visible côté portail client (si activé).
* **Confidentialité portail client** : jamais d’accès aux marges, coûts d’achat ni décaissements internes.

### 4.3 Services Hors-Chantier (Évolution Métier)
* Prestations hors-chantier : confection de meubles, carreaux, gilets de sécurité, etc.
* **Flux dédié** : `Client` + `Type de service` + `Employé assigné` → demande de décaissement rattachée au service → **rapport spécifique au service** (distinct du rapport chantier).

---

## 5. Workflows Financiers & Trésorerie (Caisse ERP)

### 5.1 Approvisionnement & Historique des Fonds
* Seuls le **DG** et le **Comptable** peuvent approvisionner la caisse.
* **Historique obligatoire d’ajout de fonds** :
  * Auteur explicite (**DG** ou **Comptable**) + rôle capturé au moment de l’action.
  * Caisse ciblée, montant, source/origine (espèces, virement, chèque, apport).
  * **Solde avant / Solde après**, référence de pièce/justificatif, note, horodatage.
  * Aucune suppression brute : toute correction passe par une contre-passation/annulation motivée.

### 5.2 Cycle des Décaissements
1. **Demande** : initiée par la **Secrétaire** (bénéficiaire + montant + motif + rattachement *Chantier* ou *Service*). Aucun impact sur le solde.
2. **Décision** : **Valider** ou **Refuser** par le **DG** ou le **Comptable** (motif obligatoire en cas de refus).
3. **Décaissement effectif** : décrémente le solde de manière atomique (garde-fou anti-solde négatif).
4. **Annulation après décaissement** : par contre-passation uniquement (recrédit de la caisse).

### 5.3 Rapports de Dépenses & Comptabilisation (Validation Unique DG)
* **Règle d’éligibilité universelle** : un utilisateur (**employé** ou **secrétaire**) peut soumettre un rapport **uniquement** si `beneficiaire == utilisateur_connecte` **ET** `demande validée par le DG` **ET** `fonds décaissés`.
* **Pas de double validation** : le rapport soumis passe directement sous l’**arbitrage unique du DG** :
  * **Valider** : les dépenses du rapport deviennent **comptabilisées** dans le coût réel du chantier (ou du service) et déclenchent le calcul d’écart (`montant_decaisse - total_valide`).
  * **Demander des modifications** : retour au bénéficiaire avec commentaire précis ; re-soumission avec historique.
  * **Refuser** : motif obligatoire ; **aucune comptabilisation** dans le coût réel du chantier.
* **Distinction comptable** : séparer clairement les sommes *Décaissées (trésorerie)* des sommes *Validées/Comptabilisées (coût réel)* et des rapports *En attente / À corriger*.

---

## 6. Stratégie PWA & Notifications Temps Réel

* **Channels (temps réel)** : rafraîchissement des compteurs, files de validation et soldes de caisse sans rechargement.
* **Celery + PyWebPush (push ciblé)** :
  * Nouvelle demande de décaissement → DG & Comptable.
  * Décaissement validé/refusé/effectué → Secrétaire & Bénéficiaire.
  * Affectation à un chantier ou un service → Chef de chantier / Employé.
  * Rapport : *Modification demandée*, *Validé* ou *Refusé* → Bénéficiaire (et Comptable en visibilité si régularisation).
  * Client (portail activé uniquement) → jalons et mises à jour marqués *visibles client*.

---

## 7. Feuille de Route par Phases

1. **Phase 1 — Socle & Modèles Neufs** : authentification `INTERNE`/`CLIENT`, rôles, fiches `Client`, `Chantier`, `Contrat`, `Service`.
2. **Phase 2 — Caisse & Traçabilité** : caisse ERP isolée de l’e-commerce, historique d’approvisionnement (`DG`/`Comptable`), décaissements et contre-passations.
3. **Phase 3 — Rapports & Arbitrage DG** : soumission liée au bénéficiaire, validation unique DG (*Valider* / *Modifier* / *Refuser*), comptabilisation chantier uniquement après validation.
4. **Phase 4 — Temps Réel, Analytics & PWA** : intégration Channels/Celery/PyWebPush, tableaux de bord (engagé vs comptabilisé), portail client optionnel.

---

## 8. Décisions en Attente (Validation DG)

* **Caisse des services hors-chantier** : confirmer si les décaissements *Services* (meubles, carreaux, gilets de sécurité) utiliseront la **même caisse opérationnelle** que les chantiers ou une **sous-caisse / enveloppe dédiée**. *(Conception recommandée : prévoir un axe d’imputation `Chantier` vs `Service` et un identifiant de caisse paramétrable).*

---

*Plan stratégique rédigé par Gemini.*

## Mise à jour — Onboarding, UX & Actions groupées DG

- **Création de comptes employés** : le DG (superuser) crée le compte ; identifiants générés automatiquement et envoyés par e-mail. Après connexion, l'employé peut modifier son identifiant/mot de passe et personnaliser son profil (dont la photo de profil).
- **Fluidité & anti-friction** : limiter les redirections et rechargements complets au profit de vues partielles, tiroirs/modales et mises à jour en direct (HTMX, Alpine.js, Channels, PWA).
- **Sélection multiple DG** : cases à cocher et barre d'actions groupées sur la liste des **rapports de dépenses** et sur la liste des **demandes de décaissement**, avec motif obligatoire sur refus et journal d'audit individuel par élément traité.

*Document préparé et mis à jour par Gemini (assistant IA).*