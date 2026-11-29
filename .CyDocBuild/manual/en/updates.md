---
id: updates
title: Install, update and recover with CyInstaller
description: Update installed and portable copies through GitHub Releases and preserve personal files.
section: Preferences
parent: settings
order: 81
revision: 4
---

## Check for a release {#download}

Open **Settings → CyInstaller updates**. Both an installation and the official autonomous portable archive use their own `_cyinstall/` engine. Manual checks ignore the automatic interval; **Check at startup** respects the engine preference and 24-hour interval. **Beta / Alpha** includes prereleases; **Stable** selects stable versions.

This release explicitly uses **GitHub verification mode**: the configured GitHub repository, HTTPS and SHA-256 integrity checks. It has no publisher signature, private signing key or GitHub authentication field. Do not describe these releases as cryptographically signed. Online checks and downloads require application assets accessible without authentication; no GitHub token is shipped.

**Open CyInstaller** opens the local engine's update window. **Later** keeps QuestDev running. Stop active transfers, captures, mirroring and AI responses before accepting an update. QuestDev saves preferences on normal closure; the engine verifies files, closes the caller, applies the update and relaunches it. Errors remain errors, and offline cached results are labelled.

## First migration and installation {#install}

The first public CyInstaller distribution is **0.10.0-alpha.2**. Older 0.9 and earlier downloads used the previous installer/updater. Keep a backup and the old application until migration is verified.

For an installed copy, close the old app and run the official **win-x64-setup.exe** in a new empty directory. The default is `%LOCALAPPDATA%/Programs/CyVR QuestDev`; another location can be selected. If the normal destination contains a legacy installation, back up personal files outside the program folder, close it and use its verified uninstaller before starting the new setup. Confirm the destination is available; do not invent a suffix to bypass an occupied folder. Existing preferences stay under `%LOCALAPPDATA%/CyVR/QuestDev`; known appearance, layout and AI preferences are copied once into its `config` subfolder without overwriting targets or deleting originals. Personal plugins, plugin profiles, assistant data and `MetricsCaptures` retain their locations. Standard uninstall preserves personal data.

The corrected packaging keeps application version **0.10.0-alpha.2** and the validated executable unchanged. Existing managed installations, including those in `CyVR QuestDev-CyInstaller`, are not moved by the new default. A same-version packaging correction is not an automatic version upgrade. To change an installed location: back up `%LOCALAPPDATA%/CyVR/QuestDev` and any personal files inside the program folder elsewhere, close QuestDev, run that installation's `_cyinstall/cyinstall.exe uninstall --app mrmybal.cyvr.questdev --yes` without purge, then run the corrected setup in the normal or chosen available directory. Check retained preferences and captures after starting it. Do not rename an installed folder or edit receipts/registry paths. Future higher-version updates continue to use its recorded location.

For portable use, extract the complete **win-x64-portable.zip** into a separate writable folder, then run `CyVR_QuestDev.exe`. The archive already contains the engine and its real portable receipt; no setup or system registration is needed. Its configuration is `UserData/config`, assistant data is `UserData/assistant`, and captures/plugins/profiles stay in `UserData`. Move the entire folder after closing it. Each portable copy has independent data and update state; it does not update another copy or an installed application. `CyInstallerUpdate.exe` also opens its updater directly. The **portable-payload.zip** is for the updater, not initial extraction.

Older ZIP distributions used the shared AppData profile. To migrate one, close it, back up that profile, and explicitly copy the desired settings into the new portable `UserData/config` and personal files into the matching `UserData` subfolders. Nothing is silently moved or deleted. Copying engine files into an arbitrary old folder does not establish a valid managed copy.

**Local signed prototype:** 0.10.0-alpha.1 was an unpublished Ed25519 experiment. A copy that adopted that trust policy cannot downgrade to GitHub mode through an ordinary update. Back up its personal files, close it, use its existing engine's standard uninstall while keeping data, then install the new official setup into an empty directory. For a signed portable copy, extract the new portable archive separately and transfer the desired user data explicitly. No signing trust record is rewritten to bypass this restriction.

After moving to a different executable folder, copy the new MCP configuration into external clients because its Python path changes. Preserve any personal files previously placed inside a program directory until you have transferred them deliberately.

## Startup confirmation and recovery {#restore}

QuestDev calls its local engine at startup and confirms only after the UI and Core service initialize. Repeated unconfirmed starts can suggest recovery code 103 and open the engine's recovery window. `rollback` restores an available previous version, including for a moved portable folder, while preserved user data remains separate.

A missing installed engine or receipt requires repair or the known setup. Restore a damaged portable copy from its official complete archive while keeping `UserData`; do not repair it as an installed application. There is no fallback to the removed Python updater. Keep `_cyinstall/`, Python, plugins and `Documentation/` with the app. The local manual works offline; online updates need accessible [GitHub release assets](https://github.com/MrMybal/CyVR_QuestDev/releases).
