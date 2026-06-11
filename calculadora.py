import sys
import re
import os
from datetime import datetime
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QGroupBox, QMessageBox, QHBoxLayout, QScrollArea
)

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet


@dataclass
class PrintJob:
    filament_price_kg: float
    piece_weight_g: float
    supports_g: float
    purge_g: float
    print_hours: float
    electricity_kwh_price: float
    printer_watts: float
    printer_price: float
    printer_life_hours: float
    maintenance_hour: float
    labor_minutes: float
    labor_hour_price: float
    packaging_cost: float
    failure_rate: float
    desired_margin: float
    model_license_cost: float = 0.0
    patreon_monthly_cost: float = 0.0
    commercial_license_cost: float = 0.0
    expected_monthly_units: float = 0.0


def calculate(job: PrintJob) -> dict:
    total_filament_g = job.piece_weight_g + job.supports_g + job.purge_g
    material_cost = (total_filament_g / 1000) * job.filament_price_kg
    electricity_cost = job.print_hours * (job.printer_watts / 1000) * job.electricity_kwh_price
    amortization_cost = (job.printer_price / job.printer_life_hours) * job.print_hours
    maintenance_cost = job.maintenance_hour * job.print_hours
    labor_cost = (job.labor_minutes / 60) * job.labor_hour_price

    patreon_cost_per_piece = 0.0
    if job.patreon_monthly_cost > 0 and job.expected_monthly_units > 0:
        patreon_cost_per_piece = job.patreon_monthly_cost / job.expected_monthly_units

    license_total = job.model_license_cost + job.commercial_license_cost + patreon_cost_per_piece

    subtotal = (
        material_cost + electricity_cost + amortization_cost + maintenance_cost
        + labor_cost + job.packaging_cost + license_total
    )

    adjusted_cost = subtotal / (1 - job.failure_rate / 100)
    recommended_price = adjusted_cost / (1 - job.desired_margin / 100)
    net_profit = recommended_price - adjusted_cost
    real_margin = (net_profit / recommended_price) * 100 if recommended_price else 0

    return {
        "Filamento total usado": f"{total_filament_g:.2f} g",
        "Coste material": f"{material_cost:.2f} €",
        "Coste electricidad": f"{electricity_cost:.2f} €",
        "Amortización impresora": f"{amortization_cost:.2f} €",
        "Mantenimiento": f"{maintenance_cost:.2f} €",
        "Mano de obra": f"{labor_cost:.2f} €",
        "Embalaje": f"{job.packaging_cost:.2f} €",
        "Licencia modelo 3D": f"{job.model_license_cost:.2f} €",
        "Licencia comercial": f"{job.commercial_license_cost:.2f} €",
        "Patreon por pieza": f"{patreon_cost_per_piece:.2f} €",
        "Coste total licencias": f"{license_total:.2f} €",
        "Coste antes de fallos": f"{subtotal:.2f} €",
        "Coste real ajustado": f"{adjusted_cost:.2f} €",
        "Precio recomendado": f"{recommended_price:.2f} €",
        "Beneficio neto": f"{net_profit:.2f} €",
        "Margen real": f"{real_margin:.2f} %",
    }


def generate_pdf_report(job: PrintJob, results: dict) -> str:
    os.makedirs("informes_pdf", exist_ok=True)

    now = datetime.now()
    filename = f"informes_pdf/informe_impresion_3d_{now.strftime('%Y%m%d_%H%M%S')}.pdf"

    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Informe detallado de impresion 3D", styles["Title"]))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(f"Fecha del calculo: {now.strftime('%d/%m/%Y %H:%M:%S')}", styles["Normal"]))
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Resumen ejecutivo", styles["Heading2"]))

    executive_data = [
        ["Coste real ajustado", results.get("Coste real ajustado", "N/D")],
        ["Precio recomendado", results.get("Precio recomendado", "N/D")],
        ["Beneficio neto", results.get("Beneficio neto", "N/D")],
        ["Margen real", results.get("Margen real", "N/D")],
    ]

    executive_table = Table(executive_data, colWidths=[240, 220])
    executive_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#e0f2fe")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(executive_table)
    elements.append(Spacer(1, 18))

    elements.append(Paragraph("Datos introducidos", styles["Heading2"]))

    input_data = [
        ["Campo", "Valor"],
        ["Precio filamento EUR/kg", f"{job.filament_price_kg:.2f}"],
        ["Peso pieza g", f"{job.piece_weight_g:.2f}"],
        ["Soportes g", f"{job.supports_g:.2f}"],
        ["Purga / torre color g", f"{job.purge_g:.2f}"],
        ["Horas impresion", f"{job.print_hours:.2f}"],
        ["Precio electricidad EUR/kWh", f"{job.electricity_kwh_price:.2f}"],
        ["Consumo medio impresora W", f"{job.printer_watts:.2f}"],
        ["Precio impresora EUR", f"{job.printer_price:.2f}"],
        ["Vida util impresora horas", f"{job.printer_life_hours:.2f}"],
        ["Mantenimiento EUR/hora", f"{job.maintenance_hour:.2f}"],
        ["Mano de obra minutos", f"{job.labor_minutes:.2f}"],
        ["Precio mano de obra EUR/hora", f"{job.labor_hour_price:.2f}"],
        ["Embalaje EUR", f"{job.packaging_cost:.2f}"],
        ["Fallos %", f"{job.failure_rate:.2f}"],
        ["Margen deseado %", f"{job.desired_margin:.2f}"],
        ["Licencia modelo 3D EUR", f"{job.model_license_cost:.2f}"],
        ["Patreon mensual EUR", f"{job.patreon_monthly_cost:.2f}"],
        ["Licencia comercial EUR", f"{job.commercial_license_cost:.2f}"],
        ["Unidades estimadas al mes", f"{job.expected_monthly_units:.2f}"],
    ]

    table_inputs = Table(input_data, colWidths=[280, 180])
    table_inputs.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(table_inputs)
    elements.append(Spacer(1, 18))

    elements.append(Paragraph("Resultados del calculo", styles["Heading2"]))

    result_data = [["Concepto", "Resultado"]]
    for key, value in results.items():
        result_data.append([key, value])

    table_results = Table(result_data, colWidths=[280, 180])
    table_results.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0284c7")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#e0f2fe")]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(table_results)
    elements.append(Spacer(1, 18))

    elements.append(Paragraph("Observaciones", styles["Heading2"]))
    elements.append(Paragraph(
        "Este informe calcula el coste estimado de una impresion 3D teniendo en cuenta "
        "material, electricidad, amortizacion de impresora, mantenimiento, mano de obra, "
        "embalaje, tasa de fallos y posibles costes de licencia. Los datos deben revisarse "
        "con la informacion real obtenida en Bambu Studio tras laminar la pieza.",
        styles["Normal"]
    ))

    doc.build(elements)
    return filename


class CalculatorWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Calculadora profesional de impresión 3D - Bambu Lab")
        self.setMinimumSize(1100, 800)

        self.inputs = {}
        self.zoom_level = 1.0

        root_widget = QWidget()
        root_layout = QVBoxLayout(root_widget)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)

        content_widget = QWidget()
        main_layout = QVBoxLayout(content_widget)

        scroll_area.setWidget(content_widget)
        root_layout.addWidget(scroll_area)

        title = QLabel("Calculadora profesional de impresión 3D")
        title.setObjectName("title")

        subtitle = QLabel("Coste real, color, amortización, licencias opcionales y precio recomendado")
        subtitle.setObjectName("subtitle")

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        required_fields = [
            "Precio filamento €/kg",
            "Peso pieza g",
            "Soportes g",
            "Purga / torre color g",
            "Horas impresión",
            "Precio electricidad €/kWh",
            "Consumo medio impresora W",
            "Precio impresora €",
            "Vida útil impresora horas",
            "Mantenimiento €/hora",
            "Mano de obra minutos",
            "Precio mano de obra €/hora",
            "Embalaje €",
            "Fallos %",
            "Margen deseado %",
        ]

        self.add_fields_group(main_layout, "Datos obligatorios", required_fields, optional=False)

        optional_fields = [
            "Licencia modelo 3D €",
            "Patreon mensual €",
            "Licencia comercial €",
            "Unidades estimadas al mes",
        ]

        self.add_fields_group(main_layout, "Licencias y costes opcionales", optional_fields, optional=True)

        buttons_layout = QHBoxLayout()

        self.button_calculate = QPushButton("Calcular y generar PDF")
        self.button_calculate.setObjectName("primaryButton")
        self.button_calculate.clicked.connect(self.update_results)

        self.button_clear = QPushButton("Limpiar campos")
        self.button_clear.setObjectName("secondaryButton")
        self.button_clear.clicked.connect(self.clear_fields)

        buttons_layout.addWidget(self.button_calculate)
        buttons_layout.addWidget(self.button_clear)
        main_layout.addLayout(buttons_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Concepto", "Resultado"])
        self.table.setObjectName("resultsTable")
        self.table.setMinimumHeight(460)
        main_layout.addWidget(self.table)

        self.setCentralWidget(root_widget)
        self.apply_styles()

    def add_fields_group(self, layout, title, fields, optional=False):
        box = QGroupBox(title)
        box.setObjectName("card")

        grid = QGridLayout(box)
        grid.setSpacing(14)

        for row, name in enumerate(fields):
            label = QLabel(name)

            input_field = QLineEdit()
            input_field.setObjectName("inputOptional" if optional else "input")
            input_field.setPlaceholderText("Opcional: vacío = 0" if optional else "Introduce un número")
            input_field.returnPressed.connect(self.update_results)

            self.inputs[name] = input_field

            grid.addWidget(label, row, 0)
            grid.addWidget(input_field, row, 1)

        layout.addWidget(box)

    def clean_number(self, text: str, field_name: str) -> float:
        text = text.strip()

        if not text:
            raise ValueError(f"El campo '{field_name}' está vacío.")

        text = text.replace(",", ".")
        text = text.replace("€", "")
        text = text.replace("%", "")
        text = text.replace("kg", "")
        text = text.replace("g", "")
        text = text.replace("h", "")
        text = text.replace("W", "")
        text = text.replace("w", "")
        text = text.replace(" ", "")

        match = re.search(r"-?\d+(\.\d+)?", text)

        if not match:
            raise ValueError(f"El campo '{field_name}' debe contener un número válido.")

        return float(match.group())

    def get_required_value(self, field_name: str) -> float:
        text = self.inputs[field_name].text()
        if text.strip() == "":
            raise ValueError(f"Falta rellenar el campo obligatorio: {field_name}")
        return self.clean_number(text, field_name)

    def get_optional_value(self, field_name: str) -> float:
        text = self.inputs[field_name].text()
        if text.strip() == "":
            return 0.0
        return self.clean_number(text, field_name)

    def get_job(self) -> PrintJob:
        job = PrintJob(
            filament_price_kg=self.get_required_value("Precio filamento €/kg"),
            piece_weight_g=self.get_required_value("Peso pieza g"),
            supports_g=self.get_required_value("Soportes g"),
            purge_g=self.get_required_value("Purga / torre color g"),
            print_hours=self.get_required_value("Horas impresión"),
            electricity_kwh_price=self.get_required_value("Precio electricidad €/kWh"),
            printer_watts=self.get_required_value("Consumo medio impresora W"),
            printer_price=self.get_required_value("Precio impresora €"),
            printer_life_hours=self.get_required_value("Vida útil impresora horas"),
            maintenance_hour=self.get_required_value("Mantenimiento €/hora"),
            labor_minutes=self.get_required_value("Mano de obra minutos"),
            labor_hour_price=self.get_required_value("Precio mano de obra €/hora"),
            packaging_cost=self.get_required_value("Embalaje €"),
            failure_rate=self.get_required_value("Fallos %"),
            desired_margin=self.get_required_value("Margen deseado %"),
            model_license_cost=self.get_optional_value("Licencia modelo 3D €"),
            patreon_monthly_cost=self.get_optional_value("Patreon mensual €"),
            commercial_license_cost=self.get_optional_value("Licencia comercial €"),
            expected_monthly_units=self.get_optional_value("Unidades estimadas al mes"),
        )

        if job.printer_life_hours <= 0:
            raise ValueError("La vida útil de la impresora debe ser mayor que 0.")

        if job.failure_rate < 0 or job.failure_rate >= 100:
            raise ValueError("El porcentaje de fallos debe estar entre 0 y 99,99.")

        if job.desired_margin <= 0 or job.desired_margin >= 100:
            raise ValueError("El margen deseado debe estar entre 0,01 y 99,99.")

        if job.patreon_monthly_cost > 0 and job.expected_monthly_units <= 0:
            raise ValueError("Si pones Patreon mensual, debes poner unidades estimadas al mes.")

        return job

    def update_results(self):
        try:
            job = self.get_job()
            results = calculate(job)

            self.table.clearContents()
            self.table.setRowCount(len(results))

            for row, (key, value) in enumerate(results.items()):
                self.table.setItem(row, 0, QTableWidgetItem(key))
                self.table.setItem(row, 1, QTableWidgetItem(value))

            self.table.resizeColumnsToContents()
            self.table.resizeRowsToContents()

            pdf_path = generate_pdf_report(job, results)

            QMessageBox.information(
                self,
                "Cálculo finalizado",
                f"Cálculo realizado correctamente.\n\nPDF generado en:\n{pdf_path}"
            )

        except Exception as error:
            QMessageBox.critical(self, "No se pudo calcular", str(error))

    def clear_fields(self):
        for field in self.inputs.values():
            field.clear()
        self.table.clearContents()
        self.table.setRowCount(0)

    def wheelEvent(self, event):
        if event.modifiers() == Qt.ControlModifier:
            if event.angleDelta().y() > 0:
                self.zoom_level += 0.1
            else:
                self.zoom_level -= 0.1

            self.zoom_level = max(0.8, min(self.zoom_level, 2.5))
            self.apply_styles()
            event.accept()
        else:
            super().wheelEvent(event)

    def apply_styles(self):
        base_font = int(16 * self.zoom_level)
        input_font = int(20 * self.zoom_level)
        title_font = int(32 * self.zoom_level)
        subtitle_font = int(16 * self.zoom_level)
        button_font = int(17 * self.zoom_level)

        input_height = int(48 * self.zoom_level)
        input_padding = int(12 * self.zoom_level)
        border_radius = int(12 * self.zoom_level)

        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: #0f172a;
            }}

            QWidget {{
                background-color: #0f172a;
                color: #e5e7eb;
                font-family: Segoe UI, Arial;
                font-size: {base_font}px;
            }}

            QLabel#title {{
                font-size: {title_font}px;
                font-weight: bold;
                color: #38bdf8;
                padding: 12px 4px 0 4px;
            }}

            QLabel#subtitle {{
                font-size: {subtitle_font}px;
                color: #94a3b8;
                padding: 0 4px 14px 4px;
            }}

            QGroupBox#card {{
                border: 3px solid #334155;
                border-radius: 18px;
                margin-top: 18px;
                padding: 24px;
                background-color: #111827;
                font-weight: bold;
                color: #f8fafc;
            }}

            QGroupBox#card::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 12px;
                color: #38bdf8;
            }}

            QLineEdit#input {{
                background-color: #020617;
                border: 3px solid #334155;
                border-radius: {border_radius}px;
                padding: {input_padding}px;
                color: #f8fafc;
                font-size: {input_font}px;
                min-height: {input_height}px;
            }}

            QLineEdit#input:focus {{
                border: 3px solid #38bdf8;
                background-color: #0f172a;
            }}

            QLineEdit#inputOptional {{
                background-color: #111827;
                border: 3px dashed #475569;
                border-radius: {border_radius}px;
                padding: {input_padding}px;
                color: #f8fafc;
                font-size: {input_font}px;
                min-height: {input_height}px;
            }}

            QLineEdit#inputOptional:focus {{
                border: 3px solid #22c55e;
                background-color: #0f172a;
            }}

            QPushButton {{
                border-radius: 14px;
                padding: {int(15 * self.zoom_level)}px;
                font-size: {button_font}px;
                font-weight: bold;
            }}

            QPushButton#primaryButton {{
                background-color: #0284c7;
                color: white;
                border: 3px solid #38bdf8;
            }}

            QPushButton#primaryButton:hover {{
                background-color: #0369a1;
            }}

            QPushButton#secondaryButton {{
                background-color: #1e293b;
                color: #e5e7eb;
                border: 3px solid #475569;
            }}

            QPushButton#secondaryButton:hover {{
                background-color: #334155;
            }}

            QTableWidget#resultsTable {{
                background-color: #020617;
                color: #e5e7eb;
                border: 3px solid #334155;
                border-radius: 14px;
                gridline-color: #334155;
                selection-background-color: #0284c7;
                selection-color: white;
                font-size: {base_font}px;
            }}

            QHeaderView::section {{
                background-color: #1e293b;
                color: #38bdf8;
                padding: 10px;
                border: 1px solid #334155;
                font-weight: bold;
                font-size: {base_font}px;
            }}

            QScrollArea {{
                border: none;
            }}
        """)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CalculatorWindow()
    window.show()
    sys.exit(app.exec())