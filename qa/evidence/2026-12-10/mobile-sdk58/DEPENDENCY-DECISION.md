# Isolated Fair mobile verification runtime

The tracked main and phase-1 trees contain wildcard dependency declarations and no lockfile. app.json does not identify an Expo SDK. This makes the existing candidate non-reproducible.

For bounded compatibility verification only, select Expo 58.1.2, the stable official SDK58 release available on December10,2026. The package archive SHA512 matches the npm registry integrity value. Use its bundledNativeModules.json compatibility map and the official expo-template-blank-typescript58.0.38 compiler/type versions. React19.3.0,ReactNative0.88.2 and Node22.23.1 satisfy the documented SDK58 compatibility requirements. Resolve bounded SDK ranges once, pin direct dependencies to exact resulting versions, and preserve package-lock.json for npm ci.

react-test-renderer19.3.0 is an isolated QA-only dependency matching the React version. It exercises actual React rendering/effects while native boundaries remain mocked. It does not establish native Expo/SecureStore/device acceptance. No Expo build, simulator, credential, payment, or publication is involved. No tracked worktree is edited.

Sources: https://docs.expo.dev/versions/v58.0.0/ ; https://docs.expo.dev/more/expo-cli/#install ; https://registry.npmjs.org/expo/58.1.2 ; https://registry.npmjs.org/expo-template-blank-typescript/58.0.38

Resolver correction: Expo Router transitively selected react-dom19.3.1, which requires React^19.3.1 and conflicts with the SDK58 React19.3.0. Explicitly pin react-dom19.3.0 from the same Expo compatibility map. No --force or --legacy-peer-deps is used.
