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

---

## Points en attente
- Confirmation pour supprimer `src/package.json`, `src/package-lock.json` et `src/node_modules` (installation accidentelle de `cross-env` hors de `theme/static_src`).
- Choix de la prochaine étape : Phase 1 (`auth_app`, modèle `User` custom, rôles, config de base) ou installation locale de HTMX / Alpine.js dans `src/static/vendor/`.
- Décision DG du plan stratégique : caisse unique vs sous-caisse dédiée pour les *Services hors-chantier*.
