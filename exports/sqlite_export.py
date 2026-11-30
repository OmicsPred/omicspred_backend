import os
import gzip
import csv
import sqlite3
import shutil
from omicspred.models import *


class SqliteExport:

    # Flag for GTEx studies
    gtex_prefix_study = 'GTExV8'
    # For GTEx studies
    tissues_mapping = {
        "subcutaneous adipose tissue": "Adipose_Subcutaneous",
        "omental fat pad": "Adipose_Visceral_Omentum",
        "adrenal gland": "Adrenal_Gland",
        "ascending aorta": "Artery_Aorta",
        "coronary artery": "Artery_Coronary",
        "tibial artery": "Artery_Tibial",
        "amygdala": "Brain_Amygdala",
        "anterior cingulate cortex": "Brain_Anterior_cingulate_cortex_BA24",
        "caudate nucleus": "Brain_Caudate_basal_ganglia",
        "cerebellar hemisphere": "Brain_Cerebellar_Hemisphere",
        "cerebellum": "Brain_Cerebellum",
        "frontal cortex": "Brain_Cortex",
        "dorsolateral prefrontal cortex": "Brain_Frontal_Cortex_BA9",
        "Ammon's horn": "Brain_Hippocampus",
        "hypothalamus": "Brain_Hypothalamus",
        "nucleus accumbens": "Brain_Nucleus_accumbens_basal_ganglia",
        "putamen": "Brain_Putamen_basal_ganglia",
        "C1 segment of cervical spinal cord": "Brain_Spinal_cord_cervical_c-1",
        "substantia nigra": "Brain_Substantia_nigra",
        "breast epithelium": "Breast_Mammary_Tissue",
        "fibroblast derived cell line": "Cells_Cultured_fibroblasts",
        "lymphoblast": "Cells_EBV-transformed_lymphocytes",
        "sigmoid colon": "Colon_Sigmoid",
        "transverse colon": "Colon_Transverse",
        "gastroesophageal sphincter": "Esophagus_Gastroesophageal_Junction",
        "esophagus squamous epithelium": "Esophagus_Mucosa",
        "esophagus muscularis mucosa": "Esophagus_Muscularis",
        "right atrium auricular region": "Heart_Atrial_Appendage",
        "left ventricle myocardium": "Heart_Left_Ventricle",
        "cortex of kidney": "Kidney_Cortex",
        "right lobe of liver": "Liver",
        "upper lobe of left lung": "Lung",
        "anterior lingual gland": "Minor_Salivary_Gland",
        "gastrocnemius medialis": "Muscle_Skeletal",
        "tibial nerve": "Nerve_Tibial",
        "ovary": "Ovary",
        "body of pancreas": "Pancreas",
        "pituitary gland": "Pituitary",
        "prostate gland": "Prostate",
        "suprapubic skin": "Skin_Not_Sun_Exposed_Suprapubic",
        "lower leg skin": "Skin_Sun_Exposed_Lower_leg",
        "Peyer's patch": "Small_Intestine_Terminal_Ileum",
        "spleen": "Spleen",
        "stomach": "Stomach",
        "testis": "Testis",
        "thyroid gland": "Thyroid",
        "uterus": "Uterus",
        "vagina": "Vagina",
        "venous blood": "Whole_Blood"
    }
    methods_mapping = {
        'Enet': 'Elastic Net',
        'MASHR': 'MASHR'
    }
    platforms_mapping = {
        'eQTL': 'RNAseq - Expression',
        'sQTL': 'RNAseq - Splicing'
    }


    def __init__(self, opp_id:str, sqlite_dir:str, scoring_files_dir:str, datasets: list, use_different_id_as_gene:bool, sqlite_default_values:dict, has_rho:bool, insert_block_max:int=100):
        self.opp_id = opp_id
        self.sqlite_dir = sqlite_dir
        self.scoring_files_dir = scoring_files_dir
        self.datasets = datasets # List of Dataset models
        self.use_different_id_as_gene = use_different_id_as_gene
        self.sqlite_default_values = sqlite_default_values
        self.has_rho = has_rho
        self.insert_block_max = insert_block_max


    def read_scoring_file(self, dataset_dir:str, score_id:str, reported_trait_id:str, genome_build:str) -> list:
        ''' Read content of the scoring file '''

        data = []
        # Fetch correct directory (usually composed of the dataset ID + suffix)
        if not os.path.isdir(f'{self.scoring_files_dir}/{dataset_dir}'):
            for ds_dir in os.listdir(self.scoring_files_dir):
                if ds_dir.startswith(dataset_dir) and os.path.isdir(f'{self.scoring_files_dir}/{ds_dir}'):
                    dataset_dir = ds_dir
                    break
        if not os.path.isdir(f'{self.scoring_files_dir}/{dataset_dir}'):
            print(f">> Can't find the directory {self.scoring_files_dir}/{dataset_dir}")
            exit()

        # Initiate file path(s)
        scoring_file = f'{self.scoring_files_dir}/{dataset_dir}/{score_id}.txt'
        scoring_file_gz = f'{self.scoring_files_dir}/{dataset_dir}/{score_id}.txt.gz'

        if not os.path.isfile(scoring_file):
            scoring_file = f'{self.scoring_files_dir}/{dataset_dir}/{score_id}_model.txt'

        # Case of a text file
        if os.path.isfile(scoring_file):
            with open(scoring_file, newline='') as sc_file:
                # Ignore lines starting with '#'
                reader = csv.DictReader(filter(lambda row: row[0]!='#', sc_file), delimiter='\t')
                for row in reader:
                    variant_info = self.get_variant_info(row,score_id,reported_trait_id,genome_build)
                    data.append(variant_info)
        # Case of a zipped file
        elif os.path.isfile(scoring_file_gz):
            with gzip.open(scoring_file_gz, mode="rt") as sc_file:
                # Ignore lines starting with '#'
                reader = csv.DictReader(filter(lambda row: row[0]!='#', sc_file), delimiter='\t')
                for row in reader:
                    variant_info = self.get_variant_info(row,score_id,reported_trait_id,genome_build)
                    data.append(variant_info)
        else:
            print(f">>> ERROR: file not found ({scoring_file} nor {scoring_file_gz}")
        return data


    # def get_variant_info(self, row:dict, score_id:str, dataset_name:str, reported_trait_id:str, genome_build:str) -> tuple:
    def get_variant_info(self, row:dict, score_id:str, reported_trait_id:str, genome_build:str) -> tuple:
        ''' Fetch variant information of a row in the scoring file '''
        rsid = None
        if 'rsID' in row.keys():
            rsid = row['rsID']
        elif 'rsid' in row.keys():
            rsid = row['rsid']
        varid = None
        if 'chr_name' in row.keys() and 'chr_position' in row.keys():
            # 1_156000340_A_G_b38
            to_replace = 'GRCh' if genome_build.startswith('GRCh') else 'hg'
            build = 'b'+genome_build.replace(to_replace,'')
            varid = f"{row['chr_name']}_{row['chr_position']}_{row['other_allele']}_{row['effect_allele']}_{build}"
            if not rsid:
                rsid = f'chr{row['chr_name']}:{row['chr_position']}'
        elif 'variant_description' in row.keys():
            if row['variant_description'].startswith('variant_id=chr'):
                varid = row['variant_description'].split('=')[1]
        if self.use_different_id_as_gene == 'opgs_id':
            variant_info_list = [
                score_id,         # omicspred_id as 'gene'
            ]
        else:
           variant_info_list = [
                reported_trait_id, # gene
            ]
        variant_info_list.extend([
            rsid,                 # rsid
            varid,                # var_id
            row['other_allele'],  # ref_allele
            row['effect_allele'], # eff_allele
            row['effect_weight']  # weight
        ])
        return tuple(variant_info_list)
    

    def create_table_extra(self, cur:sqlite3.Cursor, omics_type:str) -> list:
        if self.use_different_id_as_gene == 'opgs_id':
            cols_extra = ['gene', 'genename', 'gene_type']
        else:
            cols_extra = ['omicspred_id', 'gene', 'genename', 'gene_type']
        if omics_type == 'Proteomics':
            cols_extra.append('protein')
        elif omics_type == 'Metabolomics':
             cols_extra.append('metabolite')
        if self.has_rho:
            cols_extra.extend(['"n.snps.in.model"', 'cv_R2_avg', '"pred.perf.R2"', 'nested_cv_fisher_pval', 'rho_avg', '"pred.perf.pval"', '"pred.perf.qval"'])
        else:
            cols_extra.extend(['"n.snps.in.model"', '"pred.perf.R2"', '"pred.perf.pval"', 'rho_avg', '"pred.perf.qval"'])
        cur.execute("DROP TABLE IF EXISTS extra;")
        cur.execute(f"CREATE TABLE extra({', '.join(cols_extra)})")
        return cols_extra


    def create_table_weights(self, cur:sqlite3.Cursor) -> None:
        if self.use_different_id_as_gene == 'opgs_id':
            cols_weights = ['gene']
        else:
            cols_weights = ['omicspred_id', 'gene']
        cols_weights.extend(['rsid', 'varID', 'ref_allele', 'eff_allele','weight'])
        cur.execute("DROP TABLE IF EXISTS weights;")
        cur.execute(f"CREATE TABLE weights({', '.join(cols_weights)})")


    def create_other_tables(self, cur:sqlite3.Cursor) -> None:
        # Table 'sample_info'
        cur.execute("DROP TABLE IF EXISTS sample_info;")
        cur.execute(f'CREATE TABLE sample_info("n.samples")')

        # Table 'genome_build'
        cur.execute("DROP TABLE IF EXISTS genome_build;")
        cur.execute(f'CREATE TABLE genome_build("build")')

    def insert_training_samples(self, cur:sqlite3.Cursor, con:sqlite3.Connection, dataset:Dataset) -> None:
        # Training samples
        sample_count = 0
        for sample_training in dataset.samples_training.all():
            sample_count += sample_training.sample_number
        if sample_count != 0:
            cur.execute("INSERT INTO sample_info VALUES (?)", (sample_count,))
            con.commit()

    def get_metrics(self,score:Score) -> dict:
        metrics = {}
        for perf in score.score_performance.all():
            if perf.eval_type == 'Training' or perf.eval_type == 'T':
                for metric in perf.performance_metric.all():
                    if metric.name_short == 'R2':
                        metrics['R2'] = metric.estimate
                        metrics['R2_pval'] = metric.pvalue
                    elif metric.name_short == 'Rho':
                        metrics['Rho'] = metric.estimate
                        metrics['Rho_pval'] = metric.pvalue
        return metrics


    def get_score_data(self, dataset_name:str, score:Score, gene:Gene, reported_trait_id:str, gene_id:str, omics_type:str, metrics:dict) -> dict:
        score_id = score.id
        if dataset_name and dataset_name.startswith(self.gtex_prefix_study):
            score_data = {
                'omicspred_id': score_id,
                'gene': reported_trait_id,
                'genename': gene.name,
                'gene_type': gene.biotype
            }
        else:
            match self.use_different_id_as_gene:
                case 'opgs_id':
                    score_data = {
                        'gene': score_id,
                        'gene_id': gene_id,
                        'genename': gene.name if gene else None,
                        'gene_type': gene.biotype if gene else None
                    }
                case 'name':
                    score_data = {
                        'omicspred_id': score_id,
                        'gene': reported_trait_id,
                        'genename': gene.name,
                        'gene_type': gene.biotype
                    }
                case _:
                    score_data = {
                        'omicspred_id': score_id,
                        'gene': gene_id,
                        'genename': gene.name,
                        'gene_type': gene.biotype
                    }
        if omics_type == 'Proteomics':
            proteins = score.proteins.all()
            protein = proteins[0]
            score_data['protein'] = protein.external_id
        elif omics_type == 'Metabolomics':
            metabolites = score.metabolites.all()
            metabolite = metabolites[0]
            score_data['metabolite'] = metabolite.name if metabolite.name else metabolite.external_id
        metrics_keys = metrics
        score_data['"n.snps.in.model"'] = score.variants_number
        score_data['"pred.perf.qval"'] = None
        if self.has_rho:
            score_data['cv_R2_avg'] = metrics['R2'] if 'R2' in metrics_keys else None
            score_data['"pred.perf.R2"'] = None
            score_data['nested_cv_fisher_pval'] = metrics['R2_pval'] if 'R2_pval' in metrics_keys else None
            score_data['rho_avg'] = metrics['Rho'] if 'Rho' in metrics_keys else None
            score_data['"pred.perf.pval"'] = metrics['Rho_pval'] if 'Rho_pval' in metrics_keys else None
        else:
            score_data['"pred.perf.R2"'] = metrics['R2'] if 'R2' in metrics_keys else None
            score_data['"pred.perf.pval"'] = metrics['R2_pval'] if 'R2_pval' in metrics_keys else None
            score_data['rho_avg'] = metrics['Rho'] if 'Rho' in metrics_keys else None
        return score_data


    def generate_sqlite_files(self,skip_zip:bool=False):
        ds_count = 1
        ds_total_count = len(self.datasets)
        for dataset in self.datasets:
            print(f"- Dataset: {dataset.id} ({ds_count}/{ds_total_count})")
            genome_build = ''
            ds_count += 1
            dataset_name = dataset.name
            omics_type = dataset.platform.platform_master.type
            dataset_label = dataset_name if dataset_name else dataset.platform.name
            if dataset_name and dataset_name.startswith(self.gtex_prefix_study):
                ds_components = dataset_name.split(' - ')
                dataset_label = f'{ds_components[0]}_{ds_components[3]}_{ds_components[1]}_{ds_components[2]}'
                method_name = self.methods_mapping[ds_components[2]]
                platform_name = self.platforms_mapping[ds_components[1]]
                if method_name != self.sqlite_default_values['method_name'] or platform_name != self.sqlite_default_values['platform_name']:
                    print('\t> Skipped')
                    continue
            dataset_label = dataset_label.replace(' - ','_').replace(' ','_').replace("'",'_').replace("-",'_').replace("/","-")
            sql_file = f'{dataset.id}_{dataset_label}.db'
            # print(f'dataset_name: {dataset_name}')
            # print(f'label: {dataset_label}')
            print(f"\t-> SQLite: {sql_file}")
            
            ## Create database
            sqlite_filepath = f'{self.sqlite_dir}/{sql_file}'
            con = sqlite3.connect(sqlite_filepath)
            cur = con.cursor()

            ## Create tables
            # Table 'extra'
            cols_extra = self.create_table_extra(cur,omics_type)

            # Table 'weights'
            self.create_table_weights(cur)

            # Table 'sample_info' and 'genome_build'
            self.create_other_tables(cur)

            # For GTEx datasets
            dataset_tissue = dataset.tissue.label
            if dataset_tissue in self.tissues_mapping.keys() and 'GTEx' in dataset.name:
                dataset_dir = self.tissues_mapping[dataset_tissue]
            else:
                dataset_dir = dataset.id
            insert_extra_block = []
            insert_weights_block = []

            # Training samples
            self.insert_training_samples(cur,con,dataset)

            extra_values_list = [ '?' for x in cols_extra]
            extra_values = ', '.join(extra_values_list)

            # For each score
            scores = Score.objects.filter(dataset=dataset).order_by('num')
            for score in scores:
                score_id = score.id
                gene = None
                gene_id = None
                genes = score.genes.all()
                if genes:
                    gene = genes[0]
                    gene_id = gene.external_id
                reported_trait_id = score.trait_reported_id
                if dataset_name and self.gtex_prefix_study in dataset_name and score.name.startswith('intron_'):
                    intron_name = score.name.split('_')
                    reported_trait_id = f'{intron_name[0]}_{intron_name[1]}_{intron_name[2]}_{intron_name[3]}'
                elif self.use_different_id_as_gene == 'name':
                    reported_trait_id = score.name
                # Get performance metrics (Training)
                metrics = self.get_metrics(score)

                # Genome build
                if genome_build == '':
                    genome_build = score.variants_genomebuild

                # 1 - Extract metadata data from DB + insert data in SQLite
                score_data = self.get_score_data(dataset_name,score,gene,reported_trait_id,gene_id, omics_type, metrics)
                data_list = []
                for col in cols_extra:
                    data_list.append(score_data[col])
                data2insert = tuple(data_list)
                insert_extra_block.append(data2insert)

                if len(insert_extra_block) == self.insert_block_max:
                    cur.executemany(f"INSERT INTO extra VALUES({extra_values})", insert_extra_block)
                    con.commit()
                    insert_extra_block = []

                # 2 - Extract data from scoring file + insert data in SQLite
                weights_values = '?, ?, ?, ?, ?, ?'
                insert_weights_block = self.read_scoring_file(dataset_dir,score_id,reported_trait_id,genome_build)
                cur.executemany(f"INSERT INTO weights VALUES({weights_values})", insert_weights_block)
                con.commit()

            # TODO: place in function to avoid code duplication
            if len(insert_extra_block) != 0:
                cur.executemany(f"INSERT INTO extra VALUES({extra_values})", insert_extra_block)
                con.commit()
                insert_extra_block = []

            # Add genome build information
            if genome_build == '':
                genome_build = 'NA'
            cur.execute("INSERT INTO genome_build VALUES (?)", (genome_build,))
            con.commit()

            # Gzip the SQLite file
            if not skip_zip:
                with open(sqlite_filepath, 'rb') as f_in:
                    with gzip.open(f'{sqlite_filepath}.gz', 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                os.remove(sqlite_filepath)
                print(f"\t-> File zipped")

        con.close()