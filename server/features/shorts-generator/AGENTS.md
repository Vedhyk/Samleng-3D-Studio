# Shorts Generator Server Slice (`server/features/shorts-generator/`)

- **Owned files:** `routes.js`, `referenceAnalyzer.js`, `scriptDirector.js`, `propBuilder.js`, `sceneRenderer.js`, `finishAndQa.js`.
- **Shared core:** `core/video/shortsBlueprint.js`.
- **License boundary:** `sculta` (GPL-3.0) is strictly invoked via external CLI subprocess in `propBuilder.js`; never import or statically link GPL code.
- **Khmer integrity:** All Khmer narration strings must pass through `normalizeKhmer()` from `src/lib/khmerNormalizer.js`.
- **Focused test:** `node --test test/shortsGenerator.test.js` and `npm run test:routes`.
