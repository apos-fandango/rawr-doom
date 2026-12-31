# Releasing

1. Raise `versionCode` and `versionName` in `app/build.gradle.kts` and push to `main`. GitHub builds the release APK **unsigned** (branch `ci-results`, `build/app-release-unsigned.apk`).
2. Sign it on a private machine. The release key is not in this repository; without it nobody can publish an update.

```
apksigner sign --v1-signing-enabled false --v2-signing-enabled true --v3-signing-enabled true \
  --lineage lineage.bin --ks app/test.keystore --ks-key-alias androiddebugkey \
  --next-signer --ks release.keystore --ks-key-alias rawrdoom --out rawr-doom-X.apk app-release-unsigned.apk
```

`lineage.bin` says that the release key follows the public test key of versions up to 0.4.3, so the release installs over them and keeps their progress. The test key can't be used the other way round.
