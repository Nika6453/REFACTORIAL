"""Report generation with Template Method and Chain of Responsibility patterns."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Any, Optional
from datetime import date
import csv
import json
import logging
from io import StringIO

# ============ Data Models ============

@dataclass
class Sale:
    id: str
    amount: float
    date: date

@dataclass
class Item:
    name: str
    stock: int
    updated: date

# ============ Strategy Pattern for Output Formats ============

class OutputFormatter(ABC):
    @abstractmethod
    def format_header(self, title: str, from_date: date, to_date: date) -> str:
        pass
    
    @abstractmethod
    def format_row(self, data: dict) -> str:
        pass
    
    @abstractmethod
    def format_footer(self, summary: dict) -> str:
        pass

class TextFormatter(OutputFormatter):
    def format_header(self, title: str, from_date: date, to_date: date) -> str:
        return f"\n=== {title} ===\nPeriod: {from_date} - {to_date}\n"
    
    def format_row(self, data: dict) -> str:
        return f"{data.get('id', '')}: {data.get('value', '')}\n"
    
    def format_footer(self, summary: dict) -> str:
        return f"Total: {summary.get('total', 0)}\n"

class CSVFormatter(OutputFormatter):
    def __init__(self):
        self.first_row = True
    
    def format_header(self, title: str, from_date: date, to_date: date) -> str:
        return f"# {title}\n# Period: {from_date} - {to_date}\n"
    
    def format_row(self, data: dict) -> str:
        # Исправлено: возвращаем CSV строку с правильным форматом
        return f"{data.get('id', '')},{data.get('value', '')}\n"
    
    def format_footer(self, summary: dict) -> str:
        return f"Total,{summary.get('total', 0)}\n"

class HTMLFormatter(OutputFormatter):
    def format_header(self, title: str, from_date: date, to_date: date) -> str:
        return f"<html><body><h1>{title}</h1><p>Period: {from_date} - {to_date}</p><table border='1'>"
    
    def format_row(self, data: dict) -> str:
        return "<td>" + "".join(f"<td>{v}</td>" for v in data.values()) + "</tr>"
    
    def format_footer(self, summary: dict) -> str:
        return f"<tr><td colspan='2'><b>Total</b></td><td>{summary.get('total', 0)}</td></tr></table></body></html>"

# ============ Chain of Responsibility for Post-Processing ============

class ReportHandler(ABC):
    def __init__(self, next_handler: Optional['ReportHandler'] = None):
        self.next = next_handler
    
    def handle(self, report: str, context: dict) -> str:
        processed = self.process(report, context)
        if self.next:
            return self.next.handle(processed, context)
        return processed
    
    @abstractmethod
    def process(self, report: str, context: dict) -> str:
        pass

class LoggingHandler(ReportHandler):
    def __init__(self, logger: logging.Logger, next_handler=None):
        super().__init__(next_handler)
        self.logger = logger
    
    def process(self, report: str, context: dict) -> str:
        self.logger.info(f"Report generated: {context.get('report_type', 'Unknown')}")
        return report

class EmailHandler(ReportHandler):
    def __init__(self, email_service, recipient: str, next_handler=None):
        super().__init__(next_handler)
        self.email_service = email_service
        self.recipient = recipient
    
    def process(self, report: str, context: dict) -> str:
        self.email_service.send(self.recipient, f"{context.get('report_type')} Report", report)
        return report

class ArchiveHandler(ReportHandler):
    def __init__(self, archive_path: str, next_handler=None):
        super().__init__(next_handler)
        self.archive_path = archive_path
    
    def process(self, report: str, context: dict) -> str:
        import os
        filename = f"{self.archive_path}/{context.get('report_type')}_{context.get('timestamp')}.txt"
        os.makedirs(self.archive_path, exist_ok=True)
        with open(filename, 'w') as f:
            f.write(report)
        return report

class NullHandler(ReportHandler):
    def process(self, report: str, context: dict) -> str:
        return report

# ============ Template Method Pattern ============

class AbstractReportGenerator(ABC):
    def __init__(self, db_connection, formatter: OutputFormatter, post_processor: Optional[ReportHandler] = None):
        self.db = db_connection  # Исправлено: сохраняем db_connection как self.db
        self.formatter = formatter
        self.post_processor = post_processor or NullHandler()
    
    def generate(self, from_date: date, to_date: date) -> str:
        """Template method"""
        data = self.fetch_data(from_date, to_date)
        if not data:
            return self.get_empty_report(from_date, to_date)
        
        report = self.build_report(data, from_date, to_date)
        
        context = {
            'report_type': self.get_report_type(),
            'timestamp': str(from_date)
        }
        return self.post_processor.handle(report, context)
    
    @abstractmethod
    def fetch_data(self, from_date: date, to_date: date) -> List[Any]:
        pass
    
    @abstractmethod
    def get_report_type(self) -> str:
        pass
    
    def build_report(self, data: List[Any], from_date: date, to_date: date) -> str:
        """Hook method - can be overridden by subclasses"""
        output = self.formatter.format_header(self.get_report_type(), from_date, to_date)
        
        summary = self.process_data(data, output)
        
        output += self.formatter.format_footer(summary)
        return output
    
    def process_data(self, data: List[Any], output: str) -> dict:
        """Template method part - can be customized"""
        total = 0
        for item in data:
            row_data = self.format_row(item)
            output += self.formatter.format_row(row_data)
            total += self.extract_value(item)
        return {'total': total}
    
    @abstractmethod
    def format_row(self, item: Any) -> dict:
        pass
    
    @abstractmethod
    def extract_value(self, item: Any) -> float:
        pass
    
    def get_empty_report(self, from_date: date, to_date: date) -> str:
        header = self.formatter.format_header(self.get_report_type(), from_date, to_date)
        return header + "No data\n"

# ============ Concrete Implementations ============

class SalesReportGenerator(AbstractReportGenerator):
    def fetch_data(self, from_date: date, to_date: date) -> List[Sale]:
        return self.db.query("SELECT * FROM sales WHERE date BETWEEN ? AND ?", from_date, to_date)
    
    def get_report_type(self) -> str:
        return "SALES REPORT"
    
    def format_row(self, sale: Sale) -> dict:
        return {'id': sale.id, 'value': f"{sale.amount}"}
    
    def extract_value(self, sale: Sale) -> float:
        return sale.amount

class InventoryReportGenerator(AbstractReportGenerator):
    def fetch_data(self, from_date: date, to_date: date) -> List[Item]:
        return self.db.query("SELECT * FROM inventory WHERE updated BETWEEN ? AND ?", from_date, to_date)
    
    def get_report_type(self) -> str:
        return "INVENTORY REPORT"
    
    def format_row(self, item: Item) -> dict:
        # Исправлено: возвращаем словарь с id и value для единообразия
        return {'id': item.name, 'value': f"{item.stock} units"}
    
    def extract_value(self, item: Item) -> float:
        return float(item.stock)

class CustomerReportGenerator(AbstractReportGenerator):
    # Исправлено: добавляем явный __init__ для совместимости
    def __init__(self, db_connection, formatter: OutputFormatter, post_processor=None):
        super().__init__(db_connection, formatter, post_processor)
    
    def fetch_data(self, from_date: date, to_date: date) -> List[Any]:
        return self.db.query("SELECT * FROM customers WHERE created BETWEEN ? AND ?", from_date, to_date)
    
    def get_report_type(self) -> str:
        return "CUSTOMER REPORT"
    
    def format_row(self, customer: Any) -> dict:
        return {'id': customer.name, 'value': customer.email}
    
    def extract_value(self, customer: Any) -> float:
        return 0  # No numeric value for customers