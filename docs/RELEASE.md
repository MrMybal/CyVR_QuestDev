# Distributions Windows avec CyInstaller

Version : `0.10.0-alpha.2`. Windows x64 / Win32 / DirectX 11 uniquement ; le projet ne fournit pas de compilation Linux. Tout est compilé/testé localement, sans GitHub Actions. Identité Git : configuration habituelle MrMybal avec adresse noreply, sans co-auteur IA.

Correction du dossier : `install.default_dir` est omis pour utiliser `{programs}/{app.name}`, sans changement de parent. `app.name`, raccourcis et désinstallation portent le vrai nom CyVR QuestDev ; `allow_custom_dir` reste vrai. Pour une correction de paquetage seule, réutiliser le binaire validé et son `UI-BUILD.json`, vérifier leur SHA-256 contre la release précédente et régénérer les documents/payloads sans appeler le compilateur. Garder la version applicative et remplacer l’ensemble cohérent de la release. Ne jamais renommer une installation existante ni réécrire ses reçus.

## Préparer et vérifier le moteur

La release amont v0.1.0 de CyInstaller est épinglée à `410d520f2f7298f61f8046b27d1e7ce0f338a37a`. Vérifier le ZIP téléchargé contre son digest GitHub et SHA256SUMS avant extraction/exécution. `.cyinstaller/engine.lock.json` fixe aussi les empreintes CLI/UI et du client C++17. Le dépôt amont peut rester privé : aucun identifiant ne doit entrer dans le produit. Importer le moteur vérifié avec `python tools/setup_cyinstaller.py --source <dossier-vérifié>`.

## Compiler et produire

Installer les prérequis du README, dont Node.js 22+ pour CyDoc, les roues Python verrouillées et les sources de mirroring correspondantes.

```powershell
python tools/build.py --test --build-dir build/windows
python tools/setup_mirroring.py
python tools/package_release.py --output build/releases/staging --cyui <sources-CyUI-épinglées> --build-dir build/windows
python tools/build_installer.py --product build/releases/staging/CyVR_QuestDev-0.10.0-alpha.2-Windows-x64 --output build/releases/v0.10.0-alpha.2
```

Le manifeste impose `signing: {"mode":"github"}`. Ne générer aucune clé et ne passer aucun `--key`. Le builder retire aussi les variables d’environnement de signature. La vérification utilise le dépôt GitHub configuré, HTTPS et SHA-256 ; aucune signature cryptographique ni signature Authenticode n’est annoncée.

Le builder assemble dans un dossier temporaire système court, vérifie les empreintes générées puis copie les assets complets vers la destination. Le staging peut lui aussi être placé dans un nouveau dossier temporaire pour réduire les écritures de petits fichiers sur le volume du projet. Aucun chemin propre à une machine n’est requis.

Le staging contient le vrai binaire reconstruit, Python, Core/MCP, plugins, scrcpy, manuel EN/FR et notices. Il ne contient pas de `_cyinstall/` fabriqué à la main. Le moteur `release` produit le setup `.exe` hors ligne, le payload installé, le portable complet `-portable.zip`, son `-portable-payload.zip`, `cyinstall-win-x64.zip`, `cyinstaller.json`, `update.json` et SHA256SUMS. Ajouter l’archive Source exacte puis compléter les empreintes. Ne publier ni rapports privés, ni clé, ni inventaire Inno, ni ancien updater.

Le setup graphique accepte `--silent --dir <dossier-vide> --log <fichier>` pour les essais locaux ; les options JSON appartiennent à la CLI. Les portables ont un moteur/reçu propres et conservent tout `UserData`. Le ZIP brut du staging est un intermédiaire de build, pas le portable public. Pour une prochaine release gérée, fournir `--previous <update.json-public-précédent>` et aligner version, changelog, binaire, tag et métadonnées.

## Migration et tests

Voir [.cyinstaller/README.md](../.cyinstaller/README.md), `tools/verify_cyinstaller.py`, `tools/verify_cyinstaller_portable.py`, `tools/verify_release.py` et [VALIDATION.md](VALIDATION.md). Utiliser deux vrais exécutables compilés 1.0.0/1.1.0 et de nouveaux dossiers de test sous `build/`. Vérifier installation, refus de destination occupée, intégrité, fermeture/relais/relance, confirmation, récupération, rollback et données conservées. Deux portables déplacés doivent rester indépendants l’un de l’autre et d’une installation classique.

Toutes les anciennes releases publiques jusqu’à 0.9 précèdent CyInstaller. Le prototype local Ed25519 0.10.0-alpha.1 n’est pas un prédécesseur compatible au mode GitHub : les copies ayant adopté cette confiance nécessitent la migration manuelle conservatrice décrite dans le manuel, sans réécriture des reçus.

`--system-temp` conserve les fixtures sur le volume temporaire système et écrit leur emplacement dans le `fixture.json` du dossier de rapport. Pour un hôte chargé, `tools/build.py --test --test-timeout-scale 10` adapte uniquement les délais des fixtures. `tools/verify_cyinstaller_distribution.py --release <release> --output build/<nouveau-rapport> --system-temp --portable-sdk` installe le vrai setup, confirme le démarrage, vérifie la conservation des données et teste Python embarqué, SDK et les 38 outils MCP du portable final. Les tests utilisent exclusivement ADB simulé.

## Publier sans Actions

Examiner les workflows avant chaque push/tag/publication. Utiliser `[skip ci]` ; si nécessaire, désactiver temporairement uniquement le workflow de ce dépôt qui serait déclenché et restaurer exactement son état initial après vérification. Ne déclencher ni workflow de build, ni signature, ni déploiement Pages.

Passer Gitleaks sur les changements, l’historique et les contenus extraits, puis committer. Le Source doit correspondre au commit et au binaire publiés ; archiver CyUI et les sources LGPL de mirroring avec leurs notices. Pousser le commit et le tag, créer une release Alpha avec tous les assets, comparer leurs digests GitHub aux SHA-256 locaux et vérifier les métadonnées. Conserver la visibilité du dépôt. Retirer les anciennes releases expressément autorisées seulement après vérification complète ; ne pas supprimer leurs tags ni l’historique Git.
