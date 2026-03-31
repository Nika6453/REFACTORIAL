"""Vending Machine with State Pattern."""

from abc import ABC, abstractmethod
from typing import Dict, Optional
from dataclasses import dataclass

# ============ Domain Models ============

@dataclass
class Product:
    id: str
    name: str
    price: float
    stock: int

# ============ State Interface ============

class VendingMachineState(ABC):
    @abstractmethod
    def insert_coin(self, machine: 'VendingMachine', amount: float) -> None:
        pass
    
    @abstractmethod
    def select_product(self, machine: 'VendingMachine', product_id: str) -> None:
        pass
    
    @abstractmethod
    def cancel(self, machine: 'VendingMachine') -> None:
        pass
    
    @abstractmethod
    def refill(self, machine: 'VendingMachine', product_id: str, quantity: int) -> None:
        pass

# ============ Concrete States ============

class IdleState(VendingMachineState):
    def insert_coin(self, machine: 'VendingMachine', amount: float) -> None:
        machine.balance = amount
        machine.set_state(HasMoneyState())
        print(f"Accepted {amount}. Balance: {machine.balance}")
    
    def select_product(self, machine: 'VendingMachine', product_id: str) -> None:
        print("Please insert money first")
    
    def cancel(self, machine: 'VendingMachine') -> None:
        print("No transaction to cancel")
    
    def refill(self, machine: 'VendingMachine', product_id: str, quantity: int) -> None:
        if product_id in machine.products:
            machine.products[product_id].stock += quantity
            print(f"Refilled {product_id} with {quantity} units")

class HasMoneyState(VendingMachineState):
    def insert_coin(self, machine: 'VendingMachine', amount: float) -> None:
        machine.balance += amount
        print(f"Added {amount}. Balance: {machine.balance}")
    
    def select_product(self, machine: 'VendingMachine', product_id: str) -> None:
        product = machine.products.get(product_id)
        
        if not product:
            print("Invalid product")
            return
        
        if product.stock == 0:
            machine.set_state(OutOfStockState())
            print("Out of stock")
            return
        
        if machine.balance < product.price:
            print(f"Insufficient funds. Need {product.price}")
            return
        
        machine.set_state(DispensingState())
        machine.dispense_product(product)
    
    def cancel(self, machine: 'VendingMachine') -> None:
        print(f"Returning {machine.balance}. Transaction cancelled")
        machine.balance = 0
        machine.set_state(IdleState())
    
    def refill(self, machine: 'VendingMachine', product_id: str, quantity: int) -> None:
        if product_id in machine.products:
            machine.products[product_id].stock += quantity
            print(f"Refilled {product_id} with {quantity} units")

class DispensingState(VendingMachineState):
    def insert_coin(self, machine: 'VendingMachine', amount: float) -> None:
        print("Please wait, dispensing...")
    
    def select_product(self, machine: 'VendingMachine', product_id: str) -> None:
        print("Please wait, currently dispensing...")
    
    def cancel(self, machine: 'VendingMachine') -> None:
        print("Cannot cancel, already dispensing")
    
    def refill(self, machine: 'VendingMachine', product_id: str, quantity: int) -> None:
        print("Cannot refill during dispensing")

class OutOfStockState(VendingMachineState):
    def insert_coin(self, machine: 'VendingMachine', amount: float) -> None:
        print("Out of stock. Returning coin.")
    
    def select_product(self, machine: 'VendingMachine', product_id: str) -> None:
        print("Machine is out of stock. Please refill.")
    
    def cancel(self, machine: 'VendingMachine') -> None:
        print(f"Returning {machine.balance}")
        machine.balance = 0
        machine.set_state(IdleState())
    
    def refill(self, machine: 'VendingMachine', product_id: str, quantity: int) -> None:
        if product_id in machine.products:
            machine.products[product_id].stock += quantity
            print(f"Refilled {product_id} with {quantity} units")
            machine.set_state(IdleState())

# ============ New State (OCP - no existing classes modified) ============

class MaintenanceModeState(VendingMachineState):
    def insert_coin(self, machine: 'VendingMachine', amount: float) -> None:
        print("Machine is under maintenance. Please come back later.")
    
    def select_product(self, machine: 'VendingMachine', product_id: str) -> None:
        print("Machine is under maintenance. Please come back later.")
    
    def cancel(self, machine: 'VendingMachine') -> None:
        print(f"Returning {machine.balance}")
        machine.balance = 0
        machine.set_state(IdleState())
    
    def refill(self, machine: 'VendingMachine', product_id: str, quantity: int) -> None:
        if product_id in machine.products:
            machine.products[product_id].stock += quantity
            print(f"Refilled {product_id} with {quantity} units during maintenance")
            machine.set_state(IdleState())

# ============ Context ============

class VendingMachine:
    def __init__(self, products: Dict[str, Product]):
        self.products = products
        self.balance = 0.0
        self._state: VendingMachineState = IdleState()
    
    def set_state(self, state: VendingMachineState) -> None:
        self._state = state
    
    def get_state(self) -> VendingMachineState:
        return self._state
    
    def insert_coin(self, amount: float) -> None:
        self._state.insert_coin(self, amount)
    
    def select_product(self, product_id: str) -> None:
        self._state.select_product(self, product_id)
    
    def cancel(self) -> None:
        self._state.cancel(self)
    
    def refill(self, product_id: str, quantity: int) -> None:
        self._state.refill(self, product_id, quantity)
    
    def dispense_product(self, product: Product) -> None:
        print(f"Dispensing {product.name}")
        self.balance -= product.price
        product.stock -= 1
        
        if product.stock == 0:
            self.set_state(OutOfStockState())
        else:
            self.set_state(IdleState())
        
        if self.balance > 0:
            print(f"Remaining balance: {self.balance}. Returning change.")
            self.balance = 0