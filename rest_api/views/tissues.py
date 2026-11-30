from .common import *

class RestListCellsTissues(generics.ListAPIView):
    """
    Retrieve all the Cells & Tissues
    Endpoint: /api/tissue/all
    """
    serializer_class = TissueSerializerScoresCount

    def get_queryset(self):
        request_obj = self.request
        queryset = Tissue.objects.prefetch_related(*related_dict['tissue_prefetch']).all().order_by('label')

        # Table filter data - FOR PRIVATE USE CASE
        table_filter = normalize_query_param(request_obj,'table_filter')
        queryset = filter_data(queryset, table_filter, 'tissue')

        return queryset


class RestCellTissue(generics.ListAPIView):
    """
    Retrieve the Cell/Tissue information from a given cell or tissue (external ID or name)
    Endpoint: /api/tissue/<tissue>
    """
    def get(self, request, tissue):
        try:
            queryset = Tissue.objects.get(Q(label__iexact=tissue) | Q(id__iexact=tissue))
        except Tissue.DoesNotExist:
            queryset = None
        serializer = TissueSerializerScoresCount(queryset,many=False)
        return Response(serializer.data)