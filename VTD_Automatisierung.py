import logging
from Datahandling import Measurementdata
from File_IO import Config_IO
from Calibration import Calibrationdata
from pathlib import Path

# Einlesen der Config
default_path = r'ConfigMessdatenauswertung.json'
configpath = input(f'Bitte den Pfad zur Konfigurationsdatei angeben. Drücke Enter um den Standardpfad {default_path} zu verwenden.')
configpath = configpath.strip('"').strip("'")
configpath = Path(fr'{configpath}' if configpath else default_path)

if configpath.is_file() is False:
    raise Exception(f'Dem Pfad {configpath} liegt keine Datei zugrunde. Das Programm wird beendet.')
Configfile = Config_IO(configpath)
# Auslesen der Koeffizienten zur Berechnung der Dichte aus der Konfigurationsdatei
calicoefficients = Configfile.acoeff, Configfile.bcoeff, Configfile.ccoeff

# Initialisieren des Loggings
logging.basicConfig(
    filename='VTD_Auswertung_Error.log',
    level=logging.ERROR,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

if Configfile.calibration is True:  # Kalibrierung durchführen
    # Einlesen der Einträge aus der Configdatei
    Calidata = Calibrationdata(Configfile.calibrationfluids)

    # Erstellen eines Dataframes der die zur Bestimmung der Koeffzizienten benötigten Daten enthält
    Calidata.cali_df, Calidata.vac_df = Calidata.create_calidata(Calidata.califluids)

    print(Calidata.cali_df.info())
    Calidata.cali_df.to_csv('Calibrationsfluids.txt', sep='\t', index=False)

    print(Calidata.vac_df.info())
    Calidata.vac_df.to_csv('Vacuum.txt', sep='\t', index=False)

    # Kalibrierung der Koeffizienten mit den gerade erstellen Daten
    # calicoefficients = Calidata.calibration_of_coefficients(Calidata.cali_df, Calidata.vac_df, calicoefficients)

# Erzeugen einer ausgewerteten Messdatei
Data = Measurementdata(Configfile.tek_path, Configfile.ap_path)
Data.output_df = Data.build_outputdataframe(calicoefficients)

# Speichern des Messergebnisses in einer .txt Datei
Data.output_df.to_csv('Output.txt', sep='\t', index=False)
