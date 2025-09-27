"""
Система кэширования для RentBook бота
"""
import time
from typing import Dict, Any, Optional
from logger import log_user_action


class SimpleCache:
    """
    Простая система кэширования в памяти
    """
    
    def __init__(self, default_ttl: int = 300):  # 5 минут по умолчанию
        """
        Инициализация кэша
        
        Args:
            default_ttl (int): Время жизни кэша по умолчанию в секундах
        """
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        Сохранить значение в кэш
        
        Args:
            key (str): Ключ кэша
            value (Any): Значение для кэширования
            ttl (int): Время жизни в секундах (если None, используется default_ttl)
        """
        if ttl is None:
            ttl = self.default_ttl
        
        self.cache[key] = {
            'value': value,
            'expires': time.time() + ttl
        }
    
    def get(self, key: str) -> Optional[Any]:
        """
        Получить значение из кэша
        
        Args:
            key (str): Ключ кэша
            
        Returns:
            Any: Значение из кэша или None если не найдено/истекло
        """
        if key not in self.cache:
            return None
        
        item = self.cache[key]
        
        # Проверяем, не истек ли кэш
        if time.time() > item['expires']:
            del self.cache[key]
            return None
        
        return item['value']
    
    def delete(self, key: str) -> bool:
        """
        Удалить значение из кэша
        
        Args:
            key (str): Ключ кэша
            
        Returns:
            bool: True если ключ был удален, False если не найден
        """
        if key in self.cache:
            del self.cache[key]
            return True
        return False
    
    def clear(self) -> None:
        """
        Очистить весь кэш
        """
        self.cache.clear()
    
    def cleanup_expired(self) -> int:
        """
        Очистить истекшие записи
        
        Returns:
            int: Количество удаленных записей
        """
        current_time = time.time()
        expired_keys = []
        
        for key, item in self.cache.items():
            if current_time > item['expires']:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.cache[key]
        
        return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Получить статистику кэша
        
        Returns:
            Dict: Статистика кэша
        """
        current_time = time.time()
        active_items = 0
        expired_items = 0
        
        for item in self.cache.values():
            if current_time > item['expires']:
                expired_items += 1
            else:
                active_items += 1
        
        return {
            'total_items': len(self.cache),
            'active_items': active_items,
            'expired_items': expired_items,
            'memory_usage': len(str(self.cache))
        }


# Глобальный экземпляр кэша
cache = SimpleCache(default_ttl=300)  # 5 минут


def cached_function(ttl: int = 300, key_prefix: str = ""):
    """
    Декоратор для кэширования результатов функций
    
    Args:
        ttl (int): Время жизни кэша в секундах
        key_prefix (str): Префикс для ключа кэша
    
    Returns:
        Decorator function
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Создаем ключ кэша на основе аргументов функции
            cache_key = f"{key_prefix}{func.__name__}_{hash(str(args) + str(sorted(kwargs.items())))}"
            
            # Пытаемся получить значение из кэша
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Выполняем функцию и кэшируем результат
            result = func(*args, **kwargs)
            cache.set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    return decorator


def get_cached_user_stats(user_id: int) -> Optional[Dict]:
    """
    Получить кэшированную статистику пользователя
    
    Args:
        user_id (int): ID пользователя
        
    Returns:
        Dict: Статистика пользователя или None
    """
    cache_key = f"user_stats_{user_id}"
    return cache.get(cache_key)


def set_cached_user_stats(user_id: int, stats: Dict, ttl: int = 600) -> None:
    """
    Сохранить статистику пользователя в кэш
    
    Args:
        user_id (int): ID пользователя
        stats (Dict): Статистика пользователя
        ttl (int): Время жизни кэша
    """
    cache_key = f"user_stats_{user_id}"
    cache.set(cache_key, stats, ttl)


def get_cached_system_stats() -> Optional[Dict]:
    """
    Получить кэшированную статистику системы
    
    Returns:
        Dict: Статистика системы или None
    """
    return cache.get("system_stats")


def set_cached_system_stats(stats: Dict, ttl: int = 300) -> None:
    """
    Сохранить статистику системы в кэш
    
    Args:
        stats (Dict): Статистика системы
        ttl (int): Время жизни кэша
    """
    cache.set("system_stats", stats, ttl)


def invalidate_user_cache(user_id: int) -> None:
    """
    Инвалидировать кэш пользователя
    
    Args:
        user_id (int): ID пользователя
    """
    cache.delete(f"user_stats_{user_id}")


def invalidate_system_cache() -> None:
    """
    Инвалидировать кэш системы
    """
    cache.delete("system_stats")
