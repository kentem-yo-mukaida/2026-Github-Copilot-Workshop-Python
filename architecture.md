# ポモドーロタイマー Webアプリケーション - アーキテクチャ設計

## 概要

このドキュメントは、Flask と HTML/CSS/JavaScriptを使用したポモドーロタイマー Webアプリケーションの推奨アーキテクチャを描述します。特に**ユニットテストのしやすさ**を重視した設計となっています。

---

## 1. プロジェクト構造

```
1.pomodoro/
├── app.py                      # Flaskメインアプリケーション（薄いレイヤー）
├── models/
│   ├── __init__.py
│   └── timer.py                # ★ コアロジック（Flask独立）
├── services/
│   ├── __init__.py
│   └── pomodoro_service.py      # ★ ビジネスロジック層
├── static/
│   ├── css/
│   │   └── style.css           # CSSスタイル定義
│   └── js/
│       └── app.js              # フロントエンドロジック
├── templates/
│   └── index.html              # メインHTMLテンプレート
├── tests/                       # ★ テストディレクトリ
│   ├── __init__.py
│   ├── test_timer.py           # タイマーユニットテスト
│   ├── test_pomodoro_service.py # サービスユニットテスト
│   └── test_app.py             # APIエンドポイントテスト
├── config.py                   # 設定管理（環境別）
├── requirements.txt            # Python依存パッケージ
└── README.md                   # 使用方法ドキュメント
```

---

## 2. アーキテクチャ層

### 2.1 データモデル層 (`models/timer.py`)

**責務**: ポモドーロタイマーのコアロジック

**特徴**:
- Flask完全独立 → ユニットテスト容易
- ステートレス設計を可能な限り採用
- Pure関数でタイマー状態を管理

**実装例**:
```python
class PomodoroTimer:
    def __init__(self, work_time=25*60, break_time=5*60):
        self.work_time = work_time          # 作業時間（秒）
        self.break_time = break_time        # 休憩時間（秒）
        self.elapsed = 0                    # 経過時間（秒）
        self.is_running = False             # 実行中フラグ
        self.is_work_time = True            # 作業 or 休憩フラグ
    
    def tick(self) -> dict:
        """1秒進める - 返値で状態を返す"""
        if self.is_running:
            self.elapsed += 1
        return self.get_state()
    
    def get_state(self) -> dict:
        """現在の状態を辞書形式で返す"""
        current_limit = self.work_time if self.is_work_time else self.break_time
        remaining = current_limit - self.elapsed
        
        return {
            'elapsed': self.elapsed,
            'remaining': max(remaining, 0),
            'is_running': self.is_running,
            'is_completed': remaining <= 0,
            'phase': 'work' if self.is_work_time else 'break'
        }
    
    def start(self):
        """タイマーを開始"""
        self.is_running = True
    
    def pause(self):
        """タイマーを一時停止"""
        self.is_running = False
    
    def reset(self):
        """タイマーをリセット"""
        self.elapsed = 0
        self.is_running = False
    
    def next_phase(self):
        """次のフェーズに切り替え"""
        self.is_work_time = not self.is_work_time
        self.elapsed = 0
```

---

### 2.2 ビジネスロジック層 (`services/pomodoro_service.py`)

**責務**: ポモドーロタイマーの高度なロジック管理

**特徴**:
- 依存性の注入（DI）によるテスト可能性向上
- タイマーとのやり取りは注入されたオブジェクト経由
- セッション管理やストレージ操作を統括

**実装例**:
```python
class PomodoroService:
    def __init__(self, timer: PomodoroTimer, storage_service=None):
        self.timer = timer                  # タイマーオブジェクト（注入可能）
        self.storage = storage_service      # ストレージ（モック可能）
        self.session_count = 0              # セッション数
        self.history = []                   # 履歴
    
    def update(self) -> dict:
        """タイマーを更新し、状態を返す"""
        state = self.timer.tick()
        
        # 完了時の処理
        if state['is_completed'] and state['remaining'] == 0:
            self._handle_phase_completion(state)
        
        return state
    
    def _handle_phase_completion(self, state: dict):
        """フェーズ完了時の処理"""
        if state['phase'] == 'work':
            self.session_count += 1
        
        self.history.append({
            'phase': state['phase'],
            'session': self.session_count
        })
        
        self.timer.next_phase()
    
    def get_stats(self) -> dict:
        """統計情報を取得"""
        return {
            'completed_sessions': self.session_count,
            'total_history_length': len(self.history)
        }
```

---

### 2.3 プレゼンテーション層 (`app.py`)

**責務**: HTTP リクエスト/レスポンス処理

**特徴**:
- Flask固有のロジックのみ
- ビジネスロジックはサービス層に委譲
- 薄いレイヤーとして設計

**実装例**:
```python
from flask import Flask, jsonify
from services.pomodoro_service import PomodoroService
from models.timer import PomodoroTimer
from config import Config

def create_app(config_class=Config):
    """アプリケーションファクトリパターン"""
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # 依存性の初期化
    timer = PomodoroTimer(
        work_time=app.config['WORK_TIME'],
        break_time=app.config['BREAK_TIME']
    )
    service = PomodoroService(timer)
    
    @app.route('/api/timer/state', methods=['GET'])
    def get_state():
        """タイマーの現在状態を取得"""
        return jsonify(service.timer.get_state())
    
    @app.route('/api/timer/start', methods=['POST'])
    def start_timer():
        """タイマーを開始"""
        service.timer.start()
        return jsonify({'status': 'started'})
    
    @app.route('/api/timer/pause', methods=['POST'])
    def pause_timer():
        """タイマーを一時停止"""
        service.timer.pause()
        return jsonify({'status': 'paused'})
    
    @app.route('/api/timer/reset', methods=['PUT'])
    def reset_timer():
        """タイマーをリセット"""
        service.timer.reset()
        return jsonify({'status': 'reset'})
    
    @app.route('/api/timer/update', methods=['POST'])
    def update_timer():
        """タイマーを更新（1秒進める）"""
        state = service.update()
        return jsonify(state)
    
    @app.route('/api/stats', methods=['GET'])
    def get_stats():
        """統計情報を取得"""
        return jsonify(service.get_stats())
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
```

---

### 2.4 フロントエンド層 (`static/js/app.js`, `templates/index.html`, `static/css/style.css`)

**責務**: ユーザインターフェース制御

**特徴**:
- バックエンド API と通信して状態を更新
- リアルタイムでタイマー表示を更新
- ユーザーアクション（ボタンクリック）を処理
- LocalStorage を使用した統計情報の永続化

#### 2.4.1 UIコンポーネント設計

UIモックに基づいた、以下のコンポーネント構成：

```
┌─────────────────────────────────────┐
│ ポモドーロタイマー    [−] [□] [×]  │  ← ヘッダー
├─────────────────────────────────────┤
│                                       │
│          「作業中」 ＜テキスト＞       │
│                                       │
│            ⏱ 25:00 ◯  ＜タイマー＞   │
│         (円形プログレスバー)           │
│                                       │
│    [●開始]  [◯リセット]              │  ← 操作ボタン
│                                       │
├─────────────────────────────────────┤
│ 今日の進捗                              │
│ 4 完了            1時間40分 集中時間  │  ← 統計情報
└─────────────────────────────────────┘
```

#### 2.4.2 HTMLテンプレート (`templates/index.html`)

```html
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ポモドーロタイマー</title>
    <link rel="stylesheet" href="../static/css/style.css">
</head>
<body>
    <div class="container">
        <!-- ヘッダー -->
        <header class="header">
            <h1 class="title">ポモドーロタイマー</h1>
            <div class="window-controls">
                <button class="window-btn minimize">−</button>
                <button class="window-btn maximize">□</button>
                <button class="window-btn close">×</button>
            </div>
        </header>

        <!-- メインコンテンツ -->
        <main class="main-content">
            <!-- ステータス表示 -->
            <div class="status-section">
                <h2 class="status-text" id="phaseLabel">作業中</h2>
            </div>

            <!-- タイマー表示 -->
            <div class="timer-section">
                <div class="timer-container">
                    <svg class="progress-ring" width="240" height="240">
                        <circle class="progress-ring-circle" stroke="white" 
                                fill="transparent" r="110" cx="120" cy="120" />
                        <circle class="progress-ring-fill" stroke="#9b7dd4" 
                                fill="transparent" r="110" cx="120" cy="120" />
                    </svg>
                    <div class="timer-display">
                        <span id="timerText">25:00</span>
                    </div>
                </div>
            </div>

            <!-- 操作ボタン -->
            <div class="controls-section">
                <button class="control-btn start-btn" id="startBtn">
                    <span class="btn-icon">●</span> 開始
                </button>
                <button class="control-btn reset-btn" id="resetBtn">
                    <span class="btn-icon">◯</span> リセット
                </button>
            </div>

            <!-- 統計情報 -->
            <div class="stats-section">
                <h3 class="stats-title">今日の進捗</h3>
                <div class="stats-content">
                    <div class="stats-item completed">
                        <span id="completedCount">0</span> 完了
                    </div>
                    <div class="stats-item focus-time">
                        <span id="focusTime">0時間0分</span> 集中時間
                    </div>
                </div>
            </div>
        </main>
    </div>

    <script src="../static/js/app.js"></script>
</body>
</html>
```

#### 2.4.3 CSSスタイル (`static/css/style.css`)

```css
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

:root {
    --primary-color: #9b7dd4;      /* パープル */
    --light-bg: #f5f3f9;            /* 淡いパープル背景 */
    --white: #ffffff;
    --gray-light: #f0f0f0;
    --text-primary: #2d2d2d;
    --text-secondary: #666666;
}

body {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    background-color: var(--light-bg);
    color: var(--text-primary);
}

.container {
    width: 100%;
    max-width: 500px;
    height: 100vh;
    background-color: var(--white);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
    display: flex;
    flex-direction: column;
    margin: 0 auto;
}

/* ===== ヘッダー ===== */
.header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 16px 20px;
    border-bottom: 1px solid var(--gray-light);
    background-color: var(--white);
}

.title {
    font-size: 16px;
    font-weight: 600;
    color: var(--text-primary);
}

.window-controls {
    display: flex;
    gap: 8px;
}

.window-btn {
    width: 32px;
    height: 32px;
    border: none;
    border-radius: 4px;
    background-color: transparent;
    color: var(--text-secondary);
    cursor: pointer;
    font-size: 16px;
    transition: background-color 0.2s;
}

.window-btn:hover {
    background-color: var(--gray-light);
}

.window-btn.close:hover {
    background-color: #ff6b6b;
    color: var(--white);
}

/* ===== メインコンテンツ ===== */
.main-content {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
    align-items: center;
    padding: 40px 20px;
    overflow-y: auto;
}

/* ===== ステータス表示 ===== */
.status-section {
    text-align: center;
    margin-bottom: 30px;
}

.status-text {
    font-size: 18px;
    font-weight: 500;
    color: var(--text-secondary);
}

/* ===== タイマー表示 ===== */
.timer-section {
    display: flex;
    justify-content: center;
    align-items: center;
    margin-bottom: 40px;
}

.timer-container {
    position: relative;
    width: 240px;
    height: 240px;
}

.progress-ring {
    transform: rotate(-90deg);
    width: 100%;
    height: 100%;
}

.progress-ring-circle {
    stroke-width: 8;
    stroke-dasharray: 690.88;  /* 2 * π * 110 */
    stroke-dashoffset: 0;
}

.progress-ring-fill {
    stroke-width: 8;
    stroke-dasharray: 690.88;
    stroke-dashoffset: 690.88;  /* 初期状態で非表示 */
    transition: stroke-dashoffset 1s linear;
}

.timer-display {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    text-align: center;
}

#timerText {
    font-size: 64px;
    font-weight: 700;
    color: var(--text-primary);
    font-variant-numeric: tabular-nums;  /* 数字の幅を固定 */
}

/* ===== 操作ボタン ===== */
.controls-section {
    display: flex;
    gap: 16px;
    margin-bottom: 40px;
    justify-content: center;
}

.control-btn {
    width: 140px;
    height: 56px;
    border: 2px solid var(--primary-color);
    border-radius: 28px;
    font-size: 16px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.3s;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
}

.start-btn {
    background-color: var(--primary-color);
    color: var(--white);
}

.start-btn:hover {
    background-color: #8a5fa3;
    box-shadow: 0 4px 12px rgba(155, 125, 212, 0.3);
}

.start-btn.paused {
    background-color: var(--primary-color);
}

.start-btn.running {
    background-color: var(--white);
    color: var(--primary-color);
}

.reset-btn {
    background-color: var(--white);
    color: var(--primary-color);
}

.reset-btn:hover {
    background-color: var(--light-bg);
}

.btn-icon {
    font-size: 14px;
}

/* ===== 統計情報 ===== */
.stats-section {
    width: 100%;
    padding: 24px 20px;
    background-color: var(--gray-light);
    border-radius: 12px;
    margin-top: auto;
}

.stats-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-secondary);
    margin-bottom: 12px;
}

.stats-content {
    display: flex;
    justify-content: space-between;
    gap: 16px;
}

.stats-item {
    flex: 1;
    font-size: 14px;
    color: var(--text-secondary);
}

.stats-item span {
    font-weight: 700;
    color: var(--text-primary);
    font-size: 18px;
}

/* ===== レスポンシブ ===== */
@media (max-width: 600px) {
    .container {
        max-width: 100%;
        height: auto;
        min-height: 100vh;
    }

    .main-content {
        padding: 30px 16px;
    }

    .timer-container {
        width: 200px;
        height: 200px;
    }

    #timerText {
        font-size: 48px;
    }

    .control-btn {
        width: 120px;
        height: 48px;
        font-size: 14px;
    }
}
```

#### 2.4.4 JavaScriptロジック (`static/js/app.js`)

```javascript
class PomodoroUI {
    constructor() {
        // タイマー設定
        this.WORK_TIME = 25 * 60;        // 25分
        this.BREAK_TIME = 5 * 60;        // 5分
        this.UPDATE_INTERVAL = 1000;     // 1秒ごと更新

        // 状態管理
        this.timerState = {
            elapsed: 0,
            remaining: this.WORK_TIME,
            is_running: false,
            is_work_time: true,
            is_completed: false
        };

        // DOM要素
        this.elements = {
            timerText: document.getElementById('timerText'),
            startBtn: document.getElementById('startBtn'),
            resetBtn: document.getElementById('resetBtn'),
            phaseLabel: document.getElementById('phaseLabel'),
            completedCount: document.getElementById('completedCount'),
            focusTime: document.getElementById('focusTime'),
            progressRing: document.querySelector('.progress-ring-fill')
        };

        // 統計情報（LocalStorage）
        this.stats = this.loadStats();

        // イベントリスナー
        this.setupEventListeners();

        // 初期表示
        this.updateDisplay();
        this.startAutoUpdate();
    }

    setupEventListeners() {
        this.elements.startBtn.addEventListener('click', () => this.toggleTimer());
        this.elements.resetBtn.addEventListener('click', () => this.resetTimer());
    }

    toggleTimer() {
        if (this.timerState.is_running) {
            this.pauseTimer();
        } else {
            this.startTimer();
        }
    }

    startTimer() {
        this.timerState.is_running = true;
        this.updateButtonState();
    }

    pauseTimer() {
        this.timerState.is_running = false;
        this.updateButtonState();
    }

    resetTimer() {
        this.timerState.elapsed = 0;
        this.timerState.is_running = false;
        this.timerState.is_completed = false;
        this.updateButtonState();
        this.updateDisplay();
    }

    tick() {
        if (!this.timerState.is_running) return;

        this.timerState.elapsed += 1;

        const limit = this.timerState.is_work_time 
            ? this.WORK_TIME 
            : this.BREAK_TIME;

        this.timerState.remaining = Math.max(0, limit - this.timerState.elapsed);

        if (this.timerState.remaining === 0 && !this.timerState.is_completed) {
            this.handlePhaseCompletion();
        }

        this.updateDisplay();
    }

    handlePhaseCompletion() {
        this.timerState.is_completed = true;
        this.timerState.is_running = false;

        if (this.timerState.is_work_time) {
            // 作業フェーズ完了
            this.stats.completedSessions += 1;
            this.stats.totalFocusMinutes += this.WORK_TIME / 60;
        }

        this.saveStats();
        this.playNotification();

        // 3秒後に自動的に次フェーズに切り替え
        setTimeout(() => this.nextPhase(), 3000);
    }

    nextPhase() {
        this.timerState.is_work_time = !this.timerState.is_work_time;
        this.timerState.elapsed = 0;
        this.timerState.is_completed = false;
        this.updateButtonState();
        this.updateDisplay();
    }

    updateDisplay() {
        // タイマーテキスト更新
        this.elements.timerText.textContent = this.formatTime(this.timerState.remaining);

        // ステータステキスト更新
        const phaseText = this.timerState.is_work_time ? '作業中' : '休憩中';
        this.elements.phaseLabel.textContent = phaseText;

        // プログレスバー更新
        this.updateProgressRing();

        // 統計情報更新
        this.updateStats();
    }

    formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
    }

    updateProgressRing() {
        const limit = this.timerState.is_work_time 
            ? this.WORK_TIME 
            : this.BREAK_TIME;

        const progress = this.timerState.elapsed / limit;
        const circumference = 2 * Math.PI * 110;  // 半径110
        const offset = circumference * (1 - progress);

        this.elements.progressRing.style.strokeDashoffset = offset;
    }

    updateStats() {
        this.elements.completedCount.textContent = this.stats.completedSessions;
        this.elements.focusTime.textContent = this.formatFocusTime(this.stats.totalFocusMinutes);
    }

    formatFocusTime(minutes) {
        const hours = Math.floor(minutes / 60);
        const mins = Math.floor(minutes % 60);
        return `${hours}時間${mins}分`;
    }

    updateButtonState() {
        const text = this.timerState.is_running ? '⏸ 一時停止' : '● 開始';
        this.elements.startBtn.textContent = text;
        this.elements.startBtn.classList.toggle('running', this.timerState.is_running);
        this.elements.startBtn.classList.toggle('paused', !this.timerState.is_running);
    }

    playNotification() {
        // ビープ音を再生（Web Audio API）
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);

        oscillator.frequency.value = 800;
        oscillator.type = 'sine';

        gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);

        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.5);
    }

    startAutoUpdate() {
        setInterval(() => this.tick(), this.UPDATE_INTERVAL);
    }

    loadStats() {
        const today = new Date().toDateString();
        const stored = localStorage.getItem('pomodoroStats');

        if (stored) {
            const data = JSON.parse(stored);
            if (data.date === today) {
                return data;
            }
        }

        // 新しい日付の統計を作成
        return {
            date: today,
            completedSessions: 0,
            totalFocusMinutes: 0
        };
    }

    saveStats() {
        localStorage.setItem('pomodoroStats', JSON.stringify(this.stats));
    }
}

// アプリケーション起動
document.addEventListener('DOMContentLoaded', () => {
    new PomodoroUI();
});
```

---

### 2.5 データ永続化層（LocalStorage）

**責務**: 統計情報の保存・読み込み

**保存形式**:
```javascript
{
    "date": "Wed Apr 17 2026",           // 日付（リセット判定用）
    "completedSessions": 4,             // 完了セッション数
    "totalFocusMinutes": 100            // 集中時間（分）
}
```

**特徴**:
- 日付ごとに統計情報を管理
- ブラウザ再起動後も統計情報を保持
- サーバーサイドストレージへの拡張に対応可能

---

## 3. テスト戦略

### 3.1 ユニットテスト（単体テスト）

**対象**: `models/timer.py`, `services/pomodoro_service.py`

**特徴**:
- Flask 起動なし → 高速実行
- Mock オブジェクト利用で依存性を制御
- 100% コードカバレッジ を目指す

**例**:
```python
# tests/test_timer.py
import pytest
from models.timer import PomodoroTimer

def test_timer_initialization():
    """タイマーの初期化をテスト"""
    timer = PomodoroTimer(work_time=600)
    assert timer.elapsed == 0
    assert timer.is_running == False

def test_timer_tick():
    """タイマーの1秒進める機能をテスト"""
    timer = PomodoroTimer(work_time=60)
    timer.is_running = True
    state = timer.tick()
    assert timer.elapsed == 1
    assert state['remaining'] == 59

def test_timer_completion():
    """タイマー完了時の判定をテスト"""
    timer = PomodoroTimer(work_time=3)
    timer.is_running = True
    timer.tick()
    timer.tick()
    timer.tick()
    state = timer.get_state()
    assert state['is_completed'] == True
    assert state['remaining'] == 0
```

### 3.2 統合テスト

**対象**: `app.py` (Flask エンドポイント)

**特徴**:
- Flask テストクライアントを使用
- API エンドポイントの応答を検証

**例**:
```python
# tests/test_app.py
import pytest
from app import create_app
from config import TestConfig

@pytest.fixture
def client():
    app = create_app(config_class=TestConfig)
    app.config['TESTING'] = True
    return app.test_client()

def test_get_state(client):
    """GET /api/timer/state をテスト"""
    response = client.get('/api/timer/state')
    assert response.status_code == 200
    data = response.get_json()
    assert 'elapsed' in data
    assert 'remaining' in data

def test_start_timer(client):
    """POST /api/timer/start をテスト"""
    response = client.post('/api/timer/start')
    assert response.status_code == 200
    assert response.get_json()['status'] == 'started'
```

### 3.3 フロントエンドテスト

**対象**: `static/js/app.js` (UI ロジック)

**フレームワーク**: Jest または Vitest を推奨

**テスト例**:
```javascript
// tests/app.test.js
import { PomodoroUI } from '../static/js/app.js';

describe('PomodoroUI', () => {
    let ui;

    beforeEach(() => {
        // DOM セットアップ
        document.body.innerHTML = `
            <button id="startBtn">開始</button>
            <button id="resetBtn">リセット</button>
            <div id="timerText">25:00</div>
            <div id="phaseLabel">作業中</div>
            <div id="completedCount">0</div>
            <div id="focusTime">0時間0分</div>
        `;
        ui = new PomodoroUI();
    });

    test('初期状態の確認', () => {
        expect(ui.timerState.is_running).toBe(false);
        expect(ui.timerState.remaining).toBe(25 * 60);
    });

    test('タイマー開始', () => {
        ui.startTimer();
        expect(ui.timerState.is_running).toBe(true);
    });

    test('タイマーリセット', () => {
        ui.timerState.elapsed = 100;
        ui.resetTimer();
        expect(ui.timerState.elapsed).toBe(0);
        expect(ui.timerState.is_running).toBe(false);
    });

    test('時間フォーマット', () => {
        expect(ui.formatTime(90)).toBe('01:30');
        expect(ui.formatTime(0)).toBe('00:00');
    });
});
```

---



## 4. 設定管理 (`config.py`)

環境ごとに異なる設定を一元管理

```python
class Config:
    """本番環境用設定"""
    WORK_TIME = 25 * 60          # 25分
    BREAK_TIME = 5 * 60          # 5分
    SESSION_LIMIT = 4            # 4セッション

class TestConfig(Config):
    """テスト環境用設定（時間を短縮）"""
    WORK_TIME = 10               # 10秒
    BREAK_TIME = 5               # 5秒
    TESTING = True

class DevelopmentConfig(Config):
    """開発環境用設定"""
    DEBUG = True
```

---

## 5. テスト可能性の利点

| 観点 | 改善内容 |
|------|--------|
| **実行速度** | Flask起動なしで高速テスト（数秒） |
| **カバレッジ** | コアロジックに集中 → 100%達成容易 |
| **保守性** | ロジック変更時、テストコード変更最小限 |
| **再利用性** | モデルをCLI等別プロジェクトでも使用可能 |
| **疎結合** | 各層の依存性が明確 → 機能追加容易 |
| **Mock対応** | ストレージやDB追加時も既存テスト不変 |

---

## 6. 依存パッケージ (`requirements.txt`)

```
Flask==2.3.0
pytest==7.3.0
pytest-cov==4.0.0
python-dotenv==1.0.0
```

---

## 7. 実装フロー

1. **Phase 1**: `models/timer.py` 実装 + ユニットテスト完全カバー
2. **Phase 2**: `services/pomodoro_service.py` 実装 + テスト
3. **Phase 3**: `app.py` (Flask) 実装 + 統合テスト
4. **Phase 4**: `static/`, `templates/` (フロントエンド) 実装
5. **Phase 5**: 手動テスト + UI/UX 調整

---

## 8. 主要な設計原則

- ✅ **関心の分離**: 各層の責務を明確に
- ✅ **依存性の注入**: テストの Mock 対応を容易に
- ✅ **テスト駆動開発**: テスト先行で品質確保
- ✅ **シンプル設計**: 過度な抽象化を避ける
- ✅ **ドキュメント**: 実装と設計の乖離を防ぐ

---

このアーキテクチャに従うことで、保守性が高く、テスト可能な高品質なポモドーロタイマー Webアプリケーションが実現できます。
