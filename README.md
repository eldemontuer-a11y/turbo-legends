# Turbo Legends Europe

Jeu de drag racing Android développé pour un groupe privé de sept amis.

## Téléchargement et mises à jour

Les versions Android signées seront disponibles dans [Releases](https://github.com/eldemontuer-a11y/turbo-legends/releases). Aucune version n'est encore publiée lors de la configuration initiale.

L'application à partir de la V5.2 vérifie les mises à jour sur GitHub au démarrage ou depuis son menu. Android demande une confirmation pour installer une mise à jour. Ne pas désinstaller l'application entre deux versions afin de conserver les sauvegardes.

## Publication depuis le PC

- Conserver l'identifiant Android `fr.turbolegends.game` et la même clé de signature privée, sauvegardée hors ligne.
- Installer GitHub CLI et se connecter avec `gh auth login --hostname github.com --web`.
- Configurer le dépôt `eldemontuer-a11y/turbo-legends` dans le projet local.
- Lancer `PUBLIER_MISE_A_JOUR.bat` pour compiler et publier une version.
- Convention : tag `v<versionCode>` et fichier `Turbo_Legends_Android.apk` dans chaque release, avec un code de version croissant.

Ce dépôt public sert uniquement à distribuer les APK autorisés à la diffusion. Ne jamais y déposer de clés de signature, jetons, secrets ou données personnelles. Le multijoueur privé utilisera un serveur séparé ; il n'est pas encore disponible.
