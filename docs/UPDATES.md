# Mises à jour CyInstaller

Le manuel utilisateur EN/FR est dans `.CyDocBuild/manual/*/updates.md`, avec les mêmes ancres pour l’app et l’export web. La release 0.10.0-alpha.2 utilise explicitement `signing.mode: github` : GitHub, HTTPS, SHA-256, sans signature éditeur ni clé. Aucun jeton n’est embarqué.

- Installation classique : défaut `%LOCALAPPDATA%/Programs/CyVR QuestDev`, autre emplacement accessible au choix. Données conservées sous `%LOCALAPPDATA%/CyVR/QuestDev`, configuration connue copiée une seule fois dans `config`. Une cible ancienne occupée nécessite sauvegarde et désinstallation vérifiée avant le setup ; ne pas ajouter de suffixe pour la contourner.
- Portable officiel : extraire le `-portable.zip` complet ; état du moteur local et données dans `UserData`. Déplacer l’ensemble fermé ; aucune copie voisine ou installation globale n’est sélectionnée par identifiant.
- Le `-portable-payload.zip` est destiné aux mises à jour et doit aussi être publié.
- Les mises à jour, startup/confirm, fermeture normale, relance et rollback sont délégués au moteur de la copie. Le programme conserve ses données et refuse une fermeture pendant une opération utilisateur active.
- Le prototype local 0.10.0-alpha.1 n’a pas été publié. Les copies Ed25519 ou root ne peuvent pas revenir au mode GitHub par une mise à jour ordinaire : sauvegarde, désinstallation standard conservant les données et nouveau setup, ou nouvelle archive portable séparée avec transfert explicite. Aucun reçu de confiance n’est modifié pour contourner la règle.

Contrat, paquetage et vérifications : [.cyinstaller/README.md](../.cyinstaller/README.md). Publication locale sans Actions : [RELEASE.md](RELEASE.md). Les nouvelles releases en ligne exigent des assets accessibles sans authentification.
