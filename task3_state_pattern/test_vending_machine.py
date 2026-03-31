import unittest
from vending_machine import *

class TestVendingMachine(unittest.TestCase):
    
    def setUp(self):
        products = {
            'A1': Product('A1', 'Coke', 1.50, 2),
            'B1': Product('B1', 'Chips', 1.00, 0)  # Out of stock initially
        }
        self.machine = VendingMachine(products)
    
    def test_idle_to_has_money(self):
        self.assertIsInstance(self.machine.get_state(), IdleState)
        self.machine.insert_coin(2.00)
        self.assertIsInstance(self.machine.get_state(), HasMoneyState)
        self.assertEqual(self.machine.balance, 2.00)
    
    def test_successful_purchase(self):
        self.machine.insert_coin(2.00)
        self.machine.select_product('A1')
        self.assertIsInstance(self.machine.get_state(), IdleState)
        self.assertEqual(self.machine.products['A1'].stock, 1)
        self.assertEqual(self.machine.balance, 0)
    
    def test_insufficient_funds(self):
        self.machine.insert_coin(1.00)
        self.machine.select_product('A1')
        self.assertIsInstance(self.machine.get_state(), HasMoneyState)
        self.assertEqual(self.machine.products['A1'].stock, 2)
    
    def test_out_of_stock(self):
        self.machine.insert_coin(1.00)
        self.machine.select_product('B1')
        self.assertIsInstance(self.machine.get_state(), OutOfStockState)
    
    def test_cancel_transaction(self):
        self.machine.insert_coin(2.00)
        self.machine.cancel()
        self.assertIsInstance(self.machine.get_state(), IdleState)
        self.assertEqual(self.machine.balance, 0)
    
    def test_refill(self):
        self.machine.insert_coin(1.00)
        self.machine.select_product('B1')  # Out of stock
        self.machine.refill('B1', 5)
        self.assertIsInstance(self.machine.get_state(), IdleState)
        self.assertEqual(self.machine.products['B1'].stock, 5)
    
    def test_maintenance_mode(self):
        self.machine.set_state(MaintenanceModeState())
        self.machine.insert_coin(1.00)
        self.assertIsInstance(self.machine.get_state(), MaintenanceModeState)
        
        self.machine.refill('A1', 10)
        self.assertIsInstance(self.machine.get_state(), IdleState)
    
    def test_full_flow(self):
        # Complete purchase flow
        self.machine.insert_coin(2.00)
        self.machine.select_product('A1')
        self.assertEqual(self.machine.products['A1'].stock, 1)
        
        # Second purchase
        self.machine.insert_coin(1.50)
        self.machine.select_product('A1')
        self.assertEqual(self.machine.products['A1'].stock, 0)
        self.assertIsInstance(self.machine.get_state(), OutOfStockState)
        
        # Refill
        self.machine.refill('A1', 5)
        self.assertIsInstance(self.machine.get_state(), IdleState)

if __name__ == '__main__':
    unittest.main()