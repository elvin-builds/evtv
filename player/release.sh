#!/bin/bash
# Signs the tested APK and publishes it as a release. Runs in GitHub Actions after all tests passed.
# The signing key is made once and kept here as player/signing-key.enc, locked with the secret APK_PASSWORD.
# Without that key Android refuses to install a new version over the old one.
set -euo pipefail
version=$(cat player/VERSION)
if gh release view "v$version" >/dev/null 2>&1; then echo "v$version is already published"; exit 0; fi
[ "${#APK_PASSWORD}" -ge 24 ] || { echo "::error::The secret APK_PASSWORD is missing or shorter than 24 characters"; exit 1; }
key=$RUNNER_TEMP/key.p12; lock=(-aes-256-cbc -pbkdf2 -iter 1000000 -pass env:APK_PASSWORD)
if [ -f player/signing-key.enc ]; then
  openssl enc -d "${lock[@]}" -in player/signing-key.enc -out "$key" || { echo "::error::APK_PASSWORD does not open the signing key"; exit 1; }
else
  keytool -genkeypair -storetype PKCS12 -keystore "$key" -storepass:env APK_PASSWORD -alias evtv \
    -keyalg RSA -keysize 4096 -validity 20000 -dname "CN=evtv"
  openssl enc "${lock[@]}" -in "$key" -out player/signing-key.enc
  git config user.name "github-actions[bot]"; git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  git add player/signing-key.enc; git commit -qm "Signing key for the TV app (locked)"
  for i in 1 2 3; do git pull -q --rebase && git push -q && break; [ $i = 3 ] && exit 1; sleep 5; done   # before the release: a release without a saved key could never be updated
fi
tools=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)
"$tools/apksigner" sign --ks "$key" --ks-type PKCS12 --ks-key-alias evtv --ks-pass env:APK_PASSWORD --out evtv.apk apk/app-release.apk
"$tools/apksigner" verify --verbose --print-certs evtv.apk | grep -E 'Verified using|SHA-256'
"$tools/zipalign" -c 4 evtv.apk
"$tools/aapt2" dump badging evtv.apk | grep -E "^package|^minSdk|^sdkVersion|native-code"
"$tools/aapt2" dump badging evtv.apk | grep -q "versionName='$version'"
rm -f "$key"
gh release create "v$version" evtv.apk --title "Channelbox EV $version" \
  --notes "Channelbox (https://github.com/Axon07/Channelbox, GPLv3, commit $(cut -c1-7 player/UPSTREAM)) with the changes in player/channelbox.patch."
