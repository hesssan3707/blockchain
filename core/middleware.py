import json
from django.http import JsonResponse
from django.core.exceptions import ValidationError
from django.http import Http404
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings

class CustomJsonExceptionMiddleware(MiddlewareMixin):
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if(settings.DEBUG == False):
            if(response.status_code >= 299 and response.status_code < 400):
                return JsonResponse({
                    "data": None,
                    "message": 'ادرس وارد شده منتقل شده است' ,
                    "status": response.status_code
                }, status=response.status_code)
            if(response.status_code == 404):
                return JsonResponse({
                    "data": None,
                    "message": response.data['message'] if hasattr(response, 'data') else 'ادرس مورد نظر پیدا نشد' ,
                    "status": 404
                }, status=404)
            elif(response.status_code >= 500):
                return JsonResponse({
                    "data": None,
                    "message": 'مشکل داخلی سرور',
                    "status": 500
                }, status=500)
        return response
