# LuCI-App CrowdSec

Unter Status → CrowdSec. Eigenständiges lokales APK für OpenWrt 25.12.5 und 25.12.6
x86_64 mit CrowdSec 1.6.2 und Firewall-Bouncer 0.0.34. Signierter
Feed-Build. Die Konfiguration bleibt in der vorhandenen Bouncer-App.

## Bauen

Go ab 1.22 und Docker. In einem sauberen Checkout `./build.sh` ausführen.
Die Datei in dist ist ein unsigniertes lokales APK. Im Release-Build verwendet
das Skript das geprüfte SDK-Werkzeug über SDK_APK und fakeroot.

## Daten und Rechte

rpcd führt cscli und nft mit festen Argumentlisten aus. Die Lese-ACL erlaubt
status, capi, blocks und alerts. ban und unban brauchen die Schreib-ACL.
Keine externen GeoIP-Anfragen. Fehlende Ländercodes werden für die
Sperrliste aus der lokalen GeoLite2-City.mmdb ergänzt, soweit vorhanden.
Zweistellige Suchbegriffe durchsuchen auch die Ländercodes. Je Seite 50
Sperren, pro Anfrage einmal die vollständige CSV-Ausgabe. Format und
Zählernamen sind versionsabhängig. Paketverluste außerhalb der
CrowdSec-Regeln werden nicht gezählt. Keine Historie einzelner Paketquellen.
Die Übersicht fragt Status und Zähler alle 15 Sekunden ab. Aktualisieren
lädt zusätzlich Sperrliste, Vorfälle und Community-API-Status neu.

## Tests

`go test ./...` prüft Adressfilter, CSV, Seitengrenze und Filter.
Für den optionalen Oberflächentest Playwright Core und Chrome bereitstellen.
luci.js sowie bootstrap/cascade.css und bootstrap/mobile.css des Zielsystems
neben die Testdatei kopieren und aus dem Paketverzeichnis
`node tests/view.cjs` starten. RPC und Dialoge werden simuliert.
