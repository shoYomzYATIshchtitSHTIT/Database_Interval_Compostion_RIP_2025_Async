# async_service/app/views.py
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import time
import random
import requests
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=1)
CALLBACK_URL = "http://localhost:8080/api/compositions/receive-result"
API_KEY = "SECRET123"


def calculate_belonging(pk):
    """Долгий расчёт принадлежности к классицизму"""
    time.sleep(random.uniform(5, 10))

    if random.random() < 0.5:
        result = "принадлежит"
    else:
        result = "не принадлежит"

    return {
        "composition_id": pk,
        "result": result,
        "calculated_at": time.time()
    }


def callback_to_go_service(task):
    """Колбэк для отправки результата в Go-сервис"""
    try:
        result = task.result()
        print(f"Calculation completed: composition_id={result['composition_id']}, result={result['result']}")
    except Exception as e:
        print(f"Calculation failed: {e}")
        return

    payload = {
        "composition_id": result["composition_id"],
        "result": result["result"],
        "api_key": API_KEY
    }

    try:
        response = requests.post(
            CALLBACK_URL,
            json=payload,
            timeout=10,
            headers={'Content-Type': 'application/json'}
        )

        if response.status_code == 200:
            print(f"✅ Result sent to Go service")
        else:
            print(f"❌ Failed: HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ Error sending callback: {e}")


@api_view(['POST'])
def calculate_composition(request):
    """Запуск асинхронного расчёта"""
    if "composition_id" not in request.data:
        return Response(
            {"error": "composition_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    composition_id = request.data["composition_id"]

    try:
        comp_id = int(composition_id)
        if comp_id <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return Response(
            {"error": "Invalid composition_id format"},
            status=status.HTTP_400_BAD_REQUEST
        )

    print(f"🚀 Starting async calculation for composition {comp_id}")

    task = executor.submit(calculate_belonging, comp_id)
    task.add_done_callback(callback_to_go_service)

    return Response(
        {
            "message": "Calculation started",
            "composition_id": comp_id,
            "estimated_time": "5-10 seconds"
        },
        status=status.HTTP_200_OK
    )