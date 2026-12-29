# Dalbhat local version archive

This branch preserves distinct local Dalbhat source snapshots alongside the repository history. Each version folder contains text/source files only.

## Safety and scope

- Local environment files, sessions/cookies, credentials, database files, personal-data-named files, dictionary/gotra datasets, generated caches, downloaded media, binary assets, and files over 5 MiB were not copied.
- Text files were checked for common credential patterns before inclusion; matching files were excluded.
- No secrets or local absolute paths are included in these manifests. Excluded files remain in their original local locations.
- `VERSION-SOURCES.csv` summarizes the distinct source snapshots. `FILE-MANIFEST.csv` lists included relative paths and SHA-256 checksums.

This is an archival snapshot, not a merged or tested application release.
