"""Paths, column definitions and experiment settings."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_PATH = ROOT / "data" / "cirrhosis.csv"
DEFAULT_RESULTS_DIR = ROOT / "results"

DATA_URL = "https://archive.ics.uci.edu/static/public/878/data.csv"
DATA_SHA256 = "539c167d30de2dc84d23376712b7f96b4ebb77d76f375574d02d2c51b76861cf"

SEED = 42
TEST_SIZE = 0.30
CV_FOLDS = 5
CV_REPEATS = 3
N_BOOTSTRAP = 2000

DAYS_PER_YEAR = 365.25

NUMERIC = [
    "Age", "Bilirubin", "Cholesterol", "Albumin", "Copper", "Alk_Phos",
    "SGOT", "Tryglicerides", "Platelets", "Prothrombin",
]
# Right-skewed laboratory values, modelled on the log scale.
LOG_SCALE = [
    "Bilirubin", "Cholesterol", "Copper", "Alk_Phos", "SGOT",
    "Tryglicerides", "Prothrombin",
]
BINARY = ["Sex", "Ascites", "Hepatomegaly", "Spiders"]
ORDINAL = ["Edema", "Stage"]
BASELINE_FEATURES = NUMERIC + BINARY + ORDINAL
ENGINEERED_FEATURES = ["Prothrombin_Albumin_Ratio", "Fluid_Overload"]

# Never model inputs. N_Days is follow-up time (known only afterwards), Status
# is the outcome, ID is an identifier, and a missing Drug value marks exactly
# the patients who were not randomised.
NON_PREDICTORS = ["ID", "N_Days", "Status", "Drug"]
