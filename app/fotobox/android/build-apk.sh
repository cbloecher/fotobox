#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
sdk_dir=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}
if [[ -z "$sdk_dir" ]]; then
    echo "ANDROID_SDK_ROOT auf das Android SDK setzen." >&2
    exit 1
fi

android_jar="$sdk_dir/platforms/android-35/android.jar"
tools="$sdk_dir/build-tools/35.0.0"
if [[ ! -f "$android_jar" || ! -x "$tools/aapt" || ! -x "$tools/d8" ||
      ! -x "$tools/zipalign" || ! -x "$tools/apksigner" ]]; then
    echo "Android SDK Platform 35 und Build Tools 35.0.0 installieren." >&2
    exit 1
fi

build_dir="$PWD/build"
mkdir -p "$build_dir"
work=$(mktemp -d "$build_dir/work.XXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/classes" "$work/generated"

"$tools/aapt" package -f -m -J "$work/generated" -S res -M AndroidManifest.xml \
    -I "$android_jar" -F "$work/unsigned.apk"
javac --release 8 -classpath "$android_jar" -d "$work/classes" \
    src/de/fotobox/terminal/*.java "$work/generated/de/fotobox/terminal/R.java"
jar --create --file "$work/classes.jar" -C "$work/classes" .
"$tools/d8" --min-api 21 --lib "$android_jar" --output "$work" "$work/classes.jar"
(cd "$work" && "$tools/aapt" add unsigned.apk classes.dex)
"$tools/zipalign" -f 4 "$work/unsigned.apk" "$work/aligned.apk"

key="$build_dir/development.p12"
if [[ ! -f "$key" ]]; then
    umask 077
    keytool -genkeypair -keystore "$key" -storetype PKCS12 -storepass android \
        -alias fotobox-local -keyalg RSA -keysize 2048 -validity 3650 -dname 'CN=Fotobox Development'
fi
"$tools/apksigner" sign --ks "$key" --ks-pass pass:android --out "$work/Fotobox.apk" "$work/aligned.apk"
"$tools/apksigner" verify "$work/Fotobox.apk"
mv "$work/Fotobox.apk" "$build_dir/Fotobox.apk"
printf '%s\n' "$build_dir/Fotobox.apk"
