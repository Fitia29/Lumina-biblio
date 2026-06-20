# Nouvelles fonctionnalités ajoutées

## 1. Recherche & catégories (livres)
- Recherche des livres uniquement par **titre** (`library/views.py::book_list`).
- Affichage des livres **groupés par catégorie** sur la page Livres (cartes modernes), en conservant le filtre par catégorie et la recherche.

## 2. Emprunts multiples + date automatique
- `library/forms.py::BorrowingForm` : sélection de 1 à 3 livres via cases à cocher (`ModelMultipleChoiceField`), groupées par catégorie, avec une barre de recherche JS en direct dans `templates/library/borrowing_form.html`.
- La date d'emprunt n'est plus un champ du formulaire : elle est **fixée automatiquement à aujourd'hui** dans `views.borrowing_create`, affichée en lecture seule.
- La limite de 3 emprunts actifs maximum par membre est vérifiée en tenant compte du nombre de livres déjà empruntés **+** ceux sélectionnés dans le formulaire.

## 3. Historique des emprunts
- Nouvelle page `/borrowings/history/` (`views.borrowing_history`, template `borrowing_history.html`) : un bloc par membre avec tous ses emprunts (date d'emprunt, date prévue, date réelle, statut).

## 4. Liste des emprunts : filtre par date
- `views.borrowing_list` accepte maintenant `date_from` / `date_to` en plus de la recherche par membre et du filtre par statut.

## 5. Sanctions + rappels hebdomadaires par e-mail
- Nouveau champ `Borrowing.last_reminder_sent` pour éviter de renvoyer un mail plus d'une fois par semaine.
- Commande `python manage.py send_overdue_reminders` : envoie un e-mail (nom du membre, livres en retard, date prévue) à chaque membre ayant au moins un emprunt en retard, une fois par semaine max, et s'arrête automatiquement dès que tous les livres sont rendus (rien à signaler = pas de mail).
- À planifier avec cron (exemple dans le fichier de la commande) ou un service comme Render Cron Jobs / GitHub Actions scheduled workflow.
- Configurer l'envoi réel via les variables d'environnement `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` (sinon les e-mails sont juste affichés dans la console, pratique en développement).

## 6. Inscription des membres via Google Forms (gratuit, sans API payante)
1. Créer un Google Form avec les champs : Nom, Prénom, Email, Téléphone, Adresse.
2. Lier les réponses à un Google Sheet.
3. Dans le Sheet : *Fichier → Partager → Publier sur le web* → onglet "Réponses" → format **CSV** → copier le lien.
4. Renseigner les variables d'environnement :
   - `GOOGLE_FORM_URL` = lien du formulaire à partager aux membres.
   - `GOOGLE_SHEET_CSV_URL` = lien CSV publié du Sheet.
5. Page **Membres → "Inviter un membre"** (`/members/invite/`) : copier/ouvrir le lien du formulaire, bouton "Importer maintenant", compteur d'inscriptions Google Form + date de la dernière inscription.
6. Import automatique en continu : planifier `python manage.py import_members_from_sheet` toutes les 10 minutes (cron).
- Les membres importés ont `source = "google_form"` (nouveau champ sur `Member`), ce qui permet le compteur affiché dans l'app.

## Migration à appliquer
```bash
python manage.py migrate
```
(la migration `0005_member_source_borrowing_reminder.py` a été écrite à la main car l'environnement de développement n'avait pas accès à Django pour générer `makemigrations` automatiquement — vérifiez-la avant de déployer, puis lancez `migrate`.)
