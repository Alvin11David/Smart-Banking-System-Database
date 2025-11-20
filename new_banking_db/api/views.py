import re
import traceback
from MySQLdb import DatabaseError, IntegrityError
from django.shortcuts import render

# Create your views here.
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
import json

@csrf_exempt
def update_employee(request, employee_id):
    if request.method != "PUT":
        return JsonResponse({"error": "Only PUT allowed"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))

        # Extract and sanitize
        first_name = str(data.get("first_name", "")).strip()
        last_name = str(data.get("last_name", "")).strip()
        position = str(data.get("position", "")).strip()
        branch_id = data.get("branch_id")
        phone_number = re.sub(r"[\s()-]", "", str(data.get("phone_number", "")).strip())
        if phone_number.startswith("+256"):
            phone_number = "0" + phone_number[4:]
        gender = str(data.get("gender", "")).strip().upper()
        NIN_number = str(data.get("NIN_number", "")).strip()
        date_hired = str(data.get("date_hired", "")).strip()
        date_of_birth = str(data.get("date_of_birth", "")).strip()

        # Validation (same as add_employee)
        if not all([first_name, last_name, position, branch_id, phone_number, gender, NIN_number, date_hired, date_of_birth]):
            return JsonResponse({"error": "All fields are required"}, status=400)
        if len(first_name) > 50 or len(last_name) > 50:
            return JsonResponse({"error": "First name or last name must be 50 characters or less"}, status=400)
        if len(position) > 100:
            return JsonResponse({"error": "Position must be 100 characters or less"}, status=400)
        if not re.match(r"^\d{10}$", phone_number):
            return JsonResponse({"error": "Phone number must be exactly 10 digits (e.g., 0700123456)"}, status=400)
        if gender not in ["F", "M"]:
            return JsonResponse({"error": "Gender must be 'F' or 'M'"}, status=400)
        if len(NIN_number) > 14:
            return JsonResponse({"error": "NIN number must be 14 characters or less"}, status=400)
        if not re.match(r"^[A-Z]{2}\d{10,12}$", NIN_number):
            return JsonResponse({"error": "NIN number must be 2 letters followed by 10-12 digits (e.g., CM1234567890)"}, status=400)
        try:
            branch_id = int(branch_id)
            if branch_id <= 0:
                return JsonResponse({"error": "Branch ID must be a positive integer"}, status=400)
        except (ValueError, TypeError):
            return JsonResponse({"error": "Branch ID must be a valid integer"}, status=400)

        # Validate branch exists
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM BRANCHES WHERE branch_id = %s", [branch_id])
            if not cursor.fetchone():
                return JsonResponse({"error": "Invalid branch_id: Branch does not exist"}, status=400)

        # Validate dates
        try:
            datetime.strptime(date_hired, "%Y-%m-%d")
            datetime.strptime(date_of_birth, "%Y-%m-%d")
        except ValueError:
            return JsonResponse({"error": "Date hired and date of birth must be in YYYY-MM-DD format"}, status=400)

        # Update employee
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE EMPLOYEES
                SET first_name=%s, last_name=%s, position=%s, branch_id=%s,
                    phone_number=%s, gender=%s, NIN_number=%s,
                    date_hired=%s, date_of_birth=%s
                WHERE employee_id=%s
            """, [
                first_name, last_name, position, branch_id,
                phone_number, gender, NIN_number,
                date_hired, date_of_birth, employee_id
            ])

            if cursor.rowcount == 0:
                return JsonResponse({"error": "Employee not found"}, status=404)

            # Fetch updated employee
            cursor.execute("""
                SELECT employee_id, first_name, last_name, position, branch_id,
                       phone_number, gender, NIN_number, date_hired, date_of_birth
                FROM EMPLOYEES WHERE employee_id = %s
            """, [employee_id])
            row = cursor.fetchone()

            updated_employee = {
                "employee_id": row[0],
                "first_name": row[1],
                "last_name": row[2],
                "position": row[3],
                "branch_id": row[4],
                "phone_number": row[5],
                "gender": row[6],
                "NIN_number": row[7],
                "date_hired": row[8].isoformat() if row[8] else None,
                "date_of_birth": row[9].isoformat() if row[9] else None,
            }

        return JsonResponse({
            "message": "Employee updated successfully",
            "employee": updated_employee
        }, status=200)

    except IntegrityError as e:
        if "Duplicate entry" in str(e):
            return JsonResponse({"error": "NIN number already exists"}, status=400)
        return JsonResponse({"error": "Database integrity error"}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_exempt
def delete_employee(request, employee_id):
    if request.method != "DELETE":
        return JsonResponse({"error": "Only DELETE allowed"}, status=405)

    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM EMPLOYEES WHERE employee_id = %s", [employee_id])
            if cursor.rowcount == 0:
                return JsonResponse({"error": "Employee not found"}, status=404)

        return JsonResponse({"message": "Employee deleted successfully"}, status=200)

    except IntegrityError as e:
        return JsonResponse({"error": "Cannot delete: Employee is referenced in other records"}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def add_branch(request):
    if request.method == "POST":
        try:
            # Handle JSON or form data (unchanged)
            if request.content_type == "application/json":
                data = json.loads(request.body.decode("utf-8"))
            else:
                data = request.POST

            # Extract & sanitize inputs (unchanged)
            branch_name = str(data.get("branch_name", "")).strip()
            location = str(data.get("location", "")).strip()
            phone_contact = str(data.get("phone_contact", "")).strip()
            manager_id = str(data.get("manager_id", "")).strip()

            # Validation rules based on DB schema (unchanged)
            if not branch_name or len(branch_name) > 100:
                return JsonResponse({"error": "branch_name is required (max 100 chars)"}, status=400)
            if not location or len(location) > 255:
                return JsonResponse({"error": "location is required (max 255 chars)"}, status=400)
            if not phone_contact or len(phone_contact) > 15:
                return JsonResponse({"error": "phone_contact is required (max 15 chars)"}, status=400)
            if not manager_id or len(manager_id) > 10:
                return JsonResponse({"error": "manager_id is required (max 10 chars)"}, status=400)

            # Insert into DB (unchanged)
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO BRANCHES (branch_name, location, phone_contact, manager_id)
                    VALUES (%s, %s, %s, %s)
                """, [branch_name, location, phone_contact, manager_id])
                branch_id = cursor.lastrowid

                # NEW: Fetch the full new branch row to return complete data
                cursor.execute("""
                    SELECT branch_id, branch_name, location, phone_contact, manager_id 
                    FROM BRANCHES WHERE branch_id = %s
                """, [branch_id])
                row = cursor.fetchone()
                new_branch = {
                    "branch_id": row[0],
                    "branch_name": row[1].strip() if row[1] else None,
                    "location": row[2].strip() if row[2] else None,
                    "phone_contact": row[3].strip() if row[3] else None,
                    "manager_id": row[4].strip() if row[4] else None,
                }

            # UPDATED: Return full branch object (helps React optimistic updates)
            return JsonResponse({
                "message": "Branch created successfully",
                "branch": new_branch  # Changed from "branch_id": branch_id
            }, status=201)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only POST allowed"}, status=405)

@csrf_exempt
def get_total_branches(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM BRANCHES")
                total_branches = cursor.fetchone()[0]
                print(f"Total branches: {total_branches}")
                return JsonResponse({"total_branches": total_branches, "branches_trend": "+0%"}, status=200)
        except Exception as e:
            print("Error in get_total_branches:")
            traceback.print_exc()
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Only GET allowed"}, status=405)

@csrf_exempt
def get_total_employees(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM EMPLOYEES")
                total_employees = cursor.fetchone()[0]
                print(f"Total employees: {total_employees}")
                return JsonResponse({"total_employees": total_employees, "employees_trend": "+0%"}, status=200)
        except Exception as e:
            print("Error in get_total_employees:")
            traceback.print_exc()
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Only GET allowed"}, status=405)


@csrf_exempt
def get_total_customers(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM customers")
                total_customers = cursor.fetchone()[0]
                print(f"Total customers: {total_customers}")
                return JsonResponse({"total_customers": total_customers, "customers_trend": "+0%"}, status=200)
        except Exception as e:
            print("Error in get_total_customers:")
            traceback.print_exc()
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Only GET allowed"}, status=405)

@csrf_exempt
def get_total_active_accounts(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM ACCOUNTS WHERE status = %s", ["active"])
                total_active_accounts = cursor.fetchone()[0]
                print(f"Total active accounts: {total_active_accounts}")
                return JsonResponse({"total_active_accounts": total_active_accounts, "active_accounts_trend": "+0%"}, status=200)
        except Exception as e:
            print("Error in get_total_active_accounts:")
            traceback.print_exc()
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Only GET allowed"}, status=405)

@csrf_exempt
def get_total_deposits(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT SUM(amount) FROM TRANSACTIONS WHERE type = %s", ["deposit"])
                total = cursor.fetchone()[0]
                total_deposits = float(total) if total is not None else 0.0
                print(f"Total deposits: {total_deposits}")
                return JsonResponse({"total_deposits": total_deposits, "deposits_trend": "+0%"}, status=200)
        except Exception as e:
            print("Error in get_total_deposits:")
            traceback.print_exc()
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Only GET allowed"}, status=405)

@csrf_exempt
def get_total_active_loans(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM LOANS WHERE status = %s", ["active"])
                total_active_loans = cursor.fetchone()[0] or 0
                print(f"Total active loans: {total_active_loans}")
                return JsonResponse({"total_active_loans": total_active_loans, "active_loans_trend": "+0%"}, status=200)
        except Exception as e:
            print("Error in get_total_active_loans:")
            traceback.print_exc()
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Only GET allowed"}, status=405)

@csrf_exempt
def get_branches(request):
    if request.method == "GET":
        try:
            # Print full query for debugging
            print("Executing get_branches - Building query...")
            
            branch_id = request.GET.get("branch_id")
            manager_id = request.GET.get("manager_id")
            branch_name = request.GET.get("branch_name")
            location = request.GET.get("location")

            query = "SELECT branch_id, branch_name, location, phone_contact, manager_id FROM BRANCHES"
            filters = []
            params = []

            if branch_id:
                filters.append("branch_id = %s")
                params.append(branch_id)
            if manager_id:
                filters.append("manager_id = %s")
                params.append(manager_id)
            if branch_name:
                filters.append("branch_name LIKE %s")
                params.append(f"%{branch_name}%")
            if location:
                filters.append("location LIKE %s")
                params.append(f"%{location}%")

            if filters:
                query += " WHERE " + " AND ".join(filters)

            print(f"Final SQL query: {query}")
            print(f"Params: {params}")

            with connection.cursor() as cursor:
                # Print row count before fetch
                cursor.execute(query, params)
                rows = cursor.fetchall()
                print(f"Number of rows fetched: {len(rows)}")
                if rows:
                    print(f"Sample row: {rows[0]}")

            branches = []
            for row in rows:
                branches.append({
                    "branch_id": row[0],
                    "branch_name": row[1].strip() if row[1] is not None else None,
                    "location": row[2].strip() if row[2] is not None else None,
                    "phone_contact": row[3].strip() if row[3] is not None else None,
                    "manager_id": row[4].strip() if row[4] is not None else None,
                })

            print(f"Returning branches: {branches}")  # Debug return
            return JsonResponse({"branches": branches}, safe=False, status=200)

        except Exception as e:
            print("Error in get_branches:")
            traceback.print_exc()
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET allowed"}, status=405)




import json
from datetime import datetime

@csrf_exempt
def add_employee(request):
    if request.method == "POST":
        try:
            # Detect JSON or form data
            if request.content_type == "application/json":
                data = json.loads(request.body.decode("utf-8"))
            else:
                data = request.POST

            # Extract and sanitize
            first_name = str(data.get("first_name", "")).strip()
            last_name = str(data.get("last_name", "")).strip()
            position = str(data.get("position", "")).strip()
            branch_id = data.get("branch_id")
            phone_number = re.sub(r"[\s()-]", "", str(data.get("phone_number", "")).strip())
            if phone_number.startswith("+256"):
                phone_number = "0" + phone_number[4:]
            gender = str(data.get("gender", "")).strip().upper()
            NIN_number = str(data.get("NIN_number", "")).strip()
            date_hired = str(data.get("date_hired", "")).strip()
            date_of_birth = str(data.get("date_of_birth", "")).strip()

            # Validation
            if not all([first_name, last_name, position, branch_id, phone_number, gender, NIN_number, date_hired, date_of_birth]):
                return JsonResponse({"error": "All fields are required"}, status=400)
            if len(first_name) > 50 or len(last_name) > 50:
                return JsonResponse({"error": "First name or last name must be 50 characters or less"}, status=400)
            if len(position) > 100:
                return JsonResponse({"error": "Position must be 100 characters or less"}, status=400)
            if not re.match(r"^\d{10}$", phone_number):
                return JsonResponse({"error": "Phone number must be exactly 10 digits (e.g., 0700123456)"}, status=400)
            if gender not in ["F", "M"]:
                return JsonResponse({"error": "Gender must be 'F' or 'M'"}, status=400)
            if len(NIN_number) > 14:
                return JsonResponse({"error": "NIN number must be 14 characters or less"}, status=400)
            if not re.match(r"^[A-Z]{2}\d{10,12}$", NIN_number):
                return JsonResponse({"error": "NIN number must be 2 letters followed by 10-12 digits (e.g., CM1234567890)"}, status=400)
            try:
                branch_id = int(branch_id)
                if branch_id <= 0:
                    return JsonResponse({"error": "Branch ID must be a positive integer"}, status=400)
            except (ValueError, TypeError):
                return JsonResponse({"error": "Branch ID must be a valid integer"}, status=400)

            # Added: Validate foreign key for branch_id
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 FROM BRANCHES WHERE branch_id = %s", [branch_id])
                if not cursor.fetchone():
                    return JsonResponse({"error": "Invalid branch_id: Branch does not exist"}, status=400)

            # Validate date format YYYY-MM-DD
            try:
                datetime.strptime(date_hired, "%Y-%m-%d")
                datetime.strptime(date_of_birth, "%Y-%m-%d")
            except ValueError:
                return JsonResponse({"error": "Date hired and date of birth must be in YYYY-MM-DD format"}, status=400)

            # Insert into DB
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO EMPLOYEES 
                    (first_name, last_name, position, branch_id, phone_number, gender, NIN_number, date_hired, date_of_birth)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, [first_name, last_name, position, branch_id, phone_number, gender, NIN_number, date_hired, date_of_birth])
                employee_id = cursor.lastrowid

            return JsonResponse({
                "message": "Employee added successfully",
                "employee_id": employee_id
            }, status=201)

        except IntegrityError as e:
            # Added: Handle unique constraint for NIN_number
            if "Duplicate entry" in str(e):
                return JsonResponse({"error": "NIN number already exists"}, status=400)
            print(f"IntegrityError: {str(e)}")  # Log for debugging
            return JsonResponse({"error": "Database integrity error"}, status=400)
        except Exception as e:
            print(f"Database error: {str(e)}")  # Log for debugging
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only POST allowed"}, status=405)



@csrf_exempt
def get_employees(request):
    if request.method == "GET":
        try:
            # Extract query parameters
            employee_id = request.GET.get("employee_id")
            branch_id = request.GET.get("branch_id")
            position = request.GET.get("position")
            gender = request.GET.get("gender")
            first_name = request.GET.get("first_name")
            last_name = request.GET.get("last_name")
            sort_by = request.GET.get("sort_by")
            sort_order = request.GET.get("sort_order", "asc").lower()

            query = """
                SELECT employee_id, first_name, last_name, position, branch_id,
                       phone_number, gender, NIN_number, date_hired, date_of_birth
                FROM EMPLOYEES
            """
            filters = []
            params = []

            # Validate and build dynamic WHERE clause (existing filters unchanged)
            if employee_id:
                try:
                    employee_id = int(employee_id)
                    filters.append("employee_id = %s")
                    params.append(employee_id)
                except (ValueError, TypeError):
                    return JsonResponse({"error": "Invalid employee_id: Must be an integer"}, status=400)

            if branch_id:
                try:
                    branch_id = int(branch_id)
                    filters.append("branch_id = %s")
                    params.append(branch_id)
                except (ValueError, TypeError):
                    return JsonResponse({"error": "Invalid branch_id: Must be an integer"}, status=400)

            if position:
                if len(position) > 100:
                    return JsonResponse({"error": "Position query too long"}, status=400)
                filters.append("position LIKE %s")
                params.append(f"%{position}%")

            if gender:
                gender = gender.upper()
                if gender not in ["F", "M"]:
                    return JsonResponse({"error": "Invalid gender: Must be 'F' or 'M'"}, status=400)
                filters.append("gender = %s")
                params.append(gender)

            if first_name:
                if len(first_name) > 50:
                    return JsonResponse({"error": "First name query too long"}, status=400)
                filters.append("first_name LIKE %s")
                params.append(f"%{first_name}%")

            if last_name:
                if len(last_name) > 50:
                    return JsonResponse({"error": "Last name query too long"}, status=400)
                filters.append("last_name LIKE %s")
                params.append(f"%{last_name}%")

            if filters:
                query += " WHERE " + " AND ".join(filters)

            # Add sorting
            if sort_by in ["position", "gender", "branch_id"]:
                order_dir = "DESC" if sort_order == "desc" else "ASC"
                query += f" ORDER BY {sort_by} {order_dir}"

            # Execute query
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()
                print(f"get_employees: Fetched {len(rows)} employees: {[row[0] for row in rows]}")

            # Convert to list of dicts
            employees = [
                {
                    "employee_id": row[0],
                    "first_name": row[1],
                    "last_name": row[2],
                    "position": row[3],
                    "branch_id": row[4],
                    "phone_number": row[5],
                    "gender": row[6],
                    "NIN_number": row[7],
                    "date_hired": row[8].isoformat() if row[8] else None,
                    "date_of_birth": row[9].isoformat() if row[9] else None,
                }
                for row in rows
            ]

            return JsonResponse(employees, safe=False, status=200)

        except DatabaseError as e:
            print(f"Database error in get_employees: {str(e)}")
            return JsonResponse({"error": f"Database error: {str(e)}"}, status=500)
        except Exception as e:
            print(f"Unexpected error in get_employees: {str(e)}")
            return JsonResponse({"error": f"Unexpected error: {str(e)}"}, status=500)

    return JsonResponse({"error": "Only GET allowed"}, status=405)






@csrf_exempt
def add_customer(request):
    if request.method == "POST":
        try:
            # Detect JSON or form data
            if request.content_type == "application/json":
                data = json.loads(request.body.decode("utf-8"))
            else:
                data = request.POST

            # Extract & sanitize inputs
            first_name = str(data.get("first_name", "")).strip()
            last_name = str(data.get("last_name", "")).strip()
            date_of_birth = str(data.get("date_of_birth", "")).strip()
            phone_contact = str(data.get("phone_contact", "")).strip()
            NIN_number = str(data.get("NIN_number", "")).strip()
            branch_id = data.get("branch_id")
            gender = str(data.get("Gender", "")).strip().upper()  # Note capital 'Gender' matches DB

            # Validation
            if not all([first_name, last_name, date_of_birth, phone_contact, NIN_number, branch_id, gender]):
                return JsonResponse({"error": "All fields are required"}, status=400)
            if len(first_name) > 50 or len(last_name) > 50:
                return JsonResponse({"error": "first_name/last_name max 50 chars"}, status=400)
            if len(phone_contact) > 15:
                return JsonResponse({"error": "phone_contact max 15 chars"}, status=400)
            if len(NIN_number) != 14:
                return JsonResponse({"error": "NIN_number must be exactly 14 characters"}, status=400)
            if gender not in ["F", "M"]:
                return JsonResponse({"error": "Gender must be 'F' or 'M'"}, status=400)

            # Validate date format YYYY-MM-DD
            try:
                datetime.strptime(date_of_birth, "%Y-%m-%d")
            except ValueError:
                return JsonResponse({"error": "date_of_birth must be YYYY-MM-DD"}, status=400)

            # Insert into database
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO customers
                    (first_name, last_name, date_of_birth, phone_contact, NIN_number, branch_id, Gender)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, [first_name, last_name, date_of_birth, phone_contact, NIN_number, branch_id, gender])
                customer_id = cursor.lastrowid

            return JsonResponse({
                "message": "Customer added successfully",
                "customer_id": customer_id
            }, status=201)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only POST allowed"}, status=405)






@csrf_exempt
def get_customers(request):
    if request.method != "GET":
        return JsonResponse({"error": "Only GET allowed"}, status=405)

    try:
        customer_id = request.GET.get("customer_id")
        phone = request.GET.get("phone_contact")
        nin = request.GET.get("NIN_number")
        branch_id = request.GET.get("branch_id")   # ✅ add this

        query = """
            SELECT c.customer_id, c.first_name, c.last_name, c.phone_contact,
                   c.NIN_number, b.branch_name, c.Gender
            FROM customers c
            JOIN BRANCHES b ON c.branch_id = b.branch_id
        """

        filters = []
        params = []

        if customer_id:
            try:
                int(customer_id)
                filters.append("c.customer_id = %s")
                params.append(customer_id)
            except ValueError:
                return JsonResponse({"error": "customer_id must be integer"}, status=400)

        if phone:
            filters.append("c.phone_contact = %s")
            params.append(phone)

        if nin:
            filters.append("c.NIN_number = %s")
            params.append(nin)

        # ✅ allow branch_id as a filter
        if branch_id:
            filters.append("c.branch_id = %s")
            params.append(branch_id)

        # ✅ Now allow queries with branch only
        if not filters:
            return JsonResponse({"error": "At least one filter required (e.g., branch_id)"}, status=400)

        query += " WHERE " + " AND ".join(filters)

        with connection.cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()

        customers = [
            {
                "customer_id": str(row[0]),
                "first_name": row[1] or "",
                "last_name": row[2] or "",
                "phone_contact": row[3],
                "NIN_number": row[4],
                "branch_name": row[5] or "",
                "Gender": row[6]
            }
            for row in rows
        ]

        return JsonResponse(customers, safe=False, status=200)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

from datetime import datetime, date
@csrf_exempt
def add_account(request):
    if request.method == "POST":
        try:
            # Detect JSON or form data
            if request.content_type == "application/json":
                data = json.loads(request.body.decode("utf-8"))
            else:
                data = request.POST

            # Extract & sanitize
            account_number = str(data.get("account_number", "")).strip()
            customer_id = data.get("customer_id")
            account_type = str(data.get("account_type", "")).strip()
            balance = float(data.get("balance", 0.00))  # default 0.00
            loan_value = float(data.get("loan_value", 0.00))  # default 0.00
            loan_value_to_pay = float(data.get("loan_value_to_pay", 0.00))  # default 0.00
            date_opened = str(data.get("date_opened", date.today().isoformat())).strip()
            status = str(data.get("status", "")).strip()

            # Validation
            if not all([account_number, customer_id, account_type, status]):
                return JsonResponse({"error": "account_number, customer_id, account_type, status are required"}, status=400)
            if len(account_number) != 11:
                return JsonResponse({"error": "account_number must be exactly 11 characters"}, status=400)
            if account_type not in ['Savings','Fixed','Current']:
                return JsonResponse({"error": "account_type must be 'Savings', 'Fixed', or 'Current'"}, status=400)
            if status not in ['active','frozen','closed']:
                return JsonResponse({"error": "status must be 'active', 'frozen', or 'closed'"}, status=400)
            if balance < 0 or loan_value < 0 or loan_value_to_pay < 0:
                return JsonResponse({"error": "balance, loan_value, loan_value_to_pay cannot be negative"}, status=400)

            # Validate date format YYYY-MM-DD
            try:
                datetime.strptime(date_opened, "%Y-%m-%d")
            except ValueError:
                return JsonResponse({"error": "date_opened must be YYYY-MM-DD"}, status=400)

            # Insert into DB
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO ACCOUNTS 
                    (account_number, customer_id, account_type, balance, loan_value, loan_value_to_pay, date_opened, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, [account_number, customer_id, account_type, balance, loan_value, loan_value_to_pay, date_opened, status])

            return JsonResponse({
                "message": "Account created successfully",
                "account_number": account_number
            }, status=201)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only POST allowed"}, status=405)




# api/views.py → get_accounts (replace your current version)

@csrf_exempt
def get_accounts(request):
    if request.method == "GET":
        try:
            customer_id = request.GET.get("customer_id")
            account_type = request.GET.get("account_type")
            status = request.GET.get("status")

            query = """
                SELECT account_number, customer_id, account_type, balance, loan_value,
                       loan_value_to_pay, date_opened, status
                FROM ACCOUNTS
            """
            filters = []
            params = []

            # === SUPPORT customer_id ===
            if customer_id:
                try:
                    int(customer_id)  # validate
                    filters.append("customer_id = %s")
                    params.append(customer_id)
                except ValueError:
                    return JsonResponse({"error": "customer_id must be integer"}, status=400)

            if account_type:
                filters.append("account_type = %s")
                params.append(account_type)
            if status:
                filters.append("status = %s")
                params.append(status)

            if filters:
                query += " WHERE " + " AND ".join(filters)

            with connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()

            accounts = []
            for row in rows:
                accounts.append({
                    "account_number": row[0].strip() if row[0] else None,
                    "customer_id": row[1],
                    "account_type": row[2].strip() if row[2] else None,
                    "balance": float(row[3]),
                    "loan_value": float(row[4]),
                    "loan_value_to_pay": float(row[5]),
                    "date_opened": row[6].isoformat() if row[6] else None,
                    "status": row[7].strip() if row[7] else None
                })

            return JsonResponse(accounts, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET allowed"}, status=405)

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
import json
from datetime import date

@csrf_exempt
def make_transaction(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST allowed"}, status=405)

    try:
        # Parse JSON body
        data = json.loads(request.body)
        
        account_number = str(data.get("account_number", "")).strip()
        txn_type = str(data.get("type", "")).lower().strip()
        amount = float(data.get("amount", 0))

        # Extra fields
        recipient_account = str(data.get("recipient_account", "")).strip()
        phone_number = str(data.get("phone_number", "")).strip()
        bill_reference = str(data.get("bill_reference", "")).strip()
        merchant_code = str(data.get("merchant_code", "")).strip()

        # === BASIC VALIDATION ===
        if not account_number or len(account_number) != 11 or not account_number.isdigit():
            return JsonResponse({"error": "Sender account_number must be exactly 11 digits"}, status=400)

        if not txn_type:
            return JsonResponse({"error": "Transaction type is required"}, status=400)

        if amount <= 0:
            return JsonResponse({"error": "Amount must be greater than 0"}, status=400)

        valid_types = ["deposit", "withdraw", "transfer", "airtime", "bill", "merchant"]
        if txn_type not in valid_types:
            return JsonResponse({"error": f"Invalid type. Must be one of: {', '.join(valid_types)}"}, status=400)

        # === ACCOUNT EXISTS? ===
        with connection.cursor() as cursor:
            cursor.execute("SELECT balance, customer_id FROM ACCOUNTS WHERE account_number = %s", [account_number])
            account = cursor.fetchone()
            if not account:
                return JsonResponse({"error": "Sender account not found"}, status=400)
            balance, customer_id = account

        # === BALANCE CHECK (for debit transactions) ===
        debit_types = ["withdraw", "transfer", "airtime", "bill", "merchant"]
        if txn_type in debit_types and amount > balance:
            return JsonResponse({
                "error": "Insufficient balance",
                "available": float(balance)
            }, status=400)

        # === RECIPIENT VALIDATION (only for transfer) ===
        if txn_type == "transfer":
            if not recipient_account or len(recipient_account) != 11 or not recipient_account.isdigit():
                return JsonResponse({"error": "Recipient account must be exactly 11 digits"}, status=400)
            if recipient_account == account_number:
                return JsonResponse({"error": "Cannot transfer to your own account"}, status=400)

            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 FROM ACCOUNTS WHERE account_number = %s", [recipient_account])
                if not cursor.fetchone():
                    return JsonResponse({"error": "Recipient account does not exist"}, status=400)

        # === PHONE VALIDATION (airtime) ===
        if txn_type == "airtime":
            if not phone_number or len(phone_number) not in [9, 10] or not phone_number.isdigit():
                return JsonResponse({"error": "Valid phone number required (9-10 digits)"}, status=400)

        # === BILL & MERCHANT REFERENCE ===
        if txn_type == "bill" and not bill_reference:
            return JsonResponse({"error": "Bill reference required"}, status=400)
        if txn_type == "merchant" and not merchant_code:
            return JsonResponse({"error": "Merchant code required"}, status=400)

        # === ALL GOOD → PROCESS TRANSACTION ===
        with connection.cursor() as cursor:
            # Insert transaction record
            cursor.execute("""
                INSERT INTO TRANSACTIONS 
                (account_number, type, amount, recipient_account, phone_number, bill_reference, merchant_code)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, [
                account_number,
                txn_type,
                amount,
                recipient_account if txn_type == "transfer" else None,
                phone_number if txn_type == "airtime" else None,
                bill_reference if txn_type == "bill" else None,
                merchant_code if txn_type == "merchant" else None,
            ])

            # Update sender balance
            if txn_type in debit_types:
                cursor.execute("""
                    UPDATE ACCOUNTS SET balance = balance - %s WHERE account_number = %s
                """, [amount, account_number])
            else:  # deposit
                cursor.execute("""
                    UPDATE ACCOUNTS SET balance = balance + %s WHERE account_number = %s
                """, [amount, account_number])

            # If transfer, update recipient balance
            if txn_type == "transfer":
                cursor.execute("""
                    UPDATE ACCOUNTS SET balance = balance + %s WHERE account_number = %s
                """, [amount, recipient_account])

        return JsonResponse({
            "message": "Transaction successful!",
            "type": txn_type,
            "amount": amount,
            "new_balance": float(balance + amount if txn_type == "deposit" else balance - amount)
        }, status=201)

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except ValueError as e:
        return JsonResponse({"error": f"Invalid number format: {str(e)}"}, status=400)
    except Exception as e:
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)

@csrf_exempt
def get_transactions(request):
    if request.method == "GET":
        try:
            # === SUPPORT customer_id (MAIN FIX) ===
            customer_id = request.GET.get("customer_id")
            account_number = request.GET.get("account_number")
            txn_type = request.GET.get("type")
            min_amount = request.GET.get("min_amount")
            max_amount = request.GET.get("max_amount")
            sort_by = request.GET.get("sort_by", "date_of_transaction")
            sort_order = request.GET.get("sort_order", "desc")
            limit = request.GET.get("limit", "50")

            # Build base query
            query = """
                SELECT t.transaction_id, t.account_number, t.type, t.amount,
                       t.date_of_transaction, t.time_of_transaction
                FROM TRANSACTIONS t
                JOIN ACCOUNTS a ON t.account_number = a.account_number
            """
            filters = []
            params = []

            # === FILTER BY customer_id (NEW) ===
            if customer_id:
                try:
                    int(customer_id)
                    filters.append("a.customer_id = %s")
                    params.append(customer_id)
                except ValueError:
                    return JsonResponse({"error": "customer_id must be integer"}, status=400)

            # === FILTER BY account_number (existing) ===
            if account_number:
                if len(account_number) != 11 or not account_number.isdigit():
                    return JsonResponse({"error": "account_number must be 11 digits"}, status=400)
                filters.append("t.account_number = %s")
                params.append(account_number)

            # === Other filters ===
            if txn_type and txn_type != "any":
                if txn_type not in ["deposit", "withdraw"]:
                    return JsonResponse({"error": "type must be 'deposit' or 'withdraw'"}, status=400)
                filters.append("t.type = %s")
                params.append(txn_type)

            if min_amount:
                try:
                    filters.append("t.amount >= %s")
                    params.append(float(min_amount))
                except ValueError:
                    return JsonResponse({"error": "min_amount must be numeric"}, status=400)

            if max_amount:
                try:
                    filters.append("t.amount <= %s")
                    params.append(float(max_amount))
                except ValueError:
                    return JsonResponse({"error": "max_amount must be numeric"}, status=400)

            # Build WHERE clause
            if filters:
                query += " WHERE " + " AND ".join(filters)

            # === Sorting ===
            valid_sort_fields = ["amount", "date_of_transaction", "time_of_transaction"]
            if sort_by in valid_sort_fields:
                order = "DESC" if sort_order == "desc" else "ASC"
                query += f" ORDER BY t.{sort_by} {order}, t.time_of_transaction DESC"
            else:
                query += " ORDER BY t.date_of_transaction DESC, t.time_of_transaction DESC"

            # === Limit ===
            if limit and limit.isdigit():
                query += " LIMIT %s"
                params.append(int(limit))

            with connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()

            transactions = []
            for row in rows:
                transactions.append({
                    "transaction_id": str(row[0]),
                    "account_number": row[1],
                    "type": row[2],
                    "amount": float(row[3]),
                    "date_of_transaction": row[4].isoformat() if row[4] else None,
                    "time_of_transaction": row[5].isoformat() if row[5] else None,
                })

            return JsonResponse(transactions, safe=False, status=200)

        except Exception as e:
            import traceback
            traceback.print_exc()
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Only GET allowed"}, status=405)






from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
import json
from datetime import date
from dateutil.relativedelta import relativedelta  # install python-dateutil

@csrf_exempt
def create_loan(request):
    if request.method == "POST":
        try:
            if request.content_type == "application/json":
                data = json.loads(request.body.decode("utf-8"))
            else:
                data = request.POST

            account_number = str(data.get("account_number", "")).strip()
            amount = data.get("amount")
            interest = data.get("interest")
            term = data.get("term")
            branch_id = data.get("branch_id")
            start_date = str(data.get("start_date", date.today().isoformat())).strip()

            # Validation
            if not all([account_number, amount, interest, term, branch_id]):
                return JsonResponse({"error": "account_number, amount, interest, term, branch_id are required"}, status=400)
            if len(account_number) != 11 or not account_number.isdigit():
                return JsonResponse({"error": "account_number must be exactly 11 digits"}, status=400)
            try:
                amount = float(amount)
                interest = int(interest)
                term = int(term)
                branch_id = int(branch_id)
            except (ValueError, TypeError):
                return JsonResponse({"error": "amount, interest, term, branch_id must be numeric"}, status=400)
            if amount <= 0:
                return JsonResponse({"error": "amount must be greater than 0"}, status=400)
            if amount > 9999999999999.99:
                return JsonResponse({"error": "amount exceeds maximum value (15 digits, 2 decimals)"}, status=400)
            if interest <= 0:
                return JsonResponse({"error": "interest must be positive"}, status=400)
            if term <= 0:
                return JsonResponse({"error": "term must be at least 1 month"}, status=400)
            if branch_id <= 0:
                return JsonResponse({"error": "branch_id must be positive"}, status=400)
            try:
                datetime.strptime(start_date, "%Y-%m-%d")
            except ValueError:
                return JsonResponse({"error": "start_date must be in YYYY-MM-DD format"}, status=400)

            # Calculate end_date
            end_date = (datetime.strptime(start_date, "%Y-%m-%d") + relativedelta(months=term)).date()

            with connection.cursor() as cursor:
                # Check account_number exists
                cursor.execute("SELECT COUNT(*) FROM ACCOUNTS WHERE account_number = %s AND status = 'active'", [account_number])
                if cursor.fetchone()[0] == 0:
                    return JsonResponse({"error": "Invalid or inactive account_number"}, status=400)
                # Check branch_id exists
                cursor.execute("SELECT COUNT(*) FROM BRANCHES WHERE branch_id = %s", [branch_id])
                if cursor.fetchone()[0] == 0:
                    return JsonResponse({"error": "Invalid branch_id"}, status=400)

                # Insert loan
                cursor.execute("""
                    INSERT INTO LOANS (account_number, amount, interest, term, start_date, end_date, branch_id, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 'active')
                """, [account_number, amount, interest, term, start_date, end_date, branch_id])

                # Get the inserted loan_id
                cursor.execute("SELECT LAST_INSERT_ID()")
                loan_id = cursor.fetchone()[0]

            return JsonResponse({
                "message": "Loan created successfully",
                "loan_id": loan_id,
                "account_number": account_number,
                "amount": amount,
                "interest": interest,
                "term": term,
                "start_date": start_date,
                "end_date": end_date.isoformat(),
                "branch_id": branch_id,
                "status": "active"
            }, status=201)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only POST allowed"}, status=405)





@csrf_exempt
def get_loans(request):
    if request.method == "GET":
        try:
            loan_id = request.GET.get("loan_id")
            account_number = request.GET.get("account_number")
            branch_id = request.GET.get("branch_id")
            status = request.GET.get("status")
            start_date = request.GET.get("start_date")
            end_date = request.GET.get("end_date")
            limit = request.GET.get("limit", "50")

            query = """
                SELECT loan_id, account_number, amount, interest, term,
                       start_date, end_date, branch_id, status
                FROM LOANS
            """
            filters = []
            params = []

            if loan_id:
                try:
                    int(loan_id)
                except ValueError:
                    return JsonResponse({"error": "loan_id must be an integer"}, status=400)
                filters.append("loan_id = %s")
                params.append(loan_id)
            if account_number:
                if len(account_number) != 11 or not account_number.isdigit():
                    return JsonResponse({"error": "account_number must be exactly 11 digits"}, status=400)
                filters.append("account_number = %s")
                params.append(account_number)
            if branch_id:
                try:
                    int(branch_id)
                except ValueError:
                    return JsonResponse({"error": "branch_id must be an integer"}, status=400)
                filters.append("branch_id = %s")
                params.append(branch_id)
            if status and status not in ["active", "paid"]:
                return JsonResponse({"error": "status must be 'active' or 'paid'"}, status=400)
            if status:
                filters.append("status = %s")
                params.append(status)
            if start_date:
                try:
                    datetime.strptime(start_date, "%Y-%m-%d")
                except ValueError:
                    return JsonResponse({"error": "start_date must be in YYYY-MM-DD format"}, status=400)
                filters.append("start_date >= %s")
                params.append(start_date)
            if end_date:
                try:
                    datetime.strptime(end_date, "%Y-%m-%d")
                except ValueError:
                    return JsonResponse({"error": "end_date must be in YYYY-MM-DD format"}, status=400)
                filters.append("end_date <= %s")
                params.append(end_date)

            if filters:
                query += " WHERE " + " AND ".join(filters)

            query += " ORDER BY loan_id DESC"

            if limit and limit.isdigit():
                query += " LIMIT %s"
                params.append(int(limit))

            with connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()

            loans = []
            for row in rows:
                loans.append({
                    "loan_id": str(row[0]),
                    "account_number": row[1].strip() if row[1] else None,
                    "amount": float(row[2]),
                    "interest": int(row[3]),
                    "term": int(row[4]),
                    "start_date": row[5].isoformat() if row[5] else None,
                    "end_date": row[6].isoformat() if row[6] else None,
                    "branch_id": str(row[7]),
                    "status": row[8]
                })

            return JsonResponse(loans, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET allowed"}, status=405)


@csrf_exempt
def pay_loan(request):
    if request.method == "POST":
        try:
            if request.content_type == "application/json":
                data = json.loads(request.body.decode("utf-8"))
            else:
                data = request.POST

            loan_id = data.get("loan_id")
            amount_paid = data.get("amount_paid")

            # Validation
            if not all([loan_id, amount_paid]):
                return JsonResponse({"error": "loan_id and amount_paid are required"}, status=400)
            try:
                loan_id = int(loan_id)
                amount_paid = float(amount_paid)
            except (ValueError, TypeError):
                return JsonResponse({"error": "loan_id and amount_paid must be numeric"}, status=400)
            if amount_paid <= 0:
                return JsonResponse({"error": "amount_paid must be greater than 0"}, status=400)
            if amount_paid > 9999999999999.99:
                return JsonResponse({"error": "amount_paid exceeds maximum value (15 digits, 2 decimals)"}, status=400)

            with connection.cursor() as cursor:
                # Check if loan exists and is active
                cursor.execute("SELECT amount, status, account_number FROM LOANS WHERE loan_id = %s", [loan_id])
                result = cursor.fetchone()
                if not result:
                    return JsonResponse({"error": "Invalid loan_id"}, status=400)
                loan_amount, status, account_number = result
                if status != "active":
                    return JsonResponse({"error": "Loan is not active"}, status=400)

                # Check if payment exceeds remaining loan_value_to_pay
                cursor.execute("SELECT loan_value_to_pay FROM ACCOUNTS WHERE account_number = %s", [account_number])
                result = cursor.fetchone()
                if not result:
                    return JsonResponse({"error": "Account not found"}, status=400)
                loan_value_to_pay = result[0]
                if amount_paid > loan_value_to_pay:
                    return JsonResponse({"error": "amount_paid exceeds remaining loan balance"}, status=400)

                # Update loan_value_to_pay
                cursor.execute("""
                    UPDATE ACCOUNTS
                    SET loan_value_to_pay = loan_value_to_pay - %s
                    WHERE account_number = %s
                """, [amount_paid, account_number])

                # Check if loan is fully paid
                cursor.execute("SELECT loan_value_to_pay FROM ACCOUNTS WHERE account_number = %s", [account_number])
                updated_loan_value_to_pay = cursor.fetchone()[0]
                if updated_loan_value_to_pay <= 0:
                    cursor.execute("UPDATE LOANS SET status = 'paid' WHERE loan_id = %s", [loan_id])

            return JsonResponse({
                "message": "Payment processed successfully",
                "loan_id": loan_id,
                "amount_paid": amount_paid
            }, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only POST allowed"}, status=405)






@csrf_exempt
def add_collateral(request):
    if request.method == "POST":
        try:
            if request.content_type == "application/json":
                data = json.loads(request.body.decode("utf-8"))
            else:
                data = request.POST

            loan_id = data.get("loan_id")
            collateral_type = data.get("type", "").strip()
            description = data.get("description", "").strip()
            value = data.get("value")
            ownership_details = data.get("ownership_details", "").strip()
            status = data.get("status", "").strip()

            # Validation
            if not all([loan_id, collateral_type, description, value, ownership_details, status]):
                return JsonResponse({"error": "All fields (loan_id, type, description, value, ownership_details, status) are required"}, status=400)

            try:
                loan_id = int(loan_id)
                value = float(value)
            except (ValueError, TypeError):
                return JsonResponse({"error": "loan_id must be an integer and value must be numeric"}, status=400)

            if loan_id <= 0:
                return JsonResponse({"error": "loan_id must be a positive integer"}, status=400)
            if value <= 0:
                return JsonResponse({"error": "value must be greater than 0"}, status=400)
            if value > 9999999999999.99:
                return JsonResponse({"error": "value exceeds maximum (15 digits, 2 decimals)"}, status=400)
            if len(collateral_type) > 100:
                return JsonResponse({"error": "type must not exceed 100 characters"}, status=400)
            if len(description) > 255:
                return JsonResponse({"error": "description must not exceed 255 characters"}, status=400)
            if len(ownership_details) > 500:
                return JsonResponse({"error": "ownership_details must not exceed 500 characters"}, status=400)
            if len(status) > 30:
                return JsonResponse({"error": "status must not exceed 30 characters"}, status=400)

            with connection.cursor() as cursor:
                # Check if loan_id exists and is active
                cursor.execute("SELECT status FROM LOANS WHERE loan_id = %s", [loan_id])
                result = cursor.fetchone()
                if not result:
                    return JsonResponse({"error": "Invalid loan_id"}, status=400)
                if result[0] != 'active':
                    return JsonResponse({"error": "Loan is not active"}, status=400)

                # Insert collateral
                cursor.execute("""
                    INSERT INTO collateral_securities
                    (loan_id, type, description, value, ownership_details, status, loan_status)
                    VALUES (%s, %s, %s, %s, %s, %s, 'unsettled')
                """, [loan_id, collateral_type, description, value, ownership_details, status])

                # Get the inserted collateral_id
                cursor.execute("SELECT LAST_INSERT_ID()")
                collateral_id = cursor.fetchone()[0]

            return JsonResponse({
                "message": "Collateral security added successfully",
                "collateral_id": collateral_id,
                "loan_id": loan_id,
                "type": collateral_type,
                "description": description,
                "value": value,
                "ownership_details": ownership_details,
                "status": status,
                "loan_status": "unsettled"
            }, status=201)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only POST allowed"}, status=405)






@csrf_exempt
def get_collaterals(request):
    if request.method == "GET":
        try:
            loan_id = request.GET.get("loan_id")
            status = request.GET.get("status")
            loan_status = request.GET.get("loan_status")
            collateral_type = request.GET.get("type")
            limit = request.GET.get("limit", "50")

            query = """
                SELECT collateral_id, loan_id, type, description, value,
                       ownership_details, status, loan_status
                FROM collateral_securities
            """
            filters = []
            params = []

            if loan_id:
                try:
                    loan_id = int(loan_id)
                    if loan_id <= 0:
                        raise ValueError
                except ValueError:
                    return JsonResponse({"error": "loan_id must be a positive integer"}, status=400)
                filters.append("loan_id = %s")
                params.append(loan_id)
            if status:
                if len(status) > 30:
                    return JsonResponse({"error": "status must not exceed 30 characters"}, status=400)
                filters.append("status = %s")
                params.append(status)
            if loan_status and loan_status not in ['unsettled', 'settled']:
                return JsonResponse({"error": "loan_status must be 'unsettled' or 'settled'"}, status=400)
            if loan_status:
                filters.append("loan_status = %s")
                params.append(loan_status)
            if collateral_type:
                if len(collateral_type) > 100:
                    return JsonResponse({"error": "type must not exceed 100 characters"}, status=400)
                filters.append("type LIKE %s")
                params.append("%" + collateral_type + "%")

            if filters:
                query += " WHERE " + " AND ".join(filters)

            query += " ORDER BY collateral_id ASC"

            if limit and limit.isdigit():
                query += " LIMIT %s"
                params.append(int(limit))

            with connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()

            collaterals = []
            for row in rows:
                collaterals.append({
                    "collateral_id": str(row[0]),
                    "loan_id": str(row[1]),
                    "type": row[2],
                    "description": row[3],
                    "value": float(row[4]),
                    "ownership_details": row[5],
                    "status": row[6],
                    "loan_status": row[7]
                })

            return JsonResponse(collaterals, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET allowed"}, status=405)







@csrf_exempt
def get_loan_payments(request):
    if request.method == "GET":
        try:
            # Extract query parameters
            loan_id = request.GET.get("loan_id")
            min_amount = request.GET.get("min_amount")
            max_amount = request.GET.get("max_amount")
            start_date = request.GET.get("start_date")
            end_date = request.GET.get("end_date")
            limit = request.GET.get("limit")

            query = """
                SELECT loan_payment_id, loan_id, amount_paid, date_of_payment
                FROM LOAN_PAYMENTS
            """
            filters = []
            params = []

            # Build dynamic WHERE clause
            if loan_id:
                filters.append("loan_id = %s")
                params.append(int(loan_id))
            if min_amount:
                filters.append("amount_paid >= %s")
                params.append(float(min_amount))
            if max_amount:
                filters.append("amount_paid <= %s")
                params.append(float(max_amount))
            if start_date:
                filters.append("date_of_payment >= %s")
                params.append(start_date)
            if end_date:
                filters.append("date_of_payment <= %s")
                params.append(end_date)

            if filters:
                query += " WHERE " + " AND ".join(filters)

            query += " ORDER BY date_of_payment DESC"

            if limit and limit.isdigit():
                query += " LIMIT " + str(limit)

            with connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()

            # Convert results to list of dicts
            payments = []
            for row in rows:
                payments.append({
                    "loan_payment_id": row[0],
                    "loan_id": row[1],
                    "amount_paid": float(row[2]),
                    "date_of_payment": row[3].isoformat() if row[3] else None
                })

            return JsonResponse(payments, safe=False, status=200)

        except ValueError:
            return JsonResponse({"error": "loan_id, min_amount, max_amount must be numeric"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET allowed"}, status=405)

#### new views
@csrf_exempt
def employee_gender_summary(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT gender, COUNT(*) AS total_employees
                    FROM EMPLOYEES
                    GROUP BY gender
                """)
                rows = cursor.fetchall()

            # Format JSON output
            summary = []
            for row in rows:
                summary.append({
                    "gender": row[0],
                    "total_employees": row[1]
                })

            return JsonResponse(summary, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET allowed"}, status=405)







@csrf_exempt
def employee_position_summary(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT position, COUNT(*) AS number_of_employees
                    FROM EMPLOYEES
                    GROUP BY position
                    ORDER BY number_of_employees DESC
                """)
                rows = cursor.fetchall()

            # Convert SQL rows to JSON
            summary = []
            for row in rows:
                summary.append({
                    "position": row[0],
                    "number_of_employees": row[1]
                })

            return JsonResponse(summary, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)







@csrf_exempt
def employee_branch_summary(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT branch_id, COUNT(*) AS total_employees
                    FROM EMPLOYEES
                    GROUP BY branch_id
                """)
                rows = cursor.fetchall()

            # Convert SQL result to JSON
            summary = []
            for row in rows:
                summary.append({
                    "branch_id": row[0],
                    "total_employees": row[1]
                })

            return JsonResponse(summary, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)






@csrf_exempt
def account_type_summary(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT account_type, COUNT(*) AS number_of_accounts
                    FROM ACCOUNTS
                    GROUP BY account_type
                """)
                rows = cursor.fetchall()

            # Convert SQL result to JSON
            summary = []
            for row in rows:
                summary.append({
                    "account_type": row[0],
                    "number_of_accounts": row[1]
                })

            return JsonResponse(summary, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)





@csrf_exempt
def account_status_summary(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT status, COUNT(*) AS number_of_accounts
                    FROM ACCOUNTS
                    GROUP BY status
                """)
                rows = cursor.fetchall()

            # Convert to JSON
            summary = []
            for row in rows:
                summary.append({
                    "status": row[0],
                    "number_of_accounts": row[1]
                })

            return JsonResponse(summary, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)





@csrf_exempt
def total_account_balance(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT SUM(balance) AS total_balance
                    FROM ACCOUNTS
                """)
                row = cursor.fetchone()

            total_balance = row[0] if row[0] is not None else 0.00

            return JsonResponse({"total_balance": float(total_balance)}, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)






@csrf_exempt
def average_account_balance(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT AVG(balance) AS average_balance
                    FROM ACCOUNTS
                """)
                row = cursor.fetchone()

            average_balance = row[0] if row[0] is not None else 0.00

            return JsonResponse({"average_balance": float(average_balance)}, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)






@csrf_exempt
def top_account_by_balance(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT account_number, balance
                    FROM ACCOUNTS
                    ORDER BY balance DESC
                    LIMIT 1
                """)
                row = cursor.fetchone()

            if row:
                result = {
                    "account_number": row[0],
                    "balance": float(row[1])
                }
            else:
                result = {"message": "No accounts found."}

            return JsonResponse(result, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)






@csrf_exempt
def accounts_with_loans(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT account_number, balance, loan_value, loan_value_to_pay
                    FROM ACCOUNTS
                    WHERE loan_value_to_pay > 0
                """)
                rows = cursor.fetchall()

            accounts = []
            for row in rows:
                accounts.append({
                    "account_number": row[0],
                    "balance": float(row[1]),
                    "loan_value": float(row[2]),
                    "loan_value_to_pay": float(row[3])
                })

            return JsonResponse(accounts, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)






@csrf_exempt
def total_loans_summary(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT SUM(loan_value) AS total_loan_given,
                           SUM(loan_value_to_pay) AS total_amount_to_be_paid
                    FROM ACCOUNTS
                """)
                row = cursor.fetchone()

            total_loan_given = float(row[0]) if row[0] is not None else 0.0
            total_amount_to_be_paid = float(row[1]) if row[1] is not None else 0.0

            return JsonResponse({
                "total_loan_given": total_loan_given,
                "total_amount_to_be_paid": total_amount_to_be_paid
            }, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)





@csrf_exempt
def transaction_type_summary(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT type, COUNT(*) AS number_of_transactions
                    FROM TRANSACTIONS
                    GROUP BY type
                """)
                rows = cursor.fetchall()

            summary = []
            for row in rows:
                summary.append({
                    "type": row[0],
                    "number_of_transactions": row[1]
                })

            return JsonResponse(summary, safe=False, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)






@csrf_exempt
def total_transactions_summary(request):
    if request.method == "GET":
        try:
            with connection.cursor() as cursor:
                # Total deposits
                cursor.execute("""
                    SELECT SUM(amount) AS total_deposits
                    FROM TRANSACTIONS
                    WHERE type = 'deposit'
                """)
                deposits_row = cursor.fetchone()
                total_deposits = float(deposits_row[0]) if deposits_row[0] is not None else 0.0

                # Total withdrawals
                cursor.execute("""
                    SELECT SUM(amount) AS total_withdrawals
                    FROM TRANSACTIONS
                    WHERE type = 'withdraw'
                """)
                withdrawals_row = cursor.fetchone()
                total_withdrawals = float(withdrawals_row[0]) if withdrawals_row[0] is not None else 0.0

            return JsonResponse({
                "total_deposits": total_deposits,
                "total_withdrawals": total_withdrawals
            }, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Only GET method allowed"}, status=405)

@csrf_exempt
def update_branch(request, branch_id):
    if request.method != "PUT":
        return JsonResponse({"error": "Only PUT allowed"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))
        branch_name   = str(data.get("branch_name", "")).strip()
        location      = str(data.get("location", "")).strip()
        phone_contact = str(data.get("phone_contact", "")).strip()
        manager_id    = str(data.get("manager_id", "")).strip()

        if not branch_name or len(branch_name) > 100:
            return JsonResponse({"error": "branch_name required (≤100 chars)"}, status=400)
        if not location or len(location) > 255:
            return JsonResponse({"error": "location required (≤255 chars)"}, status=400)
        if not phone_contact or len(phone_contact) > 15:
            return JsonResponse({"error": "phone_contact required (≤15 chars)"}, status=400)
        if not manager_id or len(manager_id) > 10:
            return JsonResponse({"error": "manager_id required (≤10 chars)"}, status=400)
        with connection.cursor() as cursor:
            # UPDATE
            cursor.execute("""
                UPDATE BRANCHES
                SET branch_name=%s, location=%s, phone_contact=%s, manager_id=%s
                WHERE branch_id=%s
            """, [branch_name, location, phone_contact, manager_id, branch_id])

            if cursor.rowcount == 0:
                return JsonResponse({"error": "Branch not found"}, status=404)

            # FETCH the updated row
            cursor.execute("""
                SELECT branch_id, branch_name, location, phone_contact, manager_id
                FROM BRANCHES
                WHERE branch_id=%s
            """, [branch_id])
            row = cursor.fetchone()

            updated_branch = {
                "branch_id": row[0],
                "branch_name": row[1].strip() if row[1] else None,
                "location": row[2].strip() if row[2] else None,
                "phone_contact": row[3].strip() if row[3] else None,
                "manager_id": row[4].strip() if row[4] else None,
            }
        return JsonResponse({
            "message": "Branch updated successfully",
            "branch": updated_branch
        }, status=200)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)
    
@csrf_exempt
def delete_branch(request, branch_id):
    if request.method != 'DELETE':
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM BRANCHES WHERE branch_id = %s", [branch_id])
            if cursor.rowcount == 0:
                return JsonResponse({"error": "Branch not found"}, status=404)

        return JsonResponse({"message": "Branch deleted successfully"}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def login(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        payload = json.loads(request.body)
        uid   = payload.get("employee_id")      # same field for employee & customer
        role  = payload.get("role")             # "branch_manager" | "teller" | "customer" | "head_office_admin"

        if not uid or not role:
            return JsonResponse({"error": "employee_id and role required"}, status=400)

        user = None

        # --------------------------------------------------------------
        # 1. CUSTOMER
        # --------------------------------------------------------------
        if role == "customer":
            with connection.cursor() as cur:
                cur.execute("""
                    SELECT c.customer_id, c.first_name, c.last_name,
                           b.branch_name, a.account_number, a.account_type
                    FROM customers c
                    JOIN BRANCHES b ON c.branch_id = b.branch_id
                    LEFT JOIN ACCOUNTS a ON a.customer_id = c.customer_id
                    WHERE c.customer_id = %s
                    LIMIT 1
                """, [uid])
                row = cur.fetchone()
                if row:
                    user = {
                        "customer_id": str(row[0]),
                        "first_name": row[1] or "",
                        "last_name":  row[2] or "",
                        "branch_name": row[3] or "",
                        "account_number": row[4] or "",
                        "account_type": row[5] or "",
                        "role": "customer"
                    }

        # --------------------------------------------------------------
        # 2. EMPLOYEE – map position → UI role
        # --------------------------------------------------------------
        else:
            # Normalise UI role → DB position
            position_map = {
                "branch_manager":     "Branch Manager",
                "teller":             "Teller",
                "head_office_admin":  "Head Office Admin",   # optional – add later
                # add any other role you want
            }
            db_position = position_map.get(role)
            if not db_position:
                return JsonResponse({"error": "Invalid role"}, status=400)

            with connection.cursor() as cur:
                cur.execute("""
                    SELECT e.employee_id, e.first_name, e.last_name,
                           e.position, b.branch_name
                    FROM EMPLOYEES e
                    JOIN BRANCHES b ON e.branch_id = b.branch_id
                    WHERE e.employee_id = %s AND e.position = %s
                """, [uid, db_position])
                row = cur.fetchone()
                if row:
                    user = {
                        "employee_id": str(row[0]),
                        "first_name": row[1] or "",
                        "last_name":  row[2] or "",
                        "position":   row[3] or "",
                        "branch_name": row[4] or "",
                        "role": role
                    }

        # --------------------------------------------------------------
        # 3. RETURN
        # --------------------------------------------------------------
        if not user:
            return JsonResponse({"error": "Invalid ID or role"}, status=401)

        return JsonResponse({"user": user}, status=200)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# ──────────────────────────────────────────────────────────────
#  api/views.py  (replace the old customer_account function)
# ──────────────────────────────────────────────────────────────
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
import logging

logger = logging.getLogger(__name__)


@csrf_exempt
def customer_account(request):
    """
    GET /api/customer_account/?customer_id=<int>
    Returns:
        {
            "account_number": "...",
            "balance": 12345.67,
            "total_deposits": 98765.43,
            "total_withdrawals": 43210.00
        }
    """
    # 1. Grab & validate the query param
    raw_id = request.GET.get("customer_id")
    if not raw_id:
        return JsonResponse({"error": "customer_id is required"}, status=400)

    try:
        customer_id = int(raw_id)
    except ValueError:
        return JsonResponse({"error": "customer_id must be an integer"}, status=400)

    try:
        with connection.cursor() as cur:
            # ── Account info ─────────────────────────────────────
            cur.execute(
                """
                SELECT account_number, balance
                FROM ACCOUNTS
                WHERE customer_id = %s
                """,
                [customer_id],
            )
            row = cur.fetchone()
            if not row:
                return JsonResponse(
                    {"error": "Account not found for this customer"},
                    status=404,
                )
            account_number, balance = row

            # ── Deposits (type = 'deposit') ───────────────────────
            cur.execute(
                """
                SELECT COALESCE(SUM(amount), 0)
                FROM TRANSACTIONS
                WHERE account_number = %s AND type = 'deposit'
                """,
                [account_number],
            )
            total_deposits = cur.fetchone()[0]

            # ── Withdrawals (type = 'withdraw') ───────────────────
            cur.execute(
                """
                SELECT COALESCE(SUM(amount), 0)
                FROM TRANSACTIONS
                WHERE account_number = %s AND type = 'withdraw'
                """,
                [account_number],
            )
            total_withdrawals = cur.fetchone()[0]

        # ── Return clean JSON (money as float) ───────────────────
        return JsonResponse(
            {
                "account_number": account_number,
                "balance": float(balance),
                "total_deposits": float(total_deposits),
                "total_withdrawals": float(total_withdrawals),
            }
        )

    except Exception as e:
        # Log the real problem – helpful in production
        logger.exception("customer_account view failed")
        return JsonResponse(
            {"error": "Internal server error"},
            status=500,
        )

# api/views.py
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
import json

@csrf_exempt
def get_teller_info(request):
    """
    POST /api/get_teller_info/
    Body: { "teller_ids": ["1", "2", "5"] }
    
    Returns:
    [
        {
            "employee_id": "1",
            "first_name": "Sarah",
            "last_name": "Nalubega",
            "branch_name": "Kampala Main",
            "branch_id": 1
        },
        ...
    ]
    """
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
        teller_ids = data.get("teller_ids", [])
        
        if not teller_ids:
            return JsonResponse([], safe=False)

        # Sanitize: convert to integers, avoid injection
        try:
            teller_ids = [int(tid) for tid in teller_ids]
        except (ValueError, TypeError):
            return JsonResponse({"error": "teller_ids must be integers"}, status=400)

        # Use IN () with %s placeholders
        placeholders = ",".join(["%s"] * len(teller_ids))
        query = f"""
            SELECT 
                e.employee_id,
                e.first_name,
                e.last_name,
                COALESCE(b.branch_name, 'Unknown Branch'),
                COALESCE(b.branch_id, 0)
            FROM EMPLOYEES e
            LEFT JOIN BRANCHES b ON e.branch_id = b.branch_id
            WHERE e.employee_id IN ({placeholders})
              AND e.position = 'Teller'
            ORDER BY e.first_name
        """

        with connection.cursor() as cursor:
            cursor.execute(query, teller_ids)
            rows = cursor.fetchall()

        tellers = [
            {
                "employee_id": str(row[0]),
                "first_name": row[1].strip() if row[1] else "Unknown",
                "last_name": row[2].strip() if row[2] else "",
                "branch_name": row[3].strip() if row[3] else "Unknown Branch",
                "branch_id": row[4],
            }
            for row in rows
        ]

        return JsonResponse(tellers, safe=False, status=200)

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": "Server error"}, status=500)

# === ADD THIS ONE ONLY ===
@csrf_exempt
def branch_stats(request):
    raw_branch_id = request.GET.get("branch_id")
    if not raw_branch_id:
        return JsonResponse({"error": "branch_id is required"}, status=400)

    # Clean branch_id: "1:1" → "1"
    try:
        branch_id = int(str(raw_branch_id).split(":")[0].strip())
        if branch_id <= 0:
            raise ValueError
    except ValueError:
        return JsonResponse({"error": "Invalid branch_id"}, status=400)

    print(f"[branch_stats] Using branch_id: {branch_id}")

    try:
        with connection.cursor() as cursor:
            # 1. Get branch name
            cursor.execute("SELECT branch_name FROM BRANCHES WHERE branch_id = %s", [branch_id])
            row = cursor.fetchone()
            if not row:
                return JsonResponse({"error": "Branch not found"}, status=404)
            branch_name = row[0]

            # 2. Total employees
            cursor.execute("SELECT COUNT(*) FROM EMPLOYEES WHERE branch_id = %s", [branch_id])
            total_employees = cursor.fetchone()[0]

            # 3. Total customers
            cursor.execute("SELECT COUNT(*) FROM customers WHERE branch_id = %s", [branch_id])
            total_customers = cursor.fetchone()[0]

            # 4. Total accounts (via customers)
            cursor.execute("""
                SELECT COUNT(*) FROM ACCOUNTS a
                JOIN customers c ON a.customer_id = c.customer_id
                WHERE c.branch_id = %s
            """, [branch_id])
            total_accounts = cursor.fetchone()[0]

            # 5. Today's deposits
            today = date.today()
            cursor.execute("""
                SELECT COALESCE(SUM(t.amount), 0)
                FROM TRANSACTIONS t
                JOIN ACCOUNTS a ON t.account_number = a.account_number
                JOIN customers c ON a.customer_id = c.customer_id
                WHERE c.branch_id = %s AND t.type = 'deposit' AND DATE(t.date_of_transaction) = %s
            """, [branch_id, today])
            today_deposits = float(cursor.fetchone()[0])

            # 6. Today's withdrawals
            cursor.execute("""
                SELECT COALESCE(SUM(t.amount), 0)
                FROM TRANSACTIONS t
                JOIN ACCOUNTS a ON t.account_number = a.account_number
                JOIN customers c ON a.customer_id = c.customer_id
                WHERE c.branch_id = %s AND t.type = 'withdraw' AND DATE(t.date_of_transaction) = %s
            """, [branch_id, today])
            today_withdrawals = float(cursor.fetchone()[0])

        response = {
            "branch_name": branch_name,
            "total_employees": total_employees,
            "total_customers": total_customers,
            "total_accounts": total_accounts,
            "today_deposits": today_deposits,
            "today_withdrawals": today_withdrawals,
        }
        print(f"[branch_stats] Success: {response}")
        return JsonResponse(response)

    except Exception as e:
        print(f"[branch_stats] Error: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def teller_today_stats(request):
    if request.method != "GET":
        return JsonResponse({"error": "GET required"}, status=405)

    branch_id = request.GET.get("branch_id")
    teller_id = request.GET.get("teller_id")

    if not branch_id or not teller_id:
        return JsonResponse({"error": "branch_id and teller_id required"}, status=400)

    try:
        branch_id = int(branch_id)
        teller_id = int(teller_id)
    except ValueError:
        return JsonResponse({"error": "IDs must be integers"}, status=400)

    from datetime import date
    today = date.today()

    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT 
                COALESCE(SUM(CASE WHEN t.type = 'deposit' THEN t.amount ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN t.type = 'withdraw' THEN t.amount ELSE 0 END), 0),
                COUNT(*)
            FROM TRANSACTIONS t
            JOIN ACCOUNTS a ON t.account_number = a.account_number
            JOIN customers c ON a.customer_id = c.customer_id
            WHERE c.branch_id = %s
              AND t.teller_id = %s
              AND DATE(t.date_of_transaction) = %s
        """, [branch_id, teller_id, today])

        deposits, withdrawals, count = cursor.fetchone()

    return JsonResponse({
        "teller_id": str(teller_id),
        "today_deposits": float(deposits or 0),
        "today_withdrawals": float(withdrawals or 0),
        "transaction_count": int(count or 0)
    }, status=200)
   
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import connection

@csrf_exempt
def get_account_statement(request):
    """
    GET /api/get_account_statement/?account_number=...&limit=5
    OR fallback: ?customer_id=1001
    """
    if request.method != "GET":
        return JsonResponse({"error": "Only GET allowed"}, status=405)

    try:
        account_number = request.GET.get("account_number")
        customer_id = request.GET.get("customer_id")
        limit = request.GET.get("limit", "5")

        # === Fallback: Use customer_id to get account_number ===
        if not account_number and customer_id:
            with connection.cursor() as cur:
                cur.execute(
                    "SELECT account_number FROM ACCOUNTS WHERE customer_id = %s LIMIT 1",
                    [customer_id]
                )
                row = cur.fetchone()
                if row:
                    account_number = row[0]

        if not account_number:
            return JsonResponse({"error": "account_number is required"}, status=400)

        # === Build SQL ===
        query = """
            SELECT 
                a.account_number,
                CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
                c.phone_contact,
                c.NIN_number,
                a.account_type,
                a.balance,
                a.loan_value,
                a.loan_value_to_pay,
                a.status AS account_status,
                b.branch_name,
                t.transaction_id,
                t.date_of_transaction,
                t.time_of_transaction,
                t.type AS transaction_type,
                t.amount AS transaction_amount,
                CASE WHEN t.type = 'deposit' THEN 'Credit' ELSE 'Debit' END AS entry_type
            FROM ACCOUNTS a
            JOIN customers c ON a.customer_id = c.customer_id
            JOIN BRANCHES b ON c.branch_id = b.branch_id
            LEFT JOIN TRANSACTIONS t ON a.account_number = t.account_number
            WHERE a.account_number = %s
        """
        params = [account_number]
        filters = []

        # Optional date filters
        if request.GET.get("start_date"):
            filters.append("t.date_of_transaction >= %s")
            params.append(request.GET["start_date"])
        if request.GET.get("end_date"):
            filters.append("t.date_of_transaction <= %s")
            params.append(request.GET["end_date"])

        if filters:
            query += " AND " + " AND ".join(filters)

        query += " ORDER BY t.date_of_transaction DESC, t.time_of_transaction DESC"

        if limit and limit.isdigit():
            query += f" LIMIT {int(limit)}"

        with connection.cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()

        if not rows:
            return JsonResponse({"error": "Account not found"}, status=404)

        # Extract account info from first row
        first_row = rows[0]
        account_info = {
            "account_number": first_row[0],
            "customer_name": first_row[1],
            "phone_contact": first_row[2],
            "NIN_number": first_row[3],
            "account_type": first_row[4],
            "balance": float(first_row[5]) if first_row[5] else 0.0,
            "loan_value": float(first_row[6]) if first_row[6] else 0.0,
            "loan_value_to_pay": float(first_row[7]) if first_row[7] else 0.0,
            "account_status": first_row[8],
            "branch_name": first_row[9]
        }

        # Extract transactions
        transactions = []
        for row in rows:
            if row[10]:  # transaction_id
                transactions.append({
                    "transaction_id": row[10],
                    "date_of_transaction": row[11].isoformat() if row[11] else None,
                    "time_of_transaction": row[12].isoformat() if row[12] else None,
                    "transaction_type": row[13],
                    "transaction_amount": float(row[14]) if row[14] else 0.0,
                    "entry_type": row[15]
                })

        # Summary
        total_deposits = sum(t["transaction_amount"] for t in transactions if t["transaction_type"] == "deposit")
        total_withdrawals = sum(t["transaction_amount"] for t in transactions if t["transaction_type"] == "withdraw")

        response = {
            "account_info": account_info,
            "transaction_summary": {
                "total_transactions": len(transactions),
                "total_deposits": total_deposits,
                "total_withdrawals": total_withdrawals,
                "net_change": total_deposits - total_withdrawals
            },
            "transactions": transactions
        }

        return JsonResponse(response, status=200)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)
    
