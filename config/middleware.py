import logging
import time

logger = logging.getLogger("api.access")


class AccessLogMiddleware:
    """
    Registra uma linha de log para cada requisição.

    LGPD: de propósito, NÃO registramos o corpo da requisição, a query
    string nem cabeçalhos (como Authorization). Assim nenhum dado pessoal
    ou token vai parar nos logs.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        inicio = time.perf_counter()
        response = self.get_response(request)
        duracao_ms = (time.perf_counter() - inicio) * 1000

        user = getattr(request, "user", None)
        user_id = user.pk if user is not None and user.is_authenticated else "anonimo"

        mensagem = "%s %s status=%s duracao=%.1fms user=%s"
        args = (request.method, request.path, response.status_code, duracao_ms, user_id)

        if response.status_code >= 500:
            logger.error(mensagem, *args)
        elif response.status_code >= 400:
            logger.warning(mensagem, *args)
        else:
            logger.info(mensagem, *args)

        return response
