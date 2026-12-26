#!/bin/sh
# Packs src/ + the mod class into dist/
set -e; cd "$(dirname "$0")/.."; rm -rf build; mkdir -p build dist
# LIBS: classpath with the game (minecraft-client-patched), NeoForge and Immersive Vehicles jars, needed for the live map. JDK 25.
"${JAVAC:-javac}" --release 25 -proc:none -cp "${LIBS:?set LIBS to the game, NeoForge and Immersive Vehicles jars}" -d build/classes java/net/apexsc/*.java java/net/apexsc/mixin/*.java
rm -f dist/ApexSupercars-26.1.2-1.4.0.jar; jar --create --file dist/ApexSupercars-26.1.2-1.4.0.jar -C build/classes . -C src META-INF -C src assets -C src pack.mcmeta -C src apexsc.mixins.json; rm -rf build; ls -la dist
