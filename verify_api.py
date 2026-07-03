import sys
import os

# Add the project directory to sys.path to allow imports from app
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db

# Use a separate SQLite database for testing
TEST_DATABASE_URL = "sqlite:///./test_students.db"

engine = create_engine(
    TEST_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Override the get_db dependency to use the test database
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def setup_db():
    # Create tables
    Base.metadata.create_all(bind=engine)

def teardown_db():
    # Drop tables and remove test DB file
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_students.db"):
        try:
            os.remove("./test_students.db")
        except PermissionError:
            pass

def test_api():
    print("Initializing test database...")
    setup_db()
    
    try:
        # 1. Test registration
        print("\nTesting User Registration...")
        reg_payload = {
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "securepassword123"
        }
        res = client.post("/auth/register", json=reg_payload)
        assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
        data = res.json()
        assert data["username"] == "testuser"
        assert data["email"] == "testuser@example.com"
        assert "password" not in data
        print("[OK] Registration successful!")

        # Test duplicate registration
        res = client.post("/auth/register", json=reg_payload)
        assert res.status_code == 400, f"Expected 400 for duplicate user, got {res.status_code}"
        print("[OK] Duplicate user registration prevention successful!")

        # 2. Test login
        print("\nTesting Login / Token generation...")
        login_payload = {
            "username": "testuser",
            "password": "securepassword123"
        }
        res = client.post("/auth/token", data=login_payload)
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        token_data = res.json()
        assert "access_token" in token_data
        assert token_data["token_type"] == "bearer"
        token = token_data["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("[OK] Login successful, JWT received!")

        # Test login failure
        res = client.post("/auth/token", data={"username": "testuser", "password": "wrongpassword"})
        assert res.status_code == 401, f"Expected 401 for incorrect password, got {res.status_code}"
        print("[OK] Invalid login prevention successful!")

        # 3. Test Student CRUD
        print("\nTesting Student CRUD...")
        
        # Test creation without auth
        student_payload = {
            "first_name": "Alice",
            "last_name": "Smith",
            "email": "alice.smith@example.com",
            "age": 20,
            "grade": "A",
            "enrolled_courses": "Mathematics, computer science"
        }
        res = client.post("/students/", json=student_payload)
        assert res.status_code == 401, f"Expected 401 for unauthenticated student creation, got {res.status_code}"
        print("[OK] Unauthenticated request prevention successful!")

        # Test creation with auth
        res = client.post("/students/", json=student_payload, headers=headers)
        assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
        student = res.json()
        assert student["first_name"] == "Alice"
        assert student["last_name"] == "Smith"
        assert student["email"] == "alice.smith@example.com"
        assert student["age"] == 20
        assert student["grade"] == "A"
        assert student["enrolled_courses"] == "Mathematics, computer science"
        assert "id" in student
        assert "owner_id" in student
        student_id = student["id"]
        print("[OK] Student creation successful!")

        # Test duplicate student email prevention
        res = client.post("/students/", json=student_payload, headers=headers)
        assert res.status_code == 400, f"Expected 400 for duplicate student email, got {res.status_code}"
        print("[OK] Duplicate student email prevention successful!")

        # Test reading student list
        res = client.get("/students/", headers=headers)
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        students = res.json()
        assert len(students) == 1
        assert students[0]["id"] == student_id
        print("[OK] Read students list successful!")

        # Test reading single student
        res = client.get(f"/students/{student_id}", headers=headers)
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        assert res.json()["first_name"] == "Alice"
        print("[OK] Read single student successful!")

        # Test updating student
        update_payload = {
            "grade": "A+",
            "age": 21
        }
        res = client.put(f"/students/{student_id}", json=update_payload, headers=headers)
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        updated_student = res.json()
        assert updated_student["grade"] == "A+"
        assert updated_student["age"] == 21
        assert updated_student["first_name"] == "Alice" # should remain unchanged
        print("[OK] Update student successful!")

        # Test deleting student
        res = client.delete(f"/students/{student_id}", headers=headers)
        assert res.status_code == 204, f"Expected 204, got {res.status_code}"
        print("[OK] Delete student successful!")

        # Verify deletion
        res = client.get(f"/students/{student_id}", headers=headers)
        assert res.status_code == 404, f"Expected 404 for deleted student, got {res.status_code}"
        print("[OK] Verified deletion successfully!")

        print("\nALL TESTS PASSED SUCCESSFULLY!")
        
    finally:
        print("\nCleaning up test database...")
        teardown_db()

if __name__ == "__main__":
    test_api()
