import operator
from functools import reduce
from django.db import IntegrityError, transaction
from django.db.models import Q
import logging
from imports.generic_model import GenericData
from omicspred.models import Dataset, Species
from .publication import PublicationData
from .platform import PlatformData
from .tissue import TissueData


logger = logging.getLogger(__name__)

class DatasetData(GenericData):

    omics_data_types = {
        'Transcriptomics': 'gene expression',
        'Proteomics': 'protein',
        'Metabolomics': 'metabolite'
    }

    def __init__(self, publication:PublicationData, platform:PlatformData, 
                 tissue:TissueData, reported_cell_tissue: str,
                 data_type:str, species:Species, license:str, dataset_methods:set, name:str=None):
        GenericData.__init__(self)
        self.publication = publication
        self.platform = platform
        self.tissue = tissue
        self.name = name
        if name:
            self.data['name'] = name
        if data_type in self.omics_data_types.keys():
            self.data['omics_type'] = self.omics_data_types[data_type]
        self.data['scores_count'] = 1
        self.data['omics_count'] = 1
        self.data['species'] = species
        self.data['license'] = license
        self.data['reported_cell_tissue'] = reported_cell_tissue
        if dataset_methods:
            self.data['method_name'] = ','.join(dataset_methods)

    def add_score(self):
        self.data['scores_count'] += 1
        self.data['omics_count'] += 1


    def check_model_exist(self):
        '''
        Check if a Dataset model already exists.
        Return type: Dataset object (omicspred.models) or None
        '''
        filters_list = [
            Q(publication__pmid=self.publication.pmid),
            Q(platform__name=self.platform.name),
            Q(platform__version=self.platform.version),
            Q(tissue__label=self.tissue.label),
            Q(scores_count=self.data['scores_count'])
        ]
# reduce(operator.and_,filters_list)

        try:
            if self.name:
                filters_list.append(Q(name__iexact=self.name))
            dataset = Dataset.objects.get(reduce(operator.and_,filters_list))
            self.model = dataset
            # ! WARNING might need to check the samples as well
        except Dataset.DoesNotExist:
            self.model = None


    @transaction.atomic
    def create_model(self):
        '''
        Create an instance of the Dataset model.
        Return type: Dataset model
        '''
        try:
            with transaction.atomic():
                self.check_model_exist()
                if not self.model:
                    self.model = Dataset()
                    self.model.set_dataset_ids(self.next_id_number(Dataset, 'num'))
                    self.data['publication'] = self.publication.create_model()
                    self.data['platform'] = self.platform.create_model()
                    self.data['tissue'] = self.tissue.create_model()
                    for field, val in self.data.items():
                        setattr(self.model, field, val)
                    self.model.save()

        except IntegrityError as e:
            self.model = None
            logger.error(f'Error with the creation of the Dataset(s): {e}')
        return self.model


    @transaction.atomic
    def create_model_from_existing_components(self):
        '''
        Create an instance of the Dataset model, using other exsiting models
        Return type: Dataset model
        '''
        try:
            with transaction.atomic():
                self.check_model_exist()
                if not self.model:
                    self.model = Dataset()
                    self.model.set_dataset_ids(self.next_id_number(Dataset, 'num'))
                    for field, val in self.data.items():
                        setattr(self.model, field, val)
                    self.model.save()

        except IntegrityError as e:
            self.model = None
            logger.error(f'Error with the creation of the Dataset(s): {e}')
        return self.model