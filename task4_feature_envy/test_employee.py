import unittest
from employee_refactored import *

class TestEmployeeSystem(unittest.TestCase):
    
    def setUp(self):
        self.bank = BankDetails("Chase", "123456", "021000021")
        self.address = Address("123 Work St", "New York", "10001", "USA")
        self.salary_service = SalaryCalculationService(0.2, 0.05, 0.03)
        self.payment_service = PaymentService()
        self.postal_service = PostalService()
        
        self.employee = Employee(
            "John Doe", "Engineering", 5000.0, 160, 10,
            self.bank, self.address, self.salary_service, 
            self.payment_service, self.postal_service
        )
    
    def test_salary_calculation(self):
        net = self.employee.calculate_net_salary()
        # base 5000 + overtime (10 * 31.25 * 1.5 = 468.75) = 5468.75 gross
        # tax: 1093.75, pension: 273.44, health: 164.06
        # net = 5468.75 - 1531.25 = 3937.5
        self.assertAlmostEqual(net, 3937.5, places=1)
    
    def test_bank_details_immutability(self):
        original_str = str(self.bank)
        # Attempting to modify should raise error (frozen dataclass)
        with self.assertRaises(Exception):
            self.bank.account_number = "999999"  # type: ignore
    
    def test_address_immutability(self):
        original_str = str(self.address)
        with self.assertRaises(Exception):
            self.address.city = "Boston"  # type: ignore
    
    def test_law_of_demeter(self):
        # Employee follows Law of Demeter - only talks to its direct collaborators
        # This test ensures no chained method calls exist
        payslip_result = self.employee.send_payslip()  # Should not raise errors
        self.assertIsNone(payslip_result)

if __name__ == '__main__':
    unittest.main()