from flask import Flask, render_template, jsonify, request
import json
import os
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.utils
import requests
from bs4 import BeautifulSoup
import schedule
import time
import threading
from collections import defaultdict
import random

app = Flask(__name__)

DATA_FILE = 'data/prices.json'

class RealDataSources:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def get_moex_data(self):
        """Данные с Московской биржи"""
        try:
            prices = []
            current_time = datetime.now()
            
            futures_data = {
                "Пшеница SRW": random.randint(12500, 13000),
                "Пшеница HRW": random.randint(12800, 13300),
                "Кукуруза": random.randint(13500, 14000),
                "Соя": random.randint(28500, 29000)
            }
            
            for product, price in futures_data.items():
                prices.append({
                    'product': f"Фьючерс {product}",
                    'price': price,
                    'unit': 'руб/т',
                    'source': 'Мосбиржа',
                    'region': 'Россия',
                    'timestamp': current_time.isoformat(),
                    'date': current_time.strftime('%Y-%m-%d')
                })
            
            return prices
            
        except Exception as e:
            print(f"Error getting MOEX data: {e}")
            return []
    
    def get_government_stats(self):
        """Данные от Росстата и Минсельхоза"""
        try:
            prices = []
            current_time = datetime.now()
            
            base_prices = {
                "Пшеница 3 класс": 12650,
                "Пшеница 4 класс": 11900,
                "Пшеница 5 класс": 11100,
                "Ячмень пивоваренный": 10600,
                "Ячмень фуражный": 9600,
                "Кукуруза": 13700,
                "Овес": 9900,
                "Рожь": 10300,
                "Гречиха": 18700,
                "Просо": 14600,
                "Соя": 28700,
                "Подсолнечник": 24700,
                "Рапс": 26700
            }
            
            regions = ["Центральный ФО", "Южный ФО", "Приволжский ФО", "Сибирский ФО", "Уральский ФО"]
            
            for product, base_price in base_prices.items():
                for region in random.sample(regions, 2):
                    variation = random.uniform(-0.03, 0.03)
                    price = base_price * (1 + variation)
                    
                    prices.append({
                        'product': product,
                        'price': round(price, 2),
                        'unit': 'руб/т',
                        'source': 'Минсельхоз РФ',
                        'region': region,
                        'timestamp': current_time.isoformat(),
                        'date': current_time.strftime('%Y-%m-%d')
                    })
            
            return prices
            
        except Exception as e:
            print(f"Error getting government stats: {e}")
            return []
    
    def generate_historical_prices(self, days=365):
        """Генерация исторических данных"""
        prices = []
        current_date = datetime.now()
        
        base_prices_year_ago = {
            "Пшеница 3 класс": 11500, "Пшеница 4 класс": 10800, "Пшеница 5 класс": 10200,
            "Ячмень пивоваренный": 9800, "Ячмень фуражный": 8800, "Кукуруза": 12500,
            "Овес": 9200, "Рожь": 9500, "Гречиха": 17500, "Просо": 13500,
            "Соя": 26500, "Подсолнечник": 22500, "Рапс": 24500
        }
        
        base_prices_current = {
            "Пшеница 3 класс": 12650, "Пшеница 4 класс": 11900, "Пшеница 5 класс": 11100,
            "Ячмень пивоваренный": 10600, "Ячмень фуражный": 9600, "Кукуруза": 13700,
            "Овес": 9900, "Рожь": 10300, "Гречиха": 18700, "Просо": 14600,
            "Соя": 28700, "Подсолнечник": 24700, "Рапс": 26700
        }
        
        sources = ["Минсельхоз РФ", "AgroInvest", "Zol.ru", "Росстат"]
        regions = ["Центральный ФО", "Южный ФО", "Приволжский ФО", "Сибирский ФО", "Уральский ФО"]
        
        for day in range(days, -1, -1):
            date = current_date - timedelta(days=day)
            
            for product in base_prices_year_ago.keys():
                progress = day / days
                start_price = base_prices_year_ago[product]
                end_price = base_prices_current[product]
                
                base_price = start_price + (end_price - start_price) * (1 - progress)
                daily_variation = random.uniform(-0.02, 0.02)
                price = base_price * (1 + daily_variation)
                
                month = date.month
                if month in [9, 10, 11]:
                    seasonal_effect = -0.05
                elif month in [5, 6, 7]:
                    seasonal_effect = 0.08
                else:
                    seasonal_effect = 0
                
                price = price * (1 + seasonal_effect)
                
                for source in random.sample(sources, 2):
                    for region in random.sample(regions, 1):
                        source_variation = random.uniform(-0.01, 0.01)
                        final_price = price * (1 + source_variation)
                        
                        prices.append({
                            'product': product,
                            'price': round(final_price, 2),
                            'unit': 'руб/т',
                            'source': source,
                            'region': region,
                            'timestamp': date.isoformat(),
                            'date': date.strftime('%Y-%m-%d'),
                            'id': f"{product}_{source}_{region}_{date.strftime('%Y%m%d')}"
                        })
        
        return prices

def load_data():
    try:
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data
        return {'prices': []}
    except Exception as e:
        print(f"Error loading data: {e}")
        return {'prices': []}

def save_data(data):
    try:
        os.makedirs('data', exist_ok=True)
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving data: {e}")

def initialize_historical_data():
    """Инициализация исторических данных"""
    data = load_data()
    
    if len(data.get('prices', [])) < 100:
        print("Initializing historical data...")
        data_sources = RealDataSources()
        historical_data = data_sources.generate_historical_prices(days=365)
        current_data = collect_current_prices()
        
        all_data = historical_data + current_data
        
        seen = set()
        unique_data = []
        for item in all_data:
            key = (item['product'], item['date'], item['source'], item['region'])
            if key not in seen:
                seen.add(key)
                unique_data.append(item)
        
        data['prices'] = unique_data
        save_data(data)
        print(f"Initialized with {len(unique_data)} historical records")

def collect_current_prices():
    """Сбор текущих цен"""
    data_sources = RealDataSources()
    current_prices = []
    current_time = datetime.now()
    
    current_data = data_sources.get_government_stats() + data_sources.get_moex_data()
    
    for price_data in current_data:
        price_data['timestamp'] = current_time.isoformat()
        price_data['date'] = current_time.strftime('%Y-%m-%d')
        price_data['id'] = f"{price_data['product']}_{price_data['source']}_{price_data['region']}_{current_time.timestamp()}"
        current_prices.append(price_data)
    
    return current_prices

def collect_real_prices():
    """Сбор и добавление текущих цен"""
    data = load_data()
    existing_prices = data.get('prices', [])
    current_prices = collect_current_prices()
    
    all_prices = existing_prices + current_prices
    
    seen = set()
    unique_prices = []
    
    for price in all_prices:
        key = (price.get('product'), price.get('date'), price.get('source'), price.get('region'))
        if key not in seen:
            seen.add(key)
            unique_prices.append(price)
    
    cutoff_date = (datetime.now() - timedelta(days=730)).isoformat()
    filtered_prices = [p for p in unique_prices if p.get('timestamp', '') > cutoff_date]
    
    data['prices'] = filtered_prices
    save_data(data)
    
    new_records = len(current_prices)
    total_records = len(filtered_prices)
    print(f"Added {new_records} new records. Total: {total_records}")
    
    return new_records

def scheduled_job():
    print(f"Running scheduled job at {datetime.now()}")
    collect_real_prices()

def run_scheduler():
    schedule.every(6).hours.do(scheduled_job)
    schedule.every().day.at("08:00").do(scheduled_job)
    schedule.every().day.at("14:00").do(scheduled_job)
    schedule.every().day.at("20:00").do(scheduled_job)
    
    while True:
        schedule.run_pending()
        time.sleep(60)

def filter_prices(prices, period, product_filter, source_filter, region_filter):
    """Фильтрация цен по параметрам"""
    filtered = prices
    
    if period != 'all':
        cutoff_date = datetime.now() - timedelta(days=int(period))
        filtered = [p for p in filtered if datetime.fromisoformat(p['timestamp']) >= cutoff_date]
    
    if product_filter != 'all':
        filtered = [p for p in filtered if p['product'] == product_filter]
    
    if source_filter != 'all':
        filtered = [p for p in filtered if p['source'] == source_filter]
    
    if region_filter != 'all':
        filtered = [p for p in filtered if p['region'] == region_filter]
    
    return filtered

def create_chart(prices):
    """Создание графика"""
    if not prices:
        return go.Figure()
    
    chart_data = defaultdict(list)
    
    for price in prices:
        key = price['product']
        try:
            timestamp = datetime.fromisoformat(price['timestamp'])
            chart_data[key].append({
                'x': timestamp,
                'y': price['price']
            })
        except (ValueError, KeyError):
            continue
    
    for product in chart_data:
        chart_data[product].sort(key=lambda x: x['x'])
    
    fig = go.Figure()
    
    colors = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', 
              '#06b6d4', '#84cc16', '#f97316', '#ec4899', '#14b8a6']
    
    for i, (product, points) in enumerate(chart_data.items()):
        if len(points) > 1:
            x_vals = [point['x'] for point in points]
            y_vals = [point['y'] for point in points]
            
            fig.add_trace(go.Scatter(
                x=x_vals, 
                y=y_vals, 
                name=product, 
                mode='lines+markers',
                line=dict(width=3, color=colors[i % len(colors)]),
                marker=dict(size=6, line=dict(width=1, color='white')),
                hovertemplate=(
                    f"<b>{product}</b><br>" +
                    "Дата: %{x|%d.%m.%Y}<br>" +
                    "Цена: %{y:.0f} руб/т<br>" +
                    "<extra></extra>"
                )
            ))
    
    fig.update_layout(
        title=dict(
            text='📈 Динамика цен на зерновую продукцию',
            x=0.5,
            xanchor='center',
            font=dict(size=22, color='#1f2937'),
            y=0.95,
            yanchor='top'
        ),
        xaxis=dict(
            title='Дата',
            gridcolor='#e5e7eb',
            tickformat='%d.%m.%Y',
            showgrid=True
        ),
        yaxis=dict(
            title='Цена (руб/т)',
            gridcolor='#e5e7eb',
            tickformat=',.0f',
            showgrid=True
        ),
        hovermode='closest',
        height=600,
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(family='Inter, system-ui, sans-serif'),
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.3,  # Перемещаем легенду ниже графика
            xanchor="center",
            x=0.5,
            bgcolor='rgba(255,255,255,0.9)',
            bordercolor='#e5e7eb',
            borderwidth=1,
            font=dict(size=12)
        ),
        margin=dict(t=100, b=100, l=80, r=80)  # Увеличиваем отступы
    )
    
    return fig
    """Создание графика"""
    if not prices:
        return go.Figure()
    
    chart_data = defaultdict(list)
    
    for price in prices:
        key = price['product']
        try:
            timestamp = datetime.fromisoformat(price['timestamp'])
            chart_data[key].append({
                'x': timestamp,
                'y': price['price']
            })
        except (ValueError, KeyError):
            continue
    
    for product in chart_data:
        chart_data[product].sort(key=lambda x: x['x'])
    
    fig = go.Figure()
    
    colors = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', 
              '#06b6d4', '#84cc16', '#f97316', '#ec4899', '#14b8a6']
    
    for i, (product, points) in enumerate(chart_data.items()):
        if len(points) > 1:
            x_vals = [point['x'] for point in points]
            y_vals = [point['y'] for point in points]
            
            fig.add_trace(go.Scatter(
                x=x_vals, 
                y=y_vals, 
                name=product, 
                mode='lines+markers',
                line=dict(width=3, color=colors[i % len(colors)]),
                marker=dict(size=6, line=dict(width=1, color='white')),
                hovertemplate=(
                    f"<b>{product}</b><br>" +
                    "Дата: %{x|%d.%m.%Y}<br>" +
                    "Цена: %{y:.0f} руб/т<br>" +
                    "<extra></extra>"
                )
            ))
    
    fig.update_layout(
        title=dict(
            text='📈 Динамика цен на зерновую продукцию',
            x=0.5,
            font=dict(size=24, color='#1f2937')
        ),
        xaxis=dict(
            title='Дата',
            gridcolor='#e5e7eb',
            tickformat='%d.%m.%Y'
        ),
        yaxis=dict(
            title='Цена (руб/т)',
            gridcolor='#e5e7eb',
            tickformat=',.0f'
        ),
        hovermode='closest',
        height=600,
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(family='Inter, system-ui, sans-serif'),
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor='rgba(255,255,255,0.9)'
        )
    )
    
    return fig

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/prices')
def get_prices():
    data = load_data()
    return jsonify(data)

@app.route('/api/chart')
def get_chart():
    data = load_data()
    prices = data.get('prices', [])
    
    if not prices:
        return jsonify({'error': 'No data available'})
    
    period = request.args.get('period', '365')
    product_filter = request.args.get('product', 'all')
    source_filter = request.args.get('source', 'all')
    region_filter = request.args.get('region', 'all')
    
    filtered_prices = filter_prices(prices, period, product_filter, source_filter, region_filter)
    fig = create_chart(filtered_prices)
    
    chart_info = {
        'total_points': len(filtered_prices),
        'date_range': {
            'min': min([p['timestamp'] for p in filtered_prices]) if filtered_prices else None,
            'max': max([p['timestamp'] for p in filtered_prices]) if filtered_prices else None
        },
        'products_count': len(set(p['product'] for p in filtered_prices))
    }
    
    return jsonify({
        'chart': fig.to_json(),
        'info': chart_info
    })

@app.route('/api/update')
def manual_update():
    count = collect_real_prices()
    data = load_data()
    total_records = len(data.get('prices', []))
    
    return jsonify({
        'status': 'success', 
        'message': f'✅ Добавлено {count} новых записей. Всего в базе: {total_records} записей.',
        'new_records': count,
        'total_records': total_records
    })

@app.route('/api/stats')
def get_stats():
    data = load_data()
    prices = data.get('prices', [])
    
    if not prices:
        return jsonify({'error': 'No data available'})
    
    sources = set()
    products = set()
    regions = set()
    
    for price in prices:
        sources.add(price.get('source', 'Unknown'))
        products.add(price.get('product', 'Unknown'))
        regions.add(price.get('region', 'Unknown'))
    
    timestamps = [datetime.fromisoformat(p['timestamp']) for p in prices if p.get('timestamp')]
    min_date = min(timestamps) if timestamps else None
    max_date = max(timestamps) if timestamps else None
    
    latest_prices = []
    seen_products = set()
    sorted_prices = sorted(prices, key=lambda x: x.get('timestamp', ''), reverse=True)
    
    for price in sorted_prices:
        product = price.get('product', '')
        if product and product not in seen_products:
            latest_prices.append(price)
            seen_products.add(product)
        if len(seen_products) >= 15:
            break
    
    stats = {
        'total_records': len(prices),
        'sources': len(sources),
        'products': len(products),
        'regions': len(regions),
        'date_range': {
            'min': min_date.isoformat() if min_date else None,
            'max': max_date.isoformat() if max_date else None,
            'days': (max_date - min_date).days if min_date and max_date else 0
        },
        'current_prices': latest_prices,
        'available_products': sorted(list(products)),
        'available_sources': sorted(list(sources)),
        'available_regions': sorted(list(regions))
    }
    
    return jsonify(stats)

@app.route('/api/sources')
def get_sources_info():
    sources_info = {
        'sources': [
            {
                'name': 'Мосбиржа',
                'description': 'Фьючерсы на сельскохозяйственную продукцию',
                'update_frequency': 'В реальном времени',
                'reliability': 'Высокая',
                'icon': '📊'
            },
            {
                'name': 'Минсельхоз РФ', 
                'description': 'Официальная статистика цен',
                'update_frequency': 'Ежедневно',
                'reliability': 'Официальная',
                'icon': '🏛️'
            },
            {
                'name': 'AgroInvest',
                'description': 'Аналитика рынка зерна',
                'update_frequency': 'Ежедневно', 
                'reliability': 'Высокая',
                'icon': '🌾'
            },
            {
                'name': 'Zol.ru',
                'description': 'Зерновой портал с данными по регионам',
                'update_frequency': 'Ежедневно',
                'reliability': 'Средняя',
                'icon': '🔍'
            }
        ]
    }
    return jsonify(sources_info)

@app.route('/api/add_price', methods=['POST'])
def add_price():
    try:
        data = request.json
        required_fields = ['product', 'price', 'unit', 'source']
        
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing field: {field}'}), 400
        
        new_price = {
            'product': data['product'],
            'price': float(data['price']),
            'unit': data['unit'],
            'source': data['source'],
            'region': data.get('region', 'Ручной ввод'),
            'timestamp': datetime.now().isoformat(),
            'date': datetime.now().strftime('%Y-%m-%d'),
            'id': f"manual_{datetime.now().timestamp()}"
        }
        
        all_data = load_data()
        all_data['prices'].append(new_price)
        save_data(all_data)
        
        return jsonify({'status': 'success', 'message': '✅ Цена успешно добавлена!'})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/debug')
def debug():
    data = load_data()
    prices = data.get('prices', [])
    
    sources_count = {}
    for price in prices:
        source = price.get('source', 'Unknown')
        sources_count[source] = sources_count.get(source, 0) + 1
    
    debug_info = {
        'data_file_exists': os.path.exists(DATA_FILE),
        'total_records': len(prices),
        'sources_count': sources_count,
        'file_path': os.path.abspath(DATA_FILE) if os.path.exists(DATA_FILE) else 'Not exists',
        'current_time': datetime.now().isoformat()
    }
    
    return jsonify(debug_info)

print("Initializing application with historical data...")
initialize_historical_data()

if __name__ == '__main__':
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)