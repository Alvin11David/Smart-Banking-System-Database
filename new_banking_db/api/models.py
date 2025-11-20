from django.db import models

class Employee(models.Model):
    employee_id = models.CharField(max_length=50, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    position = models.CharField(max_length=100)
    branch_id = models.CharField(max_length=50)
    phone_number = models.CharField(max_length=20)  # Increased to avoid 15-char limit
    gender = models.CharField(max_length=1, choices=[('M', 'Male'), ('F', 'Female')])
    nin_number = models.CharField(max_length=50)
    date_hired = models.DateField()
    date_of_birth = models.DateField()

    def __str__(self):
        return f"{self.first_name} {self.last_name}"