# Visual acceptance gate
This increment improves selected screen-specific grid spans, fixes the S34/S35 family override and the S32 dark default logic, corrects the dense dark selector, and configures both HTML entries in production builds. It does not recreate missing reference artwork or specialized data controls.

Run in frontend with Node 22:
```
npm install
npm run build
npm test
npx playwright install chromium
npm run test:visual
```
The suite captures two theme screenshots for every route at 1920x1080, verifies headings, theme persistence and a local interaction. Screenshot capture is not pixel comparison. Compare against the extracted original PNGs at their native dimensions before setting an approved baseline. Original files remain local; do not publish client images to public GitHub without approval. No acceptance result claimed until tests actually execute. The data-preview.html entry remains separate. Record screenshot differences, missing assets and interaction defects per screen. No paid service required.
