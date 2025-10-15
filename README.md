# VTD-Automatisierungstool
## Purpose
Das Programm dient dazu, die Auswertung von Messdaten sowie die nötige Kalibrierung von Koeffizienten zur Berechnung der Dichte eines unbekannten Fluides zu automatisieren:
- Überprüfung der eingegebenen Daten hinsichtlich auf Fehlstellen
- Kalibrierung von Koeffizienten zur Berechnung der Dichte nach dem Outcalt Modell
- Auswertung von Messdaten eines unbekannten Fluides


---
## Ressourcen
Zum Betrieb wird eine vorhandene Python Installation, sowie eine vorhandene REFPROP Installation benötigt.

Weitere, für den Einsatz erforderliche Dateien, sind im Programmordner enthalten. Das sind im einzelnen:

- `File_IO.py`: Pythonbibliothek zum einlesen einer Konfiguration
- `ConfigMessdatenauswertung.json`: Konfigurationsdatei des Programms
- `Datahandling.py`: Enthält alle benötigten Klassen/Methoden zur Bearbeitung von dem Prüfstand der RUB produzierten Daten
- `Calibration.py`: Enthält alle benötigten Klassen/Methoden zur Kalibrierung von Koeffizienten


---
## Konfiguration
Die Grundeinstellungen für das Programm werden in der Datei `ConfigMessdatenauswertung.json` definiert. Das Format entspricht einer "gewöhnlichen" [.json](JavaSkriptObjectNotation) Datei (https://de.wikipedia.org/wiki/JavaScript_Object_Notation). In der Datei finden sich folgende Schlüssel:

| Schlüssel | Funktion |
| - | - |
Calibrationrequired | Soll eine Kalibrierung durchgeführt werden ? bool einfügen
A_Coefficients | Koeffizienten des Outcalt Modells A1-A7
B_Coefficients | Koeffizienten des Outcalt Modells B1-B6
C_Coefficients | Koeffizienten des Outcalt Modells C1-C3
AP_filepath_rawdata | Pfad zu den Anton Paar Daten eines unbekannten Fluids mit `\\`
TEK_filepath_rawdata | Pfad zu den Tek Daten eines unbekannten Fluids mit `\\`
Calibrationfluids | Liste aus: Name des Fluids, Pfad zu dem Ordner mit dazugehörigen AP-Daten, Pfad zu dem Ordner mit dazugehörigen Tek-Daten, jeweils mit `\\`.


---
## Starten der Anwendung
Das Programm kann mittels Doppelklick auf die Verknüpfung gestartet werden oder aus der Kommandozeile heraus. Wichtig ist, dass zum Start der Dateipfad zur REFPROP Installation gesetzt ist. Dieser ist in der Datei Calibration.py zu setzen.
Weiterhin wird eine Eingabe des Pfades zur Konfigurationsdatei erwartet, gibt man hier nichts ein und drückt nur Enter wird ein Standardpfad verwendet.

### Beispiel:
Mit folgendem Aufruf wird das Programm gestartet. Außerdem wird das Fehlerlogging in die Datei `VTD_Auswertung_Error.log` im Programmordner gestartet.
```
	python Pfad zum Main Verzeichnis\VTD-Automatisierung.py
```

