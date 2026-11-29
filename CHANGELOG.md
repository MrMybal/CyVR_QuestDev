# Changelog

## [0.10.0-alpha.2] - 2026-11-29
<!-- cyinstaller: severity=recommended -->

### Packaging correction (unchanged application binary)
- Restore the real product name in the default installation folder and shortcuts; retain the per-user parent and custom location choice.
- Document occupied-folder migration and controlled reinstall preserving data for existing suffixed installations.

### Changed
- Use the published, hash-verified CyInstaller 0.1.0 engine in explicit GitHub verification mode (HTTPS and SHA-256, no signing keys).
- Keep the permanent application ID and installed configuration/data paths.
- Document the manual migration required for the unpublished Ed25519 prototype.

### Added
- Autonomous portable archives with a local updater, preserved UserData, independent instances and updates after folder moves.
- Complete EN/FR offline manual and matching installer, portable payload, engine and source release assets.

## [0.10.0-alpha.1] - 2026-11-27

Unpublished local Ed25519 prototype; not a public distribution.
<!-- cyinstaller: severity=recommended -->

### Changed
- Use CyInstaller for installation, signed update discovery, update windows, startup confirmation and recovery.
- Keep existing QuestDev settings, personal plugins, assistant profiles and metric captures during migration.
- Install the first managed version into a separate folder; retain the previous installation until migration is confirmed.

### Added
- A complete English/French CyDoc manual shared by the installed application and its website, with contextual F1 help.

## [0.9.0-alpha.1] - 2026-11-01

### Changed
- Use modular CyUI views for logs, metrics, images and conversations.
