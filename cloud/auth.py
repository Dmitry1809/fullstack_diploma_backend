from rest_framework.authentication import SessionAuthentication


class CsrfHeaderSessionAuthentication(SessionAuthentication):
    def authenticate(self, request):
        user = getattr(request._request, 'user', None)
        if not user or not user.is_authenticated:
            return None
        return (user, None)
