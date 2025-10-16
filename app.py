import random
import string
import time
import threading
from copy import deepcopy
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room

# --- Inicialización ---
app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

# --- Constantes ---
CARDS_PER_PACK = 8
TOTAL_PACKS = 4
TOTAL_CARDS = CARDS_PER_PACK * TOTAL_PACKS
GAME_DURATION = 1800  # 30 minutos en segundos

# --- Utiles: generar código de sala ---
def gen_room_code(n=5):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=n))

# --- Definición de cartas mitológicas (32) ---
LETTERS = ["A","B","C","D"]
CODES = [f"{i}{LETTERS[j]}" for i in range(1,9) for j in range(4)]

MYTH_CARDS_TEMPLATE = [
    {"name":"Zeus","pantheon":"Griego","img":"/static/zeus.jpg","attrs": {"poder":98,"sabiduria":85,"velocidad":75,"influencia":95,"rareza":95}},
    {"name":"Poseidon","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":90,"sabiduria":70,"velocidad":60,"influencia":85,"rareza":88}},
    {"name":"Ares","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":85,"sabiduria":60,"velocidad":70,"influencia":80,"rareza":80}},
    {"name":"Hades","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":92,"sabiduria":88,"velocidad":65,"influencia":90,"rareza":92}},
    {"name":"Athena","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":80,"sabiduria":99,"velocidad":70,"influencia":88,"rareza":90}},
    {"name":"Apollo","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":82,"sabiduria":86,"velocidad":88,"influencia":84,"rareza":86}},
    {"name":"Odin","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":95,"sabiduria":98,"velocidad":70,"influencia":94,"rareza":94}},
    {"name":"Thor","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":97,"sabiduria":75,"velocidad":85,"influencia":90,"rareza":93}},
    {"name":"Loki","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":80,"sabiduria":90,"velocidad":80,"influencia":88,"rareza":91}},
    {"name":"Freyja","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":88,"sabiduria":86,"velocidad":90,"influencia":89,"rareza":90}},
    {"name":"Tyr","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":86,"sabiduria":78,"velocidad":82,"influencia":80,"rareza":85}},
    {"name":"Ra","pantheon":"Egipcio","img":"/static/zeus.jpg","attrs":{"poder":99,"sabiduria":93,"velocidad":85,"influencia":96,"rareza":96}},
    {"name":"Anubis","pantheon":"Egipcio","img":"/static/zeus.jpg","attrs":{"poder":90,"sabiduria":80,"velocidad":70,"influencia":85,"rareza":88}},
    {"name":"Horus","pantheon":"Egipcio","img":"/static/zeus.jpg","attrs":{"poder":91,"sabiduria":82,"velocidad":88,"influencia":86,"rareza":87}},
    {"name":"Isis","pantheon":"Egipcio","img":"/static/zeus.jpg","attrs":{"poder":85,"sabiduria":95,"velocidad":78,"influencia":92,"rareza":90}},
    {"name":"Hera","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":84,"sabiduria":88,"velocidad":62,"influencia":90,"rareza":89}},
    {"name":"Hephaestus","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":78,"sabiduria":80,"velocidad":50,"influencia":75,"rareza":77}},
    {"name":"Skadi","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":79,"sabiduria":74,"velocidad":83,"influencia":73,"rareza":82}},
    {"name":"Hel","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":82,"sabiduria":79,"velocidad":60,"influencia":78,"rareza":83}},
    {"name":"Bastet","pantheon":"Egipcio","img":"/static/zeus.jpg","attrs":{"poder":80,"sabiduria":84,"velocidad":87,"influencia":82,"rareza":85}},
    {"name":"Osiris","pantheon":"Egipcio","img":"/static/zeus.jpg","attrs":{"poder":93,"sabiduria":90,"velocidad":72,"influencia":91,"rareza":92}},
    {"name":"Demeter","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":76,"sabiduria":85,"velocidad":58,"influencia":80,"rareza":78}},
    {"name":"Hermes","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":75,"sabiduria":80,"velocidad":99,"influencia":77,"rareza":86}},
    {"name":"Njord","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":77,"sabiduria":76,"velocidad":74,"influencia":76,"rareza":79}},
    {"name":"Sif","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":76,"sabiduria":75,"velocidad":80,"influencia":74,"rareza":78}},
    {"name":"Sekhmet","pantheon":"Egipcio","img":"/static/zeus.jpg","attrs":{"poder":94,"sabiduria":83,"velocidad":76,"influencia":88,"rareza":91}},
    {"name":"Ptah","pantheon":"Egipcio","img":"/static/zeus.jpg","attrs":{"poder":81,"sabiduria":85,"velocidad":60,"influencia":79,"rareza":80}},
    {"name":"Hippolyta","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":79,"sabiduria":72,"velocidad":77,"influencia":78,"rareza":81}},
    {"name":"Baldur","pantheon":"Nórdico","img":"/static/zeus.jpg","attrs":{"poder":85,"sabiduria":88,"velocidad":85,"influencia":84,"rareza":88}},
    {"name":"Hathor","pantheon":"Egipcio","img":"/static/zeus.jpg","attrs":{"poder":82,"sabiduria":80,"velocidad":70,"influencia":83,"rareza":85}},
    {"name":"Eris","pantheon":"Griego","img":"/static/zeus.jpg","attrs":{"poder":78,"sabiduria":75,"velocidad":65,"influencia":79,"rareza":80}}
]

def build_32_cards():
    cards = deepcopy(MYTH_CARDS_TEMPLATE)
    i = 0
    while len(cards) < 32:
        base = deepcopy(MYTH_CARDS_TEMPLATE[i % len(MYTH_CARDS_TEMPLATE)])
        base['name'] = f"{base['name']} {1 + (len(cards) // len(MYTH_CARDS_TEMPLATE))}"
        cards.append(base)
        i += 1
    for idx, c in enumerate(cards[:32]):
        c['code'] = CODES[idx]
        c['img'] = 'http://localhost:5000/static/zeus.jpg'
    return cards[:32]

# --- Estado en memoria de las partidas ---
games = {}

# --- Rutas ---
@app.route("/")
def home():
    return jsonify({"message":"Card Match Battle backend activo"})

@app.route("/crear_partida", methods=["POST"])
def create_room():
    data = request.get_json() or {}
    host_name = data.get("host") or "Host"
    room = gen_room_code(5)
    games[room] = {
        "players": [],
        "started": False,
        "turn_index": 0,
        "pile": [],
        "last_play_attr": None,
        "created_at": time.time(),
        "timer_thread": None,
        "cards": build_32_cards(),
        "host": host_name
    }
    return jsonify({"room": room})

# --- Socket handlers ---
@socketio.on("connect")
def on_connect():
    print("Cliente conectado:", request.sid)
    emit("server_message", {"msg":"Conectado al backend"})

@socketio.on("disconnect")
def on_disconnect():
    print("Cliente desconectado:", request.sid)
    for room, g in list(games.items()):
        g["players"] = [p for p in g["players"] if p.get("sid") != request.sid]
        if g["players"]:
            emit("players_updated", {"players":[p["name"] for p in g["players"]]}, to=room)
        else:
            # Si no quedan jugadores, eliminar la partida
            del games[room]

@socketio.on("join_room")
def handle_join(data):
    room = data.get("room")
    name = data.get("name") or "Player"
    sid = request.sid
    
    if room not in games:
        emit("error", {"msg":"Sala no encontrada"}, to=sid)
        return
    
    g = games[room]
    
    # Verificar si el nombre ya existe en la sala
    if any(p["name"] == name for p in g["players"]):
        emit("error", {"msg":"Nombre ya existe en esta sala"}, to=sid)
        return
        
    if len(g["players"]) >= 7:
        emit("error", {"msg":"Sala llena"}, to=sid)
        return
        
    player = {"sid": sid, "name": name, "stack": []}
    g["players"].append(player)
    join_room(room)
    
    emit("joined_room", {"room":room, "name":name}, to=sid)
    emit("players_updated", {"players":[p["name"] for p in g["players"]]}, to=room)
    
    # Si hay 7 jugadores, iniciar automáticamente
    if len(g["players"]) == 7 and not g["started"]:
        start_game(room)

@socketio.on("start_game")
def handle_start(data):
    room = data.get("room")
    if room not in games:
        emit("error", {"msg":"Sala no encontrada"})
        return
    if games[room]["started"]:
        emit("error", {"msg":"Juego ya iniciado"})
        return
    if len(games[room]["players"]) < 2:
        emit("error", {"msg":"Se necesitan al menos 2 jugadores"})
        return
    start_game(room)

def start_game(room):
    g = games[room]
    g["started"] = True
    deck = deepcopy(g["cards"])
    random.shuffle(deck)
    players = g["players"]
    n = len(players)

    # Repartir cartas
    for i, card in enumerate(deck):
        players[i % n]["stack"].append(deepcopy(card))

    # Determinar quién empieza según las reglas
    start_player = determine_starting_player(players)
    g["turn_index"] = players.index(start_player)

    # Iniciar temporizador de 30 minutos
    def timer_task(room_code):
        time.sleep(GAME_DURATION)
        finalize_by_time(room_code)
    
    t = threading.Thread(target=timer_task, args=(room,), daemon=True)
    g["timer_thread"] = t
    t.start()

    # Notificar inicio del juego
    emit("game_started", {}, to=room)

    # Enviar estado inicial
    update_game_state(room)

    # Notificar turno actual
    current_player = players[g["turn_index"]]
    emit("turn_changed", {"turn_name": current_player["name"]}, to=room)

def determine_starting_player(players):
    """Determina el jugador inicial según las reglas"""
    priority_cards = ["1A", "1B", "1C", "1D", "2A", "2B", "2C", "2D"]
    
    for card_code in priority_cards:
        for player in players:
            if player["stack"] and player["stack"][0].get("code") == card_code:
                return player
    
    # Si ninguna carta prioritaria está en juego, usar el primer jugador
    return players[0]

def update_game_state(room):
    """Actualiza el estado del juego para todos los jugadores"""
    g = games[room]
    stacks = {p["name"]: len(p["stack"]) for p in g["players"]}
    
    # Enviar stacks a todos
    emit("stacks_update", {"stacks": stacks}, to=room)
    
    # Enviar carta superior a cada jugador
    for p in g["players"]:
        top_card = p["stack"][0] if p["stack"] else None
        socketio.emit("your_top_card", {"card": top_card}, to=p["sid"])

@socketio.on("choose_attribute")
def on_choose_attribute(data):
    room = data.get("room")
    attr = data.get("attr")
    sid = request.sid
    
    if room not in games:
        emit("error", {"msg":"Sala no encontrada"}, to=sid)
        return
        
    g = games[room]
    current_player = g["players"][g["turn_index"]]
    
    if current_player["sid"] != sid:
        emit("error", {"msg":"No es tu turno"}, to=sid)
        return

    g["last_play_attr"] = attr
    emit("attribute_selected", {"attr": attr, "player": current_player["name"]}, to=room)

    # Resolver la ronda inmediatamente
    resolve_round(room)

def resolve_round(room):
    g = games[room]
    attr = g["last_play_attr"]
    plays = []
    
    # Cada jugador juega su carta superior
    for p in g["players"]:
        if p["stack"]:
            card = p["stack"].pop(0)  # Tomar carta superior
            g["pile"].append(card)
            plays.append({"player": p["name"], "card": card, "value": card["attrs"].get(attr, 0)})
        else:
            plays.append({"player": p["name"], "card": None, "value": -1})

    # Enviar resultado de la ronda
    emit("round_played", {
        "plays": plays, 
        "attr": attr, 
        "pile_count": len(g["pile"])
    }, to=room)

    # Determinar ganador
    valid_plays = [p for p in plays if p["value"] >= 0]
    if not valid_plays:
        # No hay cartas válidas, empate
        emit("round_tie", {"winners": []}, to=room)
        next_turn(room)
        return

    max_value = max(p["value"] for p in valid_plays)
    winners = [p["player"] for p in valid_plays if p["value"] == max_value]

    if len(winners) == 1:
        # Hay un ganador único
        winner_name = winners[0]
        winner = next(p for p in g["players"] if p["name"] == winner_name)
        
        # El ganador recoge todas las cartas
        winner["stack"].extend(g["pile"])
        g["pile"] = []
        
        # El ganador será el siguiente en jugar
        g["turn_index"] = g["players"].index(winner)
        
        emit("round_winner", {
            "winner": winner_name, 
            "stacks": {p["name"]: len(p["stack"]) for p in g["players"]}
        }, to=room)
        
        # Verificar si el ganador tiene todas las cartas
        if len(winner["stack"]) == TOTAL_CARDS:
            emit("game_over", {"winner": winner_name}, to=room)
            return
            
    else:
        # Empate - las cartas se quedan en la pila
        emit("round_tie", {"winners": winners}, to=room)

    # Siguiente turno
    next_turn(room)

def next_turn(room):
    g = games[room]
    
    # Actualizar estado del juego
    update_game_state(room)
    
    # Notificar siguiente turno
    current_player = g["players"][g["turn_index"]]
    emit("turn_changed", {"turn_name": current_player["name"]}, to=room)

def finalize_by_time(room):
    if room not in games:
        return
        
    g = games[room]
    stacks = {p["name"]: len(p["stack"]) for p in g["players"]}
    max_cards = max(stacks.values())
    winners = [name for name, count in stacks.items() if count == max_cards]
    
    if len(winners) == 1:
        emit("game_over", {"winner": winners[0]}, to=room)
    else:
        emit("game_over", {"winner": winners, "tie": True}, to=room)

@socketio.on("leave_room")
def on_leave(data):
    room = data.get("room")
    sid = request.sid
    if room in games:
        g = games[room]
        g["players"] = [p for p in g["players"] if p["sid"] != sid]
        leave_room(room)
        emit("players_updated", {"players":[p["name"] for p in g["players"]]}, to=room)

if __name__ == "__main__":
    print("Iniciando Card Match Battle backend en http://127.0.0.1:5000")
    socketio.run(app, host="0.0.0.0", port=5000)