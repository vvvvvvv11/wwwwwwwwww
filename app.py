from flask import Flask, jsonify, request
import random
from datetime import datetime, timedelta
import json
import os
import time

app = Flask(__name__)

# Файл для сохранения данных
DATA_FILE = 'game_data.json'

# Загрузка данных из файла
def load_data():
    try:
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"Error loading data: {e}")
    return {
        'users_data': {}, 
        'game_history': [], 
        'case_history': [],
        'chat_messages': [],
        'events': []
    }

# Сохранение данных в файл
def save_data():
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump({
                'users_data': users_data,
                'game_history': game_history,
                'case_history': case_history,
                'chat_messages': chat_messages[-100:],
                'events': events
            }, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving data: {e}")

# Инициализация данных
data = load_data()
users_data = data.get('users_data', {})
game_history = data.get('game_history', [])
case_history = data.get('case_history', [])
chat_messages = data.get('chat_messages', [])
events = data.get('events', [])

# Данные кейсов
CASES_DATA = {
    'free': {
        'name': 'Бесплатный',
        'price': 0,
        'min_win': 10,
        'max_win': 50,
        'color': '#4CAF50',
        'emoji': '🎁'
    },
    'common': {
        'name': 'Обычный', 
        'price': 100,
        'min_win': 50,
        'max_win': 500,
        'color': '#2196F3',
        'emoji': '📦'
    },
    'rare': {
        'name': 'Редкий',
        'price': 500,
        'min_win': 200,
        'max_win': 2000,
        'color': '#9C27B0',
        'emoji': '💎'
    },
    'legendary': {
        'name': 'Легендарный',
        'price': 2000,
        'min_win': 1000,
        'max_win': 10000,
        'color': '#FFD700',
        'emoji': '🔥'
    }
}

# Скины для ракеты
ROCKET_SKINS = {
    'default': {'name': 'Стандартная', 'price': 0, 'emoji': '🚀'},
    'gold': {'name': 'Золотая', 'price': 5000, 'emoji': '🟡'},
    'fire': {'name': 'Огненная', 'price': 3000, 'emoji': '🔥'},
    'ice': {'name': 'Ледяная', 'price': 3000, 'emoji': '❄️'},
    'rainbow': {'name': 'Радужная', 'price': 10000, 'emoji': '🌈'},
    'alien': {'name': 'Пришелец', 'price': 8000, 'emoji': '👽'}
}

# Бустеры
BOOSTERS = {
    'double_xp': {'name': '2x Опыт', 'price': 500, 'duration': 3600, 'effect': 'double_xp'},
    'lucky_shot': {'name': 'Удача', 'price': 1000, 'duration': 1800, 'effect': 'better_odds'},
    'money_bag': {'name': 'Мешок денег', 'price': 2000, 'duration': 7200, 'effect': 'more_cash'}
}

# Достижения
ACHIEVEMENTS = {
    'first_win': {'name': 'Первая победа', 'reward': 100},
    'rich': {'name': 'Богач', 'reward': 500, 'condition': 'balance_10000'},
    'gambler': {'name': 'Азартный', 'reward': 300, 'condition': 'games_50'},
    'lucky': {'name': 'Везунчик', 'reward': 200, 'condition': 'win_streak_5'},
    'case_master': {'name': 'Мастер кейсов', 'reward': 400, 'condition': 'cases_20'}
}

def get_user_balance(user_id):
    if user_id not in users_data:
        users_data[user_id] = {
            'balance': 1000,
            'level': 1,
            'experience': 0,
            'created_at': datetime.now().isoformat(),
            'rocket_skin': 'default',
            'owned_skins': ['default'],
            'boosters': {},
            'achievements': [],
            'daily_bonus_claimed': None,
            'stats': {
                'games_played': 0,
                'games_won': 0,
                'total_winnings': 0,
                'biggest_win': 0,
                'current_streak': 0,
                'best_streak': 0,
                'cases_opened': 0
            }
        }
        save_data()
    return users_data[user_id]['balance']

def update_user_balance(user_id, amount):
    if user_id not in users_data:
        get_user_balance(user_id)
    users_data[user_id]['balance'] += amount
    if amount > 0:
        users_data[user_id]['stats']['total_winnings'] += amount
        if amount > users_data[user_id]['stats']['biggest_win']:
            users_data[user_id]['stats']['biggest_win'] = amount
    # Сохраняем после каждого изменения баланса
    save_data()

def add_experience(user_id, exp):
    if user_id not in users_data:
        get_user_balance(user_id)
    
    booster = users_data[user_id].get('boosters', {}).get('double_xp')
    if booster and booster['expires_at'] > datetime.now().isoformat():
        exp *= 2
    
    users_data[user_id]['experience'] += exp
    
    current_level = users_data[user_id]['level']
    exp_needed = current_level * 1000
    if users_data[user_id]['experience'] >= exp_needed:
        users_data[user_id]['level'] += 1
        users_data[user_id]['experience'] = 0
        update_user_balance(user_id, current_level * 500)
        save_data()

def check_achievements(user_id):
    user = users_data[user_id]
    new_achievements = []
    
    for achievement_id, achievement in ACHIEVEMENTS.items():
        if achievement_id in user.get('achievements', []):
            continue
            
        condition_met = False
        if achievement_id == 'first_win' and user['stats']['games_won'] >= 1:
            condition_met = True
        elif achievement_id == 'rich' and user['balance'] >= 10000:
            condition_met = True
        elif achievement_id == 'gambler' and user['stats']['games_played'] >= 50:
            condition_met = True
        elif achievement_id == 'lucky' and user['stats']['current_streak'] >= 5:
            condition_met = True
        elif achievement_id == 'case_master' and user['stats']['cases_opened'] >= 20:
            condition_met = True
            
        if condition_met:
            user['achievements'].append(achievement_id)
            update_user_balance(user_id, achievement['reward'])
            new_achievements.append(achievement_id)
    
    if new_achievements:
        save_data()
    return new_achievements

def add_chat_message(user_id, message):
    chat_messages.append({
        'user_id': user_id,
        'message': message,
        'timestamp': datetime.now().isoformat(),
        'user_balance': users_data.get(user_id, {}).get('balance', 0)
    })
    save_data()

# Основные маршруты
@app.route('/')
def index():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Cosmic Crash</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Rajdhani', sans-serif;
                background: linear-gradient(135deg, #0c0c2b 0%, #1a1a4b 50%, #2d1b69 100%);
                color: #ffffff; padding: 20px; text-align: center;
                overflow-x: hidden; min-height: 100vh; position: relative;
            }
            .cosmic-bg {
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
                z-index: -1; animation: cosmicShift 20s ease-in-out infinite;
            }
            .container { max-width: 430px; margin: 0 auto; position: relative; z-index: 1; }
            .header { margin-bottom: 25px; }
            .game-title {
                font-family: 'Orbitron', monospace; font-size: 2.8em; font-weight: 900;
                background: linear-gradient(45deg, #ff6b6b, #ff8e53, #ffd166, #06d6a0, #118ab2, #073b4c);
                background-size: 300% 300%; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                background-clip: text; animation: gradientShift 3s ease infinite;
                text-shadow: 0 0 30px rgba(255, 255, 255, 0.3); margin-bottom: 10px;
            }
            .subtitle {
                font-family: 'Orbitron', monospace; font-size: 1.1em; color: #64ffda;
                letter-spacing: 3px; text-transform: uppercase; margin-bottom: 20px;
            }
            .balance-card {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1) 0%, rgba(255, 255, 255, 0.05) 100%);
                backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 20px; padding: 20px; margin: 20px 0;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3); position: relative; overflow: hidden;
            }
            .balance-amount {
                font-family: 'Orbitron', monospace; font-size: 2.2em; font-weight: 700;
                color: #64ffda; text-shadow: 0 0 20px rgba(100, 255, 218, 0.5); margin: 10px 0;
            }
            .game-stats { display: flex; justify-content: space-around; margin-top: 15px; font-size: 0.9em; }
            .stat-item { text-align: center; }
            .stat-value { font-family: 'Orbitron', monospace; font-weight: 600; color: #ffd166; font-size: 1.1em; }
            .rocket-container {
                position: relative; height: 280px; margin: 25px 0; overflow: hidden;
                background: linear-gradient(to bottom, rgba(12, 12, 43, 0.8) 0%, rgba(26, 26, 75, 0.6) 50%, rgba(45, 27, 105, 0.4) 100%);
                border-radius: 20px; border: 1px solid rgba(100, 255, 218, 0.3);
                box-shadow: inset 0 0 50px rgba(100, 255, 218, 0.1), 0 0 30px rgba(100, 255, 218, 0.2);
            }
            .rocket {
                position: absolute; bottom: 30px; left: 50%; transform: translateX(-50%);
                font-size: 4em; transition: transform 0.15s cubic-bezier(0.25, 0.46, 0.45, 0.94); z-index: 10;
                filter: drop-shadow(0 0 10px rgba(255, 215, 0, 0.6)) drop-shadow(0 0 20px rgba(255, 140, 0, 0.4)) drop-shadow(0 0 30px rgba(255, 0, 100, 0.3));
            }
            .rocket.floating { animation: cosmicFloat 4s ease-in-out infinite; }
            .flame {
                position: absolute; bottom: 5px; left: 50%; transform: translateX(-50%);
                font-size: 2.2em; opacity: 0; transition: opacity 0.3s; z-index: 5; filter: blur(1px);
            }
            .flame.active { opacity: 1; animation: cosmicFlame 0.3s ease-in-out infinite; }
            .explosion {
                position: absolute; left: 50%; transform: translateX(-50%); font-size: 6em;
                opacity: 0; z-index: 15; pointer-events: none; filter: blur(2px);
            }
            .explosion.active { animation: cosmicBoom 1.5s ease-out forwards; }
            .multiplier-display {
                position: absolute; top: 20px; left: 50%; transform: translateX(-50%);
                font-family: 'Orbitron', monospace; font-size: 2em; font-weight: 700;
                background: linear-gradient(135deg, rgba(255, 107, 107, 0.9), rgba(255, 142, 83, 0.9));
                padding: 12px 25px; border-radius: 30px; border: 2px solid rgba(255, 255, 255, 0.5);
                opacity: 0; transition: all 0.3s ease; z-index: 20;
                box-shadow: 0 0 30px rgba(255, 107, 107, 0.5); text-shadow: 0 2px 10px rgba(0, 0, 0, 0.5);
            }
            .multiplier-display.active { opacity: 1; animation: pulseGlow 1s ease-in-out infinite alternate; }
            .stars { position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; }
            .star { position: absolute; background: white; border-radius: 50%; animation: cosmicTwinkle 4s infinite; }
            .bet-controls { display: flex; justify-content: center; gap: 8px; margin: 20px 0; flex-wrap: wrap; }
            .bet-btn {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                border: 1px solid rgba(100, 255, 218, 0.3); padding: 12px 16px; border-radius: 12px;
                color: #64ffda; font-family: 'Orbitron', monospace; font-weight: 600; cursor: pointer;
                transition: all 0.3s ease; min-width: 70px; backdrop-filter: blur(10px);
            }
            .bet-btn:hover { background: rgba(100, 255, 218, 0.2); transform: translateY(-2px); box-shadow: 0 5px 15px rgba(100, 255, 218, 0.3); }
            .current-bet {
                font-family: 'Orbitron', monospace; font-size: 1.4em; font-weight: 600; margin: 15px 0;
                color: #ffd166; text-shadow: 0 0 10px rgba(255, 209, 102, 0.5);
            }
            .action-btn {
                background: linear-gradient(135deg, #ff6b6b, #ff8e53); border: none; padding: 18px 30px;
                border-radius: 15px; color: white; font-family: 'Orbitron', monospace; font-size: 1.1em;
                font-weight: 700; cursor: pointer; margin: 8px; min-width: 200px; transition: all 0.3s ease;
                text-transform: uppercase; letter-spacing: 1px; box-shadow: 0 5px 20px rgba(255, 107, 107, 0.4);
            }
            .action-btn:hover { transform: translateY(-3px); box-shadow: 0 8px 25px rgba(255, 107, 107, 0.6); }
            .cashout-btn { background: linear-gradient(135deg, #06d6a0, #118ab2); box-shadow: 0 5px 20px rgba(6, 214, 160, 0.4); }
            .cashout-btn:hover { box-shadow: 0 8px 25px rgba(6, 214, 160, 0.6); }
            .navigation { display: flex; justify-content: center; gap: 12px; margin-top: 25px; flex-wrap: wrap; }
            .nav-link {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); padding: 14px 24px; border-radius: 12px; color: #a8dadc;
                text-decoration: none; font-family: 'Rajdhani', sans-serif; font-weight: 600; font-size: 1em;
                transition: all 0.3s ease; border: 1px solid rgba(168, 218, 220, 0.3); margin: 5px;
            }
            .nav-link:hover { background: rgba(168, 218, 220, 0.2); color: #ffffff; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(168, 218, 220, 0.3); }
            
            @keyframes cosmicShift { 0%, 100% { transform: scale(1) rotate(0deg); } 50% { transform: scale(1.05) rotate(0.5deg); } }
            @keyframes gradientShift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
            @keyframes cosmicFloat {
                0%, 100% { transform: translateX(-50%) translateY(0px) rotate(0deg); }
                25% { transform: translateX(-50%) translateY(-8px) rotate(3deg); }
                50% { transform: translateX(-50%) translateY(-12px) rotate(0deg); }
                75% { transform: translateX(-50%) translateY(-8px) rotate(-3deg); }
            }
            @keyframes cosmicFlame {
                0%, 100% { transform: translateX(-50%) scale(1) rotate(0deg); opacity: 0.9; }
                50% { transform: translateX(-50%) scale(1.4) rotate(5deg); opacity: 1; }
            }
            @keyframes cosmicBoom {
                0% { transform: translateX(-50%) translateY(var(--boom-y)) scale(0.5); opacity: 1; filter: blur(0px); }
                50% { transform: translateX(-50%) translateY(var(--boom-y)) scale(2.2); opacity: 0.8; filter: blur(1px); }
                100% { transform: translateX(-50%) translateY(var(--boom-y)) scale(3); opacity: 0; filter: blur(3px); }
            }
            @keyframes cosmicTwinkle { 0%, 100% { opacity: 0.2; transform: scale(1); } 50% { opacity: 1; transform: scale(1.2); } }
            @keyframes pulseGlow {
                0% { box-shadow: 0 0 30px rgba(255, 107, 107, 0.5); transform: translateX(-50%) scale(1); }
                100% { box-shadow: 0 0 50px rgba(255, 107, 107, 0.8); transform: translateX(-50%) scale(1.05); }
            }
            .particle {
                position: absolute; pointer-events: none; border-radius: 50%;
                background: radial-gradient(circle, #ff6b6b, transparent); animation: particleFloat 2s ease-out forwards;
            }
            @keyframes particleFloat {
                0% { transform: translate(0, 0) scale(1); opacity: 1; }
                100% { transform: translate(var(--tx), var(--ty)) scale(0); opacity: 0; }
            }
            .balance-update {
                position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
                background: linear-gradient(135deg, rgba(255,255,255,0.95), rgba(255,255,255,0.9));
                backdrop-filter: blur(20px); padding: 30px; border-radius: 20px; text-align: center;
                z-index: 1000; box-shadow: 0 20px 50px rgba(0,0,0,0.5); animation: balanceUpdate 2s ease-in-out;
            }
            @keyframes balanceUpdate {
                0% { transform: translate(-50%, -50%) scale(0); opacity: 0; }
                50% { transform: translate(-50%, -50%) scale(1.1); opacity: 1; }
                100% { transform: translate(-50%, -50%) scale(1); opacity: 1; }
            }
            .balance-change { font-family: 'Orbitron', monospace; font-size: 2.5em; font-weight: bold; margin: 10px 0; }
            .positive { color: #4CAF50; }
            .negative { color: #ff6b6b; }
        </style>
    </head>
    <body>
        <div class="cosmic-bg"></div>
        <div class="container">
            <div class="header">
                <div class="game-title">COSMIC CRASH</div>
                <div class="subtitle">INTERGALACTIC FORTUNE</div>
            </div>
            <div class="balance-card">
                <div style="font-size: 1.1em; color: #a8dadc;">КОСМИЧЕСКИЙ БАЛАНС</div>
                <div class="balance-amount">₽<span id="balance">1000</span></div>
                <div class="game-stats">
                    <div class="stat-item">
                        <div style="color: #a8dadc; font-size: 0.9em;">УРОВЕНЬ</div>
                        <div class="stat-value" id="level">1</div>
                    </div>
                    <div class="stat-item">
                        <div style="color: #a8dadc; font-size: 0.9em;">ОПЫТ</div>
                        <div class="stat-value" id="experience">0</div>
                    </div>
                    <div class="stat-item">
                        <div style="color: #a8dadc; font-size: 0.9em;">СТРИК</div>
                        <div class="stat-value" id="streak">0</div>
                    </div>
                </div>
            </div>
            <div id="boostersInfo" style="display: none; background: rgba(255,215,0,0.2); padding: 10px; border-radius: 10px; margin: 10px 0;">
                <span id="boosterText"></span>
            </div>
            <div class="rocket-container">
                <div class="stars" id="stars"></div>
                <div class="multiplier-display" id="multiplierDisplay">1.00x</div>
                <div class="rocket floating" id="rocket">🚀</div>
                <div class="flame" id="flame">🔥</div>
                <div class="explosion" id="explosion">💥</div>
            </div>
            <div class="current-bet">СТАВКА: <span id="currentBet">0</span> ₽</div>
            <div class="bet-controls">
                <button class="bet-btn" onclick="setBet(50)">50</button>
                <button class="bet-btn" onclick="setBet(100)">100</button>
                <button class="bet-btn" onclick="setBet(200)">200</button>
                <button class="bet-btn" onclick="setBet(500)">500</button>
                <button class="bet-btn" onclick="setBet(1000)">1000</button>
            </div>
            <div>
                <button class="action-btn" onclick="placeBet()" id="betBtn">🚀 ЗАПУСТИТЬ РАКЕТУ</button>
                <button class="action-btn cashout-btn" onclick="cashOut()" id="cashoutBtn" style="display:none;">
                    💰 ЗАБРАТЬ <span id="winAmount">0</span> ₽
                </button>
            </div>
            <div class="navigation">
                <a href="/cases" class="nav-link">🎁 КЕЙСЫ</a>
                <a href="/shop" class="nav-link">🛍️ МАГАЗИН</a>
                <a href="/achievements" class="nav-link">⭐ ДОСТИЖЕНИЯ</a>
                <a href="/chat" class="nav-link">💬 ЧАТ</a>
                <a href="/stats" class="nav-link">📊 СТАТИСТИКА</a>
                <a href="/admin" class="nav-link">⚙️ АДМИН</a>
            </div>
        </div>

        <script>
            let userId = localStorage.getItem('cosmicCrashUserId');
            if (!userId) {
                userId = 'user_' + Math.random().toString(36).substr(2, 9);
                localStorage.setItem('cosmicCrashUserId', userId);
            }
            
            let currentBet = 0;
            let gameActive = false;
            let currentMultiplier = 1.0;
            let gameInterval;
            let rocketElement = document.getElementById('rocket');
            let flameElement = document.getElementById('flame');
            let explosionElement = document.getElementById('explosion');
            let multiplierDisplay = document.getElementById('multiplierDisplay');
            let starsContainer = document.getElementById('stars');

            function createStars() {
                starsContainer.innerHTML = '';
                for (let i = 0; i < 25; i++) {
                    const star = document.createElement('div');
                    star.className = 'star';
                    star.style.width = Math.random() * 4 + 1 + 'px';
                    star.style.height = star.style.width;
                    star.style.left = Math.random() * 100 + '%';
                    star.style.top = Math.random() * 100 + '%';
                    star.style.animationDelay = Math.random() * 4 + 's';
                    star.style.opacity = Math.random() * 0.8 + 0.2;
                    starsContainer.appendChild(star);
                }
            }

            function createParticles(x, y, count = 15) {
                for (let i = 0; i < count; i++) {
                    const particle = document.createElement('div');
                    particle.className = 'particle';
                    particle.style.left = x + 'px';
                    particle.style.top = y + 'px';
                    particle.style.width = Math.random() * 8 + 4 + 'px';
                    particle.style.height = particle.style.width;
                    particle.style.setProperty('--tx', (Math.random() - 0.5) * 100 + 'px');
                    particle.style.setProperty('--ty', (Math.random() - 0.5) * 100 + 'px');
                    document.body.appendChild(particle);
                    setTimeout(() => particle.remove(), 2000);
                }
            }

            async function loadBalance() {
                try {
                    const response = await fetch('/api/user/' + userId);
                    const data = await response.json();
                    document.getElementById('balance').textContent = data.balance;
                    document.getElementById('level').textContent = data.level;
                    document.getElementById('experience').textContent = data.experience;
                    document.getElementById('streak').textContent = data.stats.current_streak;
                    updateRocketSkin(data.rocket_skin);
                    checkBoosters(data.boosters);
                } catch (error) {
                    console.error('Error:', error);
                }
            }

            function updateRocketSkin(skinId) {
                fetch('/api/shop/skins')
                    .then(response => response.json())
                    .then(skins => {
                        if (skins[skinId]) {
                            rocketElement.textContent = skins[skinId].emoji;
                        }
                    })
                    .catch(error => console.error('Error loading skins:', error));
            }

            function checkBoosters(boosters) {
                const boostersInfo = document.getElementById('boostersInfo');
                const boosterText = document.getElementById('boosterText');
                let activeBoosters = [];
                for (const [boosterId, booster] of Object.entries(boosters || {})) {
                    if (new Date(booster.expires_at) > new Date()) {
                        const timeLeft = Math.round((new Date(booster.expires_at) - new Date()) / 1000 / 60);
                        activeBoosters.push(`${booster.name} (${timeLeft}м)`);
                    }
                }
                if (activeBoosters.length > 0) {
                    boosterText.textContent = 'Активные бустеры: ' + activeBoosters.join(', ');
                    boostersInfo.style.display = 'block';
                } else {
                    boostersInfo.style.display = 'none';
                }
            }

            function setBet(amount) {
                if (!gameActive) {
                    currentBet = amount;
                    document.getElementById('currentBet').textContent = amount;
                    updateWinAmount();
                    createParticles(event.clientX, event.clientY, 8);
                }
            }

            function updateWinAmount() {
                const winAmount = Math.floor(currentBet * currentMultiplier);
                document.getElementById('winAmount').textContent = winAmount;
            }

            function resetRocket() {
                rocketElement.className = 'rocket floating';
                flameElement.className = 'flame';
                explosionElement.className = 'explosion';
                multiplierDisplay.className = 'multiplier-display';
                currentMultiplier = 1.0;
                updateRocketPosition();
                updateWinAmount();
            }

            function startRocketFlight() {
                rocketElement.className = 'rocket';
                flameElement.className = 'flame active';
                multiplierDisplay.className = 'multiplier-display active';
            }

            function explodeRocket() {
                const rocketRect = rocketElement.getBoundingClientRect();
                const containerRect = rocketElement.parentElement.getBoundingClientRect();
                const explosionY = rocketRect.top - containerRect.top;
                explosionElement.style.setProperty('--boom-y', explosionY + 'px');
                explosionElement.className = 'explosion active';
                createParticles(rocketRect.left + rocketRect.width/2, rocketRect.top + rocketRect.height/2, 30);
                rocketElement.style.opacity = '0';
                setTimeout(() => {
                    resetRocket();
                    rocketElement.style.opacity = '1';
                }, 1500);
            }

            function cashOutRocket() {
                rocketElement.style.transition = 'transform 1.5s cubic-bezier(0.34, 1.56, 0.64, 1)';
                rocketElement.style.transform = 'translateX(-50%) translateY(0px)';
                flameElement.className = 'flame';
                multiplierDisplay.className = 'multiplier-display';
                createParticles(window.innerWidth/2, 200, 20);
                setTimeout(() => {
                    rocketElement.style.transition = '';
                    resetRocket();
                }, 1500);
            }

            function updateRocketPosition() {
                const maxHeight = 200;
                const progress = Math.min((currentMultiplier - 1) / 9, 1);
                const targetHeight = progress * maxHeight;
                rocketElement.style.transform = `translateX(-50%) translateY(-${targetHeight}px)`;
                multiplierDisplay.textContent = currentMultiplier.toFixed(2) + 'x';
                updateWinAmount();
            }

            async function placeBet() {
                if (currentBet <= 0) {
                    alert('Выберите ставку!');
                    return;
                }

                const userBalance = parseInt(document.getElementById('balance').textContent);
                if (currentBet > userBalance) {
                    alert('Недостаточно средств!');
                    return;
                }

                gameActive = true;
                currentMultiplier = 1.0;
                document.getElementById('betBtn').style.display = 'none';
                document.getElementById('cashoutBtn').style.display = 'block';

                resetRocket();
                setTimeout(() => {
                    startRocketFlight();
                    simulateGame();
                }, 300);
            }

            async function cashOut() {
                if (!gameActive) return;

                const winAmount = Math.floor(currentBet * currentMultiplier);
                const currentBalance = parseInt(document.getElementById('balance').textContent);
                const newBalance = currentBalance + winAmount;
                document.getElementById('balance').textContent = newBalance;
                showBalanceUpdate(winAmount);
                
                cashOutRocket();
                await saveGameResult('win', winAmount);
                
                gameActive = false;
                clearInterval(gameInterval);
                document.getElementById('betBtn').style.display = 'block';
                document.getElementById('cashoutBtn').style.display = 'none';
            }

            function simulateGame() {
                let crashPoint = (Math.random() * 8 + 1.5).toFixed(2);
                let speed = 0.02;
                
                gameInterval = setInterval(() => {
                    if (!gameActive) {
                        clearInterval(gameInterval);
                        return;
                    }

                    speed = Math.min(speed * 1.001, 0.06);
                    currentMultiplier += speed;
                    updateRocketPosition();

                    if (currentMultiplier >= crashPoint || Math.random() < 0.008) {
                        clearInterval(gameInterval);
                        gameActive = false;
                        setTimeout(() => explodeRocket(), 100);
                        setTimeout(() => {
                            // При проигрыше списываем ставку
                            const currentBalance = parseInt(document.getElementById('balance').textContent);
                            const newBalance = currentBalance - currentBet;
                            document.getElementById('balance').textContent = newBalance;
                            showBalanceUpdate(-currentBet);
                            saveGameResult('loss', 0);
                        }, 800);
                        document.getElementById('betBtn').style.display = 'block';
                        document.getElementById('cashoutBtn').style.display = 'none';
                    }
                }, 50);
            }

            function showBalanceUpdate(amount) {
                const balanceUpdate = document.createElement('div');
                balanceUpdate.className = 'balance-update';
                if (amount > 0) {
                    balanceUpdate.innerHTML = `
                        <div style="font-size: 3em;">🎉</div>
                        <div class="balance-change positive">+${amount} ₽</div>
                        <div style="color: #333; font-size: 1.2em;">Баланс обновлен!</div>
                    `;
                } else {
                    balanceUpdate.innerHTML = `
                        <div style="font-size: 3em;">💸</div>
                        <div class="balance-change negative">${amount} ₽</div>
                        <div style="color: #333; font-size: 1.2em;">Ставка списана</div>
                    `;
                }
                document.body.appendChild(balanceUpdate);
                setTimeout(() => balanceUpdate.remove(), 2000);
            }

            async function saveGameResult(result, winAmount) {
                try {
                    const response = await fetch('/api/user/' + userId + '/game', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            multiplier: currentMultiplier.toFixed(2),
                            bet_amount: currentBet,
                            win_amount: winAmount,
                            result: result
                        })
                    });

                    const data = await response.json();
                    if (data.status === 'success') {
                        // Синхронизируем с сервером
                        document.getElementById('balance').textContent = data.new_balance;
                        document.getElementById('level').textContent = data.new_level;
                        document.getElementById('experience').textContent = data.new_experience;
                        document.getElementById('streak').textContent = data.stats.current_streak;
                        checkBoosters(data.boosters);
                        if (data.new_achievements && data.new_achievements.length > 0) {
                            showAchievements(data.new_achievements);
                        }
                    }
                } catch (error) {
                    console.error('Error saving game:', error);
                }
            }

            function showAchievements(achievements) {
                achievements.forEach(achievementId => {
                    const achievement = {
                        'first_win': {name: 'Первая победа', reward: 100},
                        'rich': {name: 'Богач', reward: 500},
                        'gambler': {name: 'Азартный', reward: 300},
                        'lucky': {name: 'Везунчик', reward: 200},
                        'case_master': {name: 'Мастер кейсов', reward: 400}
                    }[achievementId];
                    
                    if (achievement) {
                        const popup = document.createElement('div');
                        popup.className = 'achievement-popup';
                        popup.innerHTML = `
                            <h3>🎉 ДОСТИЖЕНИЕ!</h3>
                            <h2>${achievement.name}</h2>
                            <p>+${achievement.reward} ₽</p>
                        `;
                        document.body.appendChild(popup);
                        setTimeout(() => popup.remove(), 3000);
                    }
                });
            }

            loadBalance();
            createStars();
        </script>
    </body>
    </html>
    '''

# API маршруты
@app.route('/api/user/<user_id>', methods=['GET'])
def get_user_data(user_id):
    try:
        balance = get_user_balance(user_id)
        user = users_data.get(user_id, {'level': 1, 'experience': 0, 'stats': {}, 'boosters': {}, 'owned_skins': ['default']})
        
        return jsonify({
            'balance': balance,
            'level': user.get('level', 1),
            'experience': user.get('experience', 0),
            'rocket_skin': user.get('rocket_skin', 'default'),
            'owned_skins': user.get('owned_skins', ['default']),
            'boosters': user.get('boosters', {}),
            'achievements': user.get('achievements', []),
            'stats': user.get('stats', {})
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/user/<user_id>/game', methods=['POST'])
def save_game(user_id):
    try:
        data = request.json
        multiplier = data.get('multiplier', 1)
        bet_amount = data.get('bet_amount', 0)
        win_amount = data.get('win_amount', 0)
        result = data.get('result', 'loss')
        
        # При проигрыше списываем ставку, при выигрыше добавляем чистый выигрыш
        if result == 'win':
            # Чистый выигрыш = выигрыш - ставка (ставка уже списана)
            net_win = win_amount
            update_user_balance(user_id, net_win)
            users_data[user_id]['stats']['games_won'] = users_data[user_id]['stats'].get('games_won', 0) + 1
            users_data[user_id]['stats']['current_streak'] = users_data[user_id]['stats'].get('current_streak', 0) + 1
            if users_data[user_id]['stats']['current_streak'] > users_data[user_id]['stats'].get('best_streak', 0):
                users_data[user_id]['stats']['best_streak'] = users_data[user_id]['stats']['current_streak']
        else:
            # При проигрыше списываем ставку
            update_user_balance(user_id, -bet_amount)
            users_data[user_id]['stats']['current_streak'] = 0
        
        users_data[user_id]['stats']['games_played'] = users_data[user_id]['stats'].get('games_played', 0) + 1
        
        exp_earned = bet_amount // 10
        add_experience(user_id, exp_earned)
        
        game_history.append({
            'user_id': user_id,
            'multiplier': multiplier,
            'bet_amount': bet_amount,
            'win_amount': win_amount,
            'result': result,
            'created_at': datetime.now().isoformat()
        })
        
        new_achievements = check_achievements(user_id)
        save_data()  # Сохраняем все изменения
        
        new_balance = get_user_balance(user_id)
        user = users_data.get(user_id, {'level': 1, 'experience': 0, 'stats': {}, 'boosters': {}})
        
        return jsonify({
            'status': 'success', 
            'new_balance': new_balance,
            'new_level': user.get('level', 1),
            'new_experience': user.get('experience', 0),
            'stats': user.get('stats', {}),
            'boosters': user.get('boosters', {}),
            'new_achievements': new_achievements,
            'exp_earned': exp_earned
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cases', methods=['GET'])
def get_cases():
    return jsonify(CASES_DATA)

@app.route('/api/user/<user_id>/case/open', methods=['POST'])
def open_case(user_id):
    try:
        data = request.json
        case_type = data.get('case_type', 'free')
        
        if case_type not in CASES_DATA:
            return jsonify({'error': 'Неверный тип кейса'}), 400
        
        case_data = CASES_DATA[case_type]
        user_balance = get_user_balance(user_id)
        
        if case_data['price'] > 0 and user_balance < case_data['price']:
            return jsonify({'error': 'Недостаточно средств'}), 400
        
        if case_data['price'] > 0:
            update_user_balance(user_id, -case_data['price'])
        
        # Проверяем бустер удачи
        booster = users_data[user_id].get('boosters', {}).get('lucky_shot')
        win_chance = 0.8 if booster and booster['expires_at'] > datetime.now().isoformat() else 0.7
        
        if random.random() < win_chance:
            win_amount = random.randint(case_data['min_win'], case_data['max_win'])
            # Бустер денег
            money_booster = users_data[user_id].get('boosters', {}).get('money_bag')
            if money_booster and money_booster['expires_at'] > datetime.now().isoformat():
                win_amount = int(win_amount * 1.5)
        else:
            win_amount = 0
        
        if win_amount > 0:
            update_user_balance(user_id, win_amount)
        
        case_history.append({
            'user_id': user_id,
            'case_type': case_type,
            'case_name': case_data['name'],
            'price': case_data['price'],
            'win_amount': win_amount,
            'created_at': datetime.now().isoformat()
        })
        
        # Обновляем статистику
        users_data[user_id]['stats']['cases_opened'] = users_data[user_id]['stats'].get('cases_opened', 0) + 1
        
        # Проверяем достижения
        check_achievements(user_id)
        save_data()
        
        new_balance = get_user_balance(user_id)
        
        return jsonify({
            'status': 'success',
            'case_type': case_type,
            'case_name': case_data['name'],
            'price': case_data['price'],
            'win_amount': win_amount,
            'new_balance': new_balance,
            'is_win': win_amount > 0
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/cases')
def cases_page():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Кейсы - Cosmic Crash</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            body { 
                font-family: 'Rajdhani', sans-serif;
                background: linear-gradient(135deg, #0c0c2b 0%, #1a1a4b 50%, #2d1b69 100%);
                color: #ffffff; padding: 20px;
            }
            .container { max-width: 430px; margin: 0 auto; }
            .balance-card {
                background: linear-gradient(135deg, rgba(255,255,255,0.1), rgba(255,255,255,0.05));
                backdrop-filter: blur(10px); padding: 20px; border-radius: 20px; margin: 20px 0;
                border: 1px solid rgba(255,255,255,0.2);
            }
            .case-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin: 20px 0; }
            .case-card {
                background: linear-gradient(135deg, rgba(255,255,255,0.1), rgba(255,255,255,0.05));
                backdrop-filter: blur(10px); padding: 20px; border-radius: 15px; text-align: center;
                border: 1px solid rgba(255,255,255,0.1); cursor: pointer; transition: all 0.3s ease;
            }
            .case-card:hover { transform: translateY(-5px); box-shadow: 0 10px 25px rgba(0,0,0,0.3); }
            .case-emoji { font-size: 3em; margin-bottom: 10px; }
            .case-price { font-family: 'Orbitron', monospace; font-weight: bold; margin: 10px 0; }
            .free { color: #4CAF50; } .common { color: #2196F3; } .rare { color: #9C27B0; } .legendary { color: #FFD700; }
            .nav-link {
                background: rgba(255,255,255,0.1); padding: 12px 20px; border-radius: 10px;
                color: #a8dadc; text-decoration: none; margin: 0 5px;
            }
            .reward-animation {
                position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
                background: linear-gradient(135deg, rgba(255,255,255,0.95), rgba(255,255,255,0.9));
                backdrop-filter: blur(20px); padding: 40px; border-radius: 25px; text-align: center;
                z-index: 1000; box-shadow: 0 20px 50px rgba(0,0,0,0.5); animation: rewardPop 1.5s ease-in-out;
            }
            @keyframes rewardPop {
                0% { transform: translate(-50%, -50%) scale(0); opacity: 0; }
                50% { transform: translate(-50%, -50%) scale(1.1); opacity: 1; }
                100% { transform: translate(-50%, -50%) scale(1); opacity: 1; }
            }
            .reward-emoji { font-size: 4em; margin-bottom: 20px; }
            .reward-amount { font-family: 'Orbitron', monospace; font-size: 2.5em; font-weight: bold; color: #4CAF50; margin: 10px 0; }
            .reward-text { font-size: 1.2em; color: #333; margin: 10px 0; }
            .overlay { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.7); z-index: 999; }
            .coin-animation {
                position: fixed; font-size: 2em; z-index: 1001; animation: coinFall 2s ease-out forwards;
            }
            @keyframes coinFall {
                0% { transform: translateY(-100px) rotate(0deg); opacity: 1; }
                100% { transform: translateY(100vh) rotate(360deg); opacity: 0; }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1 style="font-family: 'Orbitron', monospace; text-align: center; color: #64ffda;">🎁 КОСМИЧЕСКИЕ КЕЙСЫ</h1>
            <div style="text-align: center; margin: 20px 0;">
                <a href="/" class="nav-link">🎮 ИГРА</a>
                <a href="/shop" class="nav-link">🛍️ МАГАЗИН</a>
            </div>
            <div class="balance-card">
                <div style="text-align: center;">
                    <div style="color: #a8dadc;">Ваш баланс</div>
                    <div style="font-family: 'Orbitron', monospace; font-size: 2em; color: #64ffda;">₽<span id="balance">1000</span></div>
                </div>
            </div>
            <div class="case-grid" id="casesGrid"></div>
        </div>

        <script>
            let userId = localStorage.getItem('cosmicCrashUserId');
            
            async function loadBalance() {
                try {
                    const response = await fetch('/api/user/' + userId);
                    const data = await response.json();
                    document.getElementById('balance').textContent = data.balance;
                } catch (error) {
                    console.error('Error:', error);
                }
            }

            async function loadCases() {
                try {
                    const response = await fetch('/api/cases');
                    const cases = await response.json();
                    
                    let casesHtml = '';
                    for (const [caseId, caseData] of Object.entries(cases)) {
                        casesHtml += `
                            <div class="case-card" onclick="openCase('${caseId}')" style="border-color: ${caseData.color}">
                                <div class="case-emoji">${caseData.emoji}</div>
                                <h3>${caseData.name}</h3>
                                <div class="case-price ${caseId}">
                                    ${caseData.price === 0 ? '🆓 БЕСПЛАТНО' : '₽ ' + caseData.price}
                                </div>
                                <div style="font-size: 0.9em; color: #a8dadc;">
                                    ${caseData.min_win} - ${caseData.max_win} ₽
                                </div>
                            </div>
                        `;
                    }
                    document.getElementById('casesGrid').innerHTML = casesHtml;
                } catch (error) {
                    console.error('Error:', error);
                }
            }

            function createCoins(amount, count = 20) {
                for (let i = 0; i < count; i++) {
                    const coin = document.createElement('div');
                    coin.className = 'coin-animation';
                    coin.innerHTML = '💰';
                    coin.style.left = Math.random() * 100 + 'vw';
                    coin.style.animationDelay = Math.random() * 0.5 + 's';
                    document.body.appendChild(coin);
                    setTimeout(() => coin.remove(), 2000);
                }
            }

            async function openCase(caseType) {
                try {
                    const response = await fetch('/api/user/' + userId + '/case/open', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({ case_type: caseType })
                    });
                    
                    const result = await response.json();
                    if (result.status === 'success') {
                        const overlay = document.createElement('div');
                        overlay.className = 'overlay';
                        document.body.appendChild(overlay);
                        
                        const reward = document.createElement('div');
                        reward.className = 'reward-animation';
                        
                        if (result.is_win) {
                            reward.innerHTML = `
                                <div class="reward-emoji">${result.case_type === 'free' ? '🎁' : result.case_type === 'common' ? '📦' : result.case_type === 'rare' ? '💎' : '🔥'}</div>
                                <div class="reward-text">ПОЗДРАВЛЯЕМ!</div>
                                <div class="reward-amount">+${result.win_amount} ₽</div>
                                <div class="reward-text">из ${result.case_name}</div>
                            `;
                            createCoins(result.win_amount);
                        } else {
                            reward.innerHTML = `
                                <div class="reward-emoji">😢</div>
                                <div class="reward-text">ПОВЕЗЕТ В СЛЕДУЮЩИЙ РАЗ!</div>
                                <div class="reward-text" style="color: #ff6b6b;">Кейс оказался пустым</div>
                            `;
                        }
                        
                        document.body.appendChild(reward);
                        loadBalance();
                        
                        setTimeout(() => {
                            overlay.remove();
                            reward.remove();
                        }, 3000);
                        
                    } else {
                        alert(result.error || 'Ошибка открытия кейса');
                    }
                } catch (error) {
                    console.error('Error:', error);
                    alert('Ошибка открытия кейса');
                }
            }

            loadBalance();
            loadCases();
        </script>
    </body>
    </html>
    '''

# ... остальные маршруты (shop, achievements, chat, stats, admin) ...

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)