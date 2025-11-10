import requests

BASE_URL = "http://127.0.0.1:5000/api"

# --- Utility functions ---
def print_step(title):
    print(f"\n=== {title} ===")

def register_user(username, email, password):
    print_step("Registering user")
    data = {"username": username, "email": email, "password": password}
    res = requests.post(f"{BASE_URL}/register", json=data)
    print(res.json())
    return res

def login_user(email, password):
    print_step(f"Logging in as {email}")
    data = {"email": email, "password": password}
    res = requests.post(f"{BASE_URL}/login", json=data)
    print(res.json())
    return res.json().get("access_token")

def create_lot(token, name, address, pincode):
    print_step(f"Creating lot: {name}")
    headers = {"Authorization": f"Bearer {token}"}
    data = {
        "name": name,
        "address": address,
        "pincode": pincode,
        "price": 25,
        "number_of_spots": 10
    }
    res = requests.post(f"{BASE_URL}/parking/lots", json=data, headers=headers)
    print(res.json())
    return res.json().get("id")

def create_reservation(token, lot_id, vehicle_number):
    print_step(f"Creating reservation for vehicle {vehicle_number}")
    headers = {"Authorization": f"Bearer {token}"}
    data = {"lot_id": lot_id, "vehicle_number": vehicle_number}
    res = requests.post(f"{BASE_URL}/reservations/", json=data, headers=headers)
    print(res.json())
    return res.json().get("reservation", {}).get("id")

def release_reservation(token, reservation_id):
    print_step(f"Releasing reservation {reservation_id}")
    headers = {"Authorization": f"Bearer {token}"}
    res = requests.post(f"{BASE_URL}/reservations/{reservation_id}/release", headers=headers)
    print(res.json())

# --- Main Flow ---
if __name__ == "__main__":
    # Register normal user
    register_user("testuser", "swayamsb50@gmail.com", "user123")

    # Login as admin
    admin_token = login_user("admin@parking.com", "admin123")

    # Create 10 lots
    lot_ids = []
    for i in range(1, 11):
        lot_name = f"Lot {i}"
        address = f"Street {i}, City"
        pincode = f"60000{i}"
        lot_id = create_lot(admin_token, lot_name, address, pincode)
        lot_ids.append(lot_id)

    # Login as normal user
    user_token = login_user("user@example.com", "user123")

    # Make multiple reservations (e.g., 5)
    reservations = []
    for i, lot_id in enumerate(lot_ids[:5], start=1):
        vehicle_number = f"TN-01-XY-{1000 + i}"
        reservation_id = create_reservation(user_token, lot_id, vehicle_number)
        if reservation_id:
            reservations.append(reservation_id)

    # Optionally release all reservations
    for res_id in reservations:
        release_reservation(user_token, res_id)
