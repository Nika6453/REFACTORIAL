"""Refactored Employee system with proper separation of concerns."""

from dataclasses import dataclass
from typing import Optional
from decimal import Decimal

# ============ Value Objects (Immutable) ============

@dataclass(frozen=True)
class BankDetails:
    bank_name: str
    account_number: str
    routing_number: str
    
    def __str__(self) -> str:
        return f"{self.bank_name} {self.account_number} ({self.routing_number})"
    
    def get_payment_info(self) -> str:
        return f"{self.bank_name}|{self.account_number}|{self.routing_number}"

@dataclass(frozen=True)
class Address:
    street: str
    city: str
    zip_code: str
    country: str
    
    def __str__(self) -> str:
        return f"{self.street}, {self.city}, {self.zip_code}, {self.country}"
    
    def to_mailing_label(self) -> str:
        return f"{self.street}\n{self.city}, {self.zip_code}\n{self.country}"

# ============ Service Classes ============

class SalaryCalculationService:
    """Responsible for salary calculations - extracted from Employee."""
    
    def __init__(self, tax_rate: float, pension_rate: float, health_rate: float):
        self.tax_rate = tax_rate
        self.pension_rate = pension_rate
        self.health_rate = health_rate
    
    def calculate_gross_salary(self, base_salary: float, overtime_hours: int) -> float:
        """Calculate gross salary including overtime."""
        hourly_rate = base_salary / 160  # 4 weeks * 40 hours
        overtime_pay = overtime_hours * hourly_rate * 1.5
        return base_salary + overtime_pay
    
    def calculate_net_salary(self, base_salary: float, overtime_hours: int) -> float:
        """Calculate net salary after all deductions."""
        gross = self.calculate_gross_salary(base_salary, overtime_hours)
        tax = gross * self.tax_rate
        pension = gross * self.pension_rate
        health = gross * self.health_rate
        return gross - tax - pension - health

class PaymentService:
    """Responsible for payment processing."""
    
    def transfer_salary(self, bank_details: BankDetails, amount: float) -> bool:
        """Transfer salary to employee's bank account."""
        # BankService.transfer(bank_details.get_payment_info(), amount)
        return True
    
    def get_payment_description(self, bank_details: BankDetails) -> str:
        return str(bank_details)

class PostalService:
    """Responsible for mail delivery."""
    
    def send_payslip(self, address: Address, net_salary: float, employee_name: str) -> None:
        """Send physical payslip to employee address."""
        # PostalService.send(str(address), f"Payslip for {employee_name}: {net_salary}")
        pass

# ============ Core Entity (Now only holds identity and references) ============

class Employee:
    """Employee entity - follows Law of Demeter by delegating to services."""
    
    def __init__(self, name: str, department: str, base_salary: float, 
                 hours_worked: int, overtime_hours: int,
                 bank_details: BankDetails, address: Address,
                 salary_service: SalaryCalculationService,
                 payment_service: PaymentService,
                 postal_service: PostalService):
        self.name = name
        self.department = department
        self.base_salary = base_salary
        self.hours_worked = hours_worked
        self.overtime_hours = overtime_hours
        self.bank_details = bank_details
        self.address = address
        self._salary_service = salary_service
        self._payment_service = payment_service
        self._postal_service = postal_service
    
    def calculate_net_salary(self) -> float:
        """Delegate to salary service - no Feature Envy."""
        return self._salary_service.calculate_net_salary(self.base_salary, self.overtime_hours)
    
    def get_payment_details(self) -> str:
        """Delegate to payment service - no Feature Envy."""
        return self._payment_service.get_payment_description(self.bank_details)
    
    def get_full_address(self) -> str:
        """Delegate to Address value object."""
        return str(self.address)
    
    def send_payslip(self) -> None:
        """Orchestrate the payslip sending - no Feature Envy."""
        net = self.calculate_net_salary()
        self._postal_service.send_payslip(self.address, net, self.name)
        self._payment_service.transfer_salary(self.bank_details, net)
        # Logger.log(f"{self.name} paid {net}")
    
    # Following Law of Demeter: don't chain multiple method calls
    # BAD: self.address.get_city().get_name() - violates Law of Demeter
    # GOOD: self.address.to_mailing_label() - single level of abstraction

# ============ Factory for creating Employees ============

class EmployeeFactory:
    @staticmethod
    def create_default_employee(name: str, department: str, base_salary: float) -> Employee:
        bank = BankDetails("Default Bank", "000000", "123456789")
        address = Address("123 Main St", "Default City", "12345", "Default Country")
        salary_service = SalaryCalculationService(0.2, 0.05, 0.03)
        payment_service = PaymentService()
        postal_service = PostalService()
        
        return Employee(name, department, base_salary, 160, 0, 
                       bank, address, salary_service, payment_service, postal_service)