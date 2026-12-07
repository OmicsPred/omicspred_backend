from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from django.contrib.postgres.fields import DecimalRangeField
from datetime import datetime


box_shared_url = 'https://app.box.com/shared/static/'
box_folder_shared_url = 'https://app.box.com/s/'
default_license = 'Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)'

class Species(models.Model):
    """ Class for species information """
    taxonomy_id = models.IntegerField('NCBI Taxonomy ID', primary_key=True)
    name = models.CharField('Common name', max_length=100)
    name_latin = models.CharField('Latin name', max_length=100)


class Publication(models.Model):
    """ Class for publications with OmicsPred """

    num = models.IntegerField('Publication Number (OPP)', primary_key=True)
    id = models.CharField('Publication ID (OPP)', max_length=20, db_index=True)

    pmid = models.IntegerField('PubMed ID (PMID)', null=True)

    # Key information (also) in the spreadsheet
    doi = models.CharField('digital object identifier (doi)', max_length=100, null=True)

    journal = models.CharField('Journal Name', max_length=100)
    firstauthor = models.CharField('First Author', max_length=50)

    # Information extracted from EuropePMC
    authors = models.TextField('Authors')
    title = models.TextField('Title')
    date_publication = models.DateField('Publication Date')

    date_released = models.DateField('OmicsPred Release Date', null=True, db_index=True)

    PUBLICATION_TYPE_CHOICES = [
        ('Genetic Score', 'Genetic Score'),
        ('PheWAS', 'PheWAS'),
        ('Genetic Score and PheWAS', 'Genetic Score and PheWAS')
    ]
    publication_type = models.CharField(max_length=40,
        choices=PUBLICATION_TYPE_CHOICES,
        default='Genetic Score',
        db_index=True
    )

    # Curation information
    CURATION_STATUS_CHOICES = [
        ('C',  'Curated'),
        ('ID', 'Curated - insufficient data'),
        ('IP', 'Curation in Progress'),
        ('AW', 'Awaiting Curation'),
        ('E',  'Embargoed')
    ]
    curation_status = models.CharField(max_length=2,
                            choices=CURATION_STATUS_CHOICES,
                            default='AW',
                            verbose_name='Curation Status'
                            )
    curation_notes = models.TextField('Curation Notes', default='')

    # Methods
    def __str__(self):
        return f'{self.firstauthor} | PMID:{self.pmid}'

    class Meta:
        get_latest_by = 'num'

    def set_publication_ids(self, n):
        self.num = n
        self.id = 'OPP' + str(n).zfill(6)

    # @property
    # def is_preprint(self):
    #     return 'bioRxiv' in self.journal or 'medRxiv' in self.journal

    @property
    def pub_year(self):
        # Dependant on the context, sometimes the date_publication is returned as a string
        pub_date = self.date_publication
        if type(pub_date) == str:
            pub_date = datetime.strptime(pub_date, '%Y-%m-%d')
        return pub_date.strftime('%Y')

    @property
    def phewas_count(self):
        return self.score_phewas_publication.count()
        # return self.score_phewas_publication.only('id','publication_id').count()


class Cohort(models.Model):
    """ Class to describe cohorts used in samples """
    name_short = models.CharField('Cohort Short Name', max_length=100, db_index=True)
    name_full = models.CharField('Cohort Full Name', max_length=1000)
    name_others = models.TextField('Previous/other/additional names (e.g. sub-cohorts)', null=True)
    url = models.CharField('Cohort URL', max_length=100)
    description = models.TextField('Cohort additional information', null=True)

    def __str__(self):
        return self.name_short


class PlatformMaster(models.Model):
    """ Class to describe the platform used to get the omics data """
    name = models.CharField('Platform name', max_length=100)
    full_name = models.CharField('Platform full name', max_length=100)
    technique = models.CharField('Platform technique', max_length=100)
    type = models.CharField('Platform type', max_length=100)

    @property
    def versions(self):
        versions_list = []
        for platform in self.platform_version.all():
            if platform.version:
                versions_list.append(platform.version)
        return sorted(versions_list)

    @property
    def scores_count(self):
        total_count = 0
        # Platforms version
        for p_version in self.platform_version.all():
            # Datasets
            for dataset in p_version.platform_dataset.all():
                total_count += dataset.scores_count
        return total_count


class Platform(models.Model):
    """ Class to describe the versioned platform used to get the omics data """
    name = models.CharField('Platform name', max_length=100, db_index=True)
    version = models.CharField('Platform version', max_length=50)
    platform_master = models.ForeignKey(PlatformMaster, on_delete=models.CASCADE, related_name='platform_version', verbose_name='Platform')

    @property
    def scores_count(self):
        total_count = 0
        for dataset in self.platform_dataset.all():
            total_count += dataset.scores_count
        return total_count


class Tissue(models.Model):
    """ Class to store Tissue/Trait Ontology entries """
    id = models.CharField('Ontology ID', max_length=30, primary_key=True)
    label = models.CharField('Ontology Label', max_length=500, db_index=True)
    description = models.TextField('Tissue/Trait Description', null=True)
    url = models.CharField('Ontology URL', max_length=500)
    type = models.CharField('Entry type', max_length=100, null=True)

    child_efos = models.ManyToManyField('self', verbose_name='Children Ontology Entry', symmetrical=False, related_name='parent_efos')

    @property
    def scores_count(self):
        total_count = 0
        for dataset in self.tissue_dataset.all():
            total_count += dataset.scores_count
        return total_count


class Sample(models.Model):
    """Class to describe samples used in variant associations and PGS training/testing"""

    # Sample Information
    platform_version = models.CharField('Platform version', max_length=50)
    tissue_name = models.CharField('Tissue name', max_length=100, null=True)

    ## Numbers
    sample_number = models.IntegerField('Number of Individuals', null=True)
    sample_cases = models.IntegerField('Number of Cases', null=True)
    sample_controls = models.IntegerField('Number of Controls', null=True)
    sample_percent_male = models.FloatField('Percent of Participants Who are Male', validators=[MinValueValidator(0), MaxValueValidator(100)], null=True)
    sample_age = models.FloatField('Sample Age', null=True)
    sample_age_sd = models.FloatField('Mean standard deviation of Age', null=True)


    ## Ancestry
    ancestry_broad = models.CharField('Broad Ancestry Category', max_length=250)
    ancestry_free = models.TextField('Ancestry (e.g. French, Chinese)', null=True)
    ancestry_country = models.TextField('Country of Recruitment', null=True)
    ancestry_additional = models.TextField('Additional Ancestry Description', null=True)
    ANCESTRY_ASSIGNMENT_CHOICES = [
        ('SR', 'Self reported'),
        ('GS', 'Genetic similarity'),
        ('GSR', 'Genetic similarity to reference panel'),
        ('AS', 'Author statement - no method reported'),
        ('INF', 'Curator inferred ancestry label from cohort description (e.g. country of recruitment)'),
        ('NR', 'No population descriptor or inferrable CoR provided')
    ]
    ancestry_assignment = models.CharField(max_length=4,
        choices=ANCESTRY_ASSIGNMENT_CHOICES,
        default='SR',
        db_index=False
    )

    ## Cohorts/Sources
    source_gwas_catalog = models.CharField('GWAS Catalog Study ID (GCST...)', max_length=20, null=True)
    source_pmid = models.IntegerField('Source PubMed ID (PMID)', null=True)
    source_doi = models.CharField('Source DOI', max_length=100, null=True)
    cohorts = models.ManyToManyField(Cohort, verbose_name='Cohort(s)', related_name='cohorts_sample')
    cohorts_additional = models.TextField('Additional Sample/Cohort Information', null=True)

    # curation_notes = models.TextField('Curation Notes', default='')

    def __str__(self):
        s = 'Sample {}'.format(str(self.pk))
        if self.ancestry_broad:
            s += ' - {}'.format(self.ancestry_broad)
        s += ' '+str(self.display_sample_number_total)
        return s


    def list_cohortids(self):
        return [x.name_short for x in self.cohorts.all()]

    @property
    def sample_cases_percent(self):
        if self.sample_cases != None:
            percent = (self.sample_cases / self.sample_number) * 100
            return round(percent,2)
        else:
            return None

    # @property
    # def display_samples(self):
    #     sinfo = [common.individuals_format(self.sample_number)]
    #     if self.sample_cases != None:
    #         sstring = '[ {:,} cases'.format(self.sample_cases)
    #         if self.sample_controls != None:
    #             sstring += ', {:,} controls'.format(self.sample_controls)
    #         sstring += ' ]'
    #         sinfo.append(sstring)
    #     if self.sample_percent_male != None:
    #         sinfo.append('%s %% Male samples'%str(round(self.sample_percent_male,2)))
    #     return sinfo

    @property
    def display_samples_for_table(self):
        div_id = "sample_"+str(self.pk)
        sstring = ''
        if self.sample_cases != None:
            sstring += '<div><a class="toggle_table_btn pgs_btn_plus pgs_helptip" id="{}" title="Click to show/hide the details">{}</a></div>'.format(div_id,self.sample_number)
            sstring += '<div class="toggle_list" id="list_'+div_id+'">'
            sstring += '<span class="only_export">[</span>'
            sstring += '<ul>\n<li>{:,} cases</li>\n'.format(self.sample_cases)
            if self.sample_controls != None:
                sstring += '<li><span class="only_export">, </span>'
                sstring += '{:,} controls</li>'.format(self.sample_controls)
            sstring += '</ul>'
            sstring += '<span class="only_export">]</span>'
            sstring += '</div>'
        else:
            sstring += self.display_sample_number_total
        if self.sample_percent_male != None:
            sstring += '<span class="only_export">, </span>'
            sstring += '<div class="mt-2 smaller-90">%s %% Male samples</div>'%str(round(self.sample_percent_male,2))
        return sstring

    @property
    def display_sample_number_total(self):
        ssinfo = 'NR'
        if self.sample_number != None:
            # ssinfo = common.individuals_format(self.sample_number)
            ssinfo = self.sample_number
        return ssinfo

    @property
    def display_sample_number_detail(self):
        sinfo = []
        if self.sample_cases != None:
            sinfo.append('<div class="sample_cases">{:,} cases ({}%)</div>'.format(self.sample_cases, self.sample_cases_percent))
            if self.sample_controls != None:
                sinfo.append('<div class="sample_controls">{:,} controls</div>'.format(self.sample_controls))
        if self.sample_percent_male != None:
            sinfo.append('<div class="sample_male">%s%% Male samples</div>'%str(round(self.sample_percent_male,2)))
        return sinfo

    @property
    def display_sample_category_number(self):
        data = []
        if self.sample_cases != None:
            data.append({'name': 'Cases', 'value': self.sample_cases})
            if self.sample_controls != None:
                data.append({'name': 'Controls', 'value': self.sample_controls})
        return data

    @property
    def display_sample_gender_percentage(self):
        data = []
        if self.sample_percent_male != None:
            percent_male = round(self.sample_percent_male,2)
            data = [
                { 'name': '% Male', 'value': percent_male },
                { 'name': '% Female', 'value': round(100-percent_male,2) }
            ]
        return data

    @property
    def display_sources(self):
        d = {}
        if self.source_GWAS_catalog:
            d['GCST'] = self.source_GWAS_catalog
        if self.source_PMID:
            d['PMID'] = self.source_PMID
        if self.source_DOI:
            d['DOI'] = self.source_DOI
        return d

    @property
    def display_ancestry(self):
        if self.ancestry_free in ['NR', '', None]:
            return self.ancestry_broad
        else:
            return '{}<br/><small>({})</small>'.format(self.ancestry_broad, self.ancestry_free)

    @property
    def display_ancestry_inline(self):
        if self.ancestry_free in ['NR', '', None]:
            return self.ancestry_broad
        else:
            return '{} <small>({})</small>'.format(self.ancestry_broad, self.ancestry_free)


class Dataset(models.Model):
    """ Class providing additional information to the Platform """
    num = models.IntegerField('Dataset Number (OPD)', primary_key=True)
    id = models.CharField('Dataset ID (OPD)', max_length=20, db_index=True)
    name = models.CharField('Dataset name', max_length=150, null=True)
    publication = models.ForeignKey(Publication, on_delete=models.PROTECT, related_name='publication_dataset', verbose_name='Publication')
    platform = models.ForeignKey(Platform, on_delete=models.PROTECT, related_name='platform_dataset', verbose_name='Platform')
    omics_count = models.IntegerField('Omics Entities count', null=False)
    omics_type = models.CharField('Omics type', max_length=50)
    method_name = models.TextField('Score Development Method')
    study_url = models.CharField('Study URL', max_length=50, null=True)
    # Cis-variant, Trans-variants
    TRAINING_WINDOW_CHOICES = [
        ('',''),
        ('genome-wide', 'Genome-wide'),
        ('cis-only', 'Cis-only')
    ]
    training_window = models.CharField(max_length=25,
        choices=TRAINING_WINDOW_CHOICES,
        default='',
        db_index=True
    )
    reported_cell_tissue = models.TextField('Reported Cell/Tissue', null=True)
    tissue = models.ForeignKey(Tissue, on_delete=models.PROTECT, related_name='tissue_dataset', verbose_name='Tissue') # Tissue trait defining the sampled tissue
    scores_count = models.IntegerField('Associated Scores count', null=False)
    phewas_count = models.IntegerField('Associated PheWAS data count', default=0)
    # cohorts = models.ManyToManyField(Cohort, verbose_name='Cohort(s)', related_name='cohort_platform')
    samples_training = models.ManyToManyField(Sample, verbose_name='Training sample(s)', related_name='samples_training_dataset')
    samples_validation = models.ManyToManyField(Sample, verbose_name='Validation sample(s)', related_name='samples_validation_dataset')
    species = models.ForeignKey(Species, on_delete=models.PROTECT, related_name='species_dataset', verbose_name='Species', null=False) # Associated species

    # Ancestry distribution
    ancestry = models.JSONField('Ancestry distribution', null=True)

    # Dir ID
    files_ids = models.JSONField('Files IDs on Box', default=dict)
    # LICENSE information/text
    license = models.TextField('License/Terms of Use', default=default_license)

    class Meta:
        get_latest_by = 'num'

    def set_dataset_ids(self, n):
        self.num = n
        self.id = 'OPD' + str(n).zfill(6)

    @property
    def scoring_files_urls(self):
        urls = {}
        for file_type in self.files_ids.keys():
            url_prefix = box_shared_url
            if file_type == 'gwas_sumstats':
                url_prefix = box_folder_shared_url
            urls[file_type] = f'{url_prefix}{self.files_ids[file_type]}'
        return urls

    @property
    def cohorts_training(self):
        cohorts = set()
        for sample in self.samples_training.all():
            for cohort in sample.cohorts:
                cohorts.add(cohort.name_short)
        return list(cohorts)

    @property
    def cohorts_validation(self):
        cohorts = set()
        for sample in self.samples_validation.all():
            for cohort in sample.cohorts:
                cohorts.add(cohort.name_short)
        return list(cohorts)

    @property
    def phewas_publications(self):
        score_phewas_list = self.dataset_phewas.only('dataset_id','publication_id').select_related('publication').all().distinct('publication_id')
        return [x.publication for x in score_phewas_list]


class MolecularTrait(models.Model):
    """ Generic Class to describe a molecular trait """
    name = models.CharField('Molecular trait name', max_length=150, db_index=True,null=True)
    description = models.TextField('Description', null=True)
    external_id = models.CharField('External ID', max_length=100, db_index=True, null=True)
    external_id_source = models.CharField('External ID source', max_length=100, null=True)
    synonyms = models.JSONField('Synonyms', null=True)
    xrefs = models.JSONField('External references', null=True)

    class Meta:
        abstract = True

    @property
    def description_list(self):
        if self.description:
            return self.description.split(' | ')
        else:
            return []

    @property
    def synonyms_list(self):
        if self.synonyms:
            return [x['name'] for x in self.synonyms]
        else:
            return []



class PathwayOld(MolecularTrait):
    """ Class to describe an Old Pathway entity """


class SuperPathway(MolecularTrait):
    """ Class to describe a SuperPathway entity """


class Pathway(MolecularTrait):
    """ Class to describe a Pathway entity """
    parent_external_id = models.CharField('External ID(s) of parent pathway(s)', max_length=100, null=True)
    superpathways = models.ManyToManyField(SuperPathway, related_name='subpathway', verbose_name='SuperPathway(s)')
    top_level = models.BooleanField('Top level pathway', default=False)

    @property
    def parent_external_ids_list(self):
        if self.parent_external_id:
            return self.parent_external_id.split('|')
        else:
            return []


class Gene(MolecularTrait):
    """ Class to describe a Gene entity """
    biotype = models.CharField('Gene biotype', max_length=100, null=True)
    retired_gene_model = models.BooleanField('Retired Gene ID/model', default=False)
    pathways = models.ManyToManyField(Pathway, related_name='pathway_genes', verbose_name='Pathway(s)')

    @property
    def scores_count(self):
        return self.gene_score.count()


class Transcript(MolecularTrait):
    """ Class to describe a Transcript entity """
    gene = models.ForeignKey(Gene, on_delete=models.CASCADE, verbose_name='Associated Gene', related_name="gene_transcript", null=True)
    biotype = models.CharField('Gene biotype', max_length=100, null=True)

    @property
    def scores_count(self):
        return self.transcript_score.count()


class Protein(MolecularTrait):
    """ Class to describe a Protein entity """
    gene = models.ForeignKey(Gene, on_delete=models.CASCADE, verbose_name='Associated Gene', related_name="gene_protein", null=True)
    pathways = models.ManyToManyField(Pathway, related_name='pathway_proteins', verbose_name='Pathway(s)')

    @property
    def scores_count(self):
        return self.protein_score.count()


class Metabolite(MolecularTrait):
    """ Class to describe Metabolite entity """
    pathway_group = models.ForeignKey(PathwayOld, on_delete=models.CASCADE, verbose_name='Associated Pathway Group', related_name="pathway_group_metabolite", null=True)
    pathway_subgroup = models.ForeignKey(PathwayOld, on_delete=models.CASCADE, verbose_name='Associated Pathway Subgroup', related_name="pathway_subgroup_metabolite", null=True)
    pathways = models.ManyToManyField(Pathway, related_name='pathway_metabolites', verbose_name='Pathway(s)')

    @property
    def scores_count(self):
        return self.metabolite_score.count()


class Score(models.Model):
    """ Class for individual OmicsPred Score (OPGS) """

    # Stable identifiers
    num = models.IntegerField('OmicsPred Number', primary_key=True)
    id = models.CharField('OmicsPred ID', max_length=30, db_index=True)

    name = models.CharField('OmicsPred Name', max_length=100, null=True)

    # Trait information
    trait_reported = models.TextField('Reported Trait', null=True)
    trait_reported_id = models.CharField('Reported Trait ID', null=True)

    # PGS Development/method details
    method_name = models.TextField('Score Development Method')
    method_params = models.TextField('Score Development Details/Relevant Parameters', null=True)

    variants_number = models.IntegerField('Number of Variants', validators=[MinValueValidator(1)])
    variants_interactions = models.IntegerField('Number of Interaction Terms', default=0)
    variants_genomebuild = models.CharField('Original Genome Build', max_length=10, default='NR')

    # Links to related models
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT, related_name='dataset_score', verbose_name='Dataset')
    species = models.ForeignKey(Species, on_delete=models.PROTECT, related_name='species_score', verbose_name='Species', null=False) # Associated species

    # Omics entities
    genes = models.ManyToManyField(Gene, related_name='gene_score', verbose_name='Gene(s)')
    transcripts = models.ManyToManyField(Transcript, related_name='transcript_score', verbose_name='Transcript(s)')
    proteins = models.ManyToManyField(Protein, related_name='protein_score', verbose_name='Protein(s)')
    metabolites = models.ManyToManyField(Metabolite, related_name='metabolite_score', verbose_name='Metabolite(s)')

    # Ancestry distribution
    ancestry = models.JSONField('Ancestry distribution', null=True)

    # Comment
    comment = models.TextField('Additional comment', null=True)

    # LICENSE information/text
    license = models.TextField('License/Terms of Use', default=default_license)


    # Methods
    def __str__(self):
        if self.name:
            return f'{self.id} | {self.name}'
        else:
            return self.id

    def set_score_ids(self, n):
        self.num = n
        self.id = 'OPGS' + str(n).zfill(6)

    @property
    def performance_data(self):
        data = {}
        for perf in self.score_performance.all():
            for cohort in perf.cohort_metrics.keys():
                data[cohort] = perf.cohort_metrics[cohort]
        return data

    # TEST #
    @property
    def performance_range(self):
        data = {}
        performance_range_data = {}
        print(f'# {self.id}:')
        for perf in self.score_performance.all():
            eval_type = perf.get_eval_type_display()

            if eval_type not in data.keys():
                data[eval_type] = {}
                performance_range_data[eval_type] = {}

            for cohort_label in perf.sample_metrics.keys():
                cohort_entry = perf.sample_metrics[cohort_label]
                metric_name = cohort_entry['metric_name']
                for ancestry in cohort_entry['ancestries']:
                    if metric_name not in data[eval_type].keys():
                        data[eval_type][metric_name] = {}
                        performance_range_data[eval_type][metric_name] = []

                    if ancestry in data[eval_type][metric_name].keys():
                        data_entry = data[eval_type][metric_name][ancestry]
                        if cohort_entry['estimate'] < data_entry['range']['lower']:
                            data_entry['range']['lower'] = cohort_entry['estimate']
                        if cohort_entry['estimate'] > data_entry['range']['upper']:
                            data_entry['range']['upper'] = cohort_entry['estimate']
                    else:
                        data[eval_type][metric_name][ancestry] = {
                            'ancestry': ancestry,
                            'range': {
                                'lower': cohort_entry['estimate'],
                                'upper': cohort_entry['estimate']
                            },
                            'cohorts': set()
                        }
                    data[eval_type][metric_name][ancestry]['cohorts'].add(cohort_entry['cohort'])
       # Build performance range data structure
        for e_type in data.keys():
            for m_name in data[e_type].keys():
                new_anc_data = [ data[eval_type][metric_name][x] for x in data[eval_type][metric_name].keys()]
                performance_range_data[e_type][m_name].append(new_anc_data)
        return performance_range_data


class SourceAnnotations(models.Model):
    """ Class to store original annotations """
    score = models.OneToOneField(Score, on_delete=models.PROTECT, related_name='source_annotation_score', verbose_name='OmicsPred Score', primary_key=True)
    annotations = models.JSONField('Annotations', default=dict)


class Performance(models.Model):
    """ Class for Performance Metric """
    score = models.ForeignKey(Score, on_delete=models.CASCADE, verbose_name='Score', related_name='score_performance') # \Score that the metrics are associated with
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT, related_name='dataset_performance', verbose_name='Dataset')
    sample = models.ForeignKey(Sample, on_delete=models.PROTECT, verbose_name='Performance Sample', related_name='sample_performance') # Sample that is associated with
    # Evaluation Type
    EVALUATION_CHOICES = [
        ('T',  'Training'),
        ('IDV', 'Independent Validation'),
        ('IV', 'Internal Validation'),
        ('EV', 'External Validation'),
        ('E',  'Evaluation')
    ]
    eval_type = models.CharField(
        max_length=25,
        choices=EVALUATION_CHOICES,
        default='',
        verbose_name='Evaluation Type'
    )
    performance_additional = models.TextField('Additional Information', default='')
    source_gwas_catalog = models.CharField('GWAS Catalog Study ID (GCST...)', max_length=20, null=True)
    source_doi = models.CharField('Source DOI', max_length=100, null=True)
    covariates = models.TextField('Covariates Included in the Performance', null=True)
    cohort_label = models.CharField('Cohort label', max_length=100, default='')
    curation_notes = models.TextField('Curation Notes', default='')

    @property
    def associated_opgs_id(self):
        return self.score.id

    @property
    def performance_metrics(self):
        perf_metrics = []

        metrics = self.performance_metric.all()
        if metrics:
            # print(f">> {len(metrics)}")
            for m in metrics:
                # print(f"> {m.name_short}: {m.estimate}")
                # if type(m.estimate) == 'int':
                metric_data = {
                    'type': m.get_type_display(),
                    'name_long': m.name,
                    'name_short': m.name_short,
                    'estimate': m.display_value(m.estimate)
                }
                if m.pvalue:
                    metric_data['p_value'] = m.display_value(m.pvalue)
                perf_metrics.append(metric_data)

        return perf_metrics

    @property
    def cohort_metrics(self):
        cohort_metrics = {}
        #cohort_label = '_'.join([x.name_short for x in self.sample.cohorts.all()])
        cohort_label = self.cohort_label
        metrics = self.performance_metric.all()
        cohort_label_suffix = ''
        if self.get_eval_type_display() == 'Training':
            cohort_label_suffix = '__training'
        if metrics:
            for m in metrics:
                cohort_metrics[f'{cohort_label}_{m.name_short}{cohort_label_suffix}'] = {
                    # 'label': f'{cohort_label} {m.name_short}',
                    'estimate': m.display_value(m.estimate)
                    # 'type': self.get_eval_type_display()
                }
        return cohort_metrics

    # TEST #
    @property
    def sample_metrics(self):
        sample_data = {}
        #cohort_label = '_'.join([x.name_short for x in self.sample.cohorts.all()])
        cohort_label = self.cohort_label
        ancestries = self.sample.ancestry_broad
        metrics = self.performance_metric.all()
        if metrics:
            for m in metrics:
                sample_data[f'{cohort_label}_{m.name_short}'] = {
                    'cohort': cohort_label,
                    'metric_name': m.name_short,
                    'ancestries': ancestries.split(','),
                    'estimate': m.display_value(m.estimate)
                }
        return sample_data


class Metric(models.Model):
    """ Class to hold metric type, name, value and confidence intervals of a performance metric """
    performance = models.ForeignKey(Performance, on_delete=models.CASCADE, verbose_name='PGS Performance Metric (PPM)', related_name="performance_metric")

    TYPE_CHOICES = [
        ('PC', "Pearson's correlation"),
        ('SC', "Spearman's rank correlation")
    ]
    type = models.CharField(max_length=40,
        choices=TYPE_CHOICES,
        default='Metric Type',
        db_index=True
    )
    name = models.CharField(verbose_name='Performance Metric Name', max_length=100, null=False) # ex: " Rho score"
    name_short = models.CharField(verbose_name='Performance Metric Name (Short)', max_length=20, null=True) # ex: "Rho"
    source = models.CharField(verbose_name='Performance Metric Source', max_length=100, null=True)

    estimate = models.FloatField(verbose_name='Estimate', null=False)
    pvalue = models.FloatField(verbose_name='p-value', null=True)


    def __str__(self):
        s = '{}'.format(self.estimate)

        if (self.name_short):
            return '%s (%s): %s'%(self.name, self.name_short, s)
        else:
            return '%s: %s'%(self.name, s)


    def display_value(self,value):
        # Use the scientific notation
        if (0 < value < 0.00001) or (-0.00001 < value < 0):
            new_value = '{:.2e}'.format(value)
        # Round numbers to 5 numbers max
        else:
            new_value = round(value, 5)
        return new_value


class Phenotype(models.Model):
    """ Class for individual Phenotype entry """
    # Phenotype/Trait identifiers
    id = models.CharField('Phenotype ID', max_length=30, primary_key=True)
    label = models.CharField('Phenotype Label', max_length=150, null=False)
    description = models.TextField('Phenotype Description', null=True)
    category = models.CharField('Phenotype Category', max_length=100, null=False)
    url = models.CharField('Ontology URL', max_length=500)
    source = models.CharField('Phenotype Source', max_length=100, null=True)
    traits_reported = models.JSONField('Reported/mapped traits', null=True)
    child_phenotype = models.ManyToManyField('self', verbose_name='Children Phenotype', symmetrical=False, related_name='parent_phenotype')
    phewas_count = models.IntegerField('Associated PheWAS data count', default=0)

    @property
    def categories_list(self):
        if self.category:
            return self.category.split(' | ')
        else:
            return []

    @property
    def traits_reported_list(self):
        if self.traits_reported:
            return sorted([x['id'] for x in self.traits_reported])
        else:
            return []


class ScorePheWAS(models.Model):
    """ Class to hold Score PheWAS values """
    score = models.ForeignKey(Score, on_delete=models.CASCADE, verbose_name='Score', related_name='score_phewas') # Score that the PheWAS data are associated with
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT, verbose_name='Dataset', related_name='dataset_phewas')
    publication = models.ForeignKey(Publication, on_delete=models.PROTECT, verbose_name='PheWAS Publication', related_name='score_phewas_publication')

    # Method
    method_description= models.TextField('PheWAS Method Description', null=True)

    # Sample information
    samples = models.ManyToManyField(Sample, related_name='sample_scores', verbose_name='Sample(s)')

    # Phenotype information
    phenotypes = models.ManyToManyField(Phenotype, related_name='phenotype_scores', verbose_name='Phenotype(s)')

    # Trait information
    trait_reported = models.TextField('Reported Trait', null=True)

    # Ancestry distribution
    ancestry = models.JSONField('Ancestry distribution', null=True)

    # Values
    # r2 = models.FloatField(verbose_name='R2', null=True)
    hr = models.FloatField(verbose_name='Hazard Ratio', null=True)
    hr_ci = DecimalRangeField(verbose_name='Hazard Ratio Confidence Interval', null=True)
    adjusted_pvalue = models.FloatField(verbose_name='Adjusted P-value', null=True)
    adjusted_pvalue_method = models.CharField(verbose_name='Adjusted P-value Method', max_length=100, null=True)
    zscore = models.FloatField(verbose_name='Standard score (Z-score)', null=True)
    pvalue = models.FloatField(verbose_name='P-value', null=True)
    bonferroni = models.FloatField(verbose_name='Bonferroni adjusted P-value', null=True)
    effect_size = models.FloatField(verbose_name='Effect size (gene)', null=True)
    var_gene_exp = models.FloatField(verbose_name='Variance of the gene expression', null=True)
    variants_number_used = models.IntegerField(verbose_name='Number of variants used', null=True)
    variants_fraction_found = models.FloatField(verbose_name='Fraction of variants found', null=True)

    @property
    def values_dict(self):
        return {
            # 'R2': self.r2,
            'HR': self.hr,
            'HR_lower': float(self.hr_ci.lower) if self.hr_ci != None else None,
            'HR_upper': float(self.hr_ci.upper) if self.hr_ci != None else None,
            'adjusted_p-value': self.adjusted_pvalue,
            'z-score': self.zscore,
            'p-value': self.pvalue,
            'bonferroni': self.bonferroni,
            'effect_size': self.effect_size,
            'var_gene_exp': self.var_gene_exp
        }


class ExternalSource(models.Model):
    """ Class to hold ExternalSource values """
    name = models.CharField('External Source Name', max_length=50)
    version = models.CharField('External Source Version', max_length=50, null=True)
    url = models.CharField('External Source URL', max_length=100)


class Info(models.Model):
    """ Class to hold overall information counts/values """
    name = models.CharField('Info Name', max_length=50)
    value = models.IntegerField(verbose_name='Info Value')