---
id: updates
title: Installer, mettre à jour et récupérer avec CyInstaller
description: Mettez à jour installations et copies portables via GitHub Releases en conservant vos fichiers.
section: Préférences
parent: settings
order: 81
sourceRevision: 4
---

## Rechercher une version {#download}

Ouvrez **Réglages → Mises à jour CyInstaller**. Une installation comme l'archive portable autonome officielle utilise son propre moteur `_cyinstall/`. Une recherche manuelle ignore l'intervalle automatique ; **Rechercher au démarrage** respecte le choix du moteur et son intervalle de 24 heures. **Beta / Alpha** comprend les préversions ; **Stable** sélectionne les versions stables.

Cette release utilise explicitement le **mode de vérification GitHub** : dépôt GitHub configuré, HTTPS et contrôles d'intégrité SHA-256. Elle ne possède ni signature éditeur, ni clé privée de signature, ni champ d'authentification GitHub. Ces releases ne sont pas signées cryptographiquement. Les recherches et téléchargements en ligne nécessitent des assets applicatifs accessibles sans authentification ; aucun jeton GitHub n'est embarqué.

**Ouvrir CyInstaller** affiche la fenêtre du moteur local. **Plus tard** laisse QuestDev ouvert. Arrêtez transferts, captures, mirroring et réponse IA avant d'accepter une mise à jour. QuestDev enregistre les préférences à la fermeture normale ; le moteur vérifie les fichiers, ferme l'appelant, applique la mise à jour et le relance. Les erreurs restent des erreurs, et les résultats en cache hors ligne sont signalés.

## Première migration et installation {#install}

La première distribution publique CyInstaller est **0.10.0-alpha.2**. Les téléchargements 0.9 et antérieurs utilisaient l'ancien installateur/updater. Gardez une sauvegarde et l'ancienne application jusqu'à validation de la migration.

Pour une installation, fermez l'ancienne app puis lancez le **win-x64-setup.exe** officiel dans un nouveau dossier vide. Le défaut est `%LOCALAPPDATA%/Programs/CyVR QuestDev` ; un autre emplacement peut être choisi. Si la destination normale contient une installation ancienne, sauvegardez les fichiers personnels hors du programme, fermez-le et utilisez son désinstalleur vérifié avant de lancer le nouveau setup. Vérifiez que la destination est disponible ; n'ajoutez aucun suffixe pour contourner un dossier occupé. Les préférences restent sous `%LOCALAPPDATA%/CyVR/QuestDev` ; les réglages connus d'apparence, de disposition et d'IA sont copiés une seule fois dans `config` sans écraser la destination ni supprimer les originaux. Plugins personnels, profils de plugins, données de l'assistant et `MetricsCaptures` gardent leurs emplacements. La désinstallation standard préserve les données personnelles.

Le paquetage corrigé conserve la version **0.10.0-alpha.2** et l'exécutable validé. Les installations gérées existantes, y compris dans `CyVR QuestDev-CyInstaller`, ne sont pas déplacées par le nouveau défaut. Cette correction de même version n'est pas une mise à niveau automatique. Pour changer d'emplacement : sauvegardez ailleurs `%LOCALAPPDATA%/CyVR/QuestDev` et les éventuels fichiers personnels du programme, fermez QuestDev, lancez `_cyinstall/cyinstall.exe uninstall --app mrmybal.cyvr.questdev --yes` depuis cette installation sans purge, puis le setup corrigé dans le dossier normal ou choisi disponible. Vérifiez les réglages et captures conservés au redémarrage. Ne renommez pas un dossier installé et ne modifiez ni reçus ni chemins du registre. Les mises à jour de version supérieure conservent l'emplacement enregistré.

Pour le portable, extrayez le **win-x64-portable.zip complet** dans un dossier distinct et modifiable, puis lancez `CyVR_QuestDev.exe`. Cette archive contient déjà le moteur et son véritable reçu portable ; aucun setup ni enregistrement système n'est nécessaire. La configuration réside dans `UserData/config`, les données de l'assistant dans `UserData/assistant`, et captures/plugins/profils restent dans `UserData`. Déplacez tout le dossier après fermeture. Chaque copie possède ses propres données et son état de mise à jour ; elle ne met à jour ni une autre copie ni une installation. `CyInstallerUpdate.exe` ouvre aussi directement son updater. Le **portable-payload.zip** sert à l'updater, pas à l'extraction initiale.

Les anciennes distributions ZIP utilisaient le profil AppData partagé. Pour en migrer une, fermez-la, sauvegardez ce profil et copiez explicitement les réglages souhaités dans le nouveau `UserData/config`, puis les fichiers personnels dans les sous-dossiers correspondants de `UserData`. Aucun fichier n'est déplacé ou supprimé silencieusement. Copier un moteur dans un ancien dossier arbitraire ne crée pas une copie gérée valide.

**Prototype local signé :** la version 0.10.0-alpha.1 était une expérimentation Ed25519 non publiée. Une copie ayant adopté cette politique ne peut pas revenir au mode GitHub par une mise à jour ordinaire. Sauvegardez ses fichiers personnels, fermez-la, utilisez la désinstallation standard de son moteur existant en conservant les données, puis installez le nouveau setup officiel dans un dossier vide. Pour une copie portable signée, extrayez la nouvelle archive séparément et transférez explicitement les données utiles. Aucun enregistrement de confiance n'est réécrit pour contourner cette restriction.

Après changement du dossier de l'exécutable, recopiez la nouvelle configuration MCP dans les clients externes : le chemin du Python change. Conservez les fichiers personnels placés dans un ancien dossier de programme jusqu'à leur transfert volontaire.

## Confirmation du démarrage et récupération {#restore}

QuestDev appelle son moteur local au démarrage et confirme seulement après initialisation de l'interface et du service Core. Des démarrages répétés sans confirmation peuvent suggérer le code 103 et ouvrir la fenêtre de récupération du moteur. `rollback` restaure une version précédente disponible, y compris après déplacement d'un portable, tout en préservant les données utilisateur déclarées.

Un moteur ou reçu installé absent nécessite une réparation ou le setup connu. Restaurez un portable endommagé depuis son archive officielle complète en conservant `UserData` ; ne le réparez pas comme une installation classique. Aucun repli vers l'updater Python retiré n'existe. Gardez `_cyinstall/`, Python, plugins et `Documentation/` avec l'app. L'aide locale fonctionne hors ligne ; les mises à jour en ligne nécessitent des [assets GitHub accessibles](https://github.com/MrMybal/CyVR_QuestDev/releases).
