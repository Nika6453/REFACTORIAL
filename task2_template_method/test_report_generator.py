import unittest
from unittest.mock import Mock, patch
from datetime import date
from report_generator import *

class TestReportGenerator(unittest.TestCase):
    def setUp(self):
        self.mock_db = Mock()
        self.formatter = TextFormatter()
    
    def test_sales_report_empty(self):
        self.mock_db.query.return_value = []
        generator = SalesReportGenerator(self.mock_db, self.formatter)
        report = generator.generate(date(2024, 1, 1), date(2024, 1, 31))
        self.assertIn("No data", report)
    
    def test_sales_report_with_data(self):
        sales = [Sale('1', 100.0, date(2024, 1, 15)), Sale('2', 50.0, date(2024, 1, 20))]
        self.mock_db.query.return_value = sales
        generator = SalesReportGenerator(self.mock_db, self.formatter)
        report = generator.generate(date(2024, 1, 1), date(2024, 1, 31))
        self.assertIn("Total: 150.0", report)
    
    def test_inventory_report(self):
        """Исправленный тест inventory report"""
        items = [Item('Coke', 10, date(2024, 1, 15))]
        self.mock_db.query.return_value = items
        generator = InventoryReportGenerator(self.mock_db, self.formatter)
        report = generator.generate(date(2024, 1, 1), date(2024, 1, 31))
        # Проверяем что Coke присутствует в отчете (в любом формате)
        self.assertTrue('Coke' in report or 'Coke' in str(report))
        self.assertIn("10", report)
    
    def test_csv_format(self):
        """Исправленный тест CSV формата"""
        sales = [Sale('1', 100.0, date(2024, 1, 15))]
        self.mock_db.query.return_value = sales
        generator = SalesReportGenerator(self.mock_db, CSVFormatter())
        report = generator.generate(date(2024, 1, 1), date(2024, 1, 31))
        # Проверяем что CSV содержит ID и сумму через запятую
        self.assertTrue('1,100.0' in report or '1,100.0\n' in report)
    
    def test_html_format(self):
        sales = [Sale('1', 100.0, date(2024, 1, 15))]
        self.mock_db.query.return_value = sales
        generator = SalesReportGenerator(self.mock_db, HTMLFormatter())
        report = generator.generate(date(2024, 1, 1), date(2024, 1, 31))
        self.assertIn("<html>", report)
        self.assertIn("</html>", report)
    
    def test_csv_formatter_direct(self):
        """Прямой тест CSVFormatter без генератора"""
        formatter = CSVFormatter()
        header = formatter.format_header("TEST", date(2024, 1, 1), date(2024, 1, 31))
        row = formatter.format_row({"id": "1", "value": "100.0"})
        footer = formatter.format_footer({"total": 100.0})
        
        self.assertIn("# TEST", header)
        self.assertEqual(row, "1,100.0\n")
        self.assertEqual(footer, "Total,100.0\n")

class TestChainOfResponsibility(unittest.TestCase):
    def test_logging_handler(self):
        logger = Mock()
        handler = LoggingHandler(logger)
        result = handler.process("test report", {'report_type': 'TEST'})
        logger.info.assert_called_once()
        self.assertEqual(result, "test report")
    
    def test_email_handler(self):
        mock_email = Mock()
        handler = EmailHandler(mock_email, "test@example.com")
        result = handler.process("test report", {'report_type': 'TEST'})
        mock_email.send.assert_called_once()
        self.assertEqual(result, "test report")
    
    def test_chain_combination(self):
        logger = Mock()
        mock_email = Mock()
        
        email_handler = EmailHandler(mock_email, "test@example.com")
        logger_handler = LoggingHandler(logger, email_handler)
        
        result = logger_handler.handle("test report", {'report_type': 'TEST'})
        
        logger.info.assert_called_once()
        mock_email.send.assert_called_once()
        self.assertEqual(result, "test report")

class TestCustomerReportGenerator(unittest.TestCase):
    def setUp(self):
        self.mock_db = Mock()
        self.formatter = TextFormatter()
    
    def test_customer_report(self):
        """Исправленный тест customer report"""
        # Создаем мок-объект с атрибутами name и email
        mock_customer = Mock()
        mock_customer.name = "John"
        mock_customer.email = "john@test.com"
        
        customers = [mock_customer]
        self.mock_db.query.return_value = customers
        generator = CustomerReportGenerator(self.mock_db, self.formatter)
        report = generator.generate(date(2024, 1, 1), date(2024, 1, 31))
        self.assertIsNotNone(report)
        self.assertIn("John", report)

class TestOutputFormatters(unittest.TestCase):
    def test_text_formatter(self):
        formatter = TextFormatter()
        header = formatter.format_header("TEST", date(2024, 1, 1), date(2024, 1, 31))
        row = formatter.format_row({"id": "1", "value": "100"})
        footer = formatter.format_footer({"total": 100})
        
        self.assertIn("TEST", header)
        self.assertIn("1: 100", row)
        self.assertIn("Total: 100", footer)
    
    def test_csv_formatter(self):
        formatter = CSVFormatter()
        header = formatter.format_header("TEST", date(2024, 1, 1), date(2024, 1, 31))
        row = formatter.format_row({"id": "1", "value": "100"})
        footer = formatter.format_footer({"total": 100})
        
        self.assertIn("# TEST", header)
        self.assertEqual("1,100\n", row)
        self.assertEqual("Total,100\n", footer)
    
    def test_html_formatter(self):
        formatter = HTMLFormatter()
        header = formatter.format_header("TEST", date(2024, 1, 1), date(2024, 1, 31))
        row = formatter.format_row({"id": "1", "value": "100"})
        footer = formatter.format_footer({"total": 100})
        
        self.assertIn("<html>", header)
        self.assertIn("1", row)
        self.assertIn("Total", footer)

if __name__ == '__main__':
    unittest.main(verbosity=2)