from django.urls import re_path

from .views import CreatePaymentOrderView, MyPaymentsView, VerifyPaymentView

urlpatterns = [
    re_path(r"^create-order/?$", CreatePaymentOrderView.as_view(), name="payment-create-order"),
    re_path(r"^verify/?$", VerifyPaymentView.as_view(), name="payment-verify"),
    re_path(r"^me/?$", MyPaymentsView.as_view(), name="payment-me"),
]
