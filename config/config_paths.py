# _*_  encoding:utf-8 _*_
# ProjectName: datasets_handle_platform
# FileName: config_paths
# Autor: Lewis
# Date: 2026/5/15 16:23
import os
from pathlib import Path


CURRENT_PROJECT_ROOT = Path(__file__).parent.parent.resolve()

SOURCE_MAPPING_PATH = CURRENT_PROJECT_ROOT / 'config' / 'source_mapping.yaml'
METRICS_PATH = CURRENT_PROJECT_ROOT / 'config' / 'metrics.yaml'



DB_PATH = CURRENT_PROJECT_ROOT / 'local_db' / 'data_platform.db'

OUTPUT_FOLDER = CURRENT_PROJECT_ROOT / 'data'/'output'

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

METRICS_OUTPUT_PATH = OUTPUT_FOLDER / 'metrics_output.json'

