"""Расчёт КБЖУ по формуле Миффлина-Сан Жеора."""
from typing import Tuple


def calculate_bmr(height_cm: float, weight_kg: float, age: int, sex: str) -> float:
    """
    Базовый метаболизм (BMR) по Миффлину-Сан Жеора.
    
    Args:
        height_cm: Рост в см
        weight_kg: Вес в кг
        age: Возраст в годах
        sex: Пол ('М' или 'Ж')
    
    Returns:
        BMR в ккал/день
    """
    if sex.upper().startswith("Ж"):
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
    else:
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    return round(bmr)


def calculate_tdee(bmr: float, activity_level: int) -> int:
    """
    Суточная норма калорий (TDEE) с учётом активности.
    
    Args:
        bmr: Базовый метаболизм
        activity_level: Уровень активности (0-4)
            0 - сидячий образ жизни
            1 - лёгкая активность (1-3 раза/нед)
            2 - умеренная активность (3-5 раз/нед)
            3 - высокая активность (6-7 раз/нед)
            4 - очень высокая активность (физический труд)
    
    Returns:
        TDEE в ккал/день
    """
    factors = [1.2, 1.375, 1.55, 1.725, 1.9]
    factor = factors[max(0, min(activity_level, len(factors) - 1))]
    return round(bmr * factor)


def calculate_deficit(tdee: int, deficit_percent: float = 15.0) -> int:
    """
    Калорийность для дефицита.
    
    Args:
        tdee: Суточная норма калорий
        deficit_percent: Процент дефицита (по умолчанию 15%)
    
    Returns:
        Калорийность с дефицитом
    """
    return round(tdee * (1 - deficit_percent / 100))


def calculate_macros(kcal: int, protein_share: float = 0.30, 
                    fat_share: float = 0.30, carb_share: float = 0.40) -> Tuple[int, int, int]:
    """
    Рассчитать БЖУ по калорийности (правило Б-1.7).
    
    Args:
        kcal: Калорийность в ккал
        protein_share: Доля белков (по умолчанию 30%)
        fat_share: Доля жиров (по умолчанию 30%)
        carb_share: Доля углеводов (по умолчанию 40%)
    
    Returns:
        Кортеж (белки_г, жиры_г, углеводы_г)
    """
    protein = round((kcal * protein_share) / 4)
    fat = round((kcal * fat_share) / 9)
    carb = round((kcal * carb_share) / 4)
    return protein, fat, carb


def calculate_full_kbzhu(height_cm: float, weight_kg: float, age: int, 
                         sex: str, activity_level: int) -> dict:
    """
    Полный расчёт КБЖУ с поддержанием и дефицитом.
    
    Returns:
        Словарь с BMR, TDEE, дефицитом и макросами
    """
    bmr = calculate_bmr(height_cm, weight_kg, age, sex)
    tdee = calculate_tdee(bmr, activity_level)
    deficit = calculate_deficit(tdee, 15.0)
    
    tdee_macros = calculate_macros(tdee)
    deficit_macros = calculate_macros(deficit)
    
    return {
        "bmr": bmr,
        "tdee": tdee,
        "tdee_pfc": tdee_macros,
        "def15": deficit,
        "def15_pfc": deficit_macros,
    }

