from rest_framework.views import APIView, status
from user.models.user import User
from rest_framework.response import Response
from user.serializers import UserRequestSerializer


class UserView(APIView):

    def post(self, request):
        serializer = UserRequestSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data
            user_identifier = data["user_identifier"]

            # Check if user already exists
            if User.objects.filter(identifier=user_identifier).exists():
                return self.error_response(
                    "User already exists", status.HTTP_409_CONFLICT
                )

            self.create_new_user(user_identifier)
            return self.success_response(
                f"User {user_identifier} created successfully", status.HTTP_201_CREATED
            )
        else:
            return self.error_response(serializer.errors, status.HTTP_400_BAD_REQUEST)

    def create_new_user(self, identifier):
        return User.objects.create(identifier=identifier)

    def error_response(self, message, status_code):
        return Response(
            {
                "data": None,
                "message": message,
                "status": status_code,
            },
            status=status_code,
        )

    def success_response(self, message, status_code):
        return Response(
            {
                "data": None,
                "message": message,
                "status": status_code,
            },
            status=status_code,
        )
