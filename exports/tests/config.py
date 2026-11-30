import os

current_dir = os.getcwd()

## Project info
study_name = 'data'
project_dir = current_dir+'/exports/tests'
study_dir = f'{project_dir}/{study_name}'

dataset_selection = { 'publication_id': 1 }
use_dataset_name = False


metadata_exports_dir = project_dir+'/output'
phewas_exports_dir = project_dir+'/output'
sqlite_exports_dir = project_dir+'/data/'


sqlite_default_values = {
    'opp_id': 'OPP000001',
    'sqlite_dir': project_dir+'/output/',
    'scoring_files_dir': project_dir+'/data/scoring_files',
    'use_different_id_as_gene': 'opgs_id',
    'has_rho': True
}