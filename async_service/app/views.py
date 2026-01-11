# async_service/app/views.py
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import time
import random
import requests
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=1)

# Конфигурация
CALLBACK_URL = "http://localhost:8080/api/compositions/receive-result"
API_KEY = "SECRET123"  # 8-байтный ключ для псевдоавторизации
REQUIRED_TOKEN = "LAB8_ASYNC_TOKEN"  # Токен, который должен быть в теле запроса


def calculate_belonging(pk):
    """Долгий расчёт принадлежности к классицизму"""
    # Задержка 5-10 секунд
    delay = random.uniform(5, 10)
    time.sleep(delay)

    # Случайный результат для демо (50/50)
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

    # Формируем данные для отправки в Go-сервис
    payload = {
        "composition_id": result["composition_id"],
        "result": result["result"],
        "api_key": API_KEY
    }

    try:
        # Отправляем результат в основной сервис
        response = requests.post(
            CALLBACK_URL,
            json=payload,
            timeout=10,
            headers={'Content-Type': 'application/json'}
        )

        if response.status_code == 200:
            print(f"✅ Result successfully sent to Go service for composition {result['composition_id']}")
        else:
            print(f"❌ Failed to send result: HTTP {response.status_code}")
            print(f"Response: {response.text}")
    except requests.exceptions.Timeout:
        print(f"❌ Timeout when sending result for composition {result['composition_id']}")
    except Exception as e:
        print(f"❌ Error sending callback: {e}")


@api_view(['POST'])
def calculate_composition(request):
    """Запуск асинхронного расчёта принадлежности с проверкой токена"""
    print(f"📨 Received request: {request.data}")

    # Проверяем наличие токена в теле запроса
    if "token" not in request.data:
        print("❌ Missing token in request")
        return Response(
            {"error": "Token is required"},
            status=status.HTTP_403_FORBIDDEN
        )

    token = request.data["token"]

    # Проверяем совпадение токена
    if token != REQUIRED_TOKEN:
        print(f"❌ Invalid token received: {token}")
        return Response(
            {"error": "Invalid token"},
            status=status.HTTP_403_FORBIDDEN
        )

    # Проверяем наличие composition_id
    if "composition_id" not in request.data:
        print("❌ Missing composition_id in request")
        return Response(
            {"error": "composition_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    composition_id = request.data["composition_id"]

    # Валидация входных данных
    try:
        comp_id = int(composition_id)
        if comp_id <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return Response(
            {"error": "Invalid composition_id format"},
            status=status.HTTP_400_BAD_REQUEST
        )

    print(f"✅ Token validated, starting async calculation for composition {comp_id}")

    # Запускаем расчёт в фоновом режиме через ThreadPoolExecutor
    task = executor.submit(calculate_belonging, comp_id)
    task.add_done_callback(callback_to_go_service)

    # Возвращаем ответ сразу, не дожидаясь завершения расчёта
    return Response(
        {
            "message": "Calculation started",
            "composition_id": comp_id,
            "estimated_time": "5-10 seconds",
            "status": "accepted"
        },
        status=status.HTTP_200_OK
    )