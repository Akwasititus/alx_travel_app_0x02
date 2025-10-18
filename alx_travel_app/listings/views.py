from rest_framework import viewsets

from .serializers import ListingsSerializer, BookingSerializer
from .models import Listings, Booking
import os
import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Payment
from django.core.mail import send_mail
from django.conf import settings


class ListingViewset(viewsets.ModelViewSet):
    queryset = Listings.objects.all()
    serializer_class = ListingsSerializer

class BookingViewset(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer


@csrf_exempt
def initiate_payment(request):
    if request.method == 'POST':
        data = request.POST
        booking_ref = data.get('booking_reference')
        amount = data.get('amount')
        email = data.get('email')

        # Create unique transaction reference
        tx_ref = f"CHAPA_TX_{os.urandom(8).hex()}"

        # Create Payment record
        payment = Payment.objects.create(
            booking_reference=booking_ref,
            amount=amount,
            email=email,
            transaction_id=tx_ref,
            status='Pending'
        )

        payload = {
            "amount": amount,
            "currency": "ETB",
            "email": email,
            "tx_ref": tx_ref,
            "callback_url": "http://localhost:8000/api/verify-payment/"
        }

        headers = {
            "Authorization": f"Bearer {os.getenv('CHAPA_SECRET_KEY')}",
            "Content-Type": "application/json"
        }

        response = requests.post("https://api.chapa.co/v1/transaction/initialize", json=payload, headers=headers)
        res_data = response.json()

        if response.status_code == 200 and res_data.get("status") == "success":
            checkout_url = res_data["data"]["checkout_url"]
            return JsonResponse({"checkout_url": checkout_url})
        else:
            payment.status = "Failed"
            payment.save()
            return JsonResponse({"error": "Payment initiation failed"}, status=400)


@csrf_exempt
def verify_payment(request):
    tx_ref = request.GET.get("tx_ref")

    headers = {
        "Authorization": f"Bearer {os.getenv('CHAPA_SECRET_KEY')}",
    }

    response = requests.get(f"https://api.chapa.co/v1/transaction/verify/{tx_ref}", headers=headers)
    res_data = response.json()

    payment = Payment.objects.filter(transaction_id=tx_ref).first()

    if res_data.get("status") == "success" and payment:
        payment.status = "Completed"
        payment.save()

        # Send confirmation email
        send_mail(
            subject="Payment Successful",
            message=f"Your payment with reference {tx_ref} was successful.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[payment.email],
            fail_silently=True,
        )

        return JsonResponse({"message": "Payment verified and email sent successfully."})
    else:
        if payment:
            payment.status = "Failed"
            payment.save()
        return JsonResponse({"message": "Payment verification failed."}, status=400)
