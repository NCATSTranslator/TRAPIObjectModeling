# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.6.0] - 2026-12-15
[2.6.0]: https://github.com/NCATSTranslator/TRAPIObjectModeling/releases/tag/v2.6.0

### Changed

- Migrated from orjson to msgspec for some direct ser/des to improve security


## [2.5.2] - 2026-12-15
[2.5.2]: https://github.com/NCATSTranslator/TRAPIObjectModeling/releases/tag/v2.5.2

### Fixed

- Fixed cases of version detection marking messages as compatible when they aren't

## [2.5.1] - 2026-12-15
[2.5.1]: https://github.com/NCATSTranslator/TRAPIObjectModeling/releases/tag/v2.5.1

### Changed

- Upgrade dependencies to latest security versions

## [2.5.0] - 2026-12-11

[2.5.0]: https://github.com/NCATSTranslator/TRAPIObjectModeling/releases/tag/v2.5.0

### Added

- 2.0.0-beta2 support
- Version detection

## [2.4.1] - 2026-11-20

[2.4.1]: https://github.com/NCATSTranslator/TRAPIObjectModeling/releases/tag/v2.4.1

### Changed

- Streamline deployment workflow

### Fixed

- DictUtils which subclassed other DictUtils resolved wrong TypeAdapters, breaking
  validation
- Add missing get_parameters() to AsyncQueryDictUtil
