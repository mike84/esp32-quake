# Source credits and usage terms

This repository contains ESP32-S3 integration code, build scripts and tests. Preparation fetches upstream projects locally. Keep their copyright and license notices with the corresponding sources.

- [Quake-ESP32S3 by recrof](https://github.com/recrof/Quake-ESP32S3/tree/b4c8c22bae3298b98c02166116eaeb91a34ffc24) supplies the engine, renderer, drivers and MCUPackConverter. It builds on [Nicola Wrachien’s MG24Quake](https://github.com/next-hack/MG24Quake) and [id Software’s Quake](https://github.com/id-Software/Quake).
- The pinned Quake port’s [README](https://github.com/recrof/Quake-ESP32S3/blob/b4c8c22bae3298b98c02166116eaeb91a34ffc24/readme.md#license) names GPL v2. Its [LICENSE](https://github.com/recrof/Quake-ESP32S3/blob/b4c8c22bae3298b98c02166116eaeb91a34ffc24/LICENSE) contains GPL v3. Individual source headers, including the GPL v2 or later notice in esp_main.c and the MIT notice for Marco Paland’s printf, also apply. Review those terms before redistributing a combined build.
- [ESP32 arcade platform](https://github.com/mike84/esp32-arcade-platform/tree/2a8aa0717eb95d573542c16a35d4150366a2a5af) provides the board profiles and input, panel and audio integration. It reads the ES8311 initialization sequence from [recrof’s Duke3D-ESP32S3](https://github.com/recrof/Duke3D-ESP32S3/tree/9053c219c1dd87898fa5988ebbb68c951fbbe9fa). No Duke game data is needed.

Game assets, archives and trademarks belong to their respective owners. Supply your own data and keep converted PAKs, generated projects, saves and firmware local.
