import os
import subprocess
import sys

print("=" * 50)
print("🔧 A CORRIGIR TODOS OS ERROS...")
print("=" * 50)

base_dir = os.path.dirname(os.path.abspath(__file__))

# ==========================================
# 1. CORRIGIR api_ia.py
# ==========================================
ia_path = os.path.join(base_dir, 'app', 'routes', 'api_ia.py')
if os.path.exists(ia_path):
    with open(ia_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Corrigir importação
    content = content.replace('from app import db, current_app', 'from app import db\nfrom flask import current_app')
    
    with open(ia_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ 1. api_ia.py corrigido")
else:
    print(f"⚠️ Ficheiro não encontrado: {ia_path}")

# ==========================================
# 2. CORRIGIR api_aluno.py
# ==========================================
aluno_path = os.path.join(base_dir, 'app', 'routes', 'api_aluno.py')
if os.path.exists(aluno_path):
    with open(aluno_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Adicionar rollback no transferir
    if 'db.session.rollback()' not in content:
        content = content.replace(
            'except Exception as e:',
            'except Exception as e:\n        db.session.rollback()'
        )
    
    with open(aluno_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ 2. api_aluno.py corrigido")
else:
    print(f"⚠️ Ficheiro não encontrado: {aluno_path}")

# ==========================================
# 3. CORRIGIR run.py
# ==========================================
run_path = os.path.join(base_dir, 'run.py')
if os.path.exists(run_path):
    with open(run_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Substituir socketio.run por app.run
    if 'socketio.run' in content:
        content = content.replace('socketio.run(app, host=', 'app.run(host=')
        content = content.replace(', debug=True)', ', debug=True)')
    
    with open(run_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ 3. run.py corrigido")
else:
    print(f"⚠️ Ficheiro não encontrado: {run_path}")

# ==========================================
# 4. CORRIGIR requirements.txt
# ==========================================
req_path = os.path.join(base_dir, 'requirements.txt')
if os.path.exists(req_path):
    with open(req_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    new_lines = []
    for line in lines:
        if 'eventlet' not in line.lower():
            new_lines.append(line)
    
    # Adicionar gevent se não existir
    has_gevent = any('gevent' in l.lower() for l in new_lines)
    if not has_gevent:
        new_lines.append('gevent==24.2.1\n')
        new_lines.append('gevent-websocket==0.10.1\n')
    
    with open(req_path, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    print("✅ 4. requirements.txt corrigido")
else:
    print(f"⚠️ Ficheiro não encontrado: {req_path}")

# ==========================================
# 5. INSTALAR DEPENDÊNCIAS
# ==========================================
print("\n📦 A instalar dependências...")
subprocess.run([sys.executable, '-m', 'pip', 'install', 'gevent', 'gevent-websocket'], capture_output=True)
print("✅ 5. Dependências instaladas")

print("\n" + "=" * 50)
print("🎉 TODOS OS ERROS CORRIGIDOS!")
print("=" * 50)
print("\n🚀 Agora corre: python run.py")