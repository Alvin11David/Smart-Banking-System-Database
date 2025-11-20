# populate_data.py
from django.db import connection

print("Starting data population...")

with connection.cursor() as cur:
    # === ACCOUNTS ===
    accounts = [
        (1, 'AC001000001', 'savings', 8500000.00, 'active', 1),
        (2, 'AC001000002', 'current', 12300000.00, 'active', 1),
        (3, 'AC001000003', 'savings', 4200000.00, 'active', 1),
        (4, 'AC001000004', 'savings', 9800000.00, 'active', 1),
        (5, 'AC001000005', 'current', 15700000.00, 'active', 1),
        (6, 'AC001000006', 'savings', 6200000.00, 'active', 1),
        (7, 'AC002000007', 'savings', 5500000.00, 'active', 2),
        (8, 'AC002000008', 'current', 18900000.00, 'active', 2),
        (9, 'AC002000009', 'savings', 7100000.00, 'active', 2),
        (10, 'AC002000010', 'savings', 9200000.00, 'active', 2),
    ]

    cur.executemany("""
        INSERT INTO ACCOUNTS 
        (customer_id, account_number, account_type, balance, status, branch_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE balance = VALUES(balance)
    """, accounts)
    print("10 accounts created/updated")

    # === TRANSACTIONS ===
    transactions = [
        ('TXN001', 'AC001000001', 'deposit', 5000000.00, 'Salary', 'E001'),
        ('TXN002', 'AC001000001', 'deposit', 3500000.00, 'Bonus', 'E001'),
        ('TXN003', 'AC001000001', 'withdraw', 2000000.00, 'Rent', 'E001'),
        ('TXN004', 'AC001000002', 'deposit', 10000000.00, 'Business', 'E002'),
        ('TXN005', 'AC001000002', 'withdraw', 3000000.00, 'Supplies', 'E002'),
    ]

    cur.executemany("""
        INSERT INTO TRANSACTIONS 
        (transaction_id, account_number, type, amount, description, teller_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE amount = VALUES(amount)
    """, transactions)
    print("5 transactions added")

print("DATA POPULATION COMPLETE!")