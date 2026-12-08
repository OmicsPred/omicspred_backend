from django.conf import settings
from django_elasticsearch_dsl import Document, fields
from django_elasticsearch_dsl.registries import registry
from search_es.analyzers import id_analyzer, name_delimiter_analyzer, word_delimiter_analyzer
from omicspred.models import Tissue


# PGS index analyzer
id_analyzer = id_analyzer()
name_delimiter = name_delimiter_analyzer()
word_delimiter = word_delimiter_analyzer()


@registry.register_document
class TissueDocument(Document):
    """ Tissue elasticsearch document """
    # 'label' preferred over 'name' to be more visible in the results
    label = fields.TextField(
        analyzer=name_delimiter#
    )
    id = fields.TextField(analyzer=id_analyzer)
    id_colon = fields.TextField(analyzer=id_analyzer)
    description = fields.TextField(
        analyzer=word_delimiter
    )
    reported_cell_tissue= fields.TextField(
        analyzer=word_delimiter
    )
    scores_count = fields.IntegerField(index=False, doc_values=False)

    def prepare_id_colon(self, instance):
        return instance.id.replace('_',':')

    def prepare_reported_cell_tissue(self, instance):
        reported_cell_tissue_list = set()
        for dataset in instance.tissue_dataset.all():
            cell_tissue = dataset.reported_cell_tissue
            if cell_tissue and cell_tissue.strip() != '':
                cell_tissue = cell_tissue.strip()
                cell_tissue = cell_tissue.split(' [')[0]
                reported_cell_tissue_list.add(cell_tissue)
        return list(reported_cell_tissue_list)

    class Index:
        name = settings.ELASTICSEARCH_INDEX_NAMES[__name__]
        settings = settings.ELASTICSEARCH_INDEX_SETTINGS

    class Django:
        """Inner nested class Django."""

        model = Tissue # The model associated with this Document
        # queryset_pagination = settings.ELASTICSEARCH_DSL_QUERYSET_PAGINATION_SMALL # Index pagination
        # Extra fields to store and return
        # fields = []