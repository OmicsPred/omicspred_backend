from .common import *

class RestListPlatforms(generics.ListAPIView):
    """
    Retrieve all the Platforms
    Endpoint: /api/platform/all
    """
    serializer_class = PlatformMasterSerializer

    def get_queryset(self):
        request_obj = self.request
        queryset = PlatformMaster.objects.all().prefetch_related(*related_dict['platform_prefetch']).order_by('name')

        # Query selection filter - FOR PRIVATE USE CASE
        opp_id = normalize_query_param(request_obj,'opp_id')
        tissue_id = normalize_query_param(request_obj,'tissue')
        if opp_id and opp_id is not None:
            if opp_id.upper().startswith(OPP_PREFIX):
                publication_num = get_publication_num(opp_id)
                queryset = queryset.filter(Q(platform_version__platform_dataset__publication_id=publication_num)).distinct('name')
        elif tissue_id and tissue_id is not None:
            queryset = queryset.filter(Q(platform_version__platform_dataset__tissue_id=tissue_id)).distinct('name')

        # Table filter data - FOR PRIVATE USE CASE
        table_filter = normalize_query_param(request_obj,'table_filter')
        queryset = filter_data(queryset, table_filter, 'platform')

        return queryset


class RestPlatform(generics.RetrieveAPIView):
    """
    Retrieve one Platform
    Endpoint: /api/platform/<platform>
    """

    def get(self, request, platform):
        try:
            queryset = PlatformMaster.objects.prefetch_related(*related_dict['platform_prefetch']).get(name__iexact=platform)
        except PlatformMaster.DoesNotExist:
            queryset = None
        serializer = PlatformMasterSerializer(queryset,many=False)
        return Response(serializer.data)