from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import APIException

class SuccessResponse(Response):
    def __init__(
        self,
        data=None,
        message="Request was successful",
        status_code=status.HTTP_200_OK,
        **kwargs
    ):
        response_data = {"data": data, "message": message, "status": status_code}
        super().__init__(response_data, status=status_code, **kwargs)


class ErrorResponse(APIException):
    status_code = 400
    default_detail = "A custom error occurred."
    default_code = "custom_error"
