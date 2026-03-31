"""Refactored Order Management System following SOLID principles."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from decimal import Decimal
import smtplib
import logging

# ============ Value Objects ============

@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str
    
    def __add__(self, other: 'Money') -> 'Money':
        if self.currency != other.currency:
            raise ValueError("Currency mismatch")
        return Money(self.amount + other.amount, self.currency)
    
    def __mul__(self, multiplier: float) -> 'Money':
        return Money(self.amount * Decimal(str(multiplier)), self.currency)

@dataclass(frozen=True)
class OrderItem:
    item_id: str
    quantity: int
    price: Money

# ============ Strategy Pattern for Discounts ============

class DiscountStrategy(ABC):
    @abstractmethod
    def apply(self, total: Money) -> Money:
        pass

class NoDiscount(DiscountStrategy):
    def apply(self, total: Money) -> Money:
        return total

class PercentageDiscount(DiscountStrategy):
    def __init__(self, percentage: float):
        self.percentage = percentage
    
    def apply(self, total: Money) -> Money:
        return total * (1 - self.percentage / 100)

# ============ Domain Entities ============

@dataclass
class User:
    id: str
    email: str
    is_banned: bool = False

@dataclass
class Product:
    id: str
    price: Money
    stock: int

@dataclass
class Order:
    id: int
    user_id: str
    items: List[OrderItem]
    total: Money
    status: str

# ============ Services (Single Responsibility) ============

class UserService:
    def __init__(self, user_repository: Dict[str, User]):
        self.users = user_repository
    
    def validate_user(self, user_id: str) -> User:
        if user_id not in self.users:
            raise ValueError(f'User {user_id} not found')
        user = self.users[user_id]
        if user.is_banned:
            raise ValueError(f'User {user_id} is banned')
        return user

class InventoryService:
    def __init__(self, inventory: Dict[str, Product]):
        self.inventory = inventory
    
    def validate_stock(self, items: Dict[str, int]) -> None:
        for item_id, qty in items.items():
            if item_id not in self.inventory:
                raise ValueError(f'Item {item_id} not found')
            if self.inventory[item_id].stock < qty:
                raise ValueError(f'Insufficient stock for {item_id}')
    
    def reserve_items(self, items: Dict[str, int]) -> None:
        for item_id, qty in items.items():
            self.inventory[item_id].stock -= qty

class PricingService:
    def __init__(self, tax_rate: float):
        self.tax_rate = tax_rate
    
    def calculate_total(self, items: Dict[str, int], inventory: Dict[str, Product], 
                       discount: DiscountStrategy) -> Money:
        total = Money(Decimal('0'), next(iter(inventory.values())).price.currency)
        
        for item_id, qty in items.items():
            product = inventory[item_id]
            item_total = product.price * qty
            total = total + item_total
        
        after_discount = discount.apply(total)
        taxed_amount = after_discount.amount * (1 + Decimal(str(self.tax_rate)))
        return Money(taxed_amount, total.currency)

class OrderRepository:
    def __init__(self, db_connection):
        self.db = db_connection
        self.orders: List[Order] = []
    
    def save(self, order: Order) -> None:
        self.orders.append(order)
        self.db.execute(f'INSERT INTO orders VALUES ({order})')

class NotificationService:
    def __init__(self, smtp_host: str, smtp_port: int):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
    
    def send_order_confirmation(self, email: str, order: Order) -> None:
        server = smtplib.SMTP(self.smtp_host, self.smtp_port)
        server.sendmail('shop@store.com', email, 
                       f'Order {order.id} confirmed. Total: {order.total.amount}')
        server.quit()

# ============ Facade / Orchestrator ============

class OrderManager:
    def __init__(self, user_service: UserService, inventory_service: InventoryService,
                 pricing_service: PricingService, order_repo: OrderRepository,
                 notification_service: NotificationService):
        self.user_service = user_service
        self.inventory_service = inventory_service
        self.pricing_service = pricing_service
        self.order_repo = order_repo
        self.notification_service = notification_service
        self.next_order_id = 1
    
    def create_order(self, user_id: str, items: Dict[str, int], 
                    discount: Optional[DiscountStrategy] = None) -> Order:
        # Validate
        user = self.user_service.validate_user(user_id)
        self.inventory_service.validate_stock(items)
        
        # Calculate price
        discount = discount or NoDiscount()
        total = self.pricing_service.calculate_total(items, self.inventory_service.inventory, discount)
        
        # Update inventory
        self.inventory_service.reserve_items(items)
        
        # Create order
        order_items = [
            OrderItem(item_id, qty, self.inventory_service.inventory[item_id].price)
            for item_id, qty in items.items()
        ]
        order = Order(self.next_order_id, user_id, order_items, total, 'new')
        self.next_order_id += 1
        
        # Save and notify
        self.order_repo.save(order)
        self.notification_service.send_order_confirmation(user.email, order)
        
        return order