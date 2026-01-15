"""Простое JSON-хранилище для пользовательских данных."""
import json
import asyncio
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Any
from config import DB_PATH, TRIAL_DAYS


class UserStorage:
    """Хранилище пользовательских данных."""
    
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._lock = asyncio.Lock()
        self._ensure_db()
    
    def _ensure_db(self):
        """Создаём файл БД, если его нет."""
        if not self.db_path.exists():
            self.db_path.write_text("{}", encoding="utf-8")
    
    async def _load(self) -> Dict:
        """Загрузка данных из файла."""
        async with self._lock:
            try:
                return json.loads(self.db_path.read_text(encoding="utf-8"))
            except:
                return {}
    
    async def _save(self, data: Dict):
        """Сохранение данных в файл."""
        async with self._lock:
            self.db_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )
    
    async def get_user(self, user_id: int) -> Dict:
        """Получить данные пользователя."""
        data = await self._load()
        uid = str(user_id)
        
        if uid not in data:
            # Инициализируем нового пользователя
            data[uid] = {
                "id": user_id,
                "name": "",  # Заполнится при первом входе
                "username": "",  # Заполнится при первом входе
                "created_at": datetime.now().isoformat(),
                "trial_until": (datetime.now() + timedelta(days=TRIAL_DAYS)).isoformat(),
                "is_premium": False,
                "kbzhu": {},
                "target": {},
                "debq": {},
                "plans_history": [],
                "offered_combinations": [],  # Хэши показанных комбинаций
                "favorite_plans": [],  # Любимые рационы
            }
            await self._save(data)
        
        return data[uid]
    
    async def update_user(self, user_id: int, updates: Dict):
        """Обновить данные пользователя."""
        data = await self._load()
        uid = str(user_id)
        
        if uid not in data:
            await self.get_user(user_id)  # создаём
            data = await self._load()
        
        data[uid].update(updates)
        await self._save(data)
    
    async def set_kbzhu(self, user_id: int, kbzhu_data: Dict):
        """Сохранить результаты расчёта КБЖУ."""
        user = await self.get_user(user_id)
        user["kbzhu"] = kbzhu_data
        await self.update_user(user_id, {"kbzhu": kbzhu_data})
    
    async def set_target(self, user_id: int, target_data: Dict):
        """Установить целевую калорийность."""
        await self.update_user(user_id, {"target": target_data})
    
    async def save_debq_progress(self, user_id: int, debq_data: Dict):
        """Сохранить прогресс/результат DEBQ."""
        await self.update_user(user_id, {"debq": debq_data})
    
    async def add_plan_to_history(self, user_id: int, plan_info: Dict):
        """Добавить план в историю."""
        user = await self.get_user(user_id)
        history = user.get("plans_history", [])
        history.append({
            **plan_info,
            "created_at": datetime.now().isoformat()
        })
        await self.update_user(user_id, {"plans_history": history})
    
    async def get_plans_history(self, user_id: int) -> List[Dict]:
        """Получить историю планов."""
        user = await self.get_user(user_id)
        return user.get("plans_history", [])
    
    async def is_subscribed(self, user_id: int) -> bool:
        """Проверить, есть ли активная подписка."""
        user = await self.get_user(user_id)
        
        # Проверяем премиум
        if user.get("is_premium"):
            return True
        
        # Проверяем триал
        trial_until = user.get("trial_until")
        if trial_until:
            try:
                trial_date = datetime.fromisoformat(trial_until)
                return datetime.now() < trial_date
            except:
                pass
        
        return False
    
    async def activate_premium(self, user_id: int):
        """Активировать премиум-подписку."""
        await self.update_user(user_id, {"is_premium": True})
    
    async def get_offered_combinations(self, user_id: int) -> List[str]:
        """Получить список хэшей предложенных комбинаций."""
        user = await self.get_user(user_id)
        return user.get("offered_combinations", [])
    
    async def add_offered_combination(self, user_id: int, combination_hash: str):
        """Добавить хэш комбинации в историю предложенных."""
        user = await self.get_user(user_id)
        offered = user.get("offered_combinations", [])
        if combination_hash not in offered:
            offered.append(combination_hash)
            await self.update_user(user_id, {"offered_combinations": offered})
    
    async def clear_offered_combinations(self, user_id: int):
        """Очистить историю предложенных комбинаций (когда все исчерпаны)."""
        await self.update_user(user_id, {"offered_combinations": []})
    
    async def remove_last_offered_combination(self, user_id: int):
        """Удалить последний добавленный хэш (пользователь отклонил план и запросил новый)."""
        user = await self.get_user(user_id)
        offered = user.get("offered_combinations", [])
        if offered:
            offered.pop()  # Удаляем последний
            await self.update_user(user_id, {"offered_combinations": offered})
    
    async def remove_last_plan_from_history(self, user_id: int):
        """Удалить последний план из истории (пользователь отклонил)."""
        user = await self.get_user(user_id)
        history = user.get("plans_history", [])
        if history:
            history.pop()  # Удаляем последний
            await self.update_user(user_id, {"plans_history": history})
    
    async def add_favorite_plan(self, user_id: int, plan_data: Dict):
        """Добавить рацион в любимые."""
        user = await self.get_user(user_id)
        favorites = user.get("favorite_plans", [])
        
        # Добавляем ID и дату
        favorite = {
            **plan_data,
            "saved_at": datetime.now().isoformat(),
            "id": len(favorites)  # Простой ID
        }
        
        favorites.append(favorite)
        await self.update_user(user_id, {"favorite_plans": favorites})
    
    async def get_favorite_plans(self, user_id: int) -> List[Dict]:
        """Получить список любимых рационов."""
        user = await self.get_user(user_id)
        return user.get("favorite_plans", [])
    
    async def remove_favorite_plan(self, user_id: int, plan_id: int):
        """Удалить рацион из любимых."""
        user = await self.get_user(user_id)
        favorites = user.get("favorite_plans", [])
        
        # Удаляем по ID
        favorites = [f for f in favorites if f.get("id") != plan_id]
        
        # Переиндексируем ID
        for i, fav in enumerate(favorites):
            fav["id"] = i
        
        await self.update_user(user_id, {"favorite_plans": favorites})


# Глобальный экземпляр
storage = UserStorage()

