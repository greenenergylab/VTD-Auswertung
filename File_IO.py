import json


class Config_IO:
    """Verarbeitung aller für das Programm nötige Eingaben durch eine Configdatei
    """
    def __init__(self, config_path: str):
        """Initialisieren der Informationen aus der Configdatei"""
        self.config = self.get_config(config_path)
        self.tek_path = self.config["TEK_filepath_rawdata"]
        self.ap_path = self.config["AP_filepath_rawdata"]
        self.calibration = self.config["Calibrationrequired"]
        self.acoeff = self.config["A_Coefficients"]
        self.bcoeff = self.config["B_Coefficients"]
        self.ccoeff = self.config["C_Coefficients"]
        self.calibrationfluids = self.config["Calibrationfluids"]

    def get_config(self, filepath: str):
        """Übergabe der json Datei in das FileIO Objekt"""
        with open(filepath) as file:
            config = json.load(file)
        return config
