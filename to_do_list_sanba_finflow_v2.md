# To-Do List d’Exécution — SANBA FinFlow V2

> **Objectif** : Avancer de l’essentiel à l’essentiel (*« pas de client → pas de chantier → pas de contrat »*), en gardant la coordination fluide entre **Gemini**, **Agy** et **Copilot**.  
> **Dernière mise à jour** : `2026-12-30`

---

## Priorité 1 — Nettoyage & Synchronisation (Agy)

- [x] **1. Nettoyage technique immédiat**
  - [x] Supprimer les fichiers npm accidentels à la racine de `src/` : `src/package.json`, `src/package-lock.json`, `src/node_modules` (`cross-env` installé hors de `theme/static_src`).
  - [x] Dans `src/samba_finflow_v2/settings.py` : passer `LANGUAGE_CODE = 'fr-fr'` et `TIME_ZONE = 'Africa/Ouagadougou'`.
  - [x] Retirer les réglages `CRISPY_*` inutilisés (puisque `django-crispy-forms` n’est pas installé).
- [x] **2. Synchronisation des journaux d’intervention**
  - [x] Mettre à jour la section *Points en attente* d’`intervention_agy.md` pour retirer ce qui est déjà livré (`auth_app`, modèle `User` custom, `directeur_app`, HTMX local).
  - [x] Vérifier que `python manage.py check` et `python manage.py test auth_app directeur_app` restent au vert.
- [x] **3. Validation rapide du socle `auth_app`**
  - [x] Vérifier la présence des champs `role`, `telephone`, `photo_profil` et `must_change_credentials` sur `User`.
  - [x] Garder en tête la décision DG en attente : *caisse unique vs sous-caisse dédiée pour les Services hors-chantier*.

---

## Priorité 2 — Envoi asynchrone des identifiants (Celery)

- [x] **Mettre en place `tasks.py` (Celery) pour l’envoi des e-mails d’identifiants**
  - [x] Configurer/vérifier Celery + Redis dans le projet (`celery.py`, `__init__.py`, `settings.py`).
  - [x] Créer la tâche asynchrone `send_credentials_email_task(user_id, raw_password, ...)` dans `auth_app/tasks.py` (ou app partagée).
  - [x] Concevoir un template e-mail HTML/texte sobre aux couleurs **SANBA** (`#a80f01`, noir/anthracite, blanc/gris) contenant :
    - Nom / prénom du destinataire.
    - `username` généré automatiquement.
    - Mot de passe temporaire.
    - Lien de connexion + rappel du changement obligatoire à la 1re connexion.
  - [x] Brancher l’appel `.delay(...)` dans :
    - `personnel_create_htmx` (création d’un employé par le DG).
    - *(À réutiliser ensuite lors de la création d’un client avec compte).*
  - [x] Prévoir un mode console/fallback propre en développement local (`EMAIL_BACKEND`).

---

## Priorité 3 — Brique `client_app` (Essentiel avant `chantier_app`)

> **Règle métier** : *« Si pas de client, pas de chantier, pas de contrat. »*

- [x] **1. Modèle `Client` (`client_app/models.py`)**
  - [x] Créer et enregistrer `client_app` dans `INSTALLED_APPS`.
  - [x] Définir le modèle `Client` :
    - `nom` / raison sociale (**obligatoire seul** pour permettre un client « nom seul »).
    - `type_client` (`PARTICULIER`, `PROFESSIONNEL`, `SANS_COMPTE` / ou profil particulier/pro).
    - `telephone`, `email`, `adresse` (**optionnels**).
    - `user` : `OneToOneField` vers `auth_app.User`, **`null=True, blank=True`**, `on_delete=models.SET_NULL` (permet de créer un client sans compte et d’activer son portail plus tard sans recréer ses chantiers).
    - `created_by`, `created_at`, `updated_at`.
  - [x] Lancer `makemigrations client_app` et `migrate`.
- [x] **2. CRUD Client (accessible au DG et à la Secrétaire)**
  - [x] Permissions : restreindre la création/modification/activation portail au **DG** et à la **Secrétaire** (et lecture selon les rôles autorisés).
  - [x] Interface HTMX + Alpine.js (sans redirection inutile, tiroir/modale dans la charte SANBA) :
    - Liste + recherche instantanée + filtre (*Avec compte* / *Sans compte* / *Particulier* / *Pro*).
    - Option **« Créer sans compte »** (fiche client simple, nom seul suffisant).
    - Option **« Créer avec compte portail »** :
      - Génère automatiquement `username` + mot de passe temporaire (`role = Role.CLIENT`, `must_change_credentials = True`).
      - Déclenche l’envoi des identifiants par e-mail via la tâche Celery `tasks.py`.
    - Action **« Activer le portail »** sur un client existant qui n’avait pas encore de compte.
- [x] **3. Espace Client (`ClientDashboardView`)**
  - [x] Créer un mixin de sécurité `ClientRequiredMixin` (vérifie `user.role == Role.CLIENT`, interdit tout accès à l’ERP interne).
  - [x] Implémenter `ClientDashboardView` (CBV) :
    - Vue sobre en lecture seule (aucune visibilité sur les coûts internes, marges ou décaissements).
    - Bloc prêt à accueillir plus tard les chantiers et contrats liés au client.
  - [x] **Changement d’identifiants depuis le dashboard client** :
    - Permettre au client de modifier son `username` et/ou son mot de passe (réutilisation de `ChangeCredentialsForm` et de `ForceCredentialChangeMiddleware` si `must_change_credentials=True`).
- [x] **4. Tests `client_app`**
  - [x] Création client sans compte (nom seul).
  - [x] Création client avec compte (par DG et par Secrétaire) + génération des identifiants + appel tâche Celery.
  - [x] Connexion client → redirection vers `ClientDashboardView` (et `403` sur `/dg/`).
  - [x] Changement d’identifiants client fonctionnel.

---

## Étape suivante (après validation de `client_app`)

- [ ] **Établir le plan stratégique et fonctionnel de `chantier_app`** (lié à `Client`, `Contrat` / avenants, et `Chef de chantier` désigné par le DG).