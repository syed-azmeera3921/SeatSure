
import json
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

URL = "http://127.0.0.1:8000/bookings"

TOTAL_REQUESTS = 10
SEAT_IDS = ["16", "17", "18"]


def book_seat(seat_id, customer_number, barrier):
    data = {
        "seat_id": seat_id,
        "customer_name": f"Customer {customer_number}",
        "idempotency_key": f"multi-seat-{seat_id}-{customer_number}"
    }

    barrier.wait()

    request = urllib.request.Request(
        URL,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except Exception as error:
        print("ERROR:", error)
        return "ERROR"


if __name__ == "__main__":
    overall_pass = True

    for seat_id in SEAT_IDS:
        print(f"\nTesting Seat {seat_id}...")
        barrier = Barrier(TOTAL_REQUESTS)

        with ThreadPoolExecutor(max_workers=TOTAL_REQUESTS) as executor:
            results = list(
                executor.map(
                    lambda number: book_seat(seat_id, number, barrier),
                    range(1, TOTAL_REQUESTS + 1)
                )
            )

        success = results.count(200)
        conflicts = results.count(409)

        print("Successful bookings:", success)
        print("Conflict responses:", conflicts)

        if success == 1 and conflicts == 9:
            print(f"PASS: Seat {seat_id} was booked only once.")
        else:
            print(f"CHECK: Seat {seat_id} needs verification.")
            overall_pass = False

    if overall_pass:
        print("\nFINAL RESULT: ALL 3 SEATS PASSED!")
    else:
        print("\nFINAL RESULT: SOME TESTS NEED CHECKING.")
