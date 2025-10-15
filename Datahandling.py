import logging
import pandas as pd
from os import path
from tkinter import filedialog
from dataclasses import dataclass


logger = logging.getLogger(__name__)


@dataclass
class datamethods:
    def get_teK_data(self, filepath: str) -> pd.DataFrame:
        """Einlesen der tek_datei durch übergabe eines Dateipfades

        Args:
            filepath (str): Dateipfad der Tek-Datei

        Returns:
            pd.DataFrame: tek-Daten als dataframe
        """
        if path.isfile(filepath) is True:
            tek_df = pd.read_csv(filepath, sep=r'\s+')
            return tek_df
        else:
            logging.error(f'Der Dateipfad {filepath} konnte nicht gefunden werden')
            return

    def get_ap_data(self, filepath: str) -> pd.DataFrame:
        """Einlesen der ap_datei durch Übergabe eines Dateipfades

        Args:
            filepath (str): Dateipfad der AP-Datei

        Returns:
            pd.DataFrame: ap-Daten als dataframe
        """
        column_names = [
            'Timestamp', 'System State', 'Line State', 'Temperature °C',
            'Temperature °F', 'Pressure AI', 'Density DMA HPM', 'Period',
            'Density API 20 °C', 'API 20 °C', 'Spec.Grav.20/15.56°C',
            'Density API 15 °C', 'API 15 °C', 'Spec.Grav.15/15.56°C',
            'Generic AI 1', 'Periode (Raw)', 'Inline Pump Error',
            'Density 15.56 °C', 'API 15.56 °C', 'Spec.Grav.15.56/15.56°C',
            'Calibration DI', 'Flowstop', 'Hold']
        if path.isfile(filepath) is True:
            ap_df = pd.read_csv(filepath, delimiter='\t', names=column_names, skiprows=1)
            return ap_df
        else:
            logging.error(f'Der Dateipfad {filepath} konnte nicht gefunden werden')
            return

    def prepare_tek_df(self, tek_df: pd.DataFrame) -> pd.DataFrame:
        """Formatieren der tek Daten zur Vorbereitung der Kombination mit den ap Daten

        Args:
            tek_df (pd.DataFrame): tek-Daten als pandas dataframe

        Returns:
            pd.DataFrame: formatierte tek-Daten als pandas dataframe
        """
        tek_df.drop(columns=['Pt.', 'RT/s'], inplace=True)
        datamethods.check_dataquality(tek_df, 'Tek')
        try:
            tek_df['Timestamp'] = pd.to_datetime(tek_df['Date'] + ' ' + tek_df['Time'], format='%Y_%m_%d %H_%M_%S')
        except Exception:
            logging.error('Beim Parsen der Zeitstempel in ein datetime Objekt wurde die exception ausgelöst')
        tek_df.drop(columns=['Date', 'Time'], inplace=True)
        Column_order = ['Timestamp', 'R/Omiga']
        tek_df = tek_df[Column_order]
        return tek_df

    def prepare_ap_df(self, ap_df: pd.DataFrame) -> pd.DataFrame:
        """Formatieren der ap-Daten zur Vorbereitung der Kombination mit den tek-Daten

        Args:
            ap_df (pd.DataFrame): ap-Daten als pandas dataframe

        Returns:
            pd.DataFrame: formatierte ap-Daten als pandas dataframe
        """
        ap_df.drop(columns=[
            'System State', 'Line State', 'Temperature °C', 'Temperature °F',
            'Density DMA HPM', 'Period', 'Density API 20 °C', 'API 20 °C',
            'Spec.Grav.20/15.56°C', 'Density API 15 °C', 'API 15 °C',
            'Spec.Grav.15/15.56°C', 'Generic AI 1', 'Inline Pump Error',
            'Density 15.56 °C', 'API 15.56 °C', 'Spec.Grav.15.56/15.56°C',
            'Calibration DI', 'Flowstop', 'Hold'], inplace=True)
        ap_df.drop(index=0, inplace=True)
        ap_df.reset_index(drop=True, inplace=True)
        datamethods.check_dataquality(ap_df, 'AP')
        ap_df.rename(columns={'Pressure AI': 'PressureAI'}, inplace=True)
        ap_df.rename(columns={'Periode (Raw)': 'Periode(Raw)'}, inplace=True)
        try:
            ap_df['Timestamp'] = pd.to_datetime(ap_df['Timestamp'], format='mixed')  # '%Y_%m_%d %H_%M_%S'
        except Exception:
            print('Beim Parsen der Zeitstempel in ein datetime Objekt wurde die exception ausgelöst')
        return ap_df

    def combine_dataframes(self, tek_df: pd.DataFrame, ap_df: pd.DataFrame) -> pd.DataFrame:
        """Kombiniert tek_df und ap_df basierend auf den indexen aus find_first_match_with_tolerance, setzt den Index zurück
           und kürzt die beiden Dataframes auf die gleiche länge,
           um den Inhalt von ap_df dem tek_df hinzuzufügen

        Args:
            tek_df (pd.DataFrame): Formatiere Tek-Daten
            ap_df (pd.DataFrame): Formatierte AP-Daten

        Returns:
            pd.DataFrame: Dataframe der Zeitstempel, Temperatur, Druck und Schwingungsperioden enthält
        """
        first_match_td, first_match_apd = self.find_first_match_with_tolerance(
             tek_df,
             ap_df,
             tolerance_seconds=3)
        tek_df = tek_df.iloc[first_match_td:].reset_index(drop=True)
        ap_df = ap_df.iloc[first_match_apd:].reset_index(drop=True)
        min_length = min(len(tek_df), len(ap_df))
        tek_df = tek_df.iloc[:min_length]
        ap_df = ap_df.iloc[:min_length]
        tek_df['PressureAI'] = ap_df['PressureAI']
        tek_df['Periode(Raw)'] = ap_df['Periode(Raw)']
        return tek_df

    def find_pressure_groups(self, df: pd.DataFrame) -> pd.DataFrame:
        """Findet Bereiche in denen sich der Druck für mindestens 600 Sekunden innerhalb von +-1bar befindet
        und sortiert den eingegebenen Datenframe

        Args:
            df (pd.DataFrame): Dataframe mit einer Column [PressureAI]

        Returns:
            pd.DataFrame: Dataframe mit gruppierten Druckbereichen
        """
        df = df.copy()
        df.loc[:, 'Diff'] = df['PressureAI'].astype(float).diff().fillna(0).abs()
        df = df[df['Diff'] <= 1]
        df.loc[:, 'Diff'] = df['PressureAI'].astype(float).diff().fillna(0)
        df.loc[:, 'Group'] = (df['Diff'].abs() > 1).cumsum()
        df = df.groupby('Group').filter(lambda x: len(x) >= 60)  # es werden nur druckbereiche behalten die mehr als 60 messpunkte groß sind
        df.drop(columns=['Diff'], inplace=True)
        df.loc[:, 'Group'] = (df['Group'].diff(1) != 0).cumsum()
        return df

    def find_temperature_groups(self, df: pd.DataFrame) -> pd.DataFrame:
        """Findet Bereiche in denen sich die Temperatur für mindestens 600 Sekunden innerhalb von +-1bar befindet
        und sortiert den eingegebenen Datenframe

        Args:
            df (pd.DataFrame): Dataframe mit einer Column [R/Omiga]

        Returns:
            pd.DataFrame: Dataframe mit gruppierten Temperaturbereichen
        """
        df = df.copy()
        df.loc[:, 'Diff'] = df['R/Omiga'].astype(float).diff().fillna(0).abs()
        df = df[df['Diff'] <= 1]
        df.loc[:, 'Diff'] = df['R/Omiga'].astype(float).diff().fillna(0)
        df.loc[:, 'Group'] = (df['Diff'].abs() > 1).cumsum()
        df = df.groupby('Group').filter(lambda x: len(x) >= 60)  # es werden nur temperaturbereiche behalten die mehr als 60 messpunkte groß sind
        df.drop(columns=['Diff'], inplace=True)
        df['Group'] = (df['Group'].diff(1) != 0).cumsum()
        return df

    def split_groups(self, df: pd.DataFrame) -> dict:
        """Erstellt ein Dictionary mit den Gruppierten Druckplateus als Key und den dazugehörigen Daten als Value

        Args:
            df (pd.DataFrame): Dataframe der nur gruppierte Druckplateus enthält

        Returns:
            dict: Dicionary mit Gruppe als Key und den Daten als Value
        """
        grouped = df.groupby('Group')
        grouped_dfs = {group: data for group, data in grouped}
        return grouped_dfs

    def create_output_df(self, grouped_dfs: dict, windowdefinition: int) -> pd.DataFrame:
        """Erzeugen eines Datenframes im vorgegebenen Format basierend auf den
           voher bestimmten Bereichen in den Messdaten

        Args:
            grouped_dfs (dict): _description_
            windowdefinition (int, optional): 0 = Standardabweichung Druckbasiert
                                              1 = Standardabweichung Temperaturbasiert.

        Returns:
            pd.DataFrame: _description_
        """
        if not windowdefinition:
            windowdefinition = 0

        output_df = pd.DataFrame()
        Start_Timestamp = []
        End_Timestamp = []
        T_in_K = []
        dT_in_K = []
        p_in_bar = []
        dp_in_bar = []
        period = []
        dperiod = []

        for df in grouped_dfs.values():
            if windowdefinition == 1:
                end_index, start_index, min_std = self.find_temperature_window(df)
            else:
                end_index, start_index, min_std = self.find_pressure_window(df)
                dp_in_bar.append(min_std)
            df = df.loc[start_index:end_index]

            if windowdefinition == 1:
                p_in_bar.append(0)
                dp_in_bar.append(0)
            else:
                Pressure_mean = self.calc_pressure_mean(df)
                p_in_bar.append(Pressure_mean)

            df = self.Tempconversion(df)
            Temperature_mean, Temperatre_std = self.calc_temperature_mean_and_std(df)
            T_in_K.append(Temperature_mean), dT_in_K.append(Temperatre_std)

            Periode_mean, Periode_std = self.calc_Period_mean_and_std(df)
            period.append(Periode_mean), dperiod.append(Periode_std)

            Start_Timestamp.append(df.loc[start_index, 'Timestamp'])
            End_Timestamp.append(df.loc[end_index, 'Timestamp'])

        output_data = {
            "Start_Timestamp": Start_Timestamp,
            "End_Timestamp": End_Timestamp,
            "Temperature_mean/K": T_in_K,
            "Temperature_std/K": dT_in_K,
            "Pressure_mean/bar": p_in_bar,
            "Pressure_std/bar": dp_in_bar,
            "Period_mean/s": period,
            "Period_std/s": dperiod
            }
        output_df = pd.DataFrame(output_data)
        return output_df

    def find_first_match_with_tolerance(self, tek_df: pd.DataFrame,
                                        ap_df: pd.DataFrame,
                                        tolerance_seconds=3) -> tuple[int, int]:
        """Findet die indexe der jeweils ersten gleichen Zeitstempel innerhalb der gegebenen Toleranz

        Args:
            tek_df (pd.DataFrame): tek-Daten
            ap_df (pd.DataFrame): ap-Daten
            tolerance_seconds (int, optional): Toleranz der Zeitstempel in Sekunden. Defaults to 3.

        Returns:
            tuple[int,int]: index des tek zeitstempels, index des ap zeitstempels
        """
        tolerance = pd.Timedelta(seconds=tolerance_seconds)
        for td_index, td_row in tek_df.iterrows():
            td_timestamp = td_row['Timestamp']
            for apd_index, apd_row in ap_df.iterrows():
                apd_timestamp = apd_row['Timestamp']
                if abs(td_timestamp - apd_timestamp) <= tolerance:
                    return td_index, apd_index
        return None, None

    def Tempconversion(self, df: pd.DataFrame) -> pd.DataFrame:
        """Methode zum anwenden der Temperaturumrechnung R2T aus Matlab

        Args:
            df (pd.DataFrame): Dataframe mit Widerständen in der Spalte Namens R/Omiga

        Returns:
            pd.DataFrame: Dataframe in dem Widerstände durch Temperaturen ersetzt wurden
        """
        df = df.copy()
        df['R/Omiga'] = df['R/Omiga'].apply(self.R2T)
        df.rename(columns={'R/Omiga': 'Temperature/K'}, inplace=True)
        return df

    def R2T(self, Res: float) -> float:
        """Umrechnung von Widerständen des PT100 zu Temperaturen basierend auf der ITS90 guideline Platin Thermometry

        Args:
            Res (float): Widerstand des PT100 in K

        Returns:
            float: Temperatur in K
        """
        # Kalibirierwerte PT100
        R273 = 100.0016105263
        a_Ga = -0.0200239       # Koeffizient Gallium @ 302.9146 K
        a_In = -0.020085        # Koeffizient Indium @ 429.7485 K

        # Koeffizienten für den Referenz Widerstandswert nach ITS-90
        b = [0.183324722, 0.240975303, 0.209108771, 0.190439972, 0.142648498,
             0.077993465, 0.012475611, -0.032267127, -0.075291522, -0.05647067,
             0.076201285, 0.123893204, -0.029201193, -0.091173542, 0.001317696,
             0.026025526]

        D = [439.932854, 472.41802, 37.684494, 7.472018, 2.920828,
             0.005184, -0.963864, -0.188732, 0.191203, 0.049025]

        W = Res / R273

        if W < 1.15:
            aKoeff = a_Ga
        else:
            aKoeff = a_In

        Wr = W - aKoeff * (W - 1)

        if W < 1:
            bc = 0
            for i in range(1, len(b)):
                bc = bc + b[i] * (((Wr ** (1/6)) - 0.65) / 0.35) ** (i)

            T = (b[0] + bc) * 273.16 - 273.15
        else:
            dc = 0
            for i in range(1, len(D)):
                dc = dc + D[i] * ((Wr - 2.64) / 1.64) ** (i)

            T = D[0] + dc
        T = T + 273.15
        return T

    def find_pressure_window(self, df: pd.DataFrame) -> tuple[float, float, float]:
        """Berechnet die kleinste Standardabweichung eines 10 Minuten Fensters und returned ein Tupel aus Start und End-Index

        Args:
            df (pd.DataFrame): Dataframe der ein Druckplateu enthält

        Returns:
            tuple[float,float,float]: Letzter Index des 10 Minuten Fensters, Erster Index des 10 Minuten Fensters, Standardabweichung des 10 Minuten Fensters
        """
        pressurestd = df['PressureAI'].rolling(window=60).std()
        df.loc[:, 'PressureSTD'] = pressurestd
        min_std = pressurestd.min()
        end_index = pressurestd.idxmin()
        start_index = end_index - 60
        return end_index, start_index, min_std

    def find_temperature_window(self, df: pd.DataFrame) -> tuple[float, float, float]:
        """Berechnet die kleinste Standardabweichung eines 10 Minuten Fensters und returned ein Tupel aus Start und End-Index

        Args:
            df (pd.DataFrame): Dataframe der ein Temperaturplateu enthält

        Returns:
            tuple[float, float, float]: Letzter Index des 10 Minuten Fensters, Erster Index des 10 Minuten Fensters, Standardabweichung des 10 Minuten Fensters
        """
        resistancestd = df['R/Omiga'].rolling(window=60).std()
        df.loc[:, 'ResistanceSTD'] = resistancestd
        min_std = resistancestd.min()
        end_index = resistancestd.idxmin()
        start_index = end_index - 60
        return end_index, start_index, min_std

    def calc_temperature_mean_and_std(self, df: pd.DataFrame) -> tuple[float, float]:
        """Berechnet Standardabweichung und Mittelwerte der Temperatur/K Spalte des eingegeben Dataframes

        Args:
            df (pd.DataFrame): Dataframe der eine Temperatur/K Spalte enthält

        Returns:
            tuple[float,float]: Mittelwert,Standardabweichung
        """
        temperature_mean = df['Temperature/K'].mean()
        temperature_std = df['Temperature/K'].std()
        return temperature_mean, temperature_std

    def calc_Period_mean_and_std(self, df: pd.DataFrame) -> tuple[float, float]:
        """Berechnet Standardabweichung und Mittelwerte der Periode(Raw) Spalte des eingegeben Dataframes

        Args:
            df (pd.DataFrame): Dataframe der eine Periode(Raw) Spalte enthält

        Returns:
            tuple[float,float]: Mittelwert,Standardabweichung
        """
        Periode_mean = df['Periode(Raw)'].astype(float).mean()
        Periode_std = df['Periode(Raw)'].astype(float).std()
        return Periode_mean, Periode_std

    def calc_pressure_mean(self, df: pd.DataFrame) -> float:
        """Berechnet den Mittelwert der PressureAI Spalte des eingegebenen Dataframes

        Args:
            df (pd.DataFrame): Dataframe der eine PressureAI Spalte enthält

        Returns:
            float: Mittelwert
        """
        Pressure_mean = df['PressureAI'].astype(float).mean()
        return Pressure_mean

    def save_dataframe_as_txt(self, data: pd.DataFrame):
        """Methode die ein Filedialog Fenster öffnet um den Speicherort eines Datenframes zu wählen
            und diesen als .txt zu speichern

        Args:
            data (pd.DataFrame): Dataframe der gespeichert werden soll
        """
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if file_path:
            data.to_csv(file_path, sep='\t', index=False)
            print(f"DataFrame gespeichert als: {file_path}")
        return

    def convert_units(self, df: pd.DataFrame, pressure: bool, period: bool) -> pd.DataFrame:
        """Wandelt die Spalten Pressure_mean/bar, Periode_mean/s eines eingegebenen Dataframes
            in Pressure_mean/MPa und Periode_mean/us um

        Args:
            df (pd.DataFrame): Datenframe mit den Spalten Pressure_mean/bar und oder Periode_mean/s
            pressure (bool): Muss True sein um Drücke in MPa umzurechnen, defaults to True
            period (bool): Muss True sein um Perioden in us umzurechnen, defaults to True

        Returns:
            pd.DataFrame: Dataframe mit umberechneten Daten
        """
        if not pressure or not period:
            pressure = True
            period = True
        if pressure is True:
            df['Pressure_mean/bar'] = df['Pressure_mean/bar'] / 10
            df.rename(columns={'Pressure_mean/bar': 'Pressure_mean/MPa'}, inplace=True)
        if period is True:
            df['Period_mean/s'] = df['Period_mean/s'] * 10 ** 6
            df.rename(columns={'Period_mean/s': 'Period_mean/us'}, inplace=True)
        return df

    def densitycalculation(self,
                           df: pd.DataFrame, coeff: tuple[list]
                           ) -> pd.DataFrame:
        """Methode zur Umrechnung von Schwingungsperioden in Dichten

        Args:
            df (pd.DataFrame): Dataframe mit einer Spalte für Druck und Temperatur
            coeff (tuple[list]): acoeff, bcoeff, ccoeff

        Returns:
            pd.DataFrame: Dataframe mit einer Spalte Density/kg/m3
        """
        def calcvalue(row) -> float:
            print('Temp:', row['Temperature_mean/K'], 'Pressure:', row['Pressure_mean/MPa'])
            A = 0
            B = 0
            Tao = 0

            for i in range(len(coeff[0])):
                if i == 0:
                    a = coeff[0][i]
                if i == 1:
                    a = coeff[0][i] * row['Temperature_mean/K']
                if i == 2:
                    a = coeff[0][i] * row['Temperature_mean/K']**2
                if i == 3:
                    a = coeff[0][i] * row['Temperature_mean/K']**3
                if i == 4:
                    a = coeff[0][i] * row['Pressure_mean/MPa']
                if i == 5:
                    a = coeff[0][i] * row['Pressure_mean/MPa']**2
                if i == 6:
                    a = coeff[0][i] * row['Temperature_mean/K'] * row['Pressure_mean/MPa']
                # print(a)
                A = A + a
            # print('A:', A)

            for i in range(len(coeff[1])):
                if i == 0:
                    b = coeff[1][i]
                if i == 1:
                    b = coeff[1][i] * row['Temperature_mean/K']**2
                if i == 2:
                    b = coeff[1][i] * row['Temperature_mean/K']**3
                if i == 3:
                    b = coeff[1][i] * row['Pressure_mean/MPa']
                if i == 4:
                    b = coeff[1][i] * row['Pressure_mean/MPa']**2
                if i == 5:
                    b = coeff[1][i] * row['Temperature_mean/K'] * row['Pressure_mean/MPa']
                B = B + b
            # print('B:', B)

            for i in range(len(coeff[2])):
                if i == 0:
                    c = coeff[2][i]
                if i == 1:
                    c = coeff[2][i] * row['Temperature_mean/K']
                if i == 2:
                    c = coeff[2][i] * row['Temperature_mean/K']**2
                Tao = Tao + c
            # print('Tao0:', Tao)
            A = A/Tao**2
            # print('A/Tao^2:', A)
            Period = row['Period_mean/us']
            # print('Period:', Period)
            density = A * Period**2 - B
            print('Density:', density)
            return density
        df.loc[:, 'Density/kg/m3'] = df.apply(calcvalue, axis=1)
        return df

    def check_dataquality(df: pd.DataFrame, df_type: str):
        """Überprüft die eingelesenen Daten hinsichtlich auf Fehlstellen

        Args:
            df (pd.DataFrame): Dataframe mit Rohdaten
            df_type (str): Tek oder AP

        Raises:
            ValueError: Bei NaN-Werten oder Werten außerhalb des zu erwartenden Bereiches
            soll ein Fehler ausgegeben werden
        """
        min_pressure = -100
        max_pressure = 2000
        min_R_Omiga = 0
        max_R_Omiga = 800
        min_period = 0
        max_period = 1000

        def collect_na_errors(df: pd.DataFrame):
            """Methode zum Zusammenfassen von Fehlern innerhalb eines Dataframes

            Args:
                df (pd.DataFrame): Df bestehend aus Spalten von boolschen Ausdrücken

            Returns:
                _type_: Liste aus Strings mit Fehlereinträgen
            """
            log_entries = []

            for col in df.columns:
                indices = df.index[nan_positions[col]].tolist()

                if indices:
                    start_index = indices[0]
                    end_index = indices[0]

                    for i in range(1, len(indices)):
                        if indices[i] == indices[i-1] + 1:
                            end_index = indices[i]
                        else:
                            if start_index == end_index:
                                log_entries.append(f"Einzelner NaN bei Index {start_index} in Spalte {col}")
                            else:
                                log_entries.append(f"NaN-Bereich von Index {start_index} bis {end_index} in Spalte {col}")

                            start_index = indices[i]
                            end_index = indices[i]

                    if start_index == end_index:
                        log_entries.append(f"Einzelner NaN bei Index {start_index} in Spalte {col}")
                    else:
                        log_entries.append(f"NaN-Bereich von Index {start_index} bis {end_index} in Spalte {col}")
            return log_entries

        # Überprüfen und Ausgeben der Positionen von NaN-Werten ab der ersten Zeile (Index 1)
        nan_positions = df.iloc[1:].isna()  # .iloc[1:] überspringt die nullte Zeile (Index 0)
        if collect_na_errors(nan_positions):
            logging.error(collect_na_errors(nan_positions))

        if df_type == 'AP':
            df['Pressure AI'] = df['Pressure AI'].astype(float)
            invalid_indices = df.index[(df['Pressure AI'] < min_pressure) | (df['Pressure AI'] > max_pressure)].tolist()
            if invalid_indices:
                logging.error(f"Werte außerhalb des erlaubten Intervalls in 'Pressure AI' gefunden an den Indizes: {invalid_indices}. "
                              f"Erlaubtes Intervall ist ({min_pressure} - {max_pressure}).")
            df['Periode (Raw)'] = df['Periode (Raw)'].astype(float)
            invalid_indices = df.index[(df['Periode (Raw)'] < min_period) | (df['Periode (Raw)'] > max_period)].tolist()
            if invalid_indices:
                logging.error(f"Werte außerhalb des erlaubten Intervalls in 'Periode (Raw)' gefunden an den Indizes: {invalid_indices}. "
                              f"Erlaubtes Intervall ist ({min_period} - {max_period}).")

        elif df_type == 'Tek':
            df['R/Omiga'] = df['R/Omiga'].astype(float)
            invalid_indices = df.index[(df['R/Omiga'] < min_R_Omiga) | (df['R/Omiga'] > max_R_Omiga)].tolist()
            if invalid_indices:
                logging.error(f"Werte außerhalb des erlaubten Intervalls in 'R/Omiga' gefunden an den Indizes: {invalid_indices}. "
                              f"Erlaubtes Intervall ist ({min_R_Omiga} - {max_R_Omiga}).")

        try:
            if df_type == 'AP':
                timestamps = pd.to_datetime(df['Timestamp'], format='%Y_%m_%d %H_%M_%S', errors='coerce')
            elif df_type == 'Tek':
                timestamps = pd.to_datetime(df['Date'] + ' ' + df['Time'], format='%Y_%m_%d %H_%M_%S', errors='coerce')

        except Exception as e:
            logging.error(f"Fehler beim Konvertieren: {e}")
            logging.error(timestamps)
            invalid_values = df['Timestamp'][pd.to_datetime(df['Timestamp'], errors='coerce').isna()]
            logging.error("Ungültige Werte in der Timestamp-Spalte gefunden:")
            logging.error(invalid_values)
        return


class Measurementdata(datamethods):
    """Erzeugt eine Instanz einer auswertbaren Messdatei"""
    def __init__(self, tek_filepath: str, ap_filepath: str):
        self.tek_df = self.get_teK_data(tek_filepath)
        self.ap_df = self.get_ap_data(ap_filepath)
        self.measurement_df = pd.DataFrame()
        self.output_df = pd.DataFrame()

    def build_outputdataframe(self, coefficients: tuple):
        tek_df = self.prepare_tek_df(self.tek_df)
        ap_df = self.prepare_ap_df(self.ap_df)
        measurement_df = self.combine_dataframes(tek_df, ap_df)
        self.measurement_df = self.find_pressure_groups(measurement_df)
        Measurementdatadict = self.split_groups(self.measurement_df)
        output_df = self.create_output_df(Measurementdatadict, 0)
        output_df = self.convert_units(output_df, True, True)
        output_df = self.densitycalculation(output_df, coefficients)
        return output_df
