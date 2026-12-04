import requests

BASE_URL = "http://localhost:5004/api/patients/register"

test_patients = [
    {
        "name": "Omar Hassan",
        "email": "omar.noplan@example.com",
        "phone": "01011112222",
        "password": "password123",
        "insurance_plan_code": None,
    },
    {
        "name": "Mona Samir",
        "email": "mona.basic@example.com",
        "phone": "01122223333",
        "password": "password123",
        "insurance_plan_code": "BASIC",
    },
    {
        "name": "Sara Mahmoud",
        "email": "sara.gold@example.com",
        "phone": "01233334444",
        "password": "password123",
        "insurance_plan_code": "GOLD",
    },
]

if __name__ == "__main__":
    for p in test_patients:
        res = requests.post(BASE_URL, json=p, timeout=3)
        print(p["email"], res.status_code, res.json())
