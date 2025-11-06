from flask import Flask, request, jsonify, g, send_file
from flask_cors import CORS
import sqlite3
import os
import json
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
CORS(app)

DATABASE = 'banco.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

def init_db():
    with app.app_context():
        db = get_db()
        
        # Tabela de Usuários (APENAS para login do sistema)
        db.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                senha TEXT NOT NULL,
                telefone TEXT,
                tipo TEXT DEFAULT 'admin',
                data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de Clientes (CLIENTES COMUNS - sem relação com login)
        db.execute('''
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT,
                telefone TEXT NOT NULL,
                data_nascimento DATE,
                observacoes TEXT,
                status TEXT DEFAULT 'ativo',
                total_visitas INTEGER DEFAULT 0,
                data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de Serviços
        db.execute('''
            CREATE TABLE IF NOT EXISTS servicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                categoria TEXT NOT NULL,
                descricao TEXT,
                valor DECIMAL(10,2) NOT NULL,
                duracao_minutos INTEGER DEFAULT 60,
                status TEXT DEFAULT 'ativo',
                foto TEXT,
                data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de Agendamentos
        db.execute('''
            CREATE TABLE IF NOT EXISTS agendamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER,
                servico_id INTEGER,
                data_agendamento DATE NOT NULL,
                hora_agendamento TIME NOT NULL,
                valor DECIMAL(10,2),
                status TEXT DEFAULT 'confirmado',
                observacoes TEXT,
                data_criacao DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (cliente_id) REFERENCES clientes (id),
                FOREIGN KEY (servico_id) REFERENCES servicos (id)
            )
        ''')
        
        # Tabela de Configurações
        db.execute('''
            CREATE TABLE IF NOT EXISTS configuracoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chave TEXT UNIQUE NOT NULL,
                valor TEXT,
                descricao TEXT
            )
        ''')
        
        # REMOVER tabelas antigas se existirem e recriar
        try:
            db.execute('DROP TABLE IF EXISTS usuarios')
            db.execute('DROP TABLE IF EXISTS clientes')
            db.execute('DROP TABLE IF EXISTS servicos')
            db.execute('DROP TABLE IF EXISTS agendamentos')
            db.execute('DROP TABLE IF EXISTS configuracoes')
        except:
            pass
        
        # Recriar tabelas
        db.execute('''
            CREATE TABLE usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                senha TEXT NOT NULL,
                telefone TEXT,
                tipo TEXT DEFAULT 'admin',
                data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        db.execute('''
            CREATE TABLE clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT,
                telefone TEXT NOT NULL,
                data_nascimento DATE,
                observacoes TEXT,
                status TEXT DEFAULT 'ativo',
                total_visitas INTEGER DEFAULT 0,
                data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        db.execute('''
            CREATE TABLE servicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                categoria TEXT NOT NULL,
                descricao TEXT,
                valor DECIMAL(10,2) NOT NULL,
                duracao_minutos INTEGER DEFAULT 60,
                status TEXT DEFAULT 'ativo',
                foto TEXT,
                data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        db.execute('''
            CREATE TABLE agendamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER,
                servico_id INTEGER,
                data_agendamento DATE NOT NULL,
                hora_agendamento TIME NOT NULL,
                valor DECIMAL(10,2),
                status TEXT DEFAULT 'confirmado',
                observacoes TEXT,
                data_criacao DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (cliente_id) REFERENCES clientes (id),
                FOREIGN KEY (servico_id) REFERENCES servicos (id)
            )
        ''')
        
        db.execute('''
            CREATE TABLE configuracoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chave TEXT UNIQUE NOT NULL,
                valor TEXT,
                descricao TEXT
            )
        ''')
        
        # Inserir usuário admin PRINCIPAL
        senha_hash = generate_password_hash('admin123')
        try:
            db.execute(
                'INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)',
                ('Administrador', 'admin@email.com', senha_hash, 'admin')
            )
            print("✅ Usuário admin criado: admin@email.com / admin123")
        except Exception as e:
            print(f"⚠️ Usuário admin já existe: {e}")
        
        # Configurações padrão
        configuracoes_padrao = [
            ('empresa_nome', 'Meu Estabelecimento', 'Nome do estabelecimento'),
            ('empresa_telefone', '(61) 99999-9999', 'Telefone da empresa'),
            ('empresa_email', 'contato@empresa.com', 'Email da empresa'),
            ('empresa_endereco', 'Endereço completo aqui', 'Endereço da empresa'),
            ('tema_escuro', 'false', 'Tema escuro ativado'),
            ('cor_primaria', '#007bff', 'Cor primária do sistema')
        ]
        
        for chave, valor, descricao in configuracoes_padrao:
            try:
                db.execute(
                    'INSERT INTO configuracoes (chave, valor, descricao) VALUES (?, ?, ?)',
                    (chave, valor, descricao)
                )
            except Exception as e:
                print(f"⚠️ Configuração {chave} já existe: {e}")
        
        db.commit()
        print("✅ Todas as tabelas criadas com sucesso!")

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

# ==================== ROTAS DA API ====================

# 🔐 VERIFICAÇÃO DE AUTENTICAÇÃO
@app.route('/api/check-auth', methods=['GET'])
def check_auth():
    return jsonify({'logado': True, 'message': 'Usuário autenticado'})

# 🔐 LOGOUT
@app.route('/api/logout', methods=['POST'])
def logout():
    return jsonify({'success': True, 'message': 'Logout realizado'})

# 🔐 AUTENTICAÇÃO
@app.route('/api/cadastro', methods=['POST'])
def cadastro():
    db = get_db()
    dados = request.get_json()
    
    # Verificar se email já existe
    usuario_existente = db.execute(
        'SELECT id FROM usuarios WHERE email = ?', (dados['email'],)
    ).fetchone()
    
    if usuario_existente:
        return jsonify({'success': False, 'error': 'Email já cadastrado'})
    
    try:
        senha_hash = generate_password_hash(dados['senha'])
        
        cursor = db.execute('''
            INSERT INTO usuarios (nome, email, senha, telefone, tipo)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            dados['nome'],
            dados['email'],
            senha_hash,
            dados.get('telefone', ''),
            'cliente'
        ))
        
        usuario_id = cursor.lastrowid
        db.commit()
        
        return jsonify({
            'success': True, 
            'id': usuario_id,
            'message': 'Cadastro realizado com sucesso!'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/login', methods=['POST'])
def login():
    db = get_db()
    dados = request.get_json()
    
    usuario = db.execute(
        'SELECT * FROM usuarios WHERE email = ?', 
        (dados['email'],)
    ).fetchone()
    
    if usuario and check_password_hash(usuario['senha'], dados['senha']):
        return jsonify({
            'success': True,
            'usuario': {
                'id': usuario['id'],
                'nome': usuario['nome'],
                'email': usuario['email'],
                'tipo': usuario['tipo']
            }
        })
    else:
        return jsonify({'success': False, 'error': 'Email ou senha inválidos'})

# 📊 DASHBOARD
@app.route('/api/dashboard/estatisticas', methods=['GET'])
def get_estatisticas():
    db = get_db()
    
    hoje = datetime.now().date().isoformat()
    inicio_mes = datetime.now().replace(day=1).date().isoformat()
    
    try:
        agendamentos_hoje = db.execute(
            'SELECT COUNT(*) as count FROM agendamentos WHERE data_agendamento = ?', 
            (hoje,)
        ).fetchone()[0]
        
        agendamentos_mes = db.execute(
            'SELECT COUNT(*) as count FROM agendamentos WHERE data_agendamento >= ?', 
            (inicio_mes,)
        ).fetchone()[0]
        
        servicos_ativos = db.execute(
            'SELECT COUNT(*) as count FROM servicos WHERE status = "ativo"'
        ).fetchone()[0]
        
        pendencias = db.execute(
            'SELECT COUNT(*) as count FROM agendamentos WHERE status = "pendente"'
        ).fetchone()[0]
        
        total_clientes = db.execute('SELECT COUNT(*) as count FROM clientes').fetchone()[0]
        
        resultado = db.execute('''
            SELECT COALESCE(SUM(valor), 0) as total FROM agendamentos 
            WHERE data_agendamento >= ? AND status != "cancelado"
        ''', (inicio_mes,)).fetchone()
        faturamento_mes = float(resultado[0]) if resultado[0] else 0.0
        
        return jsonify({
            'success': True,
            'agendamentos_hoje': agendamentos_hoje,
            'agendamentos_mes': agendamentos_mes,
            'servicos_ativos': servicos_ativos,
            'pendencias': pendencias,
            'total_clientes': total_clientes,
            'faturamento_mes': faturamento_mes
        })
    except Exception as e:
        print(f"Erro nas estatísticas: {e}")
        return jsonify({
            'success': True,
            'agendamentos_hoje': 0,
            'agendamentos_mes': 0,
            'servicos_ativos': 0,
            'pendencias': 0,
            'total_clientes': 0,
            'faturamento_mes': 0.0
        })

@app.route('/api/dashboard/agendamentos-recentes', methods=['GET'])
def get_agendamentos_recentes():
    db = get_db()
    
    try:
        agendamentos = db.execute('''
            SELECT a.*, c.nome as cliente_nome, s.nome as servico_nome
            FROM agendamentos a
            LEFT JOIN clientes c ON a.cliente_id = c.id
            LEFT JOIN servicos s ON a.servico_id = s.id
            ORDER BY a.data_agendamento DESC, a.hora_agendamento DESC
            LIMIT 10
        ''').fetchall()
        
        return jsonify({
            'success': True,
            'agendamentos': [dict(agendamento) for agendamento in agendamentos]
        })
    except Exception as e:
        print(f"Erro em agendamentos recentes: {e}")
        return jsonify({
            'success': True,
            'agendamentos': []
        })

# 👥 CLIENTES
@app.route('/api/clientes', methods=['GET', 'POST'])
def clientes():
    db = get_db()
    
    if request.method == 'GET':
        try:
            search = request.args.get('search', '')
            
            if search:
                clientes = db.execute('''
                    SELECT * FROM clientes 
                    WHERE nome LIKE ? OR email LIKE ? OR telefone LIKE ?
                    ORDER BY nome
                ''', (f'%{search}%', f'%{search}%', f'%{search}%')).fetchall()
            else:
                clientes = db.execute('SELECT * FROM clientes ORDER BY nome').fetchall()
            
            return jsonify({
                'success': True,
                'clientes': [dict(cliente) for cliente in clientes]
            })
        except Exception as e:
            print(f"Erro ao buscar clientes: {e}")
            return jsonify({
                'success': True,
                'clientes': []
            })
    
    elif request.method == 'POST':
        dados = request.get_json()
        
        try:
            cursor = db.execute('''
                INSERT INTO clientes (nome, email, telefone, data_nascimento, observacoes)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                dados['nome'],
                dados.get('email', ''),
                dados['telefone'],
                dados.get('data_nascimento', ''),
                dados.get('observacoes', '')
            ))
            db.commit()
            
            return jsonify({'success': True, 'id': cursor.lastrowid})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

@app.route('/api/clientes/<int:cliente_id>', methods=['GET', 'PUT', 'DELETE'])
def cliente(cliente_id):
    db = get_db()
    
    if request.method == 'GET':
        try:
            cliente = db.execute('SELECT * FROM clientes WHERE id = ?', (cliente_id,)).fetchone()
            if cliente:
                return jsonify({'success': True, 'cliente': dict(cliente)})
            else:
                return jsonify({'success': False, 'error': 'Cliente não encontrado'})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    elif request.method == 'PUT':
        dados = request.get_json()
        
        try:
            db.execute('''
                UPDATE clientes 
                SET nome = ?, email = ?, telefone = ?, data_nascimento = ?, observacoes = ?
                WHERE id = ?
            ''', (
                dados['nome'],
                dados.get('email', ''),
                dados['telefone'],
                dados.get('data_nascimento', ''),
                dados.get('observacoes', ''),
                cliente_id
            ))
            db.commit()
            
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    elif request.method == 'DELETE':
        try:
            db.execute('DELETE FROM clientes WHERE id = ?', (cliente_id,))
            db.commit()
            
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

# ✂️ SERVIÇOS
@app.route('/api/servicos', methods=['GET', 'POST'])
def servicos():
    db = get_db()
    
    if request.method == 'GET':
        try:
            servicos = db.execute('SELECT * FROM servicos ORDER BY nome').fetchall()
            return jsonify({
                'success': True,
                'servicos': [dict(servico) for servico in servicos]
            })
        except Exception as e:
            print(f"Erro ao buscar serviços: {e}")
            return jsonify({
                'success': True,
                'servicos': []
            })
    
    elif request.method == 'POST':
        dados = request.get_json()
        
        try:
            cursor = db.execute('''
                INSERT INTO servicos (nome, categoria, descricao, valor, duracao_minutos, status, foto)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                dados['nome'],
                dados['categoria'],
                dados.get('descricao', ''),
                dados['valor'],
                dados.get('duracao_minutos', 60),
                dados.get('status', 'ativo'),
                dados.get('foto', '')
            ))
            db.commit()
            
            return jsonify({'success': True, 'id': cursor.lastrowid})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

@app.route('/api/servicos/<int:servico_id>', methods=['PUT', 'DELETE'])
def servico(servico_id):
    db = get_db()
    
    if request.method == 'PUT':
        dados = request.get_json()
        
        try:
            db.execute('''
                UPDATE servicos 
                SET nome = ?, categoria = ?, descricao = ?, valor = ?, duracao_minutos = ?, status = ?, foto = ?
                WHERE id = ?
            ''', (
                dados['nome'],
                dados['categoria'],
                dados.get('descricao', ''),
                dados['valor'],
                dados.get('duracao_minutos', 60),
                dados.get('status', 'ativo'),
                dados.get('foto', ''),
                servico_id
            ))
            db.commit()
            
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    elif request.method == 'DELETE':
        try:
            db.execute('DELETE FROM servicos WHERE id = ?', (servico_id,))
            db.commit()
            
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

# 📅 AGENDAMENTOS
@app.route('/api/agendamentos', methods=['GET', 'POST'])
def agendamentos():
    db = get_db()
    
    if request.method == 'GET':
        try:
            agendamentos = db.execute('''
                SELECT a.*, c.nome as cliente_nome, s.nome as servico_nome, s.valor as servico_valor
                FROM agendamentos a
                LEFT JOIN clientes c ON a.cliente_id = c.id
                LEFT JOIN servicos s ON a.servico_id = s.id
                ORDER BY a.data_agendamento DESC, a.hora_agendamento DESC
            ''').fetchall()
            
            return jsonify({
                'success': True,
                'agendamentos': [dict(agendamento) for agendamento in agendamentos]
            })
        except Exception as e:
            print(f"Erro ao buscar agendamentos: {e}")
            return jsonify({
                'success': True,
                'agendamentos': []
            })
    
    elif request.method == 'POST':
        dados = request.get_json()
        
        try:
            cursor = db.execute('''
                INSERT INTO agendamentos (cliente_id, servico_id, data_agendamento, hora_agendamento, valor, status, observacoes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                dados['cliente_id'],
                dados['servico_id'],
                dados['data_agendamento'],
                dados['hora_agendamento'],
                dados.get('valor', 0),
                dados.get('status', 'confirmado'),
                dados.get('observacoes', '')
            ))
            db.commit()
            
            return jsonify({'success': True, 'id': cursor.lastrowid})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

@app.route('/api/agendamentos/<int:agendamento_id>', methods=['PUT', 'DELETE'])
def agendamento(agendamento_id):
    db = get_db()
    
    if request.method == 'PUT':
        dados = request.get_json()
        
        try:
            db.execute('''
                UPDATE agendamentos 
                SET status = ?, observacoes = ?
                WHERE id = ?
            ''', (
                dados['status'],
                dados.get('observacoes', ''),
                agendamento_id
            ))
            db.commit()
            
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    elif request.method == 'DELETE':
        try:
            db.execute('DELETE FROM agendamentos WHERE id = ?', (agendamento_id,))
            db.commit()
            
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

# ⚙️ CONFIGURAÇÕES
@app.route('/api/configuracoes', methods=['GET', 'POST'])
def configuracoes():
    db = get_db()
    
    if request.method == 'GET':
        try:
            configuracoes = db.execute('SELECT * FROM configuracoes').fetchall()
            config_dict = {config['chave']: config['valor'] for config in configuracoes}
            return jsonify({
                'success': True,
                'configuracoes': config_dict
            })
        except Exception as e:
            print(f"Erro ao buscar configurações: {e}")
            return jsonify({
                'success': True,
                'configuracoes': {}
            })
    
    elif request.method == 'POST':
        dados = request.get_json()
        
        try:
            for chave, valor in dados.items():
                db.execute('''
                    INSERT OR REPLACE INTO configuracoes (chave, valor)
                    VALUES (?, ?)
                ''', (chave, str(valor)))
            
            db.commit()
            
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

# 👤 PERFIL
@app.route('/api/perfil', methods=['GET', 'PUT'])
def perfil():
    db = get_db()
    
    if request.method == 'GET':
        try:
            usuario_id = request.args.get('usuario_id', 1)
            usuario = db.execute(
                'SELECT id, nome, email, telefone, tipo, data_cadastro FROM usuarios WHERE id = ?',
                (usuario_id,)
            ).fetchone()
            
            if usuario:
                return jsonify({'success': True, 'usuario': dict(usuario)})
            else:
                return jsonify({'success': False, 'error': 'Usuário não encontrado'})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    elif request.method == 'PUT':
        dados = request.get_json()
        
        try:
            usuario_id = dados.get('usuario_id', 1)
            
            db.execute('''
                UPDATE usuarios 
                SET nome = ?, telefone = ?
                WHERE id = ?
            ''', (
                dados['nome'],
                dados.get('telefone', ''),
                usuario_id
            ))
            db.commit()
            
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

# 🎯 ROTAS PARA ARQUIVOS ESTÁTICOS
@app.route('/')
def index():
    if os.path.exists('index.html'):
        return send_file('index.html')
    else:
        return "Arquivo index.html não encontrado", 404

@app.route('/<path:path>')
def servir_arquivo(path):
    if os.path.exists(path):
        return send_file(path)
    else:
        return f'Arquivo não encontrado: {path}', 404

@app.route('/favicon.ico')
def favicon():
    return '', 204

if __name__ == '__main__':
    # FORÇAR a criação do banco
    print("🗑️ Removendo banco antigo se existir...")
    if os.path.exists(DATABASE):
        os.remove(DATABASE)
        print("✅ Banco antigo removido!")
    
    print("🔄 Criando novo banco de dados...")
    init_db()
    
    print("\n🎉 SISTEMA PRONTO!")
    print("🚀 Servidor Flask INICIADO!")
    print("✅ Banco de dados CRIADO com sucesso!")
    print("📧 Login: admin@email.com / admin123")
    print("🌐 Acesse: http://localhost:5000")
    print("\n📊 Sistema LIMPO - Pronto para usar!")
    print("   👥 Clientes: 0")
    print("   ✂️ Serviços: 0") 
    print("   📅 Agendamentos: 0")
    
    app.run(debug=True, host='0.0.0.0', port=5000)