"""Новые функции для извлечения ингредиентов."""
import re
from collections import defaultdict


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

