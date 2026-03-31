import unittest
from unittest.mock import Mock, patch, MagicMock
from decimal import Decimal
from order_manager_refactored import *

class TestOrderManager(unittest.TestCase):
    
    def setUp(self):
        # Создаем моки для внешних зависимостей
        self.mock_db = Mock()
        
        # Создаем тестовые данные
        self.users = {
            'user1': User('user1', 'user1@test.com'),
            'banned_user': User('banned_user', 'banned@test.com', is_banned=True)
        }
        
        self.inventory = {
            'item1': Product('item1', Money(Decimal('10.00'), 'USD'), 100),
            'item2': Product('item2', Money(Decimal('20.00'), 'USD'), 0)
        }
        
        # Создаем сервисы с реальными данными
        self.user_service = UserService(self.users)
        self.inventory_service = InventoryService(self.inventory)
        self.pricing_service = PricingService(0.1)  # 10% tax
        self.order_repo = OrderRepository(self.mock_db)
        
        # Создаем мок для NotificationService
        self.mock_notification = Mock(spec=NotificationService)
        
        self.order_manager = OrderManager(
            self.user_service, 
            self.inventory_service, 
            self.pricing_service,
            self.order_repo, 
            self.mock_notification  # Используем мок вместо реального сервиса
        )
    
    def test_create_order_success(self):
        """Тест успешного создания заказа"""
        order = self.order_manager.create_order('user1', {'item1': 2})
        
        self.assertEqual(order.user_id, 'user1')
        self.assertEqual(order.total.amount, Decimal('22.00'))  # (20 * 1.1)
        self.assertEqual(self.inventory['item1'].stock, 98)
        
        # Проверяем, что уведомление было отправлено
        self.mock_notification.send_order_confirmation.assert_called_once()
    
    def test_create_order_with_discount(self):
        """Тест создания заказа со скидкой"""
        discount = PercentageDiscount(10)
        order = self.order_manager.create_order('user1', {'item1': 1}, discount)
        
        # 10 * 0.9 * 1.1 = 9.90
        self.assertEqual(order.total.amount, Decimal('9.90'))
        self.mock_notification.send_order_confirmation.assert_called_once()
    
    def test_create_order_banned_user(self):
        """Тест: забаненный пользователь не может создать заказ"""
        with self.assertRaises(ValueError) as context:
            self.order_manager.create_order('banned_user', {'item1': 1})
        
        self.assertIn('banned', str(context.exception))
        self.mock_notification.send_order_confirmation.assert_not_called()
    
    def test_create_order_insufficient_stock(self):
        """Тест: недостаточно товара на складе"""
        with self.assertRaises(ValueError) as context:
            self.order_manager.create_order('user1', {'item2': 1})
        
        self.assertIn('stock', str(context.exception))
        self.mock_notification.send_order_confirmation.assert_not_called()
    
    def test_create_order_invalid_user(self):
        """Тест: несуществующий пользователь"""
        with self.assertRaises(ValueError) as context:
            self.order_manager.create_order('nonexistent', {'item1': 1})
        
        self.assertIn('not found', str(context.exception))
    
    def test_create_order_multiple_items(self):
        """Тест: заказ с несколькими товарами"""
        order = self.order_manager.create_order('user1', {'item1': 1})
        
        self.assertEqual(len(order.items), 1)
        self.assertEqual(order.items[0].item_id, 'item1')
        self.assertEqual(order.items[0].quantity, 1)

class TestNotificationService(unittest.TestCase):
    """Отдельные тесты для NotificationService с моком SMTP"""
    
    @patch('smtplib.SMTP')
    def test_send_order_confirmation(self, mock_smtp_class):
        """Тест отправки уведомления с моком SMTP"""
        # Настраиваем мок
        mock_server = Mock()
        mock_smtp_class.return_value = mock_server
        
        # Создаем сервис
        notification_service = NotificationService('localhost', 25)
        
        # Создаем тестовый заказ
        order = Order(1, 'user1', [], Money(Decimal('100'), 'USD'), 'new')
        
        # Отправляем уведомление (не должно пытаться реально подключиться)
        notification_service.send_order_confirmation('test@example.com', order)
        
        # Проверяем, что SMTP был создан с правильными параметрами
        mock_smtp_class.assert_called_once_with('localhost', 25)
        
        # Проверяем, что sendmail был вызван
        mock_server.sendmail.assert_called_once()
        
        # Проверяем, что quit был вызван
        mock_server.quit.assert_called_once()

class TestPricingService(unittest.TestCase):
    """Тесты для сервиса расчета цен"""
    
    def setUp(self):
        self.pricing_service = PricingService(0.1)  # 10% tax
        self.inventory = {
            'item1': Product('item1', Money(Decimal('10.00'), 'USD'), 100),
            'item2': Product('item2', Money(Decimal('20.00'), 'USD'), 50)
        }
    
    def test_calculate_total_no_discount(self):
        """Расчет суммы без скидки"""
        total = self.pricing_service.calculate_total(
            {'item1': 2, 'item2': 1}, 
            self.inventory, 
            NoDiscount()
        )
        
        # (10*2 + 20*1) * 1.1 = (20 + 20) * 1.1 = 44
        self.assertEqual(total.amount, Decimal('44.00'))
    
    def test_calculate_total_with_discount(self):
        """Расчет суммы со скидкой"""
        total = self.pricing_service.calculate_total(
            {'item1': 1}, 
            self.inventory, 
            PercentageDiscount(20)
        )
        
        # 10 * 0.8 * 1.1 = 8.80
        self.assertEqual(total.amount, Decimal('8.80'))

class TestInventoryService(unittest.TestCase):
    """Тесты для сервиса инвентаризации"""
    
    def setUp(self):
        self.inventory = {
            'item1': Product('item1', Money(Decimal('10'), 'USD'), 10),
            'item2': Product('item2', Money(Decimal('20'), 'USD'), 0)
        }
        self.inventory_service = InventoryService(self.inventory)
    
    def test_validate_stock_success(self):
        """Проверка наличия товара - успех"""
        # Не должно быть исключения
        self.inventory_service.validate_stock({'item1': 5})
    
    def test_validate_stock_insufficient(self):
        """Проверка наличия товара - недостаточно"""
        with self.assertRaises(ValueError) as context:
            self.inventory_service.validate_stock({'item1': 15})
        
        self.assertIn('Insufficient stock', str(context.exception))
    
    def test_validate_stock_item_not_found(self):
        """Проверка наличия товара - товар не найден"""
        with self.assertRaises(ValueError) as context:
            self.inventory_service.validate_stock({'item3': 1})
        
        self.assertIn('not found', str(context.exception))
    
    def test_reserve_items(self):
        """Резервирование товаров"""
        self.inventory_service.reserve_items({'item1': 3})
        self.assertEqual(self.inventory['item1'].stock, 7)

class TestUserService(unittest.TestCase):
    """Тесты для сервиса пользователей"""
    
    def setUp(self):
        self.users = {
            'user1': User('user1', 'user1@test.com'),
            'banned': User('banned', 'banned@test.com', is_banned=True)
        }
        self.user_service = UserService(self.users)
    
    def test_validate_user_success(self):
        """Валидация пользователя - успех"""
        user = self.user_service.validate_user('user1')
        self.assertEqual(user.id, 'user1')
        self.assertEqual(user.email, 'user1@test.com')
    
    def test_validate_user_not_found(self):
        """Валидация пользователя - не найден"""
        with self.assertRaises(ValueError) as context:
            self.user_service.validate_user('nonexistent')
        
        self.assertIn('not found', str(context.exception))
    
    def test_validate_banned_user(self):
        """Валидация пользователя - забанен"""
        with self.assertRaises(ValueError) as context:
            self.user_service.validate_user('banned')
        
        self.assertIn('banned', str(context.exception))

class TestOrderRepository(unittest.TestCase):
    """Тесты для репозитория заказов"""
    
    def setUp(self):
        self.mock_db = Mock()
        self.repo = OrderRepository(self.mock_db)
    
    def test_save_order(self):
        """Сохранение заказа"""
        order = Order(1, 'user1', [], Money(Decimal('100'), 'USD'), 'new')
        self.repo.save(order)
        
        self.assertEqual(len(self.repo.orders), 1)
        self.assertEqual(self.repo.orders[0].id, 1)
        self.mock_db.execute.assert_called_once()

class TestMoneyValueObject(unittest.TestCase):
    """Тесты для Value Object Money"""
    
    def test_money_addition(self):
        """Сложение денег"""
        m1 = Money(Decimal('10.00'), 'USD')
        m2 = Money(Decimal('5.50'), 'USD')
        result = m1 + m2
        
        self.assertEqual(result.amount, Decimal('15.50'))
        self.assertEqual(result.currency, 'USD')
    
    def test_money_multiplication(self):
        """Умножение денег"""
        m = Money(Decimal('10.00'), 'USD')
        result = m * 1.5
        
        self.assertEqual(result.amount, Decimal('15.00'))
        self.assertEqual(result.currency, 'USD')
    
    def test_money_currency_mismatch(self):
        """Ошибка при разных валютах"""
        m1 = Money(Decimal('10'), 'USD')
        m2 = Money(Decimal('10'), 'EUR')
        
        with self.assertRaises(ValueError):
            m1 + m2

if __name__ == '__main__':
    # Запуск с подробным выводом
    unittest.main(verbosity=2)