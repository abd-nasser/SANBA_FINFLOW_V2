# Journal d'Intervention — Gemini (Coordination Agents Agy & Copilot)

> **Projet** : Refonte ERP + E-commerce (découplé) + Portail Client Optionnel + PWA — **SANBA STRUCTURE METALIQUE ET DECO**  
> **Dernière mise à jour** : `2026-12-29 10:50 GMT` (Ouagadougou, Burkina Faso)  
> **Stack** : Django / HTMX / Alpine.js / Tailwind CSS / Channels / Celery / PyWebPush

---

## 1. Synthèse des Interventions (Horodatées)

### `2026-12-29` — Cadrage Stratégique & Architecture Cible
* **Livrable généré** : `plan_strategique_sanba.md`
* **Décisions actées** :
  * **Charte graphique** : Blanc, Noir/Anthracite, Rouge SANBA, Gris.
  * **Rôles & Gouvernance** : DG en `superuser` opérationnel (arbitrage unique).
  * **Abandon de l'ancien modèle `Personnel` / `Post`** : suppression des risques (`on_delete=CASCADE`) et du mélange auth/RH au profit d'un modèle `User` modulaire.
  * **Séparation stricte ERP / E-commerce** : deux systèmes distincts et **deux caisses séparées** (aucun mélange de soldes).
  * **Clients multi-profils & Portail optionnel** : création de chantier possible avec un client « nom seul » (sans compte) ; portail lecture seule activable plus tard sans recréer le chantier.
  * **Flux Caisse ERP** :
    * Approvisionnement exclusif par **DG** ou **Comptable** avec **historique d'ajout de fonds** obligatoire (auteur, rôle, solde avant/après, source, justificatif).
    * Demande initiée par la **Secrétaire** → Validation/Refus par **DG** ou **Comptable** → Décaissement effectif (décrément atomique du solde).
    * Soumission de rapport par le **bénéficiaire lié** (employé ou secrétaire) **uniquement** si la demande est validée par le DG et décaissée.
    * **Validation unique DG** sur les rapports (*Valider* / *Demander modifications* / *Refuser*). Les dépenses ne sont **comptabilisées** dans le réel du chantier qu'après validation du DG.
  * **Services hors-chantier** : flux dédié (meubles, carreaux, gilets de sécurité) avec rapport spécifique. *(Point en attente de confirmation DG : même caisse opérationnelle vs sous-caisse dédiée).*
  * **Onboarding & UX** : création des comptes employés par le DG, envoi auto des identifiants par e-mail, personnalisation (changement ID/mot de passe + photo de profil), actions groupées (sélection multiple DG sur rapports et décaissements), zéro redirection inutile (modales/drawers HTMX + Alpine).

---

### `2026-12-29` — Support Configuration Tailwind CSS (Windows)
* **Problème diagnostiqué** : `'cross-env' n'est pas reconnu en tant que commande interne ou externe` lors de `python manage.py tailwind start`.
* **Action / Solution fournie** :
  1. Se placer dans `theme/static_src`.
  2. Exécuter `npm install -D cross-env` (ou réinstaller `node_modules` proprement si incomplet).
  3. Relancer `python manage.py tailwind start`.

---

### `2026-12-29` — Génération du Socle `auth_app`
* **Objectif** : Implémenter le modèle `User` étendu, la création du superuser DG, la page de login ERP pro et les vues CRUD HTMX du personnel.
* **Fichiers / Code générés** :
  * `auth_app/models.py` : `Role(TextChoices)` (`DG`, `COMPTABLE`, `SECRETAIRE`, `MAGASINIER`, `COMMERCIAL`, `CHEF_CHANTIER`, `EMPLOYE`, `CLIENT`) + `User(AbstractUser)` avec `role`, `telephone`, `photo_profil`, `must_change_credentials`, `created_at`, `updated_at`, et propriétés `is_interne` / `is_dg`.
  * `auth_app/forms.py` : `PersonnelCreateForm` avec filtrage du rôle `CLIENT`, stylisation Tailwind et génération automatique d'un `username` + mot de passe temporaire (`must_change_credentials = True`).
  * `auth_app/views.py` :
    * `login_erp_view` (filtré sur `is_interne`).
    * `logout_view`.
    * `dg_dashboard_view` (protégé `@user_passes_test(is_dg)`).
    * `personnel_create_htmx`, `personnel_edit_htmx`, `personnel_toggle_active_htmx` (mises à jour partielles HTMX sans redirection).
  * `auth_app/urls.py` : routes nommées sous le namespace `auth_app`.
  * `templates/auth_app/login.html` : design split-screen pro (palette Noir / Blanc / Rouge SANBA / Gris).
* **Consigne de configuration rappelée** : définir `AUTH_USER_MODEL = "auth_app.User"` dans `settings.py` **avant** `makemigrations` / `migrate`, puis créer le superuser DG et lui attribuer `role = Role.DG`.

---

## 2. État des Lieux pour les Agents (Agy & Copilot)

| Composant | Statut | Action attendue / Suite |
| :--- | :--- | :--- |
| `plan_strategique_sanba.md` | ✅ Validé | Utiliser comme source de vérité métier |
| Config Tailwind (`theme`) | ✅ Résolu | Vérifier que le `--watch` tourne sans erreur |
| `auth_app` (Backend + Login) | ✅ Généré | Intégrer dans le projet, migrer et créer le superuser DG |
| Templates Dashboard DG HTMX | ⏳ À faire | Créer `dg_dashboard.html`, `partials/personnel_table.html`, `partials/personnel_form.html` |
| Envoi email identifiants (Celery) | ⏳ À faire | Brancher la tâche d'envoi dans `personnel_create_htmx` |
| Modules Chantiers / Contrats / Services | ⏳ À faire | Prochaine étape après validation d'`auth_app` |
| Module Caisse ERP & Rapports DG | ⏳ À faire | Respecter la validation unique DG et l'historique d'approvisionnement |

---

## 3. Règles Strictes à Respecter par les Agents
1. **Ne jamais mélanger** la caisse ERP et la caisse E-commerce.
2. **Ne jamais supprimer** une opération financière (utiliser des contre-passations motivées).
3. **Ne jamais comptabiliser** une dépense chantier/service tant que le rapport n'est pas au statut `Validé` par le DG.
4. **Toujours privilégier HTMX + Alpine.js** (drawers/modales, retours instantanés) pour éviter les rechargements de pages complets.
5. **Conserver le `TODO` Celery** dans `personnel_create_htmx` pour l'envoi automatique des identifiants par e-mail.

---

*Rapport horodaté généré par Gemini (assistant IA).*