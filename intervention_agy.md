# Journal des interventions — AGY (SANBA FinFlow V2)

Ce fichier recense toutes les activités réalisées par l’assistant IA (AGY) sur le projet **SANBA FinFlow V2**. Il est mis à jour à chaque intervention.

---

## 2026-12-29

### 1. Lecture du plan stratégique & état des lieux initial
- **Action** : lecture complète de [plan_strat_gique_refonte_sanba.md](plan_strat_gique_refonte_sanba.md) et inspection de la structure du projet dans `src/` (`settings.py`, `urls.py`, `auth_app/models.py`, `theme/templates/base.html`, `static/`).
- **Constats** :
  - Projet Django 6.0.4 initialisé dans `src/samba_finflow_v2` avec `auth_app` vide et `theme` (`django-tailwind`).
  - `static/` vide.
  - Décision métier en attente côté DG : caisse unique vs sous-caisse dédiée pour les *Services hors-chantier*.

### 2. Finalisation de la configuration `django-tailwind` (v4.5.0 / Tailwind v4.3.0 / DaisyUI 5.8.3)
- **Diagnostic** :
  - `src/theme/static_src/node_modules` absent (dépendances npm non installées).
  - PowerShell bloque `npm.ps1`, mais `shutil.which("npm")` résout bien `C:\Program Files\nodejs\npm.CMD`.
  - `MEDIA_URL` absent dans `settings.py` alors que `urls.py` l’utilise.
  - `package.json` / `package-lock.json` / `node_modules` accidentels à la racine de `src/` (contient uniquement `cross-env` — laissés en place en attente de validation pour suppression).
- **Modifications réalisées** :
  - Exécution de `python manage.py tailwind install` → 91 paquets installés dans `src/theme/static_src/node_modules`.
  - [src/theme/static_src/src/styles.css](src/theme/static_src/src/styles.css) :
    - Désactivation des thèmes DaisyUI par défaut (`themes: false`).
    - Création du thème DaisyUI v5 par défaut `sanba` aligné sur la charte **Blanc / Gris / Noir-anthracite / Rouge SANBA** (`#dc2626`, `#991b1b`, `#18181b`, `#27272a`).
    - Ajout des variables `@theme` (`--color-sanba-red`, `--color-sanba-red-dark`, `--color-sanba-dark`, `--color-sanba-anthracite`).
  - [src/theme/templates/base.html](src/theme/templates/base.html) :
    - Passage à `lang="fr"`, `data-theme="sanba"`, `{% tailwind_css %}`.
    - Ajout des blocs réutilisables `title`, `extra_head`, `content`, `extra_js`.
    - Suppression du contenu de démonstration.
  - [src/samba_finflow_v2/settings.py](src/samba_finflow_v2/settings.py) :
    - Ajout de `MEDIA_URL = 'media/'`.
    - Nettoyage de `STATICFILES_DIRS = [BASE_DIR / "static"]`.
- **Vérifications** :
  - `python manage.py tailwind build` → OK (`src/theme/static/css/dist/styles.css`, **7 876 octets** minifié).
  - Vérification présence dans `styles.css` : `sanba`, `#dc2626`, `--color-primary`, `base-200` → OK.
  - `python manage.py check` → `System check identified no issues (0 silenced).`
  - `python manage.py findstatic css/dist/styles.css` → trouvé dans `src/theme/static/css/dist/styles.css`.

### 3. Création du journal d’interventions
- Création de [intervention_agy.md](intervention_agy.md) à la racine du projet pour tracer toutes les interventions.

### 4. Correction des problèmes dans `settings.py` et `urls.py`
- **Problèmes détectés** :
  - `ImproperlyConfigured` : doublon de `"django_browser_reload"` dans `INSTALLED_APPS` (déclaré en dur puis ré-ajouté sous `if DEBUG:`).
  - `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL` absents (redirection par défaut vers `/accounts/login/` au lieu de `auth_app:login`).
  - Bloc `if settings.DEBUG:` commenté avec `''' ... '''` dans `urls.py` (routes `__reload__/`, médias et statiques locaux désactivées).
  - `import shutil` placé en bas de `settings.py`.
- **Modifications réalisées** :
  - [src/samba_finflow_v2/settings.py](src/samba_finflow_v2/settings.py) :
    - Suppression du doublon `"django_browser_reload"` dans la liste principale `INSTALLED_APPS`.
    - Ajout de `LOGIN_URL = "auth_app:login"`, `LOGIN_REDIRECT_URL = "auth_app:dg_dashboard"`, `LOGOUT_REDIRECT_URL = "auth_app:login"`.
    - Déplacement de `import shutil` en tête de fichier.
  - [src/samba_finflow_v2/urls.py](src/samba_finflow_v2/urls.py) :
    - Décommentage du bloc `if settings.DEBUG:` (`__reload__/`, `MEDIA_URL`, `staticfiles_urlpatterns()`).
- **Vérifications** :
  - `python manage.py check` → `System check identified no issues (0 silenced).`
- **Points signalés (non modifiés)** :
  - `contrat_app` existe dans `src/` mais n’est pas encore dans `INSTALLED_APPS`.
  - Pas de route racine `/` dans `urls.py`.
  - `LANGUAGE_CODE` est encore à `'en-us'` (et `TIME_ZONE` à `'UTC'`).
  - Réglages `CRISPY_*` présents sans `django-crispy-forms` installé.
  - `auth_app/views.py` : redirection identique des deux côtés du ternaire dans `login_erp_view` et templates `auth_app/dg_dashboard.html` / `auth_app/partials/*` à vérifier/créer.

### 5. Refonte premium de la page de connexion (`login.html`)
- **Action** : refonte complète de [src/templates/auth_templates/login.html](src/templates/auth_templates/login.html) héritant de `base.html` (`data-theme="sanba"`).
- **Éléments intégrés** :
  - Layout split plein écran (`lg:grid-cols-12`) aux couleurs SANBA (**Blanc / Gris / Noir-anthracite / Rouge `#dc2626`**), avec version mobile dédiée (bandeau sombre compact + carte blanche).
  - Panneau identité gauche : trame architecturale acier CSS, liseré rouge vertical, monogramme SVG géométrique SANBA, motif charpente métallique discret, 3 piliers métier (*Chantiers*, *Caisse ERP*, *Arbitrage DG*).
  - Formulaire droit : icônes intégrées (zéro CDN externe), conservation du nom d’utilisateur après erreur, alertes Django stylées par niveau (`success`, `warning`, `error`), validation native HTML5.
  - **Toggle d’affichage/masquage du mot de passe** accessible (`aria-pressed`, `aria-label`, icônes œil / œil barré, masquage de l’icône native Edge/IE via `::-ms-reveal`, conservation du focus et du curseur).
  - Indicateur `Verr. Maj. activé` (Caps Lock) et état de chargement (spinner + bouton désactivé à la soumission).
- **Vérifications** :
  - `python manage.py tailwind build` → OK (`src/theme/static/css/dist/styles.css`, **38 208 octets** minifié).
  - `GET /auth/login/` → `200 OK` (`toggle-password` et `caps-lock-warning` présents).

### 6. Intégration du logo officiel (`static/icons/Logo.png`) dans `login.html`
- **Inspection de l’asset** : [src/static/icons/Logo.png](src/static/icons/Logo.png) (`1406×860` RGBA, fond blanc opaque, fin liseré gris de 5 px à gauche, rouge authentique du logo mesuré à `#a80f01`).
- **Modifications réalisées** dans [src/templates/auth_templates/login.html](src/templates/auth_templates/login.html) :
  - Ajout du favicon dynamique (`{% static 'icons/Logo.png' %}`).
  - Remplacement du monogramme SVG temporaire par le logo officiel :
    - Dans un badge blanc élégant (ombre + ring) sur le panneau gauche sombre et sur le bandeau mobile.
    - En version seamless sur fond blanc (au-dessus du titre `Connexion` sur desktop) via `mix-blend-mode: multiply`.
  - Nettoyage visuel du liseré gris gauche de 5 px via `clip-path: inset(0 0 0 1%)` sans modifier le fichier source.
  - Harmonisation de toute la page (glow, liseré vertical, soulignement du titre, icônes piliers, focus ring des champs, bouton CTA) sur le rouge officiel **`#a80f01`** (hover `#850c01`).
- **Vérifications** :
  - `python manage.py tailwind build` → OK.
  - `python manage.py findstatic icons/Logo.png` → trouvé dans `src/static/icons/Logo.png`.
  - `GET /` (`reverse('auth_app:login')`) → `200 OK` (4 occurrences `/static/icons/Logo.png`, `#a80f01` présent) et `GET /static/icons/Logo.png` → `200 OK`.

### 7. Intégration d’HTMX (local) et Alpine.js (CDN) dans `base.html`
- **Vérification** : [src/static/js/htmx.min.js](src/static/js/htmx.min.js) présent (51 250 octets).
- **Modifications réalisées** :
  - [src/theme/templates/base.html](src/theme/templates/base.html) :
    - Chargement local de HTMX : `{% static 'js/htmx.min.js' %}` (`defer`).
    - Chargement d’Alpine.js via CDN : `https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js` (`defer`, après HTMX).
    - Ajout de `[x-cloak] { display: none !important; }` pour éviter le flash des modales/tiroirs Alpine.
    - Ajout de `hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'` sur `<body>` pour transmettre automatiquement le jeton CSRF sur toutes les requêtes HTMX.
    - Centralisation du favicon SANBA (`{% static 'icons/Logo.png' %}`) dans `base.html`.
  - [src/templates/auth_templates/login.html](src/templates/auth_templates/login.html) : suppression du doublon de balise `<link rel="icon">`.
- **Vérifications** :
  - `python manage.py findstatic js/htmx.min.js` → trouvé.
  - `GET /` → `200 OK` (HTMX local, CDN Alpine, `hx-headers` CSRF et `[x-cloak]` présents) et `GET /static/js/htmx.min.js` → `200 OK`.

### 8. Création du Dashboard Direction Générale (`dg_dashboard`) & CRUD personnel HTMX
- **Harmonisation backend** :
  - [src/auth_app/views.py](src/auth_app/views.py) :
    - Unification des chemins de partiels vers `partials/auth/personnel_table.html` et `partials/auth/personnel_form.html` (correction de l’incohérence `auth_app/partials/...` vs `partials/auth/...`).
    - Factorisation via `_personnel_context()` (`total_employes`, `total_actifs`, `total_inactifs`, `total_pending_creds`, `roles_internes`).
    - Protection explicite `exclude(role=Role.CLIENT)` sur `personnel_edit_htmx` et `personnel_toggle_active_htmx`.
    - Retour `422` sur formulaire d’édition invalide et en-têtes `HX-Trigger` JSON (`closeModal`, `showToast`) sur création, modification et bascule de statut.
    - Simplification du `redirect("auth_app:dg_dashboard")` dans `login_erp_view`.
  - [src/auth_app/forms.py](src/auth_app/forms.py) : styles SANBA (`sanba-input`, `#a80f01`) + placeholders français + affichage console du mot de passe uniquement à la création.
- **Templates créés** :
  - [src/templates/auth_templates/dg_dashboard.html](src/templates/auth_templates/dg_dashboard.html) :
    - Sidebar sombre anthracite responsive (logo SANBA officiel en badge blanc, sections *Direction*, *Opérations*, *Finances ERP* alignées sur le plan stratégique, carte profil DG + déconnexion).
    - Topbar sticky avec date et CTA *Nouveau collaborateur*.
    - 4 cartes KPI mises à jour en temps réel via `hx-swap-oob="true"` (*Effectif total*, *Actifs*, *Inactifs*, *1re connexion*).
    - Recherche instantanée, filtre par rôle et filtre par statut (`Tous` / `Actifs` / `Inactifs`) via Alpine.js (persistants après les swaps HTMX).
    - Modale création/édition Alpine + HTMX (gabarit vierge `<template>`, gestion `422` via `htmx:beforeSwap`, fermeture auto via `HX-Trigger: closeModal` et `Escape`) + système de toasts.
  - [src/templates/partials/auth/personnel_table.html](src/templates/partials/auth/personnel_table.html) : tableau moderne avec avatars/initiales, badges de rôle sobres (charte SANBA), statut, indicateur *1re connexion*, actions *Modifier* / *Activer–Désactiver*, compteurs OOB et bannière **identifiants temporaires générés** avec boutons *Copier*.
  - [src/templates/partials/auth/personnel_form.html](src/templates/partials/auth/personnel_form.html) : formulaire réutilisable création/édition avec erreurs par champ, en-tête membre en mode édition et spinner HTMX.
- **Vérifications** :
  - `python manage.py tailwind build` → OK.
  - `python manage.py check` → `System check identified no issues (0 silenced).`
  - Test fonctionnel complet en transaction annulée (aucune pollution de `db.sqlite3`) :
    - `GET /dg/` non authentifié → `302 /?next=/dg/`.
    - `GET /dg/` authentifié DG → `200 OK`.
    - `POST /personnel/create/` valide → `200 OK` (OOB KPI + bannière identifiants + `HX-Trigger`).
    - `POST /personnel/create/` rôle `CLIENT` → `422`.
    - `GET` / `POST /personnel/<pk>/edit/` → `200 OK` (`HX-Trigger`).
    - `POST /personnel/<pk>/toggle/` → `200 OK` (`is_active` basculé).

### 9. Déplacement de `dg_dashboard.html` vers `directeur_templates/`
- **Action** : déplacement de `dg_dashboard.html` de `src/templates/auth_templates/` vers [src/templates/directeur_templates/dg_dashboard.html](src/templates/directeur_templates/dg_dashboard.html) (remplacement du fichier vide existant, suppression du doublon dans `auth_templates/`).
- **Mise à jour vue** : [src/auth_app/views.py](src/auth_app/views.py) pointe désormais sur `"directeur_templates/dg_dashboard.html"`.
- **Vérification** : `GET /dg/` (DG connecté, transaction annulée) → `200 OK` avec `directeur_templates/dg_dashboard.html`.

---

## 2026-12-30

### 10. Changement d'identifiants par l'utilisateur connecté (branche `features/change_credentials`)
- **Modifications backend** :
  - [src/auth_app/forms.py](src/auth_app/forms.py) : ajout de `ChangeCredentialsForm` (changement de `username` et/ou mot de passe avec validation unicité insensible à la casse, vérification obligatoire du mot de passe actuel, `validate_password`, refus de réutiliser le mot de passe temporaire à la 1re connexion, refus des soumissions sans changement en mode volontaire, messages d'erreur en français).
  - [src/auth_app/middleware.py](src/auth_app/middleware.py) : ajout de `ForceCredentialChangeMiddleware` redirigeant les utilisateurs internes ayant `must_change_credentials=True` vers `auth_app:change_credentials` (avec support `HX-Redirect` pour HTMX, tout en exemptant `logout`, `login`, `admin`, `static`, `media` et `__reload__`).
  - [src/auth_app/views.py](src/auth_app/views.py) : ajout de `_post_login_redirect()` (évite la boucle de redirection pour les non-DG et force la redirection 1re connexion) et de `change_credentials_view` (`@login_required`, `update_session_auth_hash` pour garder la session active).
  - [src/auth_app/urls.py](src/auth_app/urls.py) : route `mon-compte/identifiants/` (`auth_app:change_credentials`).
  - [src/samba_finflow_v2/settings.py](src/samba_finflow_v2/settings.py) : enregistrement de `auth_app.middleware.ForceCredentialChangeMiddleware`.
- **Templates & UI** :
  - [src/templates/auth_templates/change_credentials.html](src/templates/auth_templates/change_credentials.html) : page dédiée alignée sur la charte SANBA (`#a80f01`, noir/anthracite, blanc/gris) gérant le mode *1re connexion obligatoire* et le mode *modification volontaire* (toggles visibilité mot de passe, détection Caps Lock, indicateur de correspondance en direct, spinner).
  - [src/templates/directeur_templates/dg_dashboard.html](src/templates/directeur_templates/dg_dashboard.html) : ajout du lien icône *Mes identifiants* dans la carte profil de la sidebar.
- **Tests & Vérifications** :
  - [src/auth_app/tests.py](src/auth_app/tests.py) : 14 tests couvrant le middleware, les redirections, la 1re connexion forcée, les modifications volontaires (identifiant seul, mot de passe seul, doublon insensible à la casse, mot de passe erroné, no-op, non-correspondance, client bloqué) et le lien dans `dg_dashboard`.
  - `python manage.py tailwind build` → OK.
  - `python manage.py check` → `System check identified no issues (0 silenced).`
  - `python manage.py test auth_app` → `Ran 14 tests ... OK`.

### 11. Refactorisation de `dg_dashboard_view` en CBV dans `directeur_app`
- **Création dans `directeur_app`** :
  - [src/directeur_app/views.py](src/directeur_app/views.py) : ajout de `DGRequiredMixin` (`LoginRequiredMixin`, `UserPassesTestMixin` vérifiant `is_dg` — redirection login pour anonymes, `403` pour non-DG authentifiés) et `DGDashboardView(DGRequiredMixin, TemplateView)`.
  - [src/directeur_app/urls.py](src/directeur_app/urls.py) : namespace `directeur_app`, route `""` → `dg_dashboard`.
  - [src/directeur_app/tests.py](src/directeur_app/tests.py) : 4 tests CBV (résolution `/dg/`, anonyme → `302`, non-DG → `403`, DG → `200` + contexte/KPI).
- **Mise à jour des références & nettoyage** :
  - [src/samba_finflow_v2/urls.py](src/samba_finflow_v2/urls.py) : montage de `path('dg/', include('directeur_app.urls', namespace='directeur_app'))`.
  - [src/auth_app/views.py](src/auth_app/views.py) : suppression de `dg_dashboard_view`, exposition de `get_personnel_context()` et mise à jour des redirections vers `directeur_app:dg_dashboard`.
  - [src/auth_app/urls.py](src/auth_app/urls.py) : suppression de l'ancienne route `dg/`.
  - [src/samba_finflow_v2/settings.py](src/samba_finflow_v2/settings.py), [src/templates/auth_templates/change_credentials.html](src/templates/auth_templates/change_credentials.html), [src/templates/directeur_templates/dg_dashboard.html](src/templates/directeur_templates/dg_dashboard.html) et [src/auth_app/tests.py](src/auth_app/tests.py) : bascule vers `directeur_app:dg_dashboard`.
- **Vérifications** :
  - Aucune référence résiduelle à `auth_app:dg_dashboard` ou `dg_dashboard_view`.
  - `python manage.py check` → `System check identified no issues (0 silenced).`
  - `python manage.py test auth_app directeur_app` → `Ran 18 tests ... OK`.

### 12. Priorité 1 — Nettoyage & Synchronisation ([to_do_list_sanba_finflow_v2.md](to_do_list_sanba_finflow_v2.md))
- **Nettoyage technique** :
  - Suppression de `src/package.json`, `src/package-lock.json` et `src/node_modules` (installation accidentelle de `cross-env` hors de `theme/static_src`).
  - [src/samba_finflow_v2/settings.py](src/samba_finflow_v2/settings.py) : `LANGUAGE_CODE = 'fr-fr'`, `TIME_ZONE = 'Africa/Ouagadougou'`, suppression des réglages `CRISPY_*` inutilisés.
- **Validation du socle `auth_app`** :
  - Champs `role`, `telephone`, `photo_profil` et `must_change_credentials` confirmés présents à la fois sur le modèle `User` et dans la table SQLite (`MISSING_MODEL: []`, `MISSING_DB: []`).
- **Vérifications** :
  - `python manage.py tailwind build` → OK (build autonome depuis `theme/static_src`).
  - `python manage.py check` → `System check identified no issues (0 silenced).`
  - `python manage.py test auth_app directeur_app` → `Ran 18 tests in 87.971s — OK`.

### 13. Priorité 2 — Configuration Celery + Redis & tâche e-mail d'identifiants (branche `features/change_credentials`)
- **Dépendances installées** dans `sanba_v2` : `celery==5.7.0`, `redis==8.2.1` (broker `redis://localhost:6379/0` actif).
- **Configuration Celery & Email** :
  - [src/samba_finflow_v2/celery.py](src/samba_finflow_v2/celery.py) et [src/samba_finflow_v2/__init__.py](src/samba_finflow_v2/__init__.py) : instance Celery `samba_finflow_v2` + `autodiscover_tasks()`.
  - [src/samba_finflow_v2/settings.py](src/samba_finflow_v2/settings.py) : réglages `CELERY_*`, `SITE_BASE_URL` et `EMAIL_*` pilotés par variables d'environnement avec fallback `console.EmailBackend` en `DEBUG`.
- **Tâche & templates e-mail** :
  - [src/auth_app/tasks.py](src/auth_app/tasks.py) : tâche `@shared_task(bind=True, max_retries=3, default_retry_delay=60)` `send_credentials_email_task(user_id, raw_password, login_url=None)`, réutilisable pour le personnel interne **et** le Portail Client (skip propre si utilisateur introuvable ou sans e-mail, retry sur `SMTPException`/`OSError`).
  - [src/templates/emails/credentials_welcome.txt](src/templates/emails/credentials_welcome.txt) et [src/templates/emails/credentials_welcome.html](src/templates/emails/credentials_welcome.html) : e-mail sobre aux couleurs SANBA (`#a80f01`, noir/anthracite, blanc/gris) avec nom, identifiant, mot de passe temporaire, lien de connexion et rappel de changement obligatoire à la 1re connexion.
- **Branchement vue** :
  - [src/auth_app/views.py](src/auth_app/views.py) : appel `send_credentials_email_task.delay(...)` dans `personnel_create_htmx` uniquement si `user.email` est renseigné, avec résilience si Redis est indisponible (toast `warning`, pas d'erreur 500).
- **Tests & Vérifications** :
  - [src/auth_app/tests.py](src/auth_app/tests.py) : +6 tests `CredentialsEmailTaskTests` (HTML/texte interne, client portail, e-mail/utilisateur absent, enqueue Celery, skip sans e-mail, résilience panne broker).
  - `TASK_REGISTERED: True`, `REDIS_PING: True`.
  - `python manage.py check` → `System check identified no issues (0 silenced).`
  - `python manage.py test auth_app directeur_app` → `Ran 24 tests in 111.589s — OK`.

### 14. Priorité 3 — Brique `client_app` (branche `features/clients`)
- **Modèle, service & formulaire** :
  - [src/client_app/models.py](src/client_app/models.py) : `TypeClient` (`PARTICULIER`, `PROFESSIONNEL`) + modèle `Client` (`nom` obligatoire seul, `telephone`/`email`/`adresse` optionnels, `user` `OneToOneField(SET_NULL, null=True, blank=True)`, `created_by`, `created_at`, `updated_at`, propriété `has_portal`).
  - [src/client_app/admin.py](src/client_app/admin.py) : enregistrement de `Client` dans l'admin Django.
  - [src/client_app/services.py](src/client_app/services.py) : `provision_client_portal_account(client)` (création atomique `User(role=CLIENT, must_change_credentials=True)` avec identifiant unique) et `enqueue_client_credentials_email(...)` (appel Celery `send_credentials_email_task.delay` avec repli gracieux si Redis indisponible).
  - [src/client_app/forms.py](src/client_app/forms.py) : `ClientForm` avec option `activer_portail` à la création uniquement.
  - Migration `client_app.0001_initial` générée et appliquée.
- **Vues CBV, URLs & Intégration `auth_app`** :
  - [src/client_app/views.py](src/client_app/views.py) : `ClientManagerRequiredMixin` (`DG` + `Secrétaire`), `ClientRequiredMixin` (`CLIENT` uniquement), `ClientListView`, `ClientCreateHTMXView`, `ClientEditHTMXView`, `ClientActivatePortalHTMXView`, `ClientDashboardView` (lecture seule).
  - [src/client_app/urls.py](src/client_app/urls.py) monté sur `/clients/` dans [src/samba_finflow_v2/urls.py](src/samba_finflow_v2/urls.py).
  - [src/auth_app/middleware.py](src/auth_app/middleware.py) : `ForceCredentialChangeMiddleware` étendu aux comptes `CLIENT`.
  - [src/auth_app/views.py](src/auth_app/views.py) : connexion et `change_credentials_view` ouverts aux comptes `CLIENT` ; redirections post-login/post-activation (`DG` → `directeur_app:dg_dashboard`, `Secrétaire` → `client_app:client_list`, `CLIENT` → `client_app:client_dashboard`).
- **Templates UI** :
  - [src/templates/client_templates/client_list.html](src/templates/client_templates/client_list.html), [src/templates/partials/client/client_table.html](src/templates/partials/client/client_table.html) et [src/templates/partials/client/client_form.html](src/templates/partials/client/client_form.html) (HTMX + Alpine, KPIs OOB, bannière identifiants avec boutons *Copier*, action *Activer le portail*).
  - [src/templates/client_templates/client_dashboard.html](src/templates/client_templates/client_dashboard.html) (Portail Client lecture seule avec lien *Mes identifiants* et bloc prêt pour `chantier_app`).
  - [src/templates/directeur_templates/dg_dashboard.html](src/templates/directeur_templates/dg_dashboard.html) : lien *Clients* activé dans la sidebar.
  - [src/templates/auth_templates/change_credentials.html](src/templates/auth_templates/change_credentials.html) : boutons de retour adaptés par rôle (`DG`, `Secrétaire`, `CLIENT`).
- **Tests & Vérifications** :
  - [src/client_app/tests.py](src/client_app/tests.py) : 9 tests (contrôle d'accès, création nom seul, création avec portail + Celery, résilience broker, activation ultérieure + anti-doublon, édition, parcours login client + changement forcé + isolation `403`, lien depuis `dg_dashboard`).
  - [src/auth_app/tests.py](src/auth_app/tests.py) : mise à jour des assertions de redirection (`SECRETAIRE` → `/clients/`, accès `CLIENT` à `/mon-compte/identifiants/`).
  - `python manage.py makemigrations client_app && python manage.py migrate` → OK.
  - `python manage.py tailwind build` → OK.
  - `python manage.py check` → `System check identified no issues (0 silenced).`

---

## Points en attente
- Décision DG du plan stratégique : caisse unique vs sous-caisse dédiée pour les *Services hors-chantier*.
- Étape suivante (`to_do_list_sanba_finflow_v2.md`) : plan stratégique et fonctionnel de `chantier_app` (lié à `Client`, `Contrat` / avenants, et `Chef de chantier`).
- Enregistrer `contrat_app` dans `INSTALLED_APPS` le moment venu (avec `chantier_app`).
