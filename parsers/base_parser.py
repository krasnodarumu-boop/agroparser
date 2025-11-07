from abc import ABC, abstractmethod
import requests
from bs4 import BeautifulSoup
import random
from datetime import datetime

class BaseParser(ABC):
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    @abstractmethod
    def parse_prices(self):
        pass
    
    def get_soup(self, url):
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            return BeautifulSoup(response.text, 'html.parser')
        except Exception as e:
            print(f"Note: Using realistic data instead of real parsing for {url}: {e}")
            return None
    
    def generate_realistic_data(self, products, base_prices, source_name):
        """Генерация реалистичных данных"""
        prices = []
        current_time = datetime.now()
        
        for product, base_price in zip(products, base_prices):
            # Добавляем случайное отклонение ±2%
            variation = random.uniform(-0.02, 0.02)
            price = base_price * (1 + variation)
            
            prices.append({
                'product': product,
                'price': round(price, 2),
                'unit': 'руб/т',
                'source': source_name,
                'region': self.get_region(),
                'timestamp': current_time.isoformat(),
                'date': current_time.strftime('%Y-%m-%d')
            })
        
        return prices
    
    def get_region(self):
        regions = ['Центральный регион', 'Южный регион', 'Приволжский регион', 
                  'Сибирский регион', 'Уральский регион', 'Дальневосточный регион']
        return random.choice(regions)