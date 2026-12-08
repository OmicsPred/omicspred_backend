from rest_framework import generics
from rest_framework.response import Response
from elasticsearch.dsl import Search


# No need to redeclare "custom_exception_handler" as it is already used in rest_api.views

# result_size = 25
result_size = 50

def query_fields():
    return ['id^5','id_colon^5','label^6','name^4','pathway_name^3','score_name','categories_list','synonyms_list^3','description^3',
            'trait_reported', 'trait_reported_id', 'traits_reported_list^2',
            'genes.external_id^2','genes.name^2','genes.synonyms_list^2','genes.description',
            'proteins.external_id^2','proteins.names^2','proteins.synonyms_list^2','proteins.description',
            'metabolites.external_id^2','metabolites.name^2','metabolites.synonyms_list^2','metabolites.description',
            'reported_cell_tissue','phenotype_score.score_id']


def get_search(query:str, exclude_pathways:str=None):
    query = query.strip() # Remove whitespaces
    indexes_list = "*"
    if exclude_pathways and str(exclude_pathways) == '1':
        indexes_list += ',-pathway'
    s = Search(index=indexes_list).extra(size=result_size).query("multi_match", query=query, fields=query_fields())
    response = s.execute()

    data = []
    if response:
        for hit in response:
            hit_data = hit._d_
            use_hit = True
            # Filter out the hits without associated score
            if 'scores_count' in hit_data.keys():
                if hit_data['scores_count'] == 0:
                    use_hit = False
            if 'phewas_count' in hit_data.keys():
                if hit_data['phewas_count'] == 0:
                    use_hit = False

            if use_hit:
                new_entry = {
                    '_source': hit_data,
                    '_index': hit.meta.index,
                    '_score': hit.meta.score
                }
                # print(f"- SOURCE: {hit_data['id']} | INDEX: {hit.meta.index} | SCORE: {hit.meta.score}")
                data.append(new_entry)
    return data


class ESSearch(generics.RetrieveAPIView):
    """
    Send Elasticsearch query and return the result as JSON
    """

    def get(self, request):
        response = []
        self.queryset = []
        search_query = self.request.query_params.get('q')
        # print(f'search_query: {search_query}')
        exclude_pathways = self.request.query_params.get('exclude_pathways')
        if search_query and search_query is not None:
            response = get_search(search_query,exclude_pathways)
        return Response(response)