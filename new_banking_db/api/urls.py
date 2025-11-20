# api/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # === BRANCH ===
    path("add_branch/", views.add_branch, name="add_branch"),
    path("get_branches/", views.get_branches, name="get_branches"),
    path("branch_stats/", views.branch_stats, name="branch_stats"),          #
    path("update_branch/<int:branch_id>/", views.update_branch, name="update_branch"),
    path("delete_branch/<int:branch_id>/", views.delete_branch, name="delete_branch"),

    # === DASHBOARD TOTALS (KEEP ONE) ===
    path("get_total_branches/", views.get_total_branches, name="get_total_branches"),  #
    path("get_total_employees/", views.get_total_employees, name="get_total_employees"),
    path("get_total_customers/", views.get_total_customers, name="get_total_customers"),
    path("get_total_active_accounts/", views.get_total_active_accounts, name="get_total_active_accounts"),
    path("get_total_deposits/", views.get_total_deposits, name="get_total_deposits"),
    path("get_total_active_loans/", views.get_total_active_loans, name="get_total_active_loans"),

    # === EMPLOYEE ===
    path("add_employee/", views.add_employee, name="add_employee"),
    path("get_employees/", views.get_employees, name="get_employees"),
    path("employee_gender_summary/", views.employee_gender_summary, name="employee_gender_summary"),
    path("employee_position_summary/", views.employee_position_summary, name="employee_position_summary"),
    path("employee_branch_summary/", views.employee_branch_summary, name="employee_branch_summary"),
    path('api/update_employee/<int:employee_id>/', views.update_employee),
path('api/delete_employee/<int:employee_id>/', views.delete_employee),

    # === CUSTOMER ===
    path("add_customer/", views.add_customer, name="add_customer"),
    path("get_customers/", views.get_customers, name="get_customers"),
    path("customer_account/", views.customer_account, name="customer_account"),  # ← FIXED

    # === ACCOUNT ===
    path("add_account/", views.add_account, name="add_account"),
    path("get_accounts/", views.get_accounts, name="get_accounts"),
    path("account_type_summary/", views.account_type_summary, name="account_type_summary"),
    path("account_status_summary/", views.account_status_summary, name="account_status_summary"),
    path("total_account_balance/", views.total_account_balance, name="total_account_balance"),
    path("average_account_balance/", views.average_account_balance, name="average_account_balance"),
    path("top_account_by_balance/", views.top_account_by_balance, name="top_account_by_balance"),
    path("accounts_with_loans/", views.accounts_with_loans, name="accounts_with_loans"),

    # === TRANSACTION ===
    path("make_transaction/", views.make_transaction, name="make_transaction"),
    path("get_transactions/", views.get_transactions, name="get_transactions"),
    path("transaction_type_summary/", views.transaction_type_summary, name="transaction_type_summary"),
    path("total_transactions_summary/", views.total_transactions_summary, name="total_transactions_summary"),

    # === LOAN ===
    path("create_loan/", views.create_loan, name="create_loan"),
    path("get_loans/", views.get_loans, name="get_loans"),
    path("pay_loan/", views.pay_loan, name="pay_loan"),
    path("get_loan_payments/", views.get_loan_payments, name="get_loan_payments"),
    path("total_loans_summary/", views.total_loans_summary, name="total_loans_summary"),

    # === COLLATERAL ===
    path("add_collateral/", views.add_collateral, name="add_collateral"),
    path("get_collaterals/", views.get_collaterals, name="get_collaterals"),

    # === AUTH & MISC ===
    path("login/", views.login, name="login"),
    path("get_teller_info/", views.get_teller_info, name="get_teller_info"),  # ← FIXED
    path("teller_today_stats/", views.teller_today_stats, name="teller_today_stats"),  # ← FIXED
    path("get_account_statement/", views.get_account_statement, name="get_account_statement"),

    # === ALIASES (optional) ===
    path("branches/", views.get_branches, name="branches_list"),
    path("branches/add/", views.add_branch, name="branches_add"),
]