
import json
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

URL = "http://127.0.0.1:8000/bookings"

TOTAL_REQUESTS = 10
SEAT_ID = "12"

barrier = Barrier(TOTAL_REQUESTS)


def book_seat(customer_number):
    data = {
        "seat_id": SEAT_ID,
        "customer_name": f"Customer {customer_number}",
        "idempotency_key": f"concurrency-seat-12-{customer_number}"
    }

    barrier.wait()

    request = urllib.request.Request(
        URL,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.read().decode("utf-8")

    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")

    except Exception as error:
        return "ERROR", str(error)


if __name__ == "__main__":
    print("Starting simultaneous booking test...")
    print(f"Customers: {TOTAL_REQUESTS}")
    print(f"Target seat: {SEAT_ID}")
    print("--------------------------------")

    with ThreadPoolExecutor(max_workers=TOTAL_REQUESTS) as executor:
        results = list(
            executor.map(book_seat, range(1, TOTAL_REQUESTS + 1))
        )

    success_count = sum(1 for status, _ in results if status == 200)
    conflict_count = sum(1 for status, _ in results if status == 409)

    for status, response in results:
        print(f"Status: {status} | Response: {response}")

    print("--------------------------------")
    print("SUCCESSFUL BOOKINGS:", success_count)
    print("CONFLICT RESPONSES:", conflict_count)

    if success_count == 1 and conflict_count == 9:
        print("PASS: No overselling! Only one customer booked the seat.")
    else:
        print("CHECK: Results differ from the expected outcome.")
