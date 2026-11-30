## Project info
study_name = '<name_of_the_study_dir>'
project_dir = '<root_dir_of_omicspred>'
study_dir = f'{project_dir}/Studies/{study_name}'

## Dataset selection
dataset_selection = { '<dataset_column>': '<dataset_value(s)>' }
# e.g.:
# 'publication_id': 1
# 'num': 208
# 'id__in': ['OPD000056','OPD000105','OPD000154','OPD000203']
# 'num__in': ['56','105','154','203']
use_dataset_name = True

# Metadata exports
metadata_exports_dir = '<path_to_directory>'
sqlite_exports_dir = '<path_to_sqlite_directory>' # Uncompressed databases

# PheWAS exports
phewas_exports_dir = '<path_to_directory>'

# SQLite exports
sqlite_default_values = {
    'opp_id': '<dataset_id>', # e.g. OPP000003
    'sqlite_dir': '<path_to_directory_to_store_sqlite_files>',
    'scoring_files_dir': '<path_to_scoring_files_dataset_directory>', # Uncompressed dataset directory 
    'method_name': '<dataset_method_name>',  # Only needed for GTEx exports
    'platform_name': '<platform_name>',      # Only needed for GTEx exports
    'use_different_id_as_gene': '<opgs_id_OR_name>', # Use the OmicsPred ID, the score name in the 'gene' column or not. None if the key is missing
    'use_rho': '<True_or_False>' # Indicate if the data contains Rho values
}

# Scoring files exports - only for PredictDB studies
scoring_file_config = {
    'pmid': '<pubmed ID>', # e.g. 32913098
    'variant_coords_sqlite_db_file': '<path_to_variant_coords_knowledge_base>', # Will be created if it doesn't exist yet
    'dbs_location': '<path_to_sqlite_directory>',
    'scores_root_dir': '<path_to_directory_to_store_the_scoring_files',
    'sqlite_file_prefix': '<sqlite_file_prefix>', # e.g. 'mashr_'
    'sqlite_file_suffix': '<sqlite_file_suffix>', # e.g. '_model'
    'ds_name': '<dataset_name_or_part_of_its_name>' # e.g. '- sQTL - MASHR -'
}

# Scoring files exports - from text files
scoring_file_from_file_config = {
    'publication_id': '<OPP ID>', # e.g. OPP000001
    'input_dir_root': '<path_to_dir_containing_raw_scoring_files>',
    'output_dir_root': '<path_to_omicspred_scoring_files_output_dir>'
}