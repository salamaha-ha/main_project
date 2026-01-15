"""Парсинг и выдача планов питания из plan.md."""
import re
import random
import hashlib
from typing import List, Tuple, Optional, Dict
from config import PLAN_MD_PATH


class MealPlanService:
    """Сервис для работы с планами питания."""
    
    def __init__(self):
        self.plan_md = self._read_plan()
    
    def _read_plan(self) -> str:
        """Чтение plan.md."""
        try:
            with open(PLAN_MD_PATH, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return ""
    
    def _split_days(self) -> List[Tuple[int, str]]:
        """Разбить plan.md на дни."""
        pattern = re.compile(r"^\s{0,3}#{2}\s*день\s+(\d+)\b.*$", re.I | re.M)
        matches = list(pattern.finditer(self.plan_md))
        
        days = []
        for i, match in enumerate(matches):
            day_num = int(match.group(1))
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(self.plan_md)
            day_text = self.plan_md[start:end].strip()
            days.append((day_num, day_text))
        
        return sorted(days, key=lambda x: x[0])
    
    def _split_meals(self, day_text: str) -> List[Dict[str, str]]:
        """Разбить день на приёмы пищи (завтрак, обед, ужин)."""
        # Ищем заголовки типа "### Завтрак: Название блюда"
        meal_pattern = re.compile(r"^###\s+([^:]+):\s*(.+)$", re.M)
        matches = list(meal_pattern.finditer(day_text))
        
        meals = []
        for i, match in enumerate(matches):
            meal_type = match.group(1).strip()  # Завтрак, Обед, Ужин
            meal_name = match.group(2).strip()  # Название блюда
            
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(day_text)
            meal_text = day_text[start:end].strip()
            
            meals.append({
                "type": meal_type,
                "name": meal_name,
                "text": meal_text
            })
        
        return meals
    
    def _pick_kcal_column(self, target_kcal: int) -> int:
        """Выбрать колонку из таблицы по целевой калорийности."""
        if target_kcal <= 1400:
            return 1  # 1200-1400
        elif target_kcal <= 1700:
            return 2  # 1500-1700
        else:
            return 3  # 1800-2000
    
    def _extract_ingredients_from_table(self, meal_text: str, column_idx: int) -> List[str]:
        """Извлечь ингредиенты из таблицы Markdown для нужной колонки."""
        lines = meal_text.splitlines()
        ingredients = []
        
        in_ingredients_section = False
        for line in lines:
            # Начало секции **Ингредиенты**
            if re.match(r"^\*\*Ингредиенты\*\*", line, re.I):
                in_ingredients_section = True
                continue
            
            # Конец секции - встретили **Шаги** или пустую строку после таблицы
            if in_ingredients_section and (re.match(r"^\*\*Шаги\*\*", line, re.I) or line.strip() == "---"):
                break
            
            # Парсим строки таблицы
            if in_ingredients_section and "|" in line:
                parts = [p.strip() for p in line.split("|")]
                
                # Пропускаем заголовок и разделитель
                if len(parts) < 4 or parts[1] == "---" or parts[1].startswith("Ингредиент"):
                    continue
                
                # Извлекаем: название ингредиента + значение из нужной колонки
                if len(parts) >= column_idx + 2:
                    ingredient_name = parts[1].strip()
                    ingredient_value = parts[column_idx + 1].strip()
                    
                    if ingredient_name and ingredient_value:
                        ingredients.append(f"• {ingredient_name}: {ingredient_value}")
        
        return ingredients
    
    def _extract_steps(self, meal_text: str) -> List[str]:
        """Извлечь шаги приготовления из раздела **Шаги**."""
        lines = meal_text.splitlines()
        steps = []
        
        in_steps_section = False
        for line in lines:
            # Начало секции **Шаги**
            if re.match(r"^\*\*Шаги\*\*", line, re.I):
                in_steps_section = True
                continue
            
            # Конец секции - встретили разделитель или новый заголовок
            if in_steps_section and (line.strip() == "---" or line.startswith("##")):
                break
            
            # Собираем шаги (нумерованный список)
            if in_steps_section and line.strip():
                # Убираем лишние пробелы
                steps.append(line.strip())
        
        return steps
    
    def _extract_kcal_from_table(self, meal_text: str, column_idx: int) -> str:
        """Извлечь калорийность из таблицы БЖУ."""
        lines = meal_text.splitlines()
        
        in_kcal_section = False
        for line in lines:
            if re.match(r"^\*\*Калорийность и БЖУ\*\*", line, re.I):
                in_kcal_section = True
                continue
            
            if in_kcal_section and "|" in line:
                parts = [p.strip() for p in line.split("|")]
                
                # Пропускаем заголовок и разделитель
                if len(parts) < 4 or parts[1] == "---" or parts[1].startswith("Диапазон"):
                    continue
                
                # Проверяем строку по индексу (1200-1400, 1500-1700, 1800-2000)
                if len(parts) >= 3:
                    # Индекс строки в таблице соответствует column_idx
                    # Строки идут последовательно: 1, 2, 3
                    # Нам нужна строка с индексом column_idx
                    table_row = parts[1]  # Диапазон
                    if ("1200" in table_row and column_idx == 1) or \
                       ("1500" in table_row and column_idx == 2) or \
                       ("1800" in table_row and column_idx == 3):
                        kcal = parts[3].strip()  # Колонка Ккал
                        return kcal
        
        return ""
    
    def get_day_plan(self, day_num: int, target_kcal: int, display_day_num: int = None) -> str:
        """
        Получить план на день с рецептами под целевую калорийность.
        
        Args:
            day_num: Номер дня в plan.md (источник)
            target_kcal: Целевая калорийность
            display_day_num: Номер дня для отображения пользователю (если None, используется day_num)
        
        Returns:
            Текст плана питания с рецептами
        """
        if display_day_num is None:
            display_day_num = day_num
            
        days = self._split_days()
        
        if not days:
            return "В plan.md не найдены секции «День N»."
        
        # Ищем нужный день
        day_text = None
        for num, text in days:
            if num == day_num:
                day_text = text
                break
        
        if not day_text:
            return f"День {display_day_num} не найден в plan.md."
        
        # Разбиваем на приёмы пищи
        meals = self._split_meals(day_text)
        
        if not meals:
            return f"День {display_day_num}: не найдены рецепты."
        
        # Выбираем колонку калорийности
        column_idx = self._pick_kcal_column(target_kcal)
        
        # Формируем текст плана с номером для отображения
        result = [f"📅 **День {display_day_num}** (~{target_kcal} ккал)\n"]
        
        for meal in meals:
            meal_type = meal["type"]
            meal_name = meal["name"]
            meal_text = meal["text"]
            
            # Извлекаем ккал для этого блюда
            kcal = self._extract_kcal_from_table(meal_text, column_idx)
            
            # Заголовок блюда
            result.append(f"\n**{meal_type}: {meal_name}**")
            if kcal:
                result.append(f"Ккал: {kcal}")
            
            # Ингредиенты
            ingredients = self._extract_ingredients_from_table(meal_text, column_idx)
            if ingredients:
                result.append("\n*Ингредиенты:*")
                result.extend(ingredients)
            
            # Шаги приготовления
            steps = self._extract_steps(meal_text)
            if steps:
                result.append("\n*Приготовление:*")
                result.extend(steps)
            
            result.append("\n---")
        
        return "\n".join(result)
    
    def _get_mixed_day_plan(self, day_index: int, meal_sources: List[int], target_kcal: int) -> str:
        """
        Создать план дня из приёмов пищи разных дней.
        
        Args:
            day_index: Индекс дня в итоговом плане (для отображения)
            meal_sources: Список из 3 номеров дней [завтрак_день, обед_день, ужин_день]
            target_kcal: Целевая калорийность
        
        Returns:
            Текст плана дня
        """
        days = self._split_days()
        days_dict = {num: text for num, text in days}
        
        column_idx = self._pick_kcal_column(target_kcal)
        result = [f"📅 **День {day_index}** (~{target_kcal} ккал)\n"]
        
        meal_types = ["Завтрак", "Обед", "Ужин"]
        
        for i, source_day in enumerate(meal_sources):
            if source_day not in days_dict:
                continue
            
            day_text = days_dict[source_day]
            meals = self._split_meals(day_text)
            
            # Ищем нужный приём пищи (по индексу или типу)
            target_meal = None
            for meal in meals:
                if meal_types[i] in meal["type"]:
                    target_meal = meal
                    break
            
            if not target_meal:
                # Fallback: берём первый/второй/третий приём пищи
                if i < len(meals):
                    target_meal = meals[i]
            
            if target_meal:
                meal_name = target_meal["name"]
                meal_text = target_meal["text"]
                
                kcal = self._extract_kcal_from_table(meal_text, column_idx)
                
                result.append(f"\n**{meal_types[i]}: {meal_name}**")
                if kcal:
                    result.append(f"Ккал: {kcal}")
                
                ingredients = self._extract_ingredients_from_table(meal_text, column_idx)
                if ingredients:
                    result.append("\n*Ингредиенты:*")
                    result.extend(ingredients)
                
                steps = self._extract_steps(meal_text)
                if steps:
                    result.append("\n*Приготовление:*")
                    result.extend(steps)
                
                result.append("\n---")
        
        return "\n".join(result)
    
    def get_multi_day_plan(self, num_days: int, target_kcal: int, offered_combinations: List[str] = None) -> Tuple[List[str], str]:
        """
        Получить план на несколько дней с уникальной комбинацией.
        
        Логика:
        1. Сначала предлагаем уникальные комбинации целых дней
        2. Когда все дни исчерпаны - переходим к миксованию приёмов пищи
        
        Args:
            num_days: Количество дней (1, 3 или 7)
            target_kcal: Целевая калорийность
            offered_combinations: Список хэшей уже предложенных комбинаций
        
        Returns:
            (список текстов планов, хэш комбинации)
        """
        if offered_combinations is None:
            offered_combinations = []
        
        # Получаем все доступные дни
        days = self._split_days()
        available_days = [num for num, _ in days]
        
        if not available_days:
            return [f"День {i}: нет данных" for i in range(1, num_days + 1)], "empty"
        
        max_attempts = 1000
        attempt = 0
        
        # ЭТАП 1: Пробуем найти уникальную комбинацию целых дней
        while attempt < max_attempts:
            if len(available_days) >= num_days:
                selected_days = random.sample(available_days, num_days)
            else:
                selected_days = random.choices(available_days, k=num_days)
            
            combination_str = "days:" + ",".join(map(str, sorted(selected_days)))
            combination_hash = hashlib.md5(f"{combination_str}_{target_kcal}".encode()).hexdigest()[:12]
            
            if combination_hash not in offered_combinations:
                # Генерируем планы с перенумерацией для пользователя (1, 2, 3...)
                plans = [self.get_day_plan(day, target_kcal, display_day_num=idx) for idx, day in enumerate(selected_days, 1)]
                return plans, combination_hash
            
            attempt += 1
        
        # ЭТАП 2: Все комбинации дней исчерпаны → миксуем приёмы пищи
        attempt = 0
        while attempt < max_attempts:
            # Для каждого дня плана выбираем случайные источники завтрака/обеда/ужина
            meal_sources_per_day = []
            for _ in range(num_days):
                # Выбираем 3 случайных дня для завтрака, обеда, ужина
                breakfast_day = random.choice(available_days)
                lunch_day = random.choice(available_days)
                dinner_day = random.choice(available_days)
                meal_sources_per_day.append([breakfast_day, lunch_day, dinner_day])
            
            # Создаем хэш миксованной комбинации
            mix_str = "mix:" + ";".join([",".join(map(str, sources)) for sources in meal_sources_per_day])
            combination_hash = hashlib.md5(f"{mix_str}_{target_kcal}".encode()).hexdigest()[:12]
            
            if combination_hash not in offered_combinations:
                # Генерируем миксованные планы
                plans = []
                for day_idx, meal_sources in enumerate(meal_sources_per_day, 1):
                    plan = self._get_mixed_day_plan(day_idx, meal_sources, target_kcal)
                    plans.append(plan)
                return plans, combination_hash
            
            attempt += 1
        
        # Fallback: возвращаем случайную комбинацию
        selected_days = random.sample(available_days, min(num_days, len(available_days)))
        combination_str = "fallback:" + ",".join(map(str, sorted(selected_days)))
        combination_hash = hashlib.md5(f"{combination_str}_{target_kcal}".encode()).hexdigest()[:12]
        plans = [self.get_day_plan(day, target_kcal, display_day_num=idx) for idx, day in enumerate(selected_days, 1)]
        return plans, combination_hash


# Глобальный экземпляр
meal_plans = MealPlanService()
