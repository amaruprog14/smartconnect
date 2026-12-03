"""Paginación opcional para los listados de la API."""
from rest_framework.pagination import PageNumberPagination


class PaginacionOpcional(PageNumberPagination):
    """Pagina solo si la petición trae ?page=; sin ese parámetro, el listado no cambia.

    Es opcional para no romper el formato de la entrega 2: sin ?page= los listados
    siguen respondiendo una lista JSON, como esperan la colección y los clientes que
    ya existen. Con ?page=N responden {count, next, previous, results}, de a 10.
    Una página inexistente o un page no numérico responde 404 "Página inválida."
    (un ?page= vacío es la página 1, como en DRF),
    igual que el historial de intentos, que sigue paginado siempre con su propia clase.

    Se aplica después del alcance y de los filtros (get_queryset), sobre querysets
    ordenados por id, así que las páginas no repiten ni saltan registros.
    """
    page_size = 10

    def paginate_queryset(self, queryset, request, view=None):
        if self.page_query_param not in request.query_params:
            return None
        return super().paginate_queryset(queryset, request, view)
