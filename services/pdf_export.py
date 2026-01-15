"""Экспорт планов питания в PDF."""
import os
import re
from io import BytesIO
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, 
    Table, TableStyle, KeepTogether, Image,
    PageTemplate, Frame, BaseDocTemplate, NextPageTemplate
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfgen import canvas


def generate_pdf_filename(file_type: str, days: int, calories: int) -> str:
    """
    Генерирует имя файла по формату: тип_ДД.ММ_днДн_калорииkkal.pdf
    
    Args:
        file_type: 'рацион' или 'список покупок'
        days: Количество дней
        calories: Калорийность
    
    Returns:
        Имя файла
    """
    date_str = datetime.now().strftime("%d.%m")
    return f"{file_type}_{date_str}_{days}дн_{calories}kkal.pdf"


def register_fonts():
    """Регистрация шрифтов с поддержкой кириллицы."""
    try:
        # Попытка использовать системные шрифты
        pdfmetrics.registerFont(TTFont('DejaVuSans', '/System/Library/Fonts/Supplemental/Arial.ttf'))
        pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'))
        return True
    except:
        try:
            # Альтернативный путь для Linux
            pdfmetrics.registerFont(TTFont('DejaVuSans', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
            pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
            return True
        except:
            return False


def get_template_images():
    """Получить пути к изображениям шаблона."""
    base_dir = Path(__file__).parent.parent
    data_dir = base_dir / "data"
    
    # Приоритет: sapka4/podval4 (оптимизированные), затем предыдущие версии
    for header_name in ['sapka4.jpg', 'sapka4.png', 'sapka3.jpg', 'sapka3.png', 'sapka2.jpg', 'sapka2.png', 'sapka.png', 'template_header.jpg']:
        header_path = data_dir / header_name
        if header_path.exists():
            break
    else:
        header_path = None
    
    for footer_name in ['podval4.jpg', 'podval4.png', 'podval3.jpg', 'podval3.png', 'podval2.jpg', 'podval2.png', 'podval.png', 'template_footer.jpg']:
        footer_path = data_dir / footer_name
        if footer_path.exists():
            break
    else:
        footer_path = None
    
    return (header_path, footer_path)


class NumberedCanvas(canvas.Canvas):
    """Canvas с автоматической вставкой шапки и подвала только на первой странице."""
    
    def __init__(self, *args, **kwargs):
        self.header_path = kwargs.pop('header_path', None)
        self.footer_path = kwargs.pop('footer_path', None)
        self._page_num = 0
        canvas.Canvas.__init__(self, *args, **kwargs)
        
    def showPage(self):
        """Добавляем шапку и подвал только на первую страницу."""
        if self._page_num == 0:
            self.draw_template()
        self._page_num += 1
        canvas.Canvas.showPage(self)
        
    def draw_template(self):
        """Рисуем шаблон (шапка и подвал) - только на первой странице."""
        page_width, page_height = A4
        
        # Шапка - уменьшена до 5см
        if self.header_path and self.header_path.exists():
            # Вставляем шапку во всю ширину вверху БЕЗ сжатия
            self.drawImage(
                str(self.header_path),
                0, page_height - 5*cm,  # Позиция Y (от верха) - уменьшили с 7 до 5см
                width=page_width,
                height=5*cm,  # Высота 5см вместо 7см
                preserveAspectRatio=False,
                mask='auto'  # Поддержка прозрачности
            )
        
        # Подвал
        if self.footer_path and self.footer_path.exists():
            # Вставляем подвал внизу БЕЗ сжатия
            self.drawImage(
                str(self.footer_path),
                0, 0,  # В самом низу
                width=page_width,
                height=3*cm,
                preserveAspectRatio=False,
                mask='auto'  # Поддержка прозрачности
            )


def create_pdf(user_name: str, plans: list, kbzhu_info: dict) -> BytesIO:
    """
    Создать PDF с планом питания.
    
    Args:
        user_name: Имя пользователя
        plans: Список текстов планов на дни
        kbzhu_info: Информация о КБЖУ
    
    Returns:
        BytesIO объект с PDF
    """
    buffer = BytesIO()
    
    # Получаем пути к изображениям шаблона
    header_path, footer_path = get_template_images()
    
    # Создаем документ с BaseDocTemplate для разных шаблонов страниц
    doc = BaseDocTemplate(
        buffer, 
        pagesize=A4, 
        rightMargin=2*cm, 
        leftMargin=2*cm,
        topMargin=5.5*cm,  # Отступ для шапки (уменьшили с 7.5 до 5.5)
        bottomMargin=3.5*cm  # Отступ для подвала
    )
    
    # Создаем два Frame: для первой страницы и для остальных
    frame_first = Frame(
        doc.leftMargin, 
        doc.bottomMargin,
        doc.width, 
        doc.height,
        id='first'
    )
    
    # Для последующих страниц (без шапки) создаем Frame с минимальным отступом сверху
    frame_normal = Frame(
        2*cm,  # leftMargin
        0.5*cm,  # МИНИМАЛЬНЫЙ bottom margin
        A4[0] - 4*cm,  # width = A4 ширина - левый и правый margins
        A4[1] - 1*cm,  # height = почти вся высота страницы (0.5см снизу + 0.5см сверху)
        id='normal'
    )
    
    # Устанавливаем кастомный Canvas с шаблоном
    def make_canvas(filename, **kwargs):
        return NumberedCanvas(filename, header_path=header_path, footer_path=footer_path, **kwargs)
    
    # Создаем шаблоны страниц (onPage вызывается автоматически через Canvas)
    doc.addPageTemplates([
        PageTemplate(id='First', frames=[frame_first]),
        PageTemplate(id='Later', frames=[frame_normal])
    ])
    
    story = []
    
    # Проверяем поддержку кириллицы
    has_cyrillic = register_fonts()
    
    # Стили
    styles = getSampleStyleSheet()
    
    if has_cyrillic:
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontName='DejaVuSans-Bold',
            fontSize=16,
            alignment=TA_LEFT,
            spaceAfter=12,
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontName='DejaVuSans-Bold',
            fontSize=13,
            spaceAfter=10,
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontName='DejaVuSans',
            fontSize=10,
            alignment=TA_LEFT,
            leading=14,
        )
        
        small_style = ParagraphStyle(
            'CustomSmall',
            parent=styles['Normal'],
            fontName='DejaVuSans',
            fontSize=9,
            alignment=TA_LEFT,
        )
    else:
        title_style = styles['Title']
        heading_style = styles['Heading2']
        normal_style = styles['Normal']
        small_style = styles['Normal']
    
    # Заголовок
    title = Paragraph(f"План питания для {user_name}", title_style)
    story.append(title)
    story.append(Spacer(1, 0.3*cm))
    
    # Информация о КБЖУ
    if kbzhu_info:
        kbzhu_lines = []
        kbzhu_lines.append("<b>Твои показатели:</b>")
        kbzhu_lines.append(f"BMR: {kbzhu_info.get('bmr', '—')} ккал/день")
        kbzhu_lines.append(f"Поддержание: {kbzhu_info.get('tdee', '—')} ккал")
        kbzhu_lines.append(f"Дефицит: {kbzhu_info.get('def15', '—')} ккал")
        
        if 'target' in kbzhu_info:
            target = kbzhu_info['target']
            kbzhu_lines.append("")
            kbzhu_lines.append(f"<b>Целевой план:</b> {target.get('kcal', '—')} ккал")
        
        kbzhu_text = "<br/>".join(kbzhu_lines)
        story.append(Paragraph(kbzhu_text, normal_style))
        story.append(Spacer(1, 0.6*cm))
    
    # Переключаемся на шаблон без шапки для всех последующих страниц
    story.append(NextPageTemplate('Later'))
    
    # Планы на дни
    for i, plan_text in enumerate(plans, 1):
        if i > 1:
            # Разрыв страницы (шаблон уже переключен после первого дня)
            story.append(PageBreak())
        
        # Очищаем от markdown разметки
        cleaned_text = plan_text.replace('**', '').replace('*', '').replace('#', '')
        
        # Разбиваем на строки и форматируем
        lines = cleaned_text.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                story.append(Spacer(1, 0.2*cm))
                continue
            
            if line.startswith('📅') or line.startswith('День'):
                p = Paragraph(line, heading_style)
            else:
                p = Paragraph(line, normal_style)
            
            story.append(p)
            story.append(Spacer(1, 0.15*cm))
    
    # Генерируем PDF с кастомным Canvas
    doc.build(story, canvasmaker=make_canvas)
    buffer.seek(0)
    
    return buffer




def extract_ingredients_with_amounts(plans: list) -> dict:
    """
    Извлечь ингредиенты с граммовками из всех планов и суммировать их.
    
    Args:
        plans: Список текстов планов на дни
    
    Returns:
        Словарь {продукт: общее_количество_грамм}
    """
    # Словарь для накопления количеств
    ingredients_total = defaultdict(float)
    
    # Регулярные выражения для извлечения ингредиентов
    # Ищем строки типа: "• кабачок: 180 г" или "- мука ц/з: 70 г"
    pattern = r'[•\-\*]\s*([^:]+):\s*(\d+(?:[.,]\d+)?)\s*([гмлкштзубчсткнп].*?)(?:\n|$)'
    
    for plan in plans:
        lines = plan.split('\n')
        in_ingredients = False
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Начало блока ингредиентов
            if 'ингредиент' in line_lower:
                in_ingredients = True
                continue
            
            # Конец блока ингредиентов
            if in_ingredients and ('приготовление' in line_lower or 
                                  'завтрак' in line_lower or 
                                  'обед' in line_lower or 
                                  'ужин' in line_lower or
                                  'перекус' in line_lower or
                                  'ккал' in line_lower):
                in_ingredients = False
                continue
            
            # Если мы в блоке ингредиентов
            if in_ingredients and line.strip():
                # Извлекаем ингредиент с помощью regex
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    product = match.group(1).strip()
                    amount_str = match.group(2).replace(',', '.')
                    unit = match.group(3).strip().lower()
                    
                    try:
                        amount = float(amount_str)
                        
                        # Нормализуем единицы измерения
                        if unit.startswith('г'):
                            # граммы - оставляем как есть
                            pass
                        elif unit.startswith('кг'):
                            amount *= 1000  # конвертируем в граммы
                        elif unit.startswith('мл') or unit.startswith('л'):
                            # оставляем мл/л как есть, добавим к названию
                            product = f"{product} ({unit})"
                            amount = float(amount_str)
                        elif unit.startswith('шт') or unit.startswith('ч') or unit.startswith('ст'):
                            # штуки, чайные ложки, стаканы - добавляем к названию
                            product = f"{product} ({unit})"
                            amount = float(amount_str)
                        
                        # Добавляем к общему количеству
                        ingredients_total[product] += amount
                        
                    except ValueError:
                        # Если не удалось распарсить число - пропускаем
                        continue
    
    return dict(ingredients_total)


def categorize_ingredient(product_name: str) -> str:
    """Определить категорию продукта."""
    product_lower = product_name.lower()
    
    keywords = {
        'Овощи и зелень': ['помидор', 'огурец', 'салат', 'шпинат', 'брокколи', 'капуст', 'морков', 
                          'перец', 'лук', 'чеснок', 'зелен', 'укроп', 'петрушк', 'руккол', 
                          'листь', 'свекл', 'редис', 'кабачок', 'баклажан', 'цуккини'],
        'Фрукты и ягоды': ['яблок', 'банан', 'груш', 'апельсин', 'мандарин', 'киви', 'ягод', 
                          'черник', 'клубник', 'малин', 'виноград', 'ананас', 'персик', 'абрикос'],
        'Мясо и птица': ['курица', 'куриц', 'индейк', 'говядин', 'свинин', 'мяс', 'филе', 
                        'грудка', 'бедр'],
        'Рыба и морепродукты': ['рыб', 'лосось', 'семга', 'тунец', 'треска', 'креветк', 
                               'кальмар', 'икра', 'минтай', 'горбуша'],
        'Молочные продукты': ['молоко', 'кефир', 'йогурт', 'творог', 'сыр', 'сметан', 'ряженк', 
                             'масло сливочное'],
        'Крупы и злаки': ['рис', 'гречк', 'овсянк', 'пшен', 'перловк', 'булгур', 'киноа', 
                         'макарон', 'хлеб', 'мука', 'хлопья'],
        'Масла и жиры': ['масло', 'олив', 'подсолнеч', 'сливочн'],
        'Специи и приправы': ['соль', 'перец', 'укроп сушен', 'базилик', 'орегано', 'паприк', 
                             'куркум', 'кориандр'],
        'Другое': []
    }
    
    for category, words in keywords.items():
        for word in words:
            if word in product_lower:
                return category
    
    return 'Другое'


def format_amount(amount: float, product_name: str) -> str:
    """Форматировать количество для отображения."""
    # Если в названии уже есть единица измерения (шт, ст.л и т.д.)
    if '(' in product_name:
        # Убираем дробную часть для штук
        if 'шт' in product_name:
            return f"{int(amount)}"
        return f"{amount:.1f}".rstrip('0').rstrip('.')
    
    # Для граммов
    if amount >= 1000:
        kg = amount / 1000
        return f"{kg:.1f}".rstrip('0').rstrip('.') + " кг"
    else:
        return f"{int(amount)} г"



def create_shopping_list_pdf(user_name: str, plans: list) -> BytesIO:
    """
    Создать PDF со списком покупок.
    
    Args:
        user_name: Имя пользователя
        plans: Список текстов планов на дни
    
    Returns:
        BytesIO объект с PDF
    """
    buffer = BytesIO()
    
    # Получаем пути к изображениям шаблона
    header_path, footer_path = get_template_images()
    
    # Создаем документ с BaseDocTemplate для разных шаблонов страниц
    doc = BaseDocTemplate(
        buffer, 
        pagesize=A4, 
        rightMargin=2*cm, 
        leftMargin=2*cm,
        topMargin=5.5*cm,  # Отступ для шапки
        bottomMargin=3.5*cm  # Отступ для подвала
    )
    
    # Создаем два Frame: для первой страницы и для остальных
    frame_first = Frame(
        doc.leftMargin, 
        doc.bottomMargin,
        doc.width, 
        doc.height,
        id='first'
    )
    
    # Для последующих страниц (без шапки) создаем Frame с минимальным отступом сверху
    frame_normal = Frame(
        2*cm,  # leftMargin
        0.5*cm,  # МИНИМАЛЬНЫЙ bottom margin
        A4[0] - 4*cm,  # width = A4 ширина - левый и правый margins
        A4[1] - 1*cm,  # height = почти вся высота страницы (0.5см снизу + 0.5см сверху)
        id='normal'
    )
    
    # Устанавливаем кастомный Canvas с шаблоном
    def make_canvas(filename, **kwargs):
        return NumberedCanvas(filename, header_path=header_path, footer_path=footer_path, **kwargs)
    
    # Создаем шаблоны страниц
    doc.addPageTemplates([
        PageTemplate(id='First', frames=[frame_first]),
        PageTemplate(id='Later', frames=[frame_normal])
    ])
    
    story = []
    
    # Проверяем поддержку кириллицы
    has_cyrillic = register_fonts()
    
    # Стили
    styles = getSampleStyleSheet()
    
    if has_cyrillic:
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontName='DejaVuSans-Bold',
            fontSize=18,
            alignment=TA_LEFT,
            spaceAfter=16,
        )
        
        category_style = ParagraphStyle(
            'CategoryStyle',
            parent=styles['Heading2'],
            fontName='DejaVuSans-Bold',
            fontSize=13,
            spaceAfter=8,
            textColor=colors.HexColor('#6B8E6B')  # Зеленоватый
        )
        
        item_style = ParagraphStyle(
            'ItemStyle',
            parent=styles['Normal'],
            fontName='DejaVuSans',
            fontSize=11,
            alignment=TA_LEFT,
            leftIndent=0.5*cm,
            leading=16,
        )
    else:
        title_style = styles['Title']
        category_style = styles['Heading2']
        item_style = styles['Normal']
    
    # Заголовок
    title = Paragraph(f"🛒 Список покупок для {user_name}", title_style)
    story.append(title)
    story.append(Spacer(1, 0.5*cm))
    
    # Переключаемся на шаблон для последующих страниц (если список большой)
    story.append(NextPageTemplate('Later'))
    
    # Извлекаем ингредиенты С СУММИРОВАНИЕМ ПО ВСЕМ ДНЯМ
    ingredients_total = extract_ingredients_with_amounts(plans)
    
    if not ingredients_total:
        story.append(Paragraph(
            "💭 Не удалось автоматически извлечь список покупок из плана питания.",
            item_style
        ))
    else:
        # Группируем по категориям (без дублирования)
        categorized = defaultdict(set)
        for product, amount in ingredients_total.items():
            category = categorize_ingredient(product)
            # Убираем единицы измерения из названия (шт, мл и т.д.)
            clean_product = re.sub(r'\s*\([^)]+\)$', '', product).strip()
            categorized[category].add(clean_product)
        
        # Выводим по категориям
        for category in ['Овощи и зелень', 'Фрукты и ягоды', 'Мясо и птица', 
                        'Рыба и морепродукты', 'Молочные продукты', 'Крупы и злаки',
                        'Масла и жиры', 'Специи и приправы', 'Другое']:
            if category in categorized and categorized[category]:
                # Заголовок категории
                story.append(Paragraph(f"🌿 {category}", category_style))
                
                # Список продуктов БЕЗ количества в 2 колонки
                products_sorted = sorted(categorized[category])
                
                # Разбиваем на 2 колонки
                table_data = []
                for i in range(0, len(products_sorted), 2):
                    left = Paragraph(f"• {products_sorted[i]}", item_style)
                    right = Paragraph(f"• {products_sorted[i+1]}", item_style) if i+1 < len(products_sorted) else Paragraph("", item_style)
                    table_data.append([left, right])
                
                # Создаём таблицу для 2 колонок
                product_table = Table(table_data, colWidths=[doc.width/2, doc.width/2])
                product_table.setStyle(TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 0),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ]))
                
                story.append(product_table)
                story.append(Spacer(1, 0.4*cm))
    
    # Генерируем PDF с кастомным Canvas
    doc.build(story, canvasmaker=make_canvas)
    buffer.seek(0)
    
    return buffer
