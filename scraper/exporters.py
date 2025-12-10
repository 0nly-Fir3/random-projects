"""
Data exporters for various formats: JSON, CSV, Excel, SQLite
"""

import json
import csv
import sqlite3
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime


class BaseExporter(ABC):
    """Base class for all exporters"""
    
    @abstractmethod
    def export(self, data: List[Dict[str, Any]], filepath: str) -> str:
        """Export data to file"""
        pass
    
    def _ensure_directory(self, filepath: str) -> None:
        """Ensure the directory exists"""
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    
    def _generate_filename(self, prefix: str, extension: str) -> str:
        """Generate a timestamped filename"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{timestamp}.{extension}"


class JSONExporter(BaseExporter):
    """Export data to JSON format"""
    
    def __init__(self, indent: int = 2, ensure_ascii: bool = False):
        self.indent = indent
        self.ensure_ascii = ensure_ascii
    
    def export(self, data: List[Dict[str, Any]], filepath: str) -> str:
        """
        Export data to JSON file
        
        Args:
            data: List of dictionaries to export
            filepath: Output file path
            
        Returns:
            Path to exported file
        """
        self._ensure_directory(filepath)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=self.indent, ensure_ascii=self.ensure_ascii, default=str)
        
        return filepath
    
    def export_pretty(self, data: List[Dict[str, Any]], filepath: str) -> str:
        """Export with pretty formatting"""
        self.indent = 4
        return self.export(data, filepath)
    
    def to_string(self, data: List[Dict[str, Any]]) -> str:
        """Convert data to JSON string"""
        return json.dumps(data, indent=self.indent, ensure_ascii=self.ensure_ascii, default=str)


class CSVExporter(BaseExporter):
    """Export data to CSV format"""
    
    def __init__(self, delimiter: str = ",", quoting: int = csv.QUOTE_MINIMAL):
        self.delimiter = delimiter
        self.quoting = quoting
    
    def export(self, data: List[Dict[str, Any]], filepath: str) -> str:
        """
        Export data to CSV file
        
        Args:
            data: List of dictionaries to export
            filepath: Output file path
            
        Returns:
            Path to exported file
        """
        if not data:
            return filepath
        
        self._ensure_directory(filepath)
        
        # Get all unique keys from all dictionaries
        fieldnames = []
        for item in data:
            for key in item.keys():
                if key not in fieldnames:
                    fieldnames.append(key)
        
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, 
                fieldnames=fieldnames, 
                delimiter=self.delimiter,
                quoting=self.quoting
            )
            writer.writeheader()
            writer.writerows(data)
        
        return filepath
    
    def export_tsv(self, data: List[Dict[str, Any]], filepath: str) -> str:
        """Export as Tab-Separated Values"""
        self.delimiter = "\t"
        return self.export(data, filepath)


class ExcelExporter(BaseExporter):
    """Export data to Excel format (requires openpyxl)"""
    
    def __init__(self, sheet_name: str = "Data"):
        self.sheet_name = sheet_name
    
    def export(self, data: List[Dict[str, Any]], filepath: str) -> str:
        """
        Export data to Excel file
        
        Args:
            data: List of dictionaries to export
            filepath: Output file path
            
        Returns:
            Path to exported file
        """
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
        except ImportError:
            raise ImportError("openpyxl is required for Excel export. Install with: pip install openpyxl")
        
        if not data:
            return filepath
        
        self._ensure_directory(filepath)
        
        wb = Workbook()
        ws = wb.active
        ws.title = self.sheet_name
        
        # Get all unique keys
        fieldnames = []
        for item in data:
            for key in item.keys():
                if key not in fieldnames:
                    fieldnames.append(key)
        
        # Style for headers
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center")
        
        # Write headers
        for col, header in enumerate(fieldnames, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
        
        # Write data
        for row_idx, item in enumerate(data, 2):
            for col_idx, field in enumerate(fieldnames, 1):
                value = item.get(field, "")
                # Convert lists to comma-separated strings
                if isinstance(value, (list, tuple)):
                    value = ", ".join(str(v) for v in value)
                ws.cell(row=row_idx, column=col_idx, value=value)
        
        # Auto-adjust column widths
        for col_idx, field in enumerate(fieldnames, 1):
            max_length = len(str(field))
            for row_idx in range(2, len(data) + 2):
                cell_value = ws.cell(row=row_idx, column=col_idx).value
                if cell_value:
                    max_length = max(max_length, len(str(cell_value)))
            ws.column_dimensions[get_column_letter(col_idx)].width = min(max_length + 2, 50)
        
        # Freeze header row
        ws.freeze_panes = "A2"
        
        wb.save(filepath)
        return filepath
    
    def export_multiple_sheets(self, sheets_data: Dict[str, List[Dict[str, Any]]], filepath: str) -> str:
        """Export multiple sheets to a single Excel file"""
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
        except ImportError:
            raise ImportError("openpyxl is required for Excel export. Install with: pip install openpyxl")
        
        self._ensure_directory(filepath)
        
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet
        
        for sheet_name, data in sheets_data.items():
            ws = wb.create_sheet(title=sheet_name[:31])  # Excel limits to 31 chars
            
            if not data:
                continue
            
            fieldnames = list(data[0].keys())
            
            # Write headers
            for col, header in enumerate(fieldnames, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True)
            
            # Write data
            for row_idx, item in enumerate(data, 2):
                for col_idx, field in enumerate(fieldnames, 1):
                    ws.cell(row=row_idx, column=col_idx, value=item.get(field, ""))
        
        wb.save(filepath)
        return filepath


class SQLiteExporter(BaseExporter):
    """Export data to SQLite database"""
    
    def __init__(self, table_name: str = "scraped_data"):
        self.table_name = table_name
    
    def export(self, data: List[Dict[str, Any]], filepath: str) -> str:
        """
        Export data to SQLite database
        
        Args:
            data: List of dictionaries to export
            filepath: Output database file path
            
        Returns:
            Path to exported file
        """
        if not data:
            return filepath
        
        self._ensure_directory(filepath)
        
        conn = sqlite3.connect(filepath)
        cursor = conn.cursor()
        
        # Get all unique keys and infer types
        fieldnames = []
        for item in data:
            for key in item.keys():
                if key not in fieldnames:
                    fieldnames.append(key)
        
        # Create table
        columns = ", ".join(f'"{field}" TEXT' for field in fieldnames)
        cursor.execute(f'''
            CREATE TABLE IF NOT EXISTS "{self.table_name}" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                {columns},
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Insert data
        placeholders = ", ".join("?" for _ in fieldnames)
        column_names = ", ".join(f'"{field}"' for field in fieldnames)
        
        for item in data:
            values = [str(item.get(field, "")) for field in fieldnames]
            cursor.execute(
                f'INSERT INTO "{self.table_name}" ({column_names}) VALUES ({placeholders})',
                values
            )
        
        conn.commit()
        conn.close()
        
        return filepath
    
    def query(self, filepath: str, query: str) -> List[Dict[str, Any]]:
        """Execute a query and return results as dictionaries"""
        conn = sqlite3.connect(filepath)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results


class MarkdownExporter(BaseExporter):
    """Export data to Markdown table format"""
    
    def export(self, data: List[Dict[str, Any]], filepath: str) -> str:
        """
        Export data to Markdown file
        
        Args:
            data: List of dictionaries to export
            filepath: Output file path
            
        Returns:
            Path to exported file
        """
        if not data:
            return filepath
        
        self._ensure_directory(filepath)
        
        # Get all unique keys
        fieldnames = []
        for item in data:
            for key in item.keys():
                if key not in fieldnames:
                    fieldnames.append(key)
        
        lines = []
        
        # Header row
        lines.append("| " + " | ".join(fieldnames) + " |")
        
        # Separator row
        lines.append("| " + " | ".join("---" for _ in fieldnames) + " |")
        
        # Data rows
        for item in data:
            row = []
            for field in fieldnames:
                value = item.get(field, "")
                # Escape pipe characters
                if isinstance(value, str):
                    value = value.replace("|", "\\|")
                row.append(str(value))
            lines.append("| " + " | ".join(row) + " |")
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        
        return filepath
    
    def to_string(self, data: List[Dict[str, Any]]) -> str:
        """Convert data to Markdown table string"""
        if not data:
            return ""
        
        fieldnames = list(data[0].keys())
        lines = []
        
        lines.append("| " + " | ".join(fieldnames) + " |")
        lines.append("| " + " | ".join("---" for _ in fieldnames) + " |")
        
        for item in data:
            row = [str(item.get(f, "")).replace("|", "\\|") for f in fieldnames]
            lines.append("| " + " | ".join(row) + " |")
        
        return "\n".join(lines)
