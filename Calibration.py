import logging
import pandas as pd
import numpy as np
from scipy.optimize import curve_fit
import os
from Datahandling import datamethods
from ctREFPROP.ctREFPROP import REFPROPFunctionLibrary
from pathlib import Path
import re

logger = logging.getLogger(__name__)


class Calibrationdata(datamethods):
    def __init__(self, fluids: list):
        self.califluids = self.get_fluid_dict(fluids)
        self.cali_df = pd.DataFrame()
        self.vac_df = pd.DataFrame()

    def get_file_paths(self, directory):
        return [str(file) for file in Path(directory).rglob('*') if file.is_file()]

    def check_data_relation(self, filepath1, filepath2) -> bool:
        """Methode zur Überprüfung ob eine Tek-Datei zu einer AP-Datei gehört
            basierend auf einer festgeleten Nomenklatur

        Args:
            filepath1 (_type_): Pfad der ersten Datei
            filepath2 (_type_): Pfad der zweiten Datei

        Returns:
            bool: True wenn Beide Temperaturen die gleiche Isotherme und das gleiche Datum enthalten
        """
        pattern = r"^(.*?)_(.*?)_(\d{8})_(.*?)\.txt$"

        def extract_parts(filename, pattern):
            match = re.match(pattern, filename, re.IGNORECASE)  # Ignoriert die Groß-/Kleinschreibung
            if match:
                return {
                    "Fluid": match.group(1),
                    "Temperatur": match.group(2),
                    "Datum": match.group(3),
                    "Suffix": match.group(4),
                }
            else:
                return None
        matching_parts_file1 = extract_parts(filepath1, pattern)
        matching_parts_file2 = extract_parts(filepath2, pattern)
        # print(matching_parts_file1)
        # print(matching_parts_file2)
        if matching_parts_file1 and matching_parts_file2:
            if (  # matching_parts_file1["Fluid"] == matching_parts_file2["Fluid"] and
                matching_parts_file1["Temperatur"] == matching_parts_file2["Temperatur"]
                    and matching_parts_file1["Datum"] == matching_parts_file2["Datum"]):
                return True
            else:
                logger.error(f'{filepath1} und {filepath2} konnten nicht gematched werden')
                return False
        else:
            logger.error(f'Pfad1:{filepath1} oder Pfad2:{filepath2} konnten nicht korrekt gelesen werden')
            return False

    def get_fluid_dict(self, fluids: list) -> list[dict]:
        """Methode zum einlesen der Daten aus dem in der Configdatei eingegebenen verzeichnis

        Args:
            fluids (list): Liste aus Dictionarys

        Raises:
            Exception: _description_

        Returns:
            list[dict]: _description_
        """
        for dict in fluids:
            matching_data = []
            # print(dict['AP_Data'])
            # print(dict['TeK_Data'])
            dict['AP_Data'] = self.get_file_paths(dict['AP_Data'])
            dict['TeK_Data'] = self.get_file_paths(dict['TeK_Data'])
            # print(dict['AP_Data'])
            # print(dict['TeK_Data'])
            if len(dict['AP_Data']) == len(dict['TeK_Data']):
                for i in range(len(dict['AP_Data'])):
                    if self.check_data_relation(dict['AP_Data'][i], dict['TeK_Data'][i]) is True:
                        matching_data.append(dict['AP_Data'][i])
                        matching_data.append(dict['TeK_Data'][i])
                    else:
                        raise Exception("In den eingegebenen Daten konnte ein nicht zusammengehörendes Paar gefunden werden, bitte die Benennung überprüfen")
            else:
                raise Exception(f'Die Anzahl an Tek und AP Dateien in {dict} stimmt nicht überein.'
                                'Da es nicht zu jeder Tek-Datei eine passende AP Datei geben kann wird die Ausführung beendet')
            dict['Meas_data'] = matching_data
            del dict['AP_Data']
            del dict['TeK_Data']
        return fluids

    def create_calidata(self, fluids: list) -> tuple[pd.DataFrame]:
        """Hauptfunktion zum verarbeiten der Daten zur Kalibrierung und Optimierung von Koeffizienten.

        Args:
            fluids (list): Liste aus Dictionarys{Fluid:AP_Daten,Tek_Daten}

        Returns:
            tuple[pd.DataFrame]: tuple Kalbirierdaten der Fluide, Kalibrierdaten Vakuum
        """
        cali_df = pd.DataFrame()
        vac_df = pd.DataFrame()
        for dict in fluids:
            # pathcount = len(dict['Meas_data'])
            # print(dict)
            if dict['Name'] == 'Vakuum':
                for first, second in zip(dict['Meas_data'][0::2], dict['Meas_data'][1::2]):
                    try:
                        print(f'Bearbeite Daten: {first, second}')
                        tek_data = self.get_teK_data(second)
                        tek_data = self.prepare_tek_df(tek_data)
                        ap_data = self.get_ap_data(first)
                        ap_data = self.prepare_ap_df(ap_data)
                        m_data = self.combine_dataframes(tek_data, ap_data)
                        m_data = self.find_temperature_groups(m_data)
                        m_dict = self.split_groups(m_data)
                        m_out = self.create_output_df(m_dict, 1)
                        m_out['Fluid'] = dict['Name']
                        vac_df = pd.concat([vac_df, m_out])
                    except Exception as e:
                        logging.error(f'Die Exception {e} wurde ausgelöst')

            else:
                for first, second in zip(dict['Meas_data'][0::2], dict['Meas_data'][1::2]):
                    try:
                        print(f'Bearbeite Daten: {first, second}')
                        tek_data = self.get_teK_data(second)
                        tek_data = self.prepare_tek_df(tek_data)
                        ap_data = self.get_ap_data(first)
                        ap_data = self.prepare_ap_df(ap_data)
                        m_data = self.combine_dataframes(tek_data, ap_data)
                        m_data = self.find_pressure_groups(m_data)
                        m_dict = self.split_groups(m_data)
                        m_out = self.create_output_df(m_dict, 0)
                        m_out['Fluid'] = dict['Name']
                        cali_df = pd.concat([cali_df, m_out])
                    except Exception as e:
                        logging.error(f'Die Exception {e} wurde ausgelöst')
        cali_df = self.convert_units(cali_df, True, True)
        vac_df = self.convert_units(vac_df, False, True)
        cali_df.drop(columns=['Start_Timestamp', 'End_Timestamp', 'Temperature_std/K', 'Pressure_std/bar'], inplace=True)
        vac_df.drop(columns=['Start_Timestamp', 'End_Timestamp', 'Pressure_mean/MPa', 'Temperature_std/K', 'Pressure_std/bar'], inplace=True)
        return cali_df, vac_df

    def parse_to_REFPROP(self, df: pd.DataFrame) -> pd.DataFrame:
        """Parst Werte aus dem Datenframe mit den gemittelten Daten nach REFPROP und fügt dem Datenfram
        eine Spalte mit den Dichten aus den Zustandsgleichungen hinzu

        Args:
            df (pd.DataFrame): Datenframe mit den Daten der 10 Minuten Fenster

        Returns:
            pd.DataFrame: Den eingegebenen Datenframe plus die Spalte Density_EoS/kg/m3
        """
        def getdensityfromREFPROP(Fluid: str, Temperature: float, Pressure: float) -> float:
            """Methode zum automatisierten starten und bedienen von REFPROP um basierend auf einer Temperatur und eines Druckes
                eine mit einer Zustandsgleichung berechneten Dichte zurückzuerhalten

            Args:
                Fluid (str): Fluid
                Temperature (float): Temperatur
                Pressure (float): Druck

            Returns:
                float: Dichte
            """
            os.environ['RPPREFIX'] = r'C:\Program Files (x86)\REFPROP'
            RP = REFPROPFunctionLibrary(os.environ['RPPREFIX'])
            RP.SETPATHdll(os.environ['RPPREFIX'])
            MASS_SI = RP.GETENUMdll(0, "MASS SI").iEnum
            d = RP._REFPROP1dll(Fluid, 'TP', 'D', MASS_SI, 1, 0, Temperature, Pressure, [1.0])  # Anpassen sodass der Druck in MPa übergeben wird!!!
            Density = d.Output[0]
            return Density

        def densityfetch(row) -> float:
            """Methode zum Zeilenweisen Abholen der Dichte von REFPROP basierend auf den Daten im Dataframe

            Args:
                row (_type_): Zeile des Dataframes

            Returns:
                float: Dichte
            """
            Density = getdensityfromREFPROP(
                row['Fluid'],
                row['Temperature_mean/K'],
                row['Pressure_mean/bar']
                )
            return Density
        df.loc[:, 'Density_EoS/kg/m3'] = df.apply(densityfetch, axis=1)
        return df

    def opt_a_b_coefficients(self, df: pd.DataFrame, coeff: tuple) -> tuple[list[float], list[float]]:
        # Beispiel-Messdaten (ersetze diese durch deine tatsächlichen Daten)
        T = np.array(df['Temperature_mean/K'])  # Temperaturwerte
        p = np.array(df['Pressure_mean/MPa'])  # Druckwerte
        tau = np.array(df['Periode_mean/us'])  # Messwerte für tau
        rho_true = np.array(df['Density_EoS/kg/m3'])  # Bekannte wahre Dichtewerte (z.B. von Wasser)

        # tau_0 = 0  # Der Kalibrierungswert von tau_0, den du als konstant annimmst | ist aber nicht constant weil temperaturabhängig

        # Definiere die Funktion für A(p, T)
        def A_function(p, T, A1, A2, A3, A4, A5, A6, A7):
            return (A1 + A2 * T + A3 * T**2 + A4 * T**3 + A5 * p + A6 * p**2 + A7 * p * T) / (coeff[2][0] + coeff[2][1] * T + coeff[2][2] * T**2)**2

        # Definiere die Funktion für B(p, T)
        def B_function(p, T, B1, B2, B3, B4, B5, B6):
            return B1 + B2 * T**2 + B3 * T**3 + B4 * p + B5 * p**2 + B6 * p * T

        # Definiere die kombinierte Modellfunktion für rho_F
        def model_function(x, A1, A2, A3, A4, A5, A6, A7, B1, B2, B3, B4, B5, B6):
            T, p, tau = x  # Entpacke Temperatur, Druck und tau
            A = A_function(p, T, A1, A2, A3, A4, A5, A6, A7)
            B = B_function(p, T, B1, B2, B3, B4, B5, B6)
            return A * tau**2 - B  # Die Gleichung für rho_F

        # Verwende curve_fit, um die Parameter zu optimieren
        initial_guess = coeff[0] + coeff[1]  # Initiale Schätzungen für A1 bis A7 und B1 bis B6
        popt, pcov = curve_fit(model_function, (T, p, tau), rho_true, p0=initial_guess)

        # Extrahiere die optimierten Parameter
        A1, A2, A3, A4, A5, A6, A7, B1, B2, B3, B4, B5, B6 = popt
        coeff[0] = [A1, A2, A3, A4, A5, A6, A7]
        coeff[1] = [B1, B2, B3, B4, B5, B6]

        print("Optimierte Koeffizienten für A(p, T):", A1, A2, A3, A4, A5, A6, A7)
        print("Optimierte Koeffizienten für B(p, T):", B1, B2, B3, B4, B5, B6)
        return coeff

    def opt_c_coefficients(df: pd.DataFrame, coeff: tuple) -> list[float]:
        ccoeff = []
        return ccoeff

    def calibration_of_coefficients(self, cali_df: pd.DataFrame,
                                    vac_df: pd.DataFrame,
                                    coefficients: tuple) -> tuple:
        """Methode zur Durchführung der Kalibrierung der Koeffizienten

        Args:
            cali_df (pd.DataFrame): Datenframe mit Fluiddaten
            vac_df (pd.DataFrame): Datenframe mit Vakuumdaten
            coefficients (tuple): Koeffizienten für die Kalibrierung A,B,C

        Returns:
            tuple: Kalibrierte Koeffizienten
        """
        cali_df = self.densitycalculation(cali_df, coefficients)
        vac_df = self.densitycalculation(vac_df, coefficients)
        cali_df = self.parse_to_REFPROP(cali_df)
        coefficients[2] = self.opt_c_coefficients(vac_df, coefficients)
        coefficients = self.opt_a_b_coefficients(cali_df, coefficients)
        return coefficients
